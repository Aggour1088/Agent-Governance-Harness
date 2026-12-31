import os
import tempfile
import unittest
from pathlib import Path

import orchestrator


class TestOrchestrator(unittest.TestCase):
    def test_isolated_env_strips_api_keys(self):
        os.environ["OPENAI_API_KEY"] = "sk-test"
        env = orchestrator.isolated_env()
        self.assertNotIn("OPENAI_API_KEY", env)
        self.assertIn("OPENAI_API_KEY", os.environ)

    def test_failover_and_independent_review(self):
        calls = []

        def fake_runner(agent, prompt, workspace, timeout):
            calls.append(agent)
            if agent == "claude" and len(calls) == 1:
                return "rate_limited", "You've hit your monthly spend limit"
            if agent == "codex":
                return "ok", "CODEX_PRIMARY_OK"
            return "ok", "CLAUDE_REVIEW_OK"

        with tempfile.TemporaryDirectory() as tmp:
            res = orchestrator.run_task(
                task="Test task",
                workspace=Path(tmp),
                harness_dir=Path(tmp) / ".harness",
                runner=fake_runner,
            )
            self.assertEqual(res["status"], "completed")
            self.assertEqual(res["primary"], "codex")
            self.assertEqual(res["review_status"], "ok(claude)")
            self.assertEqual(res["reasons"], ["claude:rate_limited"])
            self.assertFalse((Path(tmp) / ".harness" / "workspace.lock").exists())

    def test_all_blocked_hands_off_to_antigravity(self):
        def fake_runner(agent, prompt, workspace, timeout):
            return "rate_limited", "usage limit"

        with tempfile.TemporaryDirectory() as tmp:
            res = orchestrator.run_task(
                task="Test task",
                workspace=Path(tmp),
                harness_dir=Path(tmp) / ".harness",
                runner=fake_runner,
            )
            self.assertEqual(res["status"], "BLOCKED")
            self.assertEqual(res["handoff_target"], "antigravity")


if __name__ == "__main__":
    unittest.main()
