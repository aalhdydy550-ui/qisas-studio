#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات سجل الإضافات الداخلي (lib.plugin_registry) — المرحلة 4،
جولة CLI-Anything.

تعمل بـ `python3 -m unittest tests.test_plugin_registry -v`.
بلا شبكة وبلا استدعاء LLM: فحوصات `health` ثابتة فقط
(وجود ملف/ثنائي، وجود إعداد، وجود قالب في list_templates()).
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import plugin_registry
from lib import story_templates

EXPECTED_BACKENDS = ["concat", "headless", "mlt", "openreel"]

EXPECTED_PROVIDERS = [
    "ddgw/gpt-5.4-mini",
    "groq/openai/gpt-oss-120b",
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
    "qwen2.5:7b",
]


class TestBackends(unittest.TestCase):
    def test_four_backends_complete(self):
        names = [e["name"] for e in plugin_registry.list_plugins("backends")]
        self.assertEqual(names, EXPECTED_BACKENDS)

    def test_each_backend_has_description_and_check(self):
        for entry in plugin_registry.list_plugins("backends"):
            self.assertTrue(entry["description"].strip())
            self.assertIn(entry["check"], ("file", "which"))
            self.assertTrue(entry["target"].strip())

    def test_concat_is_default(self):
        entry = plugin_registry.get_plugin("backends", "concat")
        self.assertTrue(entry["default"])
        others = [e for e in plugin_registry.list_plugins("backends")
                  if e["name"] != "concat"]
        self.assertTrue(all(not e["default"] for e in others))


class TestProviders(unittest.TestCase):
    def test_chain_complete_in_order(self):
        names = [e["name"]
                 for e in plugin_registry.list_plugins("providers")]
        self.assertEqual(names, EXPECTED_PROVIDERS)

    def test_each_provider_has_description_and_note(self):
        for entry in plugin_registry.list_plugins("providers"):
            self.assertTrue(entry["description"].strip())
            self.assertTrue(entry["note"].strip())
            self.assertTrue(entry["model"].strip())
            self.assertIn(entry["kind"],
                          ("omniroute", "gemini", "ollama"))

    def test_ollama_is_last_resort(self):
        entries = plugin_registry.list_plugins("providers")
        self.assertEqual(entries[-1]["kind"], "ollama")
        self.assertEqual(entries[-1]["name"], "qwen2.5:7b")


class TestTemplates(unittest.TestCase):
    def test_every_list_templates_entry_is_registered(self):
        for lang in ("ar", "en"):
            for name, _label in story_templates.list_templates(lang):
                entry = plugin_registry.get_plugin("templates", name)
                self.assertIsNotNone(
                    entry, "القالب %s (%s) غير مسجَّل" % (name, lang))
                self.assertEqual(entry["name"], name)

    def test_registered_templates_match_code(self):
        for entry in plugin_registry.list_plugins("templates"):
            tpl = story_templates.get_template(entry["name"],
                                               lang=entry["lang"])
            self.assertEqual(entry["label"], tpl["label"])
            self.assertEqual(entry["description"], tpl["description"])

    def test_three_template_names_per_language(self):
        names = {e["name"]
                 for e in plugin_registry.list_plugins("templates")}
        self.assertEqual(names, {"relatives_injustice", "parents",
                                 "honesty_charity"})
        langs = {e["lang"]
                 for e in plugin_registry.list_plugins("templates")}
        self.assertEqual(langs, {"ar", "en"})


class TestListAndGet(unittest.TestCase):
    def test_list_all_kinds(self):
        all_plugins = plugin_registry.list_plugins()
        self.assertEqual(sorted(all_plugins), ["backends", "providers",
                                               "templates"])
        self.assertEqual(len(all_plugins["backends"]), 4)
        self.assertEqual(len(all_plugins["providers"]), 5)
        self.assertEqual(len(all_plugins["templates"]), 6)

    def test_get_plugin_returns_copy(self):
        entry = plugin_registry.get_plugin("backends", "concat")
        entry["name"] = "معدَّل"
        again = plugin_registry.get_plugin("backends", "concat")
        self.assertEqual(again["name"], "concat")

    def test_unknown_name_returns_none(self):
        self.assertIsNone(plugin_registry.get_plugin("backends", "nope"))
        self.assertIsNone(plugin_registry.get_plugin("providers", "nope"))
        self.assertIsNone(plugin_registry.get_plugin("templates", "nope"))
        self.assertIsNone(plugin_registry.get_plugin("backends", ""))
        self.assertIsNone(plugin_registry.get_plugin("backends", None))

    def test_unknown_kind_returns_none_or_empty(self):
        self.assertIsNone(plugin_registry.get_plugin("nope", "concat"))
        self.assertEqual(plugin_registry.list_plugins("nope"), [])


class TestHealth(unittest.TestCase):
    def _assert_shape(self, result):
        self.assertIsInstance(result, dict)
        self.assertIn("ok", result)
        self.assertIn("detail", result)
        self.assertIsInstance(result["ok"], bool)
        self.assertIsInstance(result["detail"], str)
        self.assertTrue(result["detail"].strip())

    def test_known_template_is_healthy(self):
        for name, _ in story_templates.list_templates():
            result = plugin_registry.health("templates", name)
            self._assert_shape(result)
            self.assertTrue(result["ok"], result)

    def test_known_provider_is_healthy_static_only(self):
        for name in EXPECTED_PROVIDERS:
            result = plugin_registry.health("providers", name)
            self._assert_shape(result)
            self.assertTrue(result["ok"], result)

    def test_known_backend_health_shape(self):
        for name in EXPECTED_BACKENDS:
            result = plugin_registry.health("backends", name)
            self._assert_shape(result)

    def test_unknown_returns_not_ok_without_exception(self):
        for kind, name in (("backends", "nope"),
                           ("providers", "nope"),
                           ("templates", "nope"),
                           ("nope", "concat"),
                           ("backends", ""),
                           ("backends", None)):
            result = plugin_registry.health(kind, name)
            self._assert_shape(result)
            self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
