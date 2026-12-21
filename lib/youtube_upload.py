#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""رافع يوتيوب عبر YouTube Data API v3 — يُشغَّل بمفسّر .venv-youtube.

أمران:
  python youtube_upload.py auth --client-secrets FILE --token FILE
      # تبادل OAuth لمرة واحدة (يفتح المتصفح لتسجيل الدخول) ويحفظ
      # token.json. لا يُستدعى تلقائيًا أبدًا — خطوة يدوية للمستخدم.
  python youtube_upload.py upload --video FILE --title T
      --description D [--tags a,b] [--privacy public|unlisted|private]
      [--publish-at ISO] [--category-id 24] [--thumbnail IMG]
      --token FILE
      # رفع resumable + صورة مصغرة اختيارية. يطبع JSON واحدًا:
      # {"video_id": ..., "url": ...} — بلا أي نص آخر على stdout.
      # --publish-at يفرض privacyStatus=private تلقائيًا (شرط
      # YouTube API للفيديو المجدول: خاص حتى موعده ثم يُنشر).
  python youtube_upload.py preflight --token FILE --title T
      --description D [--tags a,b] --video-size BYTES
      # فحص ما قبل النشر (الجولة 8 — `studio.py publish
      # --preflight`): يتحقق من التوكن أولًا (بلا شبكة)، ثم
      # ينشئ جلسة رفع قابلة للاستئناف (resumable session) بلا
      # إرسال أي بايت من الفيديو وبلا نشر أي شيء. النجاح يعني
      # «المسار يعمل من الـVM»؛ وفشل SSL (WRONG_VERSION_NUMBER
      # — بروكسي الخروج) يطبع رسالة الرفع اليدوي الجاهزة.

لا يُنشر شيء وهمي: أي فشل يخرج برمز غير صفري ورسالة على stderr.
"""
import argparse
import json
import os
import ssl
import sys
import time

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
YT_UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
UPLOAD_SESSION_URL = ("https://www.googleapis.com/upload/youtube/v3/"
                      "videos?uploadType=resumable&part=snippet,status")

# إعادة محاولة الرفع عند عطل خادم عابر فقط (إصلاح 2026-12-21):
# 500/502/503/504 تُعاد بتراجع أسّي محدود على نفس طلب
# الاستئناف (next_chunk يستأنف من حيث وقف)؛ و429 توقف صلب
# بلا أي إعادة، وباقي 4xx أخطاء منطقية لا تُعاد أبدًا.
UPLOAD_RETRYABLE_STATUSES = frozenset({500, 502, 503, 504})
UPLOAD_MAX_RETRIES = 5
UPLOAD_RETRY_BASE_SECONDS = 1.0
UPLOAD_RETRY_MAX_SECONDS = 30.0

# رسالة الرفع اليدوي الجاهزة عند فشل SSL (بروكسي الـVM يمنع
# الاتصال المباشر بـ youtube.googleapis.com — الجولة 6/8).
SSL_MANUAL_UPLOAD_MESSAGE = (
    "فشل الاتصال بـ YouTube API من هذه الـVM "
    "(SSL: WRONG_VERSION_NUMBER — بروكسي الشبكة يمنع الاتصال "
    "المباشر بـ youtube.googleapis.com) — الرفع التلقائي غير "
    "متاح من هنا. الحل: ارفع الفيديو يدويًا من YouTube Studio "
    "(https://studio.youtube.com ← «إنشاء» ← «تحميل فيديو») "
    "بالعنوان والوصف نفسيهما؛ وحزمة الرفع اليدوي تُبنى بـ "
    "`studio.py publish --video <الملف> --title <العنوان> "
    "--dry-run` لطباعة العنوان والوصف. لم يُرسَل أي بايت من "
    "الفيديو ولم يُنشر شيء.")


class PreflightError(Exception):
    """خطأ في فحص ما قبل النشر (رسالته عربية)."""


class ApprovalBlockedError(RuntimeError):
    """رفضت بوابة الموافقة النشر على يوتيوب (جولة v0.1.63).

    .exit_code: 5 عند الرفض (deny أو رفض المستخدم تفاعليًا)،
    و3 حين يحتاج النشر إجابة بشرية والتشغيل غير تفاعلي
    (سؤال معلّق مسجَّل في runs/approval-decisions.jsonl).
    فئة فرعية من RuntimeError فيمسكها main كما يمسك فشل
    الرفع — وتعيين رمز الخروج 3/5 على سطر الأوامر مهمة
    المنسّق (studio.py) لا هذا الملف.
    """

    def __init__(self, message, exit_code=5):
        self.exit_code = exit_code
        super().__init__(message)


# مرآة محلية لأرضية الأمان وأفعال القراءة في lib/approval.py —
# تُستخدم فقط عند تعذّر استيراد البوابة أو تعطّلها، حتى لا يتحوّل
# الفشل إلى allow (fail-closed). اختبار انحدار يطابقها بالأصل
# حتى لا تنحرف عنه بصمت.
_FALLBACK_SAFETY_FLOOR = frozenset({
    "delete_published", "spend_money", "change_keys",
    "delete_project_files",
})
_FALLBACK_READ_ACTIONS = frozenset({
    "read", "read_file", "read_own_files", "list_files", "list",
    "inspect", "check", "status",
})


def _fallback_approval_decision(action):
    """قرار عند تعذّر بوابة الموافقة، على قواعد approval.py:
    أرضية الأمان deny، والقراءة العادية allow، وما عداهما ask
    (المستوى الافتراضي في approval.py هو ask) — لا allow أبدًا
    لفعل مؤثر، وفعل فارغ/غير نصي deny."""
    if not isinstance(action, str) or not action.strip():
        return "deny"
    action = action.strip()
    if action in _FALLBACK_SAFETY_FLOOR:
        return "deny"
    if action in _FALLBACK_READ_ACTIONS:
        return "allow"
    return "ask"


def _require_approval(action, scope="*"):
    """افحص بوابة الموافقة قبل النشر على يوتيوب — fail-closed.

    - بلا ملف إعداد (~/.qisas-studio/approval.json غائب):
      لا سماح تلقائي؛ البوابة تقرأ الافتراضي في approval.py
      (المستوى ask) فيُسأل عن النشر.
    - أرضية الأمان: deny دائمًا حتى بلا إعداد وحتى عند
      تعذّر استيراد البوابة.
    - allow ← يمضي؛ وdeny ← ApprovalBlockedError خروج 5؛
      وask + stdin طرفية ← سؤال تفاعلي؛ وask + بلا طرفية ←
      سؤال معلّق مسجَّل + خروج 3 — بلا تعليق أبدًا.
    - أي عطل في وحدة الموافقة (استيراد/قراءة/قرار مشوّه) ←
      ask/deny على قواعد approval.py عبر
      _fallback_approval_decision — لا allow أبدًا.
    ملاحظة: هذا الملف يُشغَّل سكربتًا مستقلًا أحيانًا
    (مفسّر .venv-youtube) فيفشل `from lib import approval`
    لأن مجلد lib نفسه على sys.path — فيُضاف جذر الاستوديو
    (أب مجلد lib) إلى sys.path وتُعاد المحاولة قبل قرار
    fail-closed الاحتياطي.
    """
    try:
        from lib import approval as approval_lib
    except Exception:  # noqa: BLE001 — محاولة عبر جذر الاستوديو
        try:
            root = os.path.dirname(os.path.dirname(
                os.path.abspath(__file__)))
            if root not in sys.path:
                sys.path.insert(0, root)
            from lib import approval as approval_lib
        except Exception:  # noqa: BLE001 — بوابة غائبة = fail-closed
            approval_lib = None
    if approval_lib is None:
        decision = _fallback_approval_decision(action)
    else:
        try:
            # الأرضية المحلية تُدمج دائمًا: غياب SAFETY_FLOOR أو
            # تشوّهه في الوحدة لا يتجاوز أرضية الأمان أبدًا.
            floor = _FALLBACK_SAFETY_FLOOR | frozenset(
                getattr(approval_lib, "SAFETY_FLOOR", None) or ())
            if isinstance(action, str) \
                    and action.strip() in floor:
                raise ApprovalBlockedError(
                    "أرضية الأمان: الفعل «%s» مرفوض دائمًا — لا "
                    "موافقة تسمح به" % action, exit_code=5)
            # غياب ملف الإعداد ليس سماحًا: البوابة تقرأ الافتراضي
            # (ask) فيُسأل/يُرفض حسب approval.py.
            gate = approval_lib.ApprovalGate()
            decision = gate.check(action, scope=scope)
        except ApprovalBlockedError:
            raise
        except Exception:  # noqa: BLE001 — فشل البوابة = fail-closed
            decision = _fallback_approval_decision(action)
    if decision == "allow":
        return "allow"
    if decision == "deny":
        raise ApprovalBlockedError(
            "بوابة الموافقة رفضت النشر «%s» — اضبط مستوى "
            "الموافقة أو امنح النشر صراحةً ثم أعد النشر"
            % action, exit_code=5)
    try:
        interactive = sys.stdin.isatty()
    except Exception:  # noqa: BLE001 — بلا طرفية = غير تفاعلي
        interactive = False
    if interactive:
        try:
            answer = input(
                "النشر يحتاج موافقتك — «%s» (نعم/لا): "
                % action).strip().lower()
        except EOFError:
            raise ApprovalBlockedError(
                "النشر «%s» يحتاج موافقة بشرية — أُغلق الإدخال "
                "قبل الإجابة؛ وسُجّل السؤال المعلّق في "
                "runs/approval-decisions.jsonl" % action,
                exit_code=3)
        except KeyboardInterrupt:
            raise
        if answer in ("نعم", "ن", "yes", "y"):
            return "allow"
        raise ApprovalBlockedError(
            "رفضتَ النشر «%s» — لم يُنشر شيء" % action,
            exit_code=5)
    raise ApprovalBlockedError(
        "النشر «%s» يحتاج موافقة بشرية — التشغيل غير تفاعلي "
        "(كرون/اختبار) فسُجّل السؤال المعلّق في "
        "runs/approval-decisions.jsonl؛ أجب عنه ثم أعد النشر"
        % action, exit_code=3)


def _import_google():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload
    except ImportError as e:
        print("مكتبات Google غير مثبّتة في هذه البيئة: %s" % e,
              file=sys.stderr)
        print("ثبّتها بـ: .venv-youtube/bin/pip install "
              "google-api-python-client google-auth-oauthlib "
              "google-auth-httplib2", file=sys.stderr)
        sys.exit(2)
    return Request, Credentials, InstalledAppFlow, build, HttpError, \
        MediaFileUpload


def load_credentials(token_path):
    """اقرأ token.json وحدّثه إن انتهى. يرجع None إن غاب أو فسد."""
    _, Credentials, _, _, _, _ = _import_google()
    if not os.path.isfile(token_path):
        return None
    try:
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    except (ValueError, OSError):
        return None
    Request, _, _, _, _, _ = _import_google()
    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            with open(token_path, "w", encoding="utf-8") as f:
                f.write(creds.to_json())
        except Exception:
            return None
    return creds if creds.valid else None


def run_auth(client_secrets, token_path):
    """تبادل OAuth لمرة واحدة (يفتح المتصفح). يحفظ token.json."""
    _, _, InstalledAppFlow, _, _, _ = _import_google()
    if not os.path.isfile(client_secrets):
        print("ملف client_secrets غير موجود: %s" % client_secrets,
              file=sys.stderr)
        return 2
    flow = InstalledAppFlow.from_client_secrets_file(client_secrets,
                                                     SCOPES)
    creds = flow.run_local_server(port=0)
    parent = os.path.dirname(os.path.abspath(token_path))
    if parent:
        # المسار الافتراضي الجديد خارج المستودع — أنشئ مجلده
        # عند أول تبادل (ع4 — 2026-12-01).
        os.makedirs(parent, exist_ok=True)
    with open(token_path, "w", encoding="utf-8") as f:
        f.write(creds.to_json())
    print("حُفظ توكن يوتيوب في: %s" % token_path)
    return 0


def build_service(creds):
    _, _, _, build, _, _ = _import_google()
    return build("youtube", "v3", credentials=creds)


def build_upload_body(title, description, tags, privacy="public",
                      publish_at=None, category_id="24"):
    """ابنِ جسم videos.insert (دالة نقية — بلا مكتبات Google).

    ملاحظة API: `publishAt` لا يقبله يوتيوب إلا مع
    `privacyStatus=private` — الفيديو المجدول يُنشأ خاصًا
    ويُنشر تلقائيًا عند موعده؛ أي privacy تُمرَّر مع
    publish_at تُستبدل بـ private.
    """
    status = {"privacyStatus": privacy or "public"}
    if publish_at:
        status["privacyStatus"] = "private"
        status["publishAt"] = publish_at
    return {
        "snippet": {
            "title": title,
            "description": description,
            "tags": [t for t in tags if t],
            "categoryId": category_id or "24",
        },
        "status": status,
    }


def _http_error_status(exc):
    """رمز HTTP من HttpError (resp.status) أو None إن تعذر إثباته."""
    resp = getattr(exc, "resp", None)
    status = getattr(resp, "status", None)
    if status is None and isinstance(resp, dict):
        status = resp.get("status")
    if status is None:
        status = getattr(exc, "status_code", None)
    if status is None:
        status = getattr(exc, "status", None)
    if type(status) is bool:
        return None
    try:
        return int(status)
    except (TypeError, ValueError):
        return None


def _upload_retry_delay(failures):
    """تراجع أسّي محدود: 1، 2، 4، ... بسقف UPLOAD_RETRY_MAX_SECONDS."""
    return min(UPLOAD_RETRY_BASE_SECONDS * (2 ** (failures - 1)),
               UPLOAD_RETRY_MAX_SECONDS)


def upload_video(service, video, title, description, tags,
                 privacy="public", publish_at=None, category_id="24",
                 thumbnail=None, sleep=None,
                 max_retries=UPLOAD_MAX_RETRIES):
    """ارفع فيديو (resumable) + صورة مصغرة اختيارية. يرجع dict النتيجة.

    بوابة الموافقة أولًا (جولة v0.1.63): بلا ملف إعداد
    موافقة يُسأل (ask الافتراضي)؛ وdeny يرفع
    ApprovalBlockedError خروج 5 قبل أي شبكة؛ وask غير
    التفاعلي يرفع خروج 3 (سؤال معلّق مسجَّل).

    عطل خادم عابر (500/502/503/504) أثناء next_chunk يُعاد
    على نفس طلب الاستئناف بتراجع أسّي محدود (حتى max_retries
    إعادة متتابعة؛ أي مقطع ناجح يصفّر العدّاد). و429 توقف
    صلب بلا إعادة، وباقي 4xx والحالة غير المثبتة فشل فوري.
    sleep قابلة للحقن في الاختبارات؛ الافتراضي time.sleep.
    """
    if type(max_retries) is not int or max_retries < 0:
        raise ValueError("max_retries عدد صحيح غير سالب")
    _require_approval("publish_youtube")
    _, _, _, _, HttpError, MediaFileUpload = _import_google()
    body = build_upload_body(title, description, tags, privacy,
                             publish_at, category_id)
    media = MediaFileUpload(video, chunksize=1024 * 1024, resumable=True)
    do_sleep = sleep or time.sleep
    try:
        request = service.videos().insert(part="snippet,status",
                                          body=body, media_body=media)
        response = None
        failures = 0
        while response is None:
            try:
                _, response = request.next_chunk()
                failures = 0
            except HttpError as e:
                status = _http_error_status(e)
                if status not in UPLOAD_RETRYABLE_STATUSES \
                        or failures >= max_retries:
                    raise
                failures += 1
                delay = _upload_retry_delay(failures)
                print("عطل عابر في رفع يوتيوب (HTTP %s) — إعادة "
                      "%d/%d بعد %.0f ثانية على نفس جلسة الاستئناف"
                      % (status, failures, max_retries, delay),
                      file=sys.stderr)
                do_sleep(delay)
    except HttpError as e:
        raise RuntimeError("رفض YouTube API الرفع: %s"
                           % getattr(e, "content", e))
    video_id = response.get("id")
    if not video_id:
        raise RuntimeError("الرفع اكتمل بلا معرّف فيديو: %s" % response)
    if thumbnail and os.path.isfile(thumbnail):
        failures = 0
        while True:
            try:
                service.thumbnails().set(
                    videoId=video_id,
                    media_body=MediaFileUpload(thumbnail)).execute()
                break
            except HttpError as e:
                status = _http_error_status(e)
                if status not in UPLOAD_RETRYABLE_STATUSES \
                        or failures >= max_retries:
                    print("تحذير: فشل رفع الصورة المصغرة: %s"
                          % getattr(e, "content", e),
                          file=sys.stderr)
                    break
                failures += 1
                do_sleep(_upload_retry_delay(failures))
    return {"video_id": video_id,
            "url": "https://www.youtube.com/watch?v=%s" % video_id}


def token_file_status(token_path):
    """فحص ثابت لملف التوكن (بلا أي شبكة): يرجع
    ("ok"|"missing"|"invalid", تفصيل عربي).

    «غير صالح» = ملف تالف أو بلا refresh_token أو بلا نطاق
    الرفع. التوكن المنتهي زمنيًا (access token) بلا refresh
    فاشل يُجدَّد تلقائيًا في load_credentials — فانتهاؤه وحده
    ليس «غير صالح» هنا؛ وإن فشل التجديد يرجع load_credentials
    ‏None فيُبلَّغ «منتهٍ أو غير صالح» قبل أي محاولة إلى
    YouTube API.
    """
    if not os.path.isfile(token_path):
        return "missing", "غير موجود (%s)" % token_path
    try:
        with open(token_path, encoding="utf-8") as f:
            data = json.load(f)
    except (ValueError, OSError) as e:
        return "invalid", "تالف أو غير مقروء: %s" % e
    if not isinstance(data, dict) or not data.get("refresh_token"):
        return "invalid", "بلا refresh_token — لا يمكن تجديده"
    scopes = data.get("scopes") or []
    if scopes and YT_UPLOAD_SCOPE not in scopes:
        return "invalid", "بلا نطاق youtube.upload — الرفع سيفشل"
    return "ok", "صالح (فيه refresh_token ونطاق الرفع)"


def _is_ssl_error(exc):
    """هل هذا الخطأ فشل SSL المعروف لبروكسي الخروج؟"""
    if isinstance(exc, ssl.SSLError):
        return True
    return "WRONG_VERSION_NUMBER" in str(exc)


def create_resumable_session(creds, body, video_size, http_post=None):
    """أنشئ جلسة رفع قابلة للاستئناف بلا إرسال أي بايت من
    الفيديو: POST واحد إلى نقطة uploadType=resumable بهدف
    إنشاء الجلسة فقط (الترويسات تعلن نوع المحتوى وحجمه)؛
    والرد 200 يرجع رابط الجلسة في ترويسة Location — يُرجع
    الرابط ويُترك الرفع نفسه (لا يُرسَل أي مقطع بعده).

    http_post: دالة قابلة للحقن http_post(url, headers, data)
    -> رد فيه status_code وheaders — للاختبار بلا شبكة؛
    والافتراضي AuthorizedSession من بيانات الاعتماد.
    يرفع PreflightError برسالة عربية عند أي فشل.
    """
    if http_post is None:
        from google.auth.transport.requests import AuthorizedSession
        http_post = AuthorizedSession(creds).post
    headers = {
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Type": "video/mp4",
        "X-Upload-Content-Length": str(int(video_size)),
    }
    try:
        response = http_post(UPLOAD_SESSION_URL, headers=headers,
                             data=json.dumps(body, ensure_ascii=False, allow_nan=False))
    except Exception as e:
        if _is_ssl_error(e):
            raise PreflightError(SSL_MANUAL_UPLOAD_MESSAGE)
        raise PreflightError("تعذر الاتصال بـ YouTube API: %s" % e)
    status = getattr(response, "status_code", None)
    if status in (401, 403):
        raise PreflightError(
            "رفض YouTube API إنشاء جلسة الرفع (رمز %s) — التوكن بلا "
            "صلاحية رفع على الأرجح؛ أعد الموافقة عبر "
            "`studio.py youtube-reauth`" % status)
    if status != 200:
        raise PreflightError(
            "رفض YouTube API إنشاء جلسة الرفع (رمز HTTP %s)"
            % status)
    headers_out = getattr(response, "headers", {}) or {}
    location = (headers_out.get("Location")
                or headers_out.get("location"))
    if not location:
        raise PreflightError(
            "أنشأ YouTube API الجلسة بلا رابط استئناف (بلا ترويسة "
            "Location) — لا يمكن تأكيد المسار")
    return location


def run_preflight(token_path, title, description, tags, video_size,
                  http_post=None):
    """فحص ما قبل النشر: صلاحية التوكن أولًا (بلا شبكة)، ثم
    إنشاء جلسة رفع قابلة للاستئناف (بلا أي بايت وبلا نشر).

    يرجع {"ok": True, "session_uri": ..., "video_size": ...}.
    يرفع PreflightError برسالة عربية: توكن منتهٍ/غير صالح
    (قبل أي محاولة إلى YouTube API)، أو فشل SSL (رسالة الرفع
    اليدوي الجاهزة)، أو رفض API.
    """
    status, detail = token_file_status(token_path)
    if status != "ok":
        raise PreflightError(
            "توكن يوتيوب %s — أعد الموافقة عبر "
            "`studio.py youtube-reauth` قبل أي محاولة رفع؛ ولم "
            "تُجرَ أي محاولة شبكة إلى YouTube API." % detail)
    creds = load_credentials(token_path)
    if not creds:
        raise PreflightError(
            "توكن يوتيوب منتهٍ أو غير صالح — أعد الموافقة عبر "
            "`studio.py youtube-reauth` قبل أي محاولة رفع؛ ولم "
            "تُجرَ أي محاولة شبكة إلى YouTube API.")
    body = build_upload_body(title, description, tags, "private")
    session_uri = create_resumable_session(
        creds, body, video_size, http_post=http_post)
    return {"ok": True, "session_uri": session_uri,
            "video_size": int(video_size)}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="youtube_upload",
                                 description="رفع يوتيوب عبر Data API v3")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("auth", help="تبادل OAuth لمرة واحدة")
    p.add_argument("--client-secrets", required=True)
    p.add_argument("--token", required=True)
    p = sub.add_parser("upload", help="رفع فيديو")
    p.add_argument("--video", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--description", default="")
    p.add_argument("--tags", default="")
    p.add_argument("--privacy", default="public",
                   choices=["public", "unlisted", "private"])
    p.add_argument("--publish-at", default=None)
    p.add_argument("--category-id", default="24")
    p.add_argument("--thumbnail", default=None)
    p.add_argument("--token", required=True)
    p = sub.add_parser("preflight",
                       help="فحص ما قبل النشر: جلسة رفع بلا بايتات "
                            "وبلا نشر")
    p.add_argument("--token", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--description", default="")
    p.add_argument("--tags", default="")
    p.add_argument("--video-size", type=int, required=True)
    args = ap.parse_args(argv)
    if args.cmd == "auth":
        return run_auth(os.path.expanduser(args.client_secrets),
                        os.path.expanduser(args.token))
    if args.cmd == "preflight":
        try:
            result = run_preflight(
                os.path.expanduser(args.token), args.title,
                args.description,
                [t.strip() for t in args.tags.split(",")
                 if t.strip()],
                args.video_size)
        except PreflightError as e:
            print("فحص ما قبل النشر على يوتيوب: فشل — %s" % e,
                  file=sys.stderr)
            return 1
        print("فحص ما قبل النشر على يوتيوب: المسار يعمل من الـVM — "
              "أُنشئت جلسة رفع قابلة للاستئناف (بلا إرسال أي بايت "
              "من الفيديو وبلا نشر).")
        print("حجم الفيديو المعلن للجلسة: %d بايت"
              % result["video_size"])
        return 0
    creds = load_credentials(os.path.expanduser(args.token))
    if not creds:
        print("توكن يوتيوب غير صالح أو غائب: %s — أكمل "
              "youtube_upload.py auth أولًا"
              % os.path.expanduser(args.token), file=sys.stderr)
        return 2
    try:
        service = build_service(creds)
        result = upload_video(
            service, os.path.expanduser(args.video), args.title,
            args.description,
            [t.strip() for t in args.tags.split(",") if t.strip()],
            privacy=args.privacy, publish_at=args.publish_at,
            category_id=args.category_id,
            thumbnail=(os.path.expanduser(args.thumbnail)
                       if args.thumbnail else None))
    except RuntimeError as e:
        print("فشل الرفع: %s" % e, file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
