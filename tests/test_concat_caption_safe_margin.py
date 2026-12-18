#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبار انحدار: هامش سفلي آمن لنصوص Concat (2026-12-14).

العيب: `check --quick` على فيديو حقيقي
(~/workspace/videos/manqasha-part2-full.mp4، تجميع Concat)
أعطى passed=False بصدق — شريط نصي y=1215–1248 من 1280
يلامس الحافة السفلى، وباقي الفحوصات ناجحة. السبب:
offsetY في Concat إزاحة مركز كتلة النص، وكانت الكابشنات
تُرسَل دائمًا بـ+0.35 مهما كان عدد الأسطر فتتمدد الكتلة
حول مركزها نحو الحافة مع كل سطر إضافي.

الإصلاح في lib/concat_mcp.py: إزاحة محسوبة من عدد الأسطر
المقدَّر (caption_offset_y) تُثبّت الحافة السفلى الاسمية
عند 92% من الارتفاع كحد أقصى، وتجميع العبارات حسب
الإزاحة (group_captions_by_offset).

هذا الاختبار يقيس بكسلات فعلية: يرسم أسطر الكابشن
الملفوفة بـPIL (خط Noto Kufi Arabic نفسه) ممركزة عند
الإزاحة المحسوبة على إطار أسود، ويقيس أسفل بكسل ساطع —
ويتحقق أن الهامش السفلي ≥5% من الارتفاع (حد فحص
المنطقة الآمنة) لعبارات من سطر إلى ستة أسطر، مع ضابط
يُظهر أن الإزاحة القديمة +0.35 كانت تخترق الحد فعلًا.
"""
import os
import tempfile
import unittest
from unittest import mock

from lib import concat_mcp

WIDTH, HEIGHT = 720, 1280
SAFE_MARGIN_PX = 0.05 * HEIGHT  # حد lib/check.py QA_SAFE_MARGIN

# عبارات بعدد أسطر متدرج (الأخيرة عبارة الفيديو الفاشل
# نفسها — 5 أسطر عند 720×1280).
PHRASES = [
    "في نص الليل",
    "ماتت زهرة… فهل عاد النقش؟",
    "وكان يقول: خبز زهرة فيه نقش يبهج القلب! وماتت زهرة.",
    "اتجوز فاطنة النشيطة. تغطي العجين وتزينه بصوابعها، "
    "لكنه يقول: مش زي خبز زهرة!",
    "وفي يوم نسيت فاطنة العجين مكشوف، فداسته الدجاجات. "
    "قدمته له، فقال: ها هو النقش عاد!",
    "عبدالجبار فلاح بسيط اتجوز زهرة الكسلانة. تعجن الخبز "
    "وتسيبه مكشوف، فالدجاج يدوسه وينقشه، وتحطه على التنور!",
]


def _render_caption_bottom(text, offset_y, width=WIDTH,
                           height=HEIGHT):
    """ارسم كتلة الكابشن كما يضعها Concat (أسطر ملفوفة
    ممركزة حول (0.5+offsetY) من الارتفاع، تباعد 1.2× حجم
    الخط) على إطار أسود، وارجع (أسفل بكسل ساطع، عدد الأسطر)
    بقياس بكسلات فعلي."""
    from PIL import Image, ImageDraw, ImageFont
    lines = concat_mcp.wrap_caption_lines(text, width, height)
    font_px = int(round(
        float(concat_mcp.CAPTION_STYLE["fontSize"]) * height))
    font = None
    for path in concat_mcp._CAPTION_FONT_FILES:
        if os.path.isfile(path):
            font = ImageFont.truetype(path, font_px)
            break
    if font is None:
        raise unittest.SkipTest("خط Noto Kufi Arabic غير متاح")
    img = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(img)
    pitch = concat_mcp.CAPTION_LINE_PITCH_FRACTION * height
    center_y = (0.5 + offset_y) * height
    top_y = center_y - len(lines) * pitch / 2.0
    for i, line in enumerate(lines):
        draw.text((width / 2.0, top_y + (i + 0.5) * pitch), line,
                  font=font, fill=255, anchor="mm",
                  direction="rtl", language="ar")
    import numpy as np
    rows = np.where((np.asarray(img) > 60).any(axis=1))[0]
    return int(rows.max()), len(lines)


class TestCaptionOffsetFormula(unittest.TestCase):
    def test_bottom_never_below_safe_fraction_any_lines(self):
        for lines in range(1, 21):
            offset = concat_mcp.caption_offset_y(lines)
            bottom = (0.5 + offset + lines
                      * concat_mcp.CAPTION_LINE_PITCH_FRACTION / 2.0)
            self.assertLessEqual(
                bottom,
                concat_mcp.CAPTION_SAFE_BOTTOM_FRACTION + 1e-9,
                "أسطر=%d إزاحة=%s حافة سفلى=%.3f"
                % (lines, offset, bottom))
            # هامش ≥5% دائمًا (حد فحص المنطقة الآمنة).
            self.assertGreaterEqual(1.0 - bottom, 0.05)

    def test_adopted_safe_zone_offset_all_lines(self):
        # معتمد 2026-12-18 «احسن»: حافة سفلى 85.16% لكل
        # عدد أسطر (هامش 190px عند 1280).
        self.assertAlmostEqual(
            concat_mcp.CAPTION_SAFE_BOTTOM_FRACTION,
            1.0 - 190.0 / 1280.0)
        self.assertEqual(concat_mcp.caption_offset_y(1), 0.3245)
        self.assertEqual(concat_mcp.caption_offset_y(2), 0.2975)
        self.assertEqual(concat_mcp.caption_offset_y(5), 0.2165)

    def test_failing_phrase_estimated_five_lines(self):
        # عبارة الفيديو الفاشل عند إطار 30ث — 5 أسطر فعلًا
        # في الإطار المستخرج (شريط أخير y=1216–1248).
        lines = concat_mcp.estimate_caption_lines(
            PHRASES[4], WIDTH, HEIGHT)
        self.assertGreaterEqual(lines, 5)

    def test_title_offset_clamped_only_when_long(self):
        self.assertEqual(
            concat_mcp.title_offset_y("ماتت زهرة… فهل عاد النقش؟",
                                      WIDTH, HEIGHT),
            concat_mcp.HOOK_OFFSET_Y)
        long_title = " ".join(["كلمة طويلة"] * 40)
        self.assertLess(
            concat_mcp.title_offset_y(long_title, WIDTH, HEIGHT),
            concat_mcp.HOOK_OFFSET_Y)


class TestCaptionPixelMargin(unittest.TestCase):
    def test_rendered_bottom_margin_at_least_safe(self):
        for text in PHRASES:
            offset = concat_mcp.caption_offset_y_for_text(
                text, WIDTH, HEIGHT)
            bottom, lines = _render_caption_bottom(text, offset)
            margin = HEIGHT - 1 - bottom
            self.assertGreaterEqual(
                margin, SAFE_MARGIN_PX,
                "عبارة %d أسطر: أسفل بكسل y=%d هامش %dpx < %.0fpx"
                % (lines, bottom, margin, SAFE_MARGIN_PX))

    def test_legacy_offset_breached_safe_margin_control(self):
        # الضابط: بالإزاحة القديمة +0.35 عبارة الأسطر الخمسة
        # تخترق حد 5% فعلًا — فالقياس أعلاه ليس تافهًا.
        bottom, lines = _render_caption_bottom(PHRASES[4], 0.35)
        self.assertGreaterEqual(lines, 5)
        self.assertLess(HEIGHT - 1 - bottom, SAFE_MARGIN_PX)

    def test_rendered_margin_other_sizes(self):
        for width, height in ((1080, 1920), (540, 960),
                              (1280, 720)):
            offset = concat_mcp.caption_offset_y_for_text(
                PHRASES[4], width, height)
            bottom, _lines = _render_caption_bottom(
                PHRASES[4], offset, width, height)
            self.assertGreaterEqual(
                height - 1 - bottom, 0.05 * height,
                "مقاس %dx%d: أسفل بكسل y=%d" % (width, height,
                                                 bottom))


class FakeMCP:
    """محاكاة MCP تسجّل الاستدعاءات (نمط test_concat_*)."""

    def __init__(self):
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def call(self, tool, args, timeout=300):
        self.calls.append((tool, args))
        canned = {
            "project_create": {},
            "timeline_read": {"tracks": []},
            "media_import": {"createdId": "m1"},
            "clips_add_sequence": {},
            "track_add": {"createdId": "t9"},
            "clip_add": {"createdId": "c2"},
            "captions_add": {},
            "project_save": {},
            "export_start": {"job": "j1"},
            "export_wait": {"state": "done"},
        }
        return canned[tool]

    def result(self, res, tool):
        return res


class TestAssembleCaptionGroups(unittest.TestCase):
    def test_each_group_offset_safe_and_no_caption_lost(self):
        manifest = {
            "sequence": ["img.jpg"],
            "phrases": [{"start": float(i * 2),
                         "end": float(i * 2 + 2), "text": text}
                        for i, text in enumerate(PHRASES)],
        }
        video = {"width": WIDTH, "height": HEIGHT, "fps": 30,
                 "codec": "h264", "crf": 23}
        fake = FakeMCP()
        with tempfile.TemporaryDirectory() as tmp:
            assets = os.path.join(tmp, "assets")
            os.makedirs(os.path.join(assets, "images"))
            os.makedirs(os.path.join(assets, "audio"))
            out_path = os.path.join(tmp, "out.mp4")
            open(out_path, "w").close()
            with mock.patch.object(concat_mcp, "MCP",
                                   lambda *a, **k: fake):
                concat_mcp.assemble(
                    "/bin/false", tmp, "p1", assets, manifest,
                    None, out_path, video,
                    os.path.join(tmp, "log.jsonl"))
        cap_calls = [args for tool, args in fake.calls
                     if tool == "captions_add"]
        # أكثر من مجموعة واحدة: العبارات الطويلة بإزاحة أخفض.
        self.assertGreater(len(cap_calls), 1)
        sent = []
        for args in cap_calls:
            self.assertEqual(args["style"],
                             concat_mcp.CAPTION_STYLE)
            for cap in args["captions"]:
                sent.append(cap["text"])
                lines = concat_mcp.estimate_caption_lines(
                    cap["text"], WIDTH, HEIGHT)
                bottom = (0.5 + args["offsetY"] + lines
                          * concat_mcp
                          .CAPTION_LINE_PITCH_FRACTION / 2.0)
                self.assertLessEqual(
                    bottom,
                    concat_mcp.CAPTION_SAFE_BOTTOM_FRACTION + 1e-9)
        # كل عبارة أُرسلت مرة واحدة بالضبط.
        self.assertEqual(sorted(sent), sorted(PHRASES))


if __name__ == "__main__":
    unittest.main()
