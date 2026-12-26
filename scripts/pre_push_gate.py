#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة ما قبل الدفع — شغّلها قبل كل push-files (AGENTS.md §9).

بلا وسيطات: تقارن بصمة blob لكل ملف محلي ضد البعيد نفسه على
GitHub (لا علامة آخر دفع وحدها — درس 2026-12-16: العلامة قفزت
فوق ملفين فقالت البوابة «0 معدلة» كذبًا) وتشغّل مجموعات
الاختبار المتأثرة + عدّ الأوامر + الترخيص + help-ar.
تعذر الوصول للبعيد = فشل مغلق «لم يُتحقق من البعيد»، لا صفر
مدّعى؛ التجاوز الصريح الوحيد --allow-unverified-remote، وهو
لا يعفي حارس اكتمال الدفعة (lib/push_batch_guard.py): بعد
تحديد الدفعة وقبل أي اختبار تُفحص الوحدات الموصولة فيها
(في الدفعة أو على البعيد — درس CI #541)، وخطة --cards
(بطاقات مفصولة بـ«;» وملفاتها بفواصل) تُفحص كاملة قبل
البطاقة الأولى فلا حالة وسيطة مكسورة؛ أي مشكلة رفض
مسجَّل وخروج 1 قبل فتح أي بطاقة.
بصمات البعيد تُكاش 15 دقيقة فالتشغيلات المتقاربة لا تنادي
GitHub، وعند 429 تهدئة محفوظة متصاعدة بلا محاولات متقاربة
(--refresh-remote يجبر إعادة جلب ولا يتجاوز التهدئة).
أي فشل اختبار = خروج 1 ولا دفع. كل رفض (فشل وحدة، نطاق
مجهول، تعذر التحقق من البعيد) يُسجَّل سطر إصابة JSONL
منقّح الأسرار في ``gate-hits.jsonl`` بجوار العلامة
(``QISAS_GATE_HIT_LOG`` يبدّله، وقيمته الفارغة تعطّله).
بعد دفع ناجح متحقق: ``--mark`` (ويبطل الكاش لأن البعيد
تغيّر). TMPDIR يُثبَّت افتراضيًا على قرص مساحة العمل
(``<parent>/.<root-name>-gate-tmp``، شقيقة للجذر خارج
شجرته) داخل البوابة نفسها — لا /tmp (tmpfs ‏512M
عطّلها مرتين 2026-12-26) ولا داخل الشجرة (نسخ متداخلة
أسقطت test_doctor/test_license_headers) ولا حاجة
لتوجيه يدوي؛ قيمة صريحة خارج /tmp وخارج الشجرة تُحترم.
"""
import argparse
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import pre_push_gate as gate


def _print_remote_report(resolved):
    report = resolved["report"]
    if resolved.get("remote_source") == "cache":
        print("تحقق من البعيد: نعم — من كاش بصمات عمره %d "
              "دقيقة (بلا نداءات GitHub؛ --refresh-remote "
              "لإعادة الجلب)."
              % int(resolved["remote_cache_age_seconds"] // 60))
    else:
        print("تحقق من البعيد: نعم — بصمات blob قورنت "
              "بالبعيد نفسه (جلب حي).")
    print("  متطابقة مع البعيد: %d" % report["identical"])
    print("  مختلفة عن البعيد: %d" % len(report["changed"]))
    for rel in report["changed"]:
        print("    ~ %s" % rel)
    print("  جديدة محليًا (غائبة عن البعيد): %d"
          % len(report["new"]))
    for rel in report["new"]:
        print("    + %s" % rel)
    if report["missing_locally"]:
        print("  تحذير: موجودة بالبعيد وغائبة محليًا: %d "
              "(push-files لا يحذف — راجعها يدويًا)"
              % len(report["missing_locally"]))
        for rel in report["missing_locally"]:
            print("    - %s" % rel)
    if resolved["marker_missed"]:
        print("تحذير عمى العلامة: %d ملفًا مختلفًا عن البعيد "
              "لم تلتقطه علامة آخر دفع — لولا مقارنة البعيد "
              "لضاع من الدفعة:" % len(resolved["marker_missed"]))
        for rel in resolved["marker_missed"]:
            print("    ! %s" % rel)


def _annotate_files(root, changed, owner, repo,
                    refresh_remote=False):
    """علّق على قائمة --files بحالة كل ملف ضد البعيد.

    يرجع مجموعة ملفات البعيد مرتبة لحارس اكتمال الدفعة،
    أو None عند تعذر التحقق — وحينها يفشل الحارس مغلقًا
    (لا «فحص اختباري فقط» كما كان قبل درس CI #541).
    """
    try:
        remote, info = gate.fetch_remote_shas_info(
            owner, repo, refresh=refresh_remote)
    except gate.PrePushGateError as exc:
        print("تحذير: لم يُتحقق من البعيد (%s/%s): %s — لا "
              "ادعاء أن القائمة كل المعدّلات، وحارس اكتمال "
              "الدفعة سيفشل مغلقًا بلا مجموعة البعيد."
              % (owner, repo, exc))
        return None
    if info["source"] == "cache":
        print("حالة البعيد من كاش بصمات عمره %d دقيقة "
              "(بلا نداءات GitHub)."
              % int(info["cache_age_seconds"] // 60))
    for rel in changed:
        posix = rel.replace(os.sep, "/")
        full = os.path.join(root, rel)
        if posix not in remote:
            print("  + %s (جديد — غائب عن البعيد)" % rel)
        elif not os.path.lexists(full):
            print("  - %s (غائب محليًا — push-files لا يحذف)"
                  % rel)
        elif gate.local_blob_sha(full) == remote[posix]:
            print("  = %s (متطابق مع البعيد — دفعه بلا أثر)"
                  % rel)
        else:
            print("  ~ %s (مختلف عن البعيد)" % rel)
    return sorted(remote)


def _parse_cards(text):
    """خطة بطاقات --cards: بطاقات بـ«;» وملفات بفواصل."""
    if not text:
        return None
    return [[f.strip() for f in card.split(",") if f.strip()]
            for card in text.split(";")]


def _check_batch_guard(root, changed, remote_files, cards):
    """حارس اكتمال الدفعة قبل أي اختبار/بطاقة.

    True عند النجاح؛ عند أي مشكلة سطر إصابة مسجَّل
    ورسالة عربية وFalse (المستدعي يخرج 1).
    """
    report = gate.check_batch_completeness(
        root, changed, remote_files, cards=cards)
    if report["ok"]:
        print("حارس اكتمال الدفعة: ناجح — كل وحدة موصولة "
              "في الدفعة أو على البعيد%s."
              % ("، وخطة %d بطاقة بلا حالة وسيطة مكسورة"
                 % len(cards) if cards else ""))
        return True
    reason = ("حارس اكتمال الدفعة يرفض قبل فتح أي "
              "بطاقة:\n- " + "\n- ".join(report["problems"]))
    gate.record_gate_rejection(
        "push_batch_guard %d files" % len(changed), reason)
    print("فشلت بوابة ما قبل الدفع: %s" % reason)
    return False


def _main(argv=None):
    parser = argparse.ArgumentParser(
        description="بوابة اختبار ما قبل الدفع")
    parser.add_argument("--root", default=os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))),
        help="جذر الاستوديو")
    parser.add_argument("--since", default=None,
                        help="بداية نافذة العلامة: "
                             "\"2026-12-13 17:34\" (مساعدة فقط؛ "
                             "الحسم لمقارنة البعيد)")
    parser.add_argument("--files", default=None,
                        help="ملفات صريحة مفصولة بفواصل")
    parser.add_argument("--cards", default=None,
                        help="خطة بطاقات الدفعة بترتيب الدفع: "
                             "بطاقات مفصولة بـ«;» وملفات كل "
                             "بطاقة بفواصل — تُفحص كاملة قبل "
                             "البطاقة الأولى (لا حالة وسيطة "
                             "مكسورة)")
    parser.add_argument("--marker", default=gate.DEFAULT_MARKER,
                        help="مسار علامة آخر دفع")
    parser.add_argument("--repo", default="%s/%s" % (
        gate.DEFAULT_OWNER, gate.DEFAULT_REPO),
        help="البعيد owner/repo للمقارنة")
    parser.add_argument("--allow-unverified-remote",
                        action="store_true",
                        help="تجاوز صريح: عند تعذر البعيد اعتمد "
                             "العلامة/--since مع تحذير ظاهر "
                             "(بلا ادعاء صفر تعديلات؛ لا يعفي "
                             "حارس اكتمال الدفعة فيفشل مغلقًا)")
    parser.add_argument("--refresh-remote", action="store_true",
                        help="تجاهل كاش بصمات البعيد (15 دقيقة) "
                             "وأعد الجلب حيًا — لا يتجاوز "
                             "تهدئة 429 المحفوظة")
    parser.add_argument("--mark", action="store_true",
                        help="حدّث العلامة الآن (بعد دفع ناجح فقط)")
    parser.add_argument("--dry-run", action="store_true",
                        help="اعرض الخطة بلا تشغيل اختبارات")
    parser.add_argument("--scope", default="full",
                        help="full افتراضيًا وإلزامي قبل الدفع؛ "
                             "dev أو فئة خطر نطاق ضيق "
                             "أثناء التطوير فقط")
    args = parser.parse_args(argv)
    # TMPDIR على قرص مساحة العمل قبل أي عمل (جلب البعيد
    # وأبناء الاختبارات يرثونه) — انظر رأس الوحدة.
    gate.ensure_gate_tmpdir(args.root)

    if args.mark:
        path = gate.write_marker(args.marker)
        print("حُدّثت علامة آخر دفع: %s (%s)"
              % (path, time.strftime("%Y-%m-%d %H:%M:%S")))
        return 0

    owner, _, repo = args.repo.partition("/")
    if not owner or not repo:
        print("--repo يجب أن يكون owner/repo: %r" % args.repo)
        return 1

    if args.files:
        changed = [f.strip() for f in args.files.split(",")
                   if f.strip()]
        print("ملفات صريحة: %d" % len(changed))
        remote_files = _annotate_files(
            args.root, changed, owner, repo,
            refresh_remote=args.refresh_remote)
    else:
        if args.since:
            since = gate.parse_since(args.since)
        else:
            since = gate.read_marker(args.marker)
        try:
            resolved = gate.resolve_changed(
                args.root, since_ts=since, owner=owner,
                repo=repo,
                allow_unverified=args.allow_unverified_remote,
                refresh_remote=args.refresh_remote)
        except gate.PrePushGateError as exc:
            # رفض بوابة إنتاجي: سطر إصابة JSONL منقّح
            # (QISAS_GATE_HIT_LOG أو الافتراضي بجوار
            # العلامة) قبل الخروج — فشل السجل تحذير
            # فقط ولا يغيّر كود الخروج.
            gate.record_gate_rejection(
                "resolve_changed %s/%s" % (owner, repo),
                str(exc))
            print("فشلت بوابة ما قبل الدفع: %s" % exc)
            return 1
        changed = resolved["changed"]
        remote_files = (resolved.get("remote_files")
                        if resolved["remote_verified"]
                        else None)
        if resolved["remote_verified"]:
            _print_remote_report(resolved)
        else:
            print("تحذير: %s" % resolved["warning"])
            print("القائمة من علامة آخر دفع فقط — غير متحقق "
                  "منها ضد البعيد، وقد تفوتها ملفات. "
                  "العدد التالي ليس ادعاء اكتمال.")
            for rel in changed:
                print("  ? %s" % rel)
        print("ملفات معدّلة معتمدة للفحص: %d" % len(changed))

    # حارس اكتمال الدفعة وترتيب بطاقاتها قبل خريطة
    # الاختبارات وأي تشغيل — فشل مغلق قبل أي بطاقة.
    if not _check_batch_guard(args.root, changed, remote_files,
                              _parse_cards(args.cards)):
        return 1

    modules, uncovered = gate.map_tests(args.root, changed)
    print("مجموعات الاختبار المتأثرة: %d" % len(modules))
    for module in modules:
        print("  * %s" % module)
    if uncovered:
        print("تحذير: ملفات lib بلا اختبار مرتبط:")
        for rel in uncovered:
            print("  ! %s" % rel)
    if args.dry_run:
        print("وضع جاف — لم تُشغَّل اختبارات.")
        return 0
    if args.scope != "full":
        print("تحذير: نطاق ضيق (%s) للتطوير فقط — "
              "الدفع يستلزم --scope full." % args.scope)
    try:
        result = gate.run_gate(args.root, changed,
                               scope=args.scope)
    except gate.PrePushGateError as exc:
        print("فشلت بوابة ما قبل الدفع: %s" % exc)
        return 1
    if not result["ok"]:
        print("فشلت بوابة ما قبل الدفع (كود %d) — لا تدفع. "
              "أصلح الفشل ثم أعد البوابة."
              % result["returncode"])
        return 1
    print("نجحت بوابة ما قبل الدفع — الدفع مسموح، وبعده "
          "شغّل: python3 scripts/pre_push_gate.py --mark")
    return 0


def main(argv=None):
    """غلاف يستعيد بيئة TMPDIR بعد الانتهاء.

    ensure_gate_tmpdir يوجّه TMPDIR لقرص مساحة العمل
    أثناء عمل البوابة وأبنائها؛ عند استدعاء main داخل
    عملية أطول عمرًا (اختبارات) لا يجوز أن يبقى التوجيه
    عالقًا لمسار قد يُحذف — تُستعاد القيم الأصلية وكاش
    tempfile في finally مهما كانت النتيجة.
    """
    saved = {var: os.environ.get(var)
             for var in ("TMPDIR", "TEMP", "TMP")}
    saved_tempdir = tempfile.tempdir
    try:
        return _main(argv)
    finally:
        for var, value in saved.items():
            if value is None:
                os.environ.pop(var, None)
            else:
                os.environ[var] = value
        tempfile.tempdir = saved_tempdir


if __name__ == "__main__":
    sys.exit(main())
