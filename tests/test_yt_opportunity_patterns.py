#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import yt_opportunity_patterns as y


def sample(views=210, subs=720, age=730, title="قصة عبرة"):
    return [{"title": title, "views": views, "age_days": age,
             "channel_subs": subs,
             "source": "youtube_data_api"}
            for _ in range(10)]


class Audit(unittest.TestCase):
    def test_ok(self):
        self.assertTrue(y.input_audit("قصة عبرة", sample(),
                                      72, 21)["ok"])

    def test_small_sample_rejected(self):
        r = y.input_audit("قصة", sample()[:4], 72, 21)
        self.assertEqual(r["reason"], "sample_too_small")

    def test_unsourced_rejected(self):
        s = sample()
        s[0]["source"] = "scraped"
        r = y.input_audit("قصة", s, 72, 21)
        self.assertEqual(r["reason"], "unsourced_input")

    def test_missing_own_not_zero(self):
        r = y.input_audit("قصة", sample(), None, 21)
        self.assertEqual(r["reason"], "own_subs_unavailable")


class Components(unittest.TestCase):
    def test_demand_ten_x(self):
        r = y.demand_component(sample(views=210), 21)
        self.assertEqual(r["score"], 100.0)

    def test_demand_equal_is_50(self):
        r = y.demand_component(sample(views=21), 21)
        self.assertEqual(r["score"], 50.0)

    def test_demand_unavailable_not_zero(self):
        s = sample()
        for row in s:
            row["views"] = None
        r = y.demand_component(s, 21)
        self.assertFalse(r["available"])
        self.assertNotIn("score", r)

    def test_competition_parts_named(self):
        r = y.competition_component("قصة عبرة", sample(), 72)
        self.assertIn("title_match", r["parts"])
        self.assertIn("channel_size", r["parts"])
        self.assertIn("incumbent_age", r["parts"])

    def test_fit_warning_outside_niche(self):
        r = y.channel_fit("أفضل هاتف رخيص")
        self.assertEqual(r["score"], 0.0)
        self.assertIsNotNone(r["warning_ar"])

    def test_fit_inside_niche(self):
        self.assertEqual(y.channel_fit("قصة عبرة")["score"],
                         100.0)


class Opportunity(unittest.TestCase):
    def test_full_score_separated(self):
        r = y.opportunity("قصة عبرة", sample(), 72, 21)
        self.assertTrue(r["ok"])
        self.assertFalse(r["partial"])
        self.assertIn("demand", r)
        self.assertIn("competition", r)
        self.assertIn("fit", r)

    def test_partial_when_demand_missing(self):
        s = sample()
        for row in s:
            row["views"] = None
        r = y.opportunity("قصة عبرة", s, 72, 21)
        self.assertTrue(r["ok"])
        self.assertTrue(r["partial"])
        self.assertNotIn("demand", r["weights_used"])

    def test_rejected_small_sample(self):
        r = y.opportunity("قصة", sample()[:2], 72, 21)
        self.assertFalse(r["ok"])


class LinksAndClaims(unittest.TestCase):
    def test_e7_all_layers(self):
        kw = "قصة عبرة"
        r = y.e7_hook_link(kw, kw + " ذبح فرسه", kw, kw, kw,
                           True, True, True)
        self.assertTrue(r["ok"])

    def test_e7_missing_layer(self):
        r = y.e7_hook_link("قصة عبرة", "قصة عبرة", "x",
                           "قصة عبرة", "قصة عبرة",
                           True, True, True)
        self.assertIn("caption", r["missing_from"])

    def test_hook_gate(self):
        kw = "قصة عبرة"
        r = y.e7_hook_link(kw, kw, kw, kw, kw,
                           False, True, True)
        self.assertFalse(r["hook_gate_ok"])

    def test_extension_opaque(self):
        r = y.extension_claim_audit(5.0, None, None,
                                    False, False)
        self.assertFalse(r["ok"])
        self.assertIn("opaque_score", r["issues"])
        self.assertIn("rating_without_review_count",
                      r["issues"])

    def test_extension_transparent_ok(self):
        r = y.extension_claim_audit(4.5, 120, 5000,
                                    True, True)
        self.assertTrue(r["ok"])

    def test_plan(self):
        r = y.plan_yt_opportunity_patterns()
        self.assertTrue(r["ok"])
        self.assertFalse(r["network"])
        self.assertFalse(r["paid"])


if __name__ == "__main__":
    unittest.main()
