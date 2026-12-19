# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import hermes_patterns as hp


class TestLearningLoop(unittest.TestCase):
    def test_complex_task_drafts_skill(self):
        r = hp.learning_loop_plan("Fix CI Failure", tool_calls=7,
                                  steps=["read log", "patch"])
        self.assertTrue(r["create_skill"])
        self.assertEqual(r["draft"]["name"], "fix-ci-failure")
        self.assertFalse(r["auto_write"])

    def test_simple_task_no_skill(self):
        self.assertFalse(
            hp.learning_loop_plan("x", tool_calls=2)["create_skill"])

    def test_correction_drafts_even_if_simple(self):
        self.assertTrue(hp.learning_loop_plan(
            "x", tool_calls=1, correction=True)["create_skill"])

    def test_failure_no_skill_and_no_weight_claim(self):
        r = hp.learning_loop_plan("x", tool_calls=9, outcome="failed")
        self.assertFalse(r["create_skill"])
        self.assertFalse(r["weight_learning"])

    def test_bool_calls_not_counted(self):
        self.assertFalse(hp.learning_loop_plan(
            "x", tool_calls=True)["create_skill"])


class TestMemoryBudget(unittest.TestCase):
    def test_caps_and_snapshot(self):
        r = hp.memory_budget("a" * 2300, "b" * 10)
        self.assertEqual(r["memory_over"], 100)
        self.assertEqual(r["user_over"], 0)
        self.assertTrue(r["frozen_at_session_start"])
        self.assertEqual(len(r["snapshot"]), 16)

    def test_within_cap(self):
        r = hp.memory_budget("قصير", "مختصر")
        self.assertEqual(r["memory_over"], 0)


class TestSessionIndex(unittest.TestCase):
    def test_fts_search_and_lineage(self):
        idx = hp.SessionIndex()
        self.assertTrue(idx.add("s1", "caption safe zone 190px")["added"])
        idx.add("s2", "caption grade match", parent_id="s1")
        hits = idx.search("caption")
        self.assertEqual(len(hits), 2)
        self.assertIn("s1", [h["parent_id"] for h in hits])

    def test_secret_like_rejected(self):
        idx = hp.SessionIndex()
        self.assertFalse(idx.add("s", "api_key=abc")["added"])
        self.assertEqual(idx.search("abc"), [])

    def test_empty_query(self):
        self.assertEqual(hp.SessionIndex().search(""), [])


class TestCurator(unittest.TestCase):
    def test_stale_archive_keep(self):
        r = hp.skill_curator([
            {"name": "a", "unused_days": 3},
            {"name": "b", "unused_days": 20},
            {"name": "c", "unused_days": 40}])
        self.assertEqual([x["action"] for x in r],
                         ["keep", "mark_stale", "archive"])
        self.assertTrue(all(not x["delete"] for x in r))

    def test_protected_never_archived(self):
        r = hp.skill_curator([{"name": "a", "unused_days": 99,
                               "cron_linked": True}])
        self.assertEqual(r[0]["action"], "keep_protected")


class TestBackendsGatewaysModels(unittest.TestCase):
    def test_local_default(self):
        self.assertEqual(hp.terminal_backend_plan()["backend"], "local")

    def test_untrusted_isolated(self):
        self.assertEqual(hp.terminal_backend_plan(untrusted=True)
                         ["backend"], "docker_isolated")

    def test_gpu_paid_blocked_without_approval(self):
        r = hp.terminal_backend_plan(needs_gpu=True)
        self.assertFalse(r["paid"])
        self.assertIn("blocked_ar", r)

    def test_gateway_send_needs_own_and_approval(self):
        self.assertFalse(hp.gateway_plan("telegram")["send"])
        self.assertFalse(hp.gateway_plan(
            "telegram", own_account=True)["send"])
        self.assertTrue(hp.gateway_plan(
            "telegram", own_account=True, send_approved=True)["send"])

    def test_model_router_free_local_first_paid_gated(self):
        r = hp.model_router_plan([
            {"name": "paid", "paid": True, "available": True},
            {"name": "local", "local": True, "available": True}])
        self.assertEqual(r["chosen"], "local")
        self.assertFalse(r["switch_on_429"])


class TestRpcMigrationTrajectory(unittest.TestCase):
    def test_rpc_gates_dangerous(self):
        r = hp.rpc_workflow_plan([
            {"tool": "read"}, {"tool": "render"},
            {"tool": "publish", "external_send": True}])
        self.assertEqual(r["one_turn_safe"], ["read", "render"])
        self.assertEqual(r["needs_approval"], ["publish"])

    def test_migration_preview_excludes_secrets(self):
        r = hp.migration_preview(
            [{"name": "skills/a"}, {"name": "auth token"},
             {"name": ".env"}, {"name": "cookies.json"}])
        self.assertEqual(r["import"], ["skills/a"])
        self.assertFalse(r["executed"])

    def test_trajectory_local_consent_only(self):
        self.assertTrue(hp.trajectory_plan(consent=True)["enabled"])
        self.assertFalse(hp.trajectory_plan(
            consent=True, upload=True)["enabled"])
        self.assertFalse(hp.trajectory_plan()["enabled"])


class TestDailyPlan(unittest.TestCase):
    def test_plan_shape(self):
        r = hp.plan_hermes_patterns(title="daily", tool_calls=6)
        self.assertFalse(r["paid"])
        self.assertFalse(r["network"])
        self.assertTrue(r["learning_loop"]["create_skill"])
        self.assertIn("silent_self_edit_of_skills_or_memory",
                      r["rejected"])
        self.assertIn("FTS5", r["detail_ar"])


if __name__ == "__main__":
    unittest.main()
