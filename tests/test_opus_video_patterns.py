#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import opus_video_patterns as ov


class CatalogEntryTest(unittest.TestCase):
    def test_verbatim_labeled(self):
        r = ov.catalog_entry("صانع", "https://x.com/a/1",
                             "verbatim", views=5000,
                             views_date="2026-12-25")
        self.assertTrue(r["ok"])
        self.assertIn("حرفيًا", r["prompt_label_ar"])

    def test_reconstructed_not_original(self):
        r = ov.catalog_entry("صانع", "https://x.com/a/1",
                             "reconstructed")
        self.assertIn("استنتاج", r["prompt_label_ar"])

    def test_source_required(self):
        self.assertFalse(ov.catalog_entry(
            "صانع", "")["ok"])

    def test_undated_views_rejected(self):
        self.assertFalse(ov.catalog_entry(
            "صانع", "https://x.com/a/1",
            views=999999)["ok"])


class ClaimRightsTest(unittest.TestCase):
    def test_viral_needs_dated_number(self):
        self.assertFalse(ov.viral_claim_audit(
            None, None)["ok"])
        r = ov.viral_claim_audit(250000, "منشور الصانع "
                                 "2026-12-24")
        self.assertTrue(r["viral"])

    def test_mit_metadata_not_media(self):
        r = ov.rights_scope("MIT")
        self.assertTrue(r["metadata_reuse"])
        self.assertFalse(r["media_reuse"])

    def test_unknown_license_study_only(self):
        self.assertFalse(ov.rights_scope(None)["ok"])


class BriefTest(unittest.TestCase):
    def test_locked_facts_timed_shots(self):
        r = ov.code_video_brief(
            ["النص: قصة وعبرة", "لون الشعار أخضر"],
            [(0, 3, "وجه قريب متحرك"),
             (3, 10, "مدار بطيء"),
             (10, 15, "شعار ثابت")], 15)
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["shots"]), 3)

    def test_no_facts_rejected(self):
        self.assertFalse(ov.code_video_brief(
            [], [(0, 5, "لقطة")], 5)["ok"])

    def test_gap_rejected(self):
        self.assertFalse(ov.code_video_brief(
            ["حقيقة"], [(0, 3, "أ"), (5, 9, "ب")],
            9)["ok"])

    def test_still_gate(self):
        shots = [(0, 3, "أ"), (3, 6, "ب")]
        self.assertFalse(ov.still_gate(shots, [0])["ok"])
        self.assertTrue(ov.still_gate(shots, [0, 1])["ok"])

    def test_weakest_three_first(self):
        r = ov.weakest_fix_loop(
            ["إضاءة", "نص صغير", "إيقاع", "لون"])
        self.assertEqual(len(r["fix_first"]), 3)
        self.assertEqual(r["deferred"], ["لون"])
        self.assertFalse(ov.weakest_fix_loop([])["ok"])


class DedupePlanTest(unittest.TestCase):
    def test_hourly_dedupe_by_source(self):
        entries = [
            {"source_url": "https://x.com/a/1"},
            {"source_url": "https://x.com/a/1/"},
            {"source_url": "https://x.com/a/2"},
            {"source_url": ""}]
        r = ov.hourly_dedupe(entries)
        self.assertEqual(r["kept_count"], 2)
        self.assertEqual(r["dropped"], 2)

    def test_plan_shape(self):
        r = ov.plan_opus_video_patterns()
        self.assertTrue(r["ok"])
        self.assertFalse(r["paid"])
        self.assertFalse(r["network"])


if __name__ == "__main__":
    unittest.main()
