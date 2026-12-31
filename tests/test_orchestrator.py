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

    def test_classify_failure_modes(self):
        self.assertEqual(orchestrator.classify_failure("You've hit your monthly spend limit", 1), "rate_limited")
        self.assertEqual(orchestrator.classify_failure("not logged in", 1), "auth_failure")
        self.assertEqual(orchestrator.classify_failure("permission denied", 1), "permission_restricted")
        self.assertEqual(orchestrator.classify_failure("traceback", 1), "error")
        self.assertEqual(orchestrator.classify_failure("OK", 0), "ok")

    def test_failover_and_read_only_independent_review(self):
        calls = []

        def fake_runner(agent, prompt, workspace, timeout, read_only=False):
            calls.append((agent, read_only))
            if agent == "claude" and len(calls) == 1:
                return "rate_limited", "You've hit your monthly spend limit"
            if agent == "codex" and not read_only:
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
            self.assertEqual(calls[-1], ("claude", True))
            self.assertFalse((Path(tmp) / ".harness" / "workspace.lock").exists())

    def test_concurrent_lock_blocks_second_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            hdir = Path(tmp) / ".harness"
            hdir.mkdir()
            (hdir / "workspace.lock").write_text("{}", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                orchestrator.run_task("Test", Path(tmp), hdir)

    def test_all_blocked_hands_off_to_antigravity(self):
        def fake_runner(agent, prompt, workspace, timeout, read_only=False):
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
