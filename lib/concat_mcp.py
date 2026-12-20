#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تجميع Concat — طبقة التجميع النهائي في studio.

يقود خادم Concat بلا شاشة (`concat --mcp headless`) عبر عميل MCP
الرسمي (حزمة `mcp`) فوق stdio، بنفس تسلسل الاستدعاءات المثبت في
اختبار Concat (مشروع عمودي، استيراد وسائط، تسلسل صور، مسار صوتي،
عنوان هوك، كتابة متزامنة، حفظ، تصدير).

تحسين عن الاختبار الأول: الكتابة والعنوان بحدود سوداء (strokeWidth)
لتكون مقروءة فوق الصور الفاتحة.
"""
import json
import math
import os
import shutil

from lib import home_vulkan

# الاستيراد الكسول لـ mcp/anyio (انظر _ensure_mcp أدناه): استيرادهما
# أعلى الوحدة كان يكسر اختبارات البيئة العارية (test_ci_skips
# وtest_publish) — فعملياتها الفرعية تعمل بـHOME مؤقت بلا
# site-packages للمستخدم، و`import studio` يجب أن ينجح فيها بلا
# mcp. تُستوردان عند أول استخدام فعلي (assemble أو دخول MCP)،
# وتُرفع ConcatError واضحة إن غابتا. الأسماء الأربعة تبقى سمات
# على مستوى الوحدة لتحافظ اختبارات TestMcpClientConnect على نقطة
# الترقيع نفسها (mock.patch.object(concat_mcp, "Client", ...)).
anyio = None
Client = None
StdioServerParameters = None
MCPError = None


def _ensure_mcp():
    """استورد mcp/anyio عند أول حاجة إليهما (لا عند استيراد الوحدة).

    لا يكتب فوق اسم رقّعه اختبار (Client وهمي مثلًا) — يُستورد
    فقط ما ما زال None. يرفع ConcatError واضحة إن غابت الحزمة.
    """
    global anyio, Client, StdioServerParameters, MCPError
    if (anyio is None or Client is None
            or StdioServerParameters is None or MCPError is None):
        try:
            import anyio as _anyio
            from mcp import Client as _Client
            from mcp import StdioServerParameters as _Params
            from mcp.shared.exceptions import MCPError as _MCPError
        except ImportError as exc:
            raise ConcatError(
                "حزمة mcp غير مثبّتة — ثبّت المتطلبات: "
                "pip install -r requirements.txt (mcp[cli]==2.3.0)"
            ) from exc
        if anyio is None:
            anyio = _anyio
        if Client is None:
            Client = _Client
        if StdioServerParameters is None:
            StdioServerParameters = _Params
        if MCPError is None:
            MCPError = _MCPError


class ConcatError(Exception):
    pass


# الأدوات الـ12 التي يستدعيها assemble() فعليًا، بترتيب الاستدعاء —
# وtitle_add + clip_update (حركة العنوان) يُتخطَّيان حين title=None
# (خيار بلا عنوان، جولة v0.1.62: العنوان هو الهوك نفسه فيُحرق
# لاحقًا بـhook-title بدل تضاعفه هنا).
EXPECTED_TOOLS = [
    "project_create", "timeline_read", "media_import",
    "clips_add_sequence", "track_add", "clip_add", "title_add",
    "clip_update", "captions_add", "project_save", "export_start",
    "export_wait",
]


class MCP:
    """عميل Concat عبر الـSDK الرسمي (`mcp`).

    مدير سياق غير متزامن: الدخول يطلق الخادم (`concat --mcp headless`)
    ويتفاوض على البروتوكول ويتحقق من الأدوات الـ12؛ والخروج يغلق
    العميل وملف السجل.
    """

    def __init__(self, concat_bin, log_path):
        self.concat_bin = concat_bin
        self.log_path = log_path
        self.client = None
        self.log = None
        self._client = None

    async def __aenter__(self):
        _ensure_mcp()
        # VK_ICD_FILENAMES منزلي (~/opt/mesa): Concat يحتاج
        # lavapipe وبلاه يفشل STUDIO-CONCAT-001؛ المنزلي ينجو
        # من مسح apt مع كل ريستارت (حل دائم 2026-12-12).
        params = StdioServerParameters(
            command=self.concat_bin, args=["--mcp", "headless"],
            env=home_vulkan.vulkan_env())
        self._client = Client(params, read_timeout_seconds=300)
        try:
            self.client = await self._client.__aenter__()
            if not self.client.protocol_version:
                raise ConcatError("لم يتفاوض Concat على إصدار بروتوكول")
            caps = self.client.server_capabilities
            if caps is None or not getattr(caps, "tools", None):
                raise ConcatError("خادم Concat لا يعلن قدرة الأدوات")
            tools = await self.client.list_tools()
            names = [t.name for t in tools.tools]
            missing = [t for t in EXPECTED_TOOLS if t not in names]
            if missing:
                raise ConcatError("أدوات ناقصة في Concat: %s"
                                  % ", ".join(missing))
            self.log = open(self.log_path, "a", encoding="utf-8")
        except Exception:
            try:
                await self._client.__aexit__(None, None, None)
            except Exception:
                pass
            raise
        return self

    async def __aexit__(self, *exc):
        try:
            if self._client is not None:
                await self._client.__aexit__(*exc)
        finally:
            if self.log is not None:
                try:
                    self.log.close()
                except Exception:
                    pass
                self.log = None
        return False

    async def call(self, tool, args, timeout=300):
        _ensure_mcp()
        try:
            with anyio.fail_after(timeout):
                res = await self.client.call_tool(tool, args)
        except TimeoutError:
            raise ConcatError("لا رد من Concat خلال %s ثانية" % timeout)
        except MCPError as e:
            raise ConcatError("%s فشل: %s" % (tool, str(e)[:600]))
        except Exception as e:
            raise ConcatError("%s فشل: %s" % (tool, str(e)[:600]))
        self._log_call(tool, res)
        return res

    def _log_call(self, tool, res):
        """سطر JSON واحد {tool, res} في السجل؛ لا يرفع أبدًا."""
        try:
            data = res.model_dump(mode="json")
        except Exception:
            try:
                data = {
                    "content": [
                        {"type": getattr(c, "type", None),
                         "text": getattr(c, "text", "")}
                        for c in res.content
                    ],
                    "is_error": bool(getattr(res, "is_error", False)),
                }
                sc = getattr(res, "structured_content", None)
                if sc is not None:
                    data["structured_content"] = sc
            except Exception:
                return
        try:
            self.log.write(json.dumps({"tool": tool, "res": data},
                                      ensure_ascii=False, default=str, allow_nan=False) + "\n")
            self.log.flush()
        except Exception:
            pass

    def result(self, res, tool):
        if res.is_error:
            text = "".join(c.text for c in res.content
                           if getattr(c, "type", None) == "text")
            raise ConcatError("%s فشل: %s" % (tool, text[:600]))
        if res.structured_content is not None:
            return res.structured_content
        text = "".join(c.text for c in res.content
                       if getattr(c, "type", None) == "text")
        try:
            return json.loads(text) if text else {}
        except Exception:
            return {}


TITLE_STYLE = {
    "fontFamily": "Noto Kufi Arabic",
    "fontSize": 0.06,
    "fontWeight": 700,
    "color": "#FFFFFF",
    "align": "center",
    "strokeWidth": 0.01,
    "strokeColor": "#000000",
    "shadow": True,
}

CAPTION_STYLE = {
    "fontFamily": "Noto Kufi Arabic",
    "fontSize": 0.045,
    "fontWeight": 600,
    "color": "#FFFFFF",
    "align": "center",
    "strokeWidth": 0.008,
    "strokeColor": "#000000",
    "shadow": True,
    # إعداد عربي مُتحقق منه في CONCAT-FEATURES-TEST.md (مشروع feat-test،
    # 2026-11-21): لوحة خلفية شبه شفافة + حد أقصى لعرض السطر حتى لا يلتصق
    # النص بحواف الإطار العمودي.
    "background": "#000000B3",
    "maxWidth": 0.9,
}

# إزاحة العنوان العمودية في Concat (كسر من ارتفاع الإطار من
# المنتصف: سالب = أعلى، موجب = أسفل؛ الكابشنات حافتها
# السفلى عند 85.16% وتنخفض إزاحتها مع عدد الأسطر —
# caption_offset_y).
# قاعدة دائمة 2026-11-22: كل نصوص الشاشة أسفل فقط، ولا نص أعلى
# أبدًا — فالعنوان يجلس أسفل الشاشة فوق الكابشنات مباشرة.
# (قبلها: -0.35 ثم -0.26 أعلى الشاشة — إصلاح 2026-11-21 كان
# يُبعده عن شارة الشعار فقط.) القيمة الأولية +0.17 تداخلت مع
# أول عبارة في ريندر حي للعنزة (عنوان 3 أسطر + عبارة أولى
# 4 أسطر) فصُححت إلى +0.12: مركز العنوان نحو y≈794 في 1280px،
# عنوان 3 أسطر (~300px) حافته السفلى ~944 وقمة العبارة ~980
# — فجوة ~36px بلا تداخل؛ و"above" أدناه طبقات لا موضع
# (الكلمة فوق الفيديو لا تحته) فيبقى True.
HOOK_OFFSET_Y = 0.12

# موضع الكابشن المعتمد 2026-12-18 بحكم المستخدم «احسن» على
# فيديو تجريبي أدوات الـ24 (Text Safe Zone): الحافة السفلى
# لكتلة الكابشن عند 85.16% من الارتفاع (هامش سفلي 190px
# عند 1280، MarginV ‏190 في ASS) بعيدًا عن واجهة المنصات،
# بدل حد الأمان القديم 92% (إصلاح 2026-12-14) الذي كان
# يلاصق منطقة أزرار/وصف المنصات. offsetY في Concat إزاحة
# **مركز** كتلة النص عن مركز الإطار (كسر من الارتفاع)،
# فالإزاحة تُحسب من عدد الأسطر المقدَّر وتُثبَّت الحافة
# السفلى الاسمية عند 85.16% لكل عبارة مهما كان عدد
# أسطرها — نفس موضع التجربة حرفيًا. الصيغة كسرية بالكامل
# فتصح في أي مقاس إطار، وعدد الأسطر يُقدَّر بقياس PIL بخط
# الكابشن نفسه (Noto Kufi Arabic) وعرض السطر الأقصى نفسه
# (maxWidth).
CAPTION_SAFE_BOTTOM_FRACTION = 1.0 - 190.0 / 1280.0
CAPTION_LINE_PITCH_FRACTION = float(CAPTION_STYLE["fontSize"]) * 1.2
# إزاحة عبارة السطر الواحد بالموضع المعتمد (احتياطي المجموعة
# الفارغة في التجميع).
CAPTION_OFFSET_Y = math.floor(
    (CAPTION_SAFE_BOTTOM_FRACTION - 0.5
     - CAPTION_LINE_PITCH_FRACTION / 2.0) * 10000) / 10000.0
TITLE_LINE_PITCH_FRACTION = float(TITLE_STYLE["fontSize"]) * 1.2
# خط قياس عرض الأسطر: Bold أوسع من وزن الكابشن 600 فيبالغ
# في عدد الأسطر قليلًا (اتجاه آمن: إزاحة أعلى)؛ وSemiBold
# بديله، وبلاهما تقدير حرفي محافظ (0.62em للحرف).
_CAPTION_FONT_FILES = (
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-SemiBold.ttf",
)
_FALLBACK_CHAR_EM = 0.62


def _measure_font(height, style):
    """خط PIL بحجم خط النمط (كسر من ارتفاع الإطار) أو None."""
    try:
        from PIL import ImageFont
    except ImportError:
        return None
    size = max(8, int(round(float(style["fontSize"]) * height)))
    for path in _CAPTION_FONT_FILES:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return None


def wrap_caption_lines(text, width, height, style=None):
    """أسطر النص كما يلفّها Concat تقريبًا: لفّ جشع على
    الكلمات بعرض أقصى maxWidth من عرض الإطار (0.9 افتراضيًا
    للعنوان بلا maxWidth)، وقياس عرض بخط النمط نفسه.
    كلمة أطول من السطر تُقسَّم حروفًا. يرجع قائمة أسطر
    (فارغة لنص فارغ)."""
    style = CAPTION_STYLE if style is None else style
    width = int(width) if width else 720
    height = int(height) if height else 1280
    max_w = float(style.get("maxWidth", 0.9)) * width
    font = _measure_font(height, style)
    font_px = float(style["fontSize"]) * height

    def measure(s):
        if font is not None:
            return float(font.getlength(s))
        return len(s) * _FALLBACK_CHAR_EM * font_px

    lines = []
    for paragraph in str(text or "").split("\n"):
        words = paragraph.split()
        if not words:
            continue
        cur = ""
        for word in words:
            # كلمة أطول من سطر كامل: قسّمها حروفًا حتى لا
            # يُقدَّر سطر واحد لنص يفيض فعلًا على أسطر.
            while measure(word) > max_w and len(word) > 1:
                cut = max(1, int(len(word) * max_w
                                 / measure(word)))
                while cut > 1 and measure(word[:cut]) > max_w:
                    cut -= 1
                if cur:
                    lines.append(cur)
                    cur = ""
                lines.append(word[:cut])
                word = word[cut:]
            trial = (cur + " " + word).strip()
            if measure(trial) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def estimate_caption_lines(text, width, height, style=None):
    """عدد أسطر النص المقدَّر عند عرضه في Concat (≥1)."""
    return max(1, len(wrap_caption_lines(text, width, height,
                                         style)))


def caption_offset_y(lines):
    """offsetY لكتلة كابشن من `lines` سطرًا: الحافة السفلى
    الاسمية مثبّتة عند الموضع المعتمد 85.16% من الارتفاع
    (هامش 190px عند 1280) لكل عدد أسطر."""
    lines = max(1, int(lines))
    # تقريب لأسفل: التقريب العادي قد يدفع الحافة فوق
    # الموضع المعتمد بجزء بكسل.
    return math.floor(
        (CAPTION_SAFE_BOTTOM_FRACTION - 0.5
         - lines * CAPTION_LINE_PITCH_FRACTION / 2.0)
        * 10000) / 10000.0


def caption_offset_y_for_text(text, width, height):
    """offsetY آمن لعبارة كابشن بعينها في إطار width×height."""
    return caption_offset_y(
        estimate_caption_lines(text, width, height))


def title_offset_y(title, width, height):
    """offsetY عنوان الهوك: HOOK_OFFSET_Y للعناوين المعتادة،
    وينخفض (يرتفع النص) فقط إن دفعت أسطر عنوان طويل حافته
    السفلى الاسمية تحت الموضع المعتمد 85.16% — نفس قاعدة
    الكابشن."""
    lines = estimate_caption_lines(title, width, height,
                                   TITLE_STYLE)
    safe = (CAPTION_SAFE_BOTTOM_FRACTION - 0.5
            - lines * TITLE_LINE_PITCH_FRACTION / 2.0)
    return round(min(HOOK_OFFSET_Y, safe), 4)


def group_captions_by_offset(caps, width, height):
    """جمّع عبارات الكابشن حسب offsetY الآمن لعدد أسطر كل
    عبارة: [(offsetY, [عبارات])] بترتيب أول ظهور للإزاحة،
    وترتيب العبارات داخل كل مجموعة كما هو — فتُرسَل كل
    مجموعة بـcaptions_add واحدة بإزاحتها، ولا عبارة تضيع
    أو تتكرر."""
    groups = {}
    order = []
    for cap in caps:
        offset = caption_offset_y_for_text(cap.get("text", ""),
                                           width, height)
        if offset not in groups:
            groups[offset] = []
            order.append(offset)
        groups[offset].append(cap)
    return [(offset, groups[offset]) for offset in order]


# حركة عنوان الهوك — مُتحقق منها في مشروع feat-test (2026-11-21):
# دخول pop وخروج fade ونبض pulse طوال مدة العنوان (4 ثوانٍ)، وتظهر
# نظيفة في الإطار المصدَّر بلا ازدواج. أسماء الحركات من مخطط Concat
# (MotionMove: pop/fade…، وClipLoop: pulse…).
TITLE_MOTION = {
    "in": {"kind": "pop", "seconds": 0.5},
    "out": {"kind": "fade", "seconds": 0.5},
    "loop": {"kind": "pulse", "seconds": 1.0, "amount": 1.0},
}


def assemble(concat_bin, projects_root, project_name, assets_dir, manifest,
             title=None, out_path=None, video=None, log_path=None):
    """يبني مشروع Concat ويصدّره. يرجع مسار ملف الفيديو عند النجاح.

    title=None (جولة v0.1.62): لا يُحرق أي عنوان ولا تُطبَّق حركة
    العنوان — للقصص التي عنوانها هو الهوك نفسه، فيُحرق لاحقًا مرة
    واحدة بـhook-title بدل تضاعفه. بعنوان معطًى السلوك كما قبل
    تمامًا (title_add مرة واحدة ثم حركة العنوان).
    """
    from lib.paths import safe_component
    safe_component(project_name, "اسم مشروع Concat")
    _ensure_mcp()
    return anyio.run(_assemble_async, concat_bin, projects_root,
                     project_name, assets_dir, manifest, title, out_path,
                     video, log_path)


async def _assemble_async(concat_bin, projects_root, project_name, assets_dir,
                          manifest, title, out_path, video, log_path):
    """التسلسل نفسه كما في assemble() المتزامنة سابقًا، عبر الـSDK."""
    from lib.paths import resolve_inside, safe_component
    images_dir = os.path.join(assets_dir, "images")
    images = []
    for n in manifest["sequence"]:
        # إصلاح اختبار اختراق 2026-11-21: اسم من البيان بلا تحقق
        # كان يشير إلى ملف خارج مجلد الأصول.
        safe_component(n, "اسم الصورة")
        images.append(resolve_inside(images_dir,
                                     os.path.join(images_dir, n),
                                     "صورة المشروع"))
    narration = os.path.join(assets_dir, "audio", "narration-full.wav")
    phrases = manifest["phrases"]
    # اسم المشروع يُحذف مجلده بـrmtree أدناه: مكوّن واحد آمن
    # وداخل جذر المشاريع حتمًا (رابط رمزي للخارج يُرفض أيضًا).
    safe_component(project_name, "اسم مشروع Concat")
    os.makedirs(projects_root, exist_ok=True)
    proj_dir = resolve_inside(
        projects_root, os.path.join(projects_root, project_name),
        "مجلد مشروع Concat")
    # إصلاح 2026-11-21: إعادة تجميع نفس التشغيل كانت تفشل لأن Concat
    # يرفض project_create على مجلد مشروع موجود. مجلد المشروع يُعاد
    # بناؤه كاملًا من البيان في كل تجميع، فإزالة النسخة القديمة آمنة
    # وتجعل assemble قابلًا لإعادة التشغيل (إعادة المحاولة بعد فشل،
    # وتغيير الخلفية/المقاس، وسلاسل البدائل في الكرونات).
    if os.path.isdir(proj_dir):
        print("مشروع Concat موجود سلفًا — يُستبدل: %s" % proj_dir)
        shutil.rmtree(proj_dir)

    async with MCP(concat_bin, log_path) as m:
        r = await m.call("project_create", {
            "location": projects_root, "name": project_name,
            "video": {"width": video["width"], "height": video["height"],
                      "rateNum": video["fps"], "rateDen": 1}})
        m.result(r, "project_create")

        r = await m.call("timeline_read", {"path": proj_dir})
        tl = m.result(r, "timeline_read")
        tracks = tl.get("tracks", [])

        ids = {}
        for path in images:
            # استيراد كل صورة مرة واحدة حتى لو تكررت في التسلسل
            name = os.path.basename(path)
            if name not in ids:
                r = await m.call("media_import", {"path": proj_dir, "file": path})
                ids[name] = m.result(r, "media_import").get("createdId")
        r = await m.call("media_import", {"path": proj_dir, "file": narration})
        aud_id = m.result(r, "media_import").get("createdId")

        seq_ids = [ids[os.path.basename(p)] for p in images]
        start = 0.0
        # تسلسل على دفعتين كالاختبار المثبت (أولًا حتى 35ث ثم الباقي)
        # — هنا دفعة واحدة تكفي لأن clips_add_sequence يقبل القائمة كاملة.
        r = await m.call("clips_add_sequence",
                         {"path": proj_dir, "mediaIds": seq_ids, "start": start})
        m.result(r, "clips_add_sequence")

        audio_track = None
        for t in tracks:
            if "audio" in str(t.get("kind", "")).lower():
                audio_track = t.get("id")
                break
        if audio_track is None:
            r = await m.call("track_add", {"path": proj_dir, "bottom": True})
            audio_track = m.result(r, "track_add").get("createdId")
        r = await m.call("clip_add", {"path": proj_dir, "mediaId": aud_id,
                                      "trackId": audio_track, "start": 0})
        m.result(r, "clip_add")

        if title is not None:
            style = dict(TITLE_STYLE)
            r = await m.call("title_add", {
                "path": proj_dir, "start": 0, "duration": 4,
                # قاعدة دائمة 2026-11-22: العنوان أسفل الشاشة فوق
                # الكابشنات (HOOK_OFFSET_Y) — لا نص أعلى أبدًا.
                # "above" طبقات لا موضع: الكلمة فوق الفيديو لا تحته.
                # الإزاحة تنخفض فقط لعنوان طويل الأسطر حتى لا
                # تلامس حافته السفلى حد الأمان (title_offset_y).
                "above": True,
                "offsetY": title_offset_y(title, video["width"],
                                          video["height"]),
                "style": dict(style, content=title)})
            title_clip = m.result(r, "title_add").get("createdId")
            # حركة العنوان المُتحقق منها (TITLE_MOTION) — دخول وخروج ونبض.
            if title_clip:
                r = await m.call("clip_update", {
                    "path": proj_dir, "clipId": title_clip,
                    "patch": {"motion": TITLE_MOTION}})
                m.result(r, "clip_update")

        caps = [{"start": p["start"], "end": p["end"], "text": p["text"]}
                for p in phrases]
        # إزاحة لكل مجموعة أسطر: الحافة السفلى مثبّتة عند
        # الموضع المعتمد 85.16% (2026-12-18 «احسن») لأن
        # الكتلة تتمدد حول مركزها — انظر
        # CAPTION_SAFE_BOTTOM_FRACTION.
        groups = group_captions_by_offset(caps, video["width"],
                                          video["height"])
        if not groups:
            groups = [(CAPTION_OFFSET_Y, [])]
        for offset_y, group_caps in groups:
            r = await m.call("captions_add", {
                "path": proj_dir, "captions": group_caps,
                "offsetY": offset_y, "style": CAPTION_STYLE})
            m.result(r, "captions_add")

        r = await m.call("project_save", {"path": proj_dir})
        m.result(r, "project_save")

        # صمود التصدير (نمط Concat 0.2.13: التصدير في عملية
        # مستقلة ويُستأنف من حيث توقف — مسح 2026-12-13): فشل
        # التصدير أو إلغاؤه لا يُسقط التجميع كله؛ المشروع محفوظ
        # أصلًا فيُعاد بدء التصدير مرة واحدة على المشروع نفسه
        # بلا إعادة بناء (وعلى Concat >= 0.2.13 يستأنف المحرك
        # من حيث توقف). مسار النجاح من أول مرة لا يتغير.
        state = {}
        for attempt in (1, 2):
            r = await m.call("export_start", {
                "path": proj_dir, "output": out_path,
                "codec": video["codec"], "crf": video["crf"],
                "width": video["width"], "height": video["height"]})
            job = m.result(r, "export_start").get("job")
            state = {}
            for _ in range(10):
                r = await m.call("export_wait",
                                 {"job": job, "timeoutSeconds": 120},
                                 timeout=180)
                state = m.result(r, "export_wait")
                if state.get("state") in ("done", "failed",
                                          "cancelled"):
                    break
            if state.get("state") == "done":
                break
            if attempt == 1:
                print("تصدير Concat لم يكتمل (%s) — إعادة بدء "
                      "التصدير على المشروع المحفوظ نفسه"
                      % state.get("state"))
        if state.get("state") != "done":
            raise ConcatError("التصدير لم يكتمل: %s" % json.dumps(state, allow_nan=False)[:400])
        if not os.path.isfile(out_path):
            raise ConcatError("انتهى التصدير لكن ملف الخرج غير موجود: %s"
                              % out_path)
        return out_path


# ------------------------------------------------------------------
# واجهة أدوات داخلية صغيرة مسماة بأفعال (google-flow-mcp §6.10
# بند 10 + §8.3.1 بند 3.1) — «بروح MCP دون MCP خارجي»: لا خادم
# ولا اتصال شبكي، بل سجل أدوات داخل العملية يربط كل فعل صغير
# بدالة عامل في lib/، بعقود إدخال/إخراج موثقة. أوامر CLI في
# studio.py أغلفة رقيقة فوق هذا السجل.
#
# الدوال الست تستدعي دوال عمال آخرين في جولة الأنماط نفسها
# بالأسماء والتوقيعات المتفق عليها بالضبط؛ وإن غابت دالة
# عامل بعدُ يرفع الاستدعاء ConcatError عربية تسمّي الواجهة
# المطلوبة بدل فشل صامت أو ادعاء نجاح.
# ------------------------------------------------------------------

def _missing_tool_interface(module, function, signature):
    """خطأ الواجهة المطلوبة: دالة عامل لم تُعرَّف بعد."""
    return ConcatError(
        "واجهة مطلوبة: الدالة %s في %s لم تُعرَّف بعد "
        "(التوقيع المتفق عليه: %s) — أكملها عاملها في جولة "
        "الأنماط ثم أعد المحاولة" % (function, module, signature))


def _worker_call(label, func, *args, **kwargs):
    """استدعِ دالة عامل وحوّل أي خطأ منها إلى ConcatError
    عربية بنفس رسالة العامل (بلا تتبّع مكدس في CLI)."""
    try:
        return func(*args, **kwargs)
    except ConcatError:
        raise
    except Exception as e:
        raise ConcatError("%s: %s" % (label, e)) from e


def tool_generate_clip(prompt, aspect="9:16", duration_seconds=8):
    """ابدأ توليد مقطع (يستدعي start_job من lib/job_registry).

    التوقيع الفعلي (جولة الأنماط): `start_job(kind, payload,
    runs_dir=None, job_id=None)` — يرجع job_id (سلسلة)
    فورًا بحالة queued. المقطع فيديو دائمًا (kind="video")؛
    والحمولة قاموس {prompt, aspect, duration_seconds}؛
    والمدة المدعومة 4/6/8/10 ثوانٍ (يفحصها العامل ويرفع
    JobRegistryError عربيًا عند مخالفتها)."""
    if not (prompt or "").strip():
        raise ConcatError("generate-clip يحتاج prompt غير فارغ")
    try:
        from lib.job_registry import start_job
    except (ImportError, AttributeError) as e:
        raise _missing_tool_interface(
            "lib/job_registry.py", "start_job",
            "start_job(kind, payload, runs_dir=None, job_id=None)"
            ) from e
    return _worker_call(
        "start_job", start_job, "video",
        {"prompt": prompt, "aspect": aspect,
         "duration_seconds": duration_seconds})


def tool_check_job(job_id, wait_seconds=45):
    """افحص مهمة (يستدعي check_job(job_id, wait_seconds=45)
    من lib/job_registry) — ينتظر حتى 45 ثانية لكل استدعاء."""
    if not (job_id or "").strip():
        raise ConcatError("check-job يحتاج job_id غير فارغ")
    try:
        from lib.job_registry import check_job
    except (ImportError, AttributeError) as e:
        raise _missing_tool_interface(
            "lib/job_registry.py", "check_job",
            "check_job(job_id, wait_seconds=45)") from e
    return _worker_call("check_job", check_job, job_id,
                        wait_seconds=wait_seconds)


def tool_show_latest(kind=None):
    """اعرض أحدث مخرج (يستدعي show_latest(kind=None) من
    lib/job_registry)."""
    try:
        from lib.job_registry import show_latest
    except (ImportError, AttributeError) as e:
        raise _missing_tool_interface(
            "lib/job_registry.py", "show_latest",
            "show_latest(kind=None)") from e
    return _worker_call("show_latest", show_latest, kind=kind)


def _shot_field(shot, field):
    if isinstance(shot, dict):
        return shot.get(field)
    return getattr(shot, field, None)


def tool_build_storyboard(brief, target_seconds=50):
    """ابنِ ستوريبورد من موجز (يستدعي build_storyboard(brief,
    target_seconds=50) من lib/scene_plan.py) — يرجع قائمة
    قواميس لقطات كل منها frame_prompt + motion_prompt +
    narrator_text + duration_seconds؛ وأي لقطة ناقصة حقلًا
    تُرفض بخطأ عربي يسمّي الحقل (عقد الإخراج لا يُرخَّى)."""
    if not (brief or "").strip():
        raise ConcatError("build-storyboard يحتاج brief غير فارغ")
    try:
        from lib.scene_plan import build_storyboard
    except (ImportError, AttributeError) as e:
        raise _missing_tool_interface(
            "lib/scene_plan.py", "build_storyboard",
            "build_storyboard(brief, target_seconds=50)") from e
    shots = _worker_call("build_storyboard", build_storyboard,
                         brief, target_seconds=target_seconds)
    if not isinstance(shots, (list, tuple)):
        raise ConcatError(
            "build_storyboard رجع %s بدل قائمة لقطات"
            % type(shots).__name__)
    required = ("frame_prompt", "motion_prompt", "narrator_text",
                "duration_seconds")
    normalized = []
    for i, shot in enumerate(shots):
        missing = [f for f in required
                   if _shot_field(shot, f) is None]
        if missing:
            raise ConcatError(
                "اللقطة %d من الستوريبورد بلا حقل: %s"
                % (i + 1, "، ".join(missing)))
        # القاموس يُنسخ كاملًا (shot وfirst_frame يمران مع
        # الحقول الأربعة)؛ والكائن يُمثَّل بالحقول الأربعة.
        if isinstance(shot, dict):
            normalized.append(dict(shot))
        else:
            normalized.append({f: _shot_field(shot, f)
                               for f in required})
    return normalized


def tool_rank_ideas(ideas):
    """رتّب أفكار قصص (يستدعي rank_story_ideas(ideas) من
    lib/story_picker.py) — يرجع الأفكار مرتبة بالأفضل أولًا."""
    if not isinstance(ideas, (list, tuple)) or not ideas:
        raise ConcatError("rank-ideas يحتاج قائمة أفكار غير فارغة")
    try:
        from lib.story_picker import rank_story_ideas
    except (ImportError, AttributeError) as e:
        raise _missing_tool_interface(
            "lib/story_picker.py", "rank_story_ideas",
            "rank_story_ideas(ideas)") from e
    return _worker_call("rank_story_ideas", rank_story_ideas, ideas)


def tool_review_draft(draft_id, decision, note=""):
    """راجع مسودة بقرار صريح (يستدعي review_draft(draft_id,
    decision, note="") من lib/publish_guard.py) — القرار
    approve | fix | reject فقط؛ وغيره يُرفض قبل الاستدعاء."""
    if not (draft_id or "").strip():
        raise ConcatError("review-draft يحتاج draft-id غير فارغ")
    if decision not in ("approve", "fix", "reject"):
        raise ConcatError(
            "قرار مراجعة غير صالح: «%s» (المسموح: approve | fix | "
            "reject)" % decision)
    try:
        from lib.publish_guard import review_draft
    except (ImportError, AttributeError) as e:
        raise _missing_tool_interface(
            "lib/publish_guard.py", "review_draft",
            "review_draft(draft_id, decision, note=\"\")") from e
    return _worker_call("review_draft", review_draft, draft_id,
                        decision, note=note)


# سجل الأدوات: الاسم ← (الوصف، وسائط الإدخال، الدالة).
# كل وسيط: {"name", "required", "default", "help"}.
INTERNAL_TOOLS = [
    {"name": "generate-clip",
     "description": "ابدأ توليد مقطع من برومبت (يرجع job_id فورًا)",
     "args": [
         {"name": "prompt", "required": True, "default": None,
          "help": "برومبت المقطع"},
         {"name": "aspect", "required": False, "default": "9:16",
          "help": "نسبة العرض (الافتراضي 9:16)"},
         {"name": "duration_seconds", "required": False, "default": 8,
          "help": "مدة المقطع بالثواني (الافتراضي 8)"},
     ],
     "call": tool_generate_clip},
    {"name": "check-job",
     "description": "افحص مهمة بالمعرّف مع انتظار حتى 45 ثانية",
     "args": [
         {"name": "job_id", "required": True, "default": None,
          "help": "معرّف المهمة"},
         {"name": "wait_seconds", "required": False, "default": 45,
          "help": "مهلة الانتظار بالثواني (الافتراضي 45)"},
     ],
     "call": tool_check_job},
    {"name": "show-latest",
     "description": "اعرض أحدث مخرج (اختياريًا بنوع محدد)",
     "args": [
         {"name": "kind", "required": False, "default": None,
          "help": "نوع المخرج (بلاه: أي نوع)"},
     ],
     "call": tool_show_latest},
    {"name": "build-storyboard",
     "description": "حوّل موجز قصة إلى ستوريبورد لقطات",
     "args": [
         {"name": "brief", "required": True, "default": None,
          "help": "موجز القصة"},
         {"name": "target_seconds", "required": False, "default": 50,
          "help": "المدة المستهدفة بالثواني (الافتراضي 50)"},
     ],
     "call": tool_build_storyboard},
    {"name": "rank-ideas",
     "description": "رتّب أفكار قصص بالأفضل أولًا",
     "args": [
         {"name": "ideas", "required": True, "default": None,
          "help": "قائمة أفكار (JSON)"},
     ],
     "call": tool_rank_ideas},
    {"name": "review-draft",
     "description": "راجع مسودة بقرار صريح (approve | fix | reject)",
     "args": [
         {"name": "draft_id", "required": True, "default": None,
          "help": "معرّف المسودة"},
         {"name": "decision", "required": True, "default": None,
          "help": "القرار: approve | fix | reject"},
         {"name": "note", "required": False, "default": "",
          "help": "ملاحظة المراجعة (اختياري)"},
     ],
     "call": tool_review_draft},
]


def list_tools():
    """عقود الأدوات الداخلية الست (اسم + وصف + وسائط) —
    بلا استدعاء أي دالة عامل."""
    return [{"name": t["name"], "description": t["description"],
             "args": [dict(a) for a in t["args"]]}
            for t in INTERNAL_TOOLS]


def call_tool(name, **kwargs):
    """استدعِ أداة داخلية بالاسم مع وسائطها؛ يرفع ConcatError
    عربية عند اسم مجهول أو وسيط مطلوب غائب أو فشل الاستدعاء."""
    tool = next((t for t in INTERNAL_TOOLS if t["name"] == name),
                None)
    if tool is None:
        raise ConcatError(
            "أداة داخلية غير معروفة: «%s» (المتاح: %s)"
            % (name, "، ".join(t["name"] for t in INTERNAL_TOOLS)))
    known = {a["name"] for a in tool["args"]}
    extra = sorted(set(kwargs) - known)
    if extra:
        raise ConcatError(
            "وسائط غير معروفة لأداة %s: %s"
            % (name, "، ".join(extra)))
    call_kwargs = {}
    for arg in tool["args"]:
        if arg["name"] in kwargs and kwargs[arg["name"]] is not None:
            call_kwargs[arg["name"]] = kwargs[arg["name"]]
        elif arg["required"]:
            raise ConcatError(
                "أداة %s تحتاج وسيطًا: %s" % (name, arg["name"]))
        elif arg["default"] is not None:
            call_kwargs[arg["name"]] = arg["default"]
    return tool["call"](**call_kwargs)
