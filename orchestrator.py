"""Minimal deterministic multi-agent orchestrator for Agent Governance Harness v7.

Roles:
- claude: Permanent lead agent (Claude Max subscription)
- codex: Primary independent reviewer (ChatGPT Plus subscription)
- antigravity: Fallback executor and testing agent (Google AI Pro subscription)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

RATE_LIMIT_RE = re.compile(r"hit your.*limit|usage limit|rate_limit|quota exceeded|429", re.I)
API_KEY_VARS = ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY")


def isolated_env() -> dict[str, str]:
    """Return a copy of os.environ with paid API keys removed."""
    env = os.environ.copy()
    for key in API_KEY_VARS:
        env.pop(key, None)
    return env


def is_rate_limited(output: str) -> bool:
    return bool(RATE_LIMIT_RE.search(output or ""))


def invoke_cli(agent: str, prompt: str, workspace: Path, timeout: int) -> tuple[str, str]:
    """Run claude or codex CLI with isolated env and bounded timeout.

    Returns (status, output) where status is 'ok', 'rate_limited', 'timeout', or 'error'.
    """
    if agent == "claude":
        cmd = ["claude", "-p", prompt]
    elif agent == "codex":
        cmd = ["codex", "exec", "--skip-git-repo-check", prompt]
    else:
        raise ValueError(f"Unsupported CLI agent: {agent}")

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(workspace),
            env=isolated_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        out = (proc.stdout or "") + (proc.stderr or "")
        if is_rate_limited(out):
            return "rate_limited", out
        if proc.returncode != 0:
            return "error", out
        return "ok", out
    except subprocess.TimeoutExpired:
        return "timeout", f"TIMEOUT after {timeout}s"
    except FileNotFoundError as exc:
        return "error", str(exc)


def run_task(
    task: str,
    workspace: Path,
    harness_dir: Path,
    agent: str = "auto",
    timeout: int = 120,
    runner=invoke_cli,
) -> dict:
    """Execute task with lockfile protection, failover, and mandatory independent review."""
    harness_dir.mkdir(parents=True, exist_ok=True)
    lock_file = harness_dir / "workspace.lock"
    state_file = harness_dir / "task-state.json"

    if lock_file.exists():
        raise RuntimeError(f"BLOCKED: Workspace lock active at {lock_file}")

    lock_file.write_text(
        json.dumps({"pid": os.getpid(), "workspace": str(workspace)}),
        encoding="utf-8",
    )
    try:
        candidates = ["claude", "codex"] if agent == "auto" else [agent]
        primary = None
        primary_out = ""
        reasons: list[str] = []

        for cand in candidates:
            status, out = runner(cand, task, workspace, timeout)
            if status == "ok":
                primary = cand
                primary_out = out
                break
            reasons.append(f"{cand}:{status}")

        review_status = "skipped"
        review_out = ""
        if primary:
            reviewer = "codex" if primary == "claude" else "claude"
            rev_status, rev_out = runner(
                reviewer,
                f"Review this output for correctness and governance compliance (read-only):\n{primary_out}",
                workspace,
                timeout,
            )
            review_status = f"{rev_status}({reviewer})"
            review_out = rev_out

        result = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "workspace": str(workspace),
            "task": task,
            "primary": primary,
            "review_status": review_status,
            "status": "completed" if primary else "BLOCKED",
            "reasons": reasons,
            "handoff_target": None if primary else "antigravity",
        }
        state_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
        result["primary_output"] = primary_out
        result["review_output"] = review_out
        return result
    finally:
        lock_file.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Agent Governance Harness v7 Multi-Agent Orchestrator")
    parser.add_argument("--task", required=True, help="Task prompt to execute")
    parser.add_argument("--agent", default="auto", choices=("auto", "claude", "codex"))
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--workspace", default=os.getcwd())
    parser.add_argument(
        "--harness-dir",
        default=str(Path.home() / ".agent-governance-v1"),
    )
    args = parser.parse_args(argv)

    res = run_task(
        task=args.task,
        workspace=Path(args.workspace),
        harness_dir=Path(args.harness_dir),
        agent=args.agent,
        timeout=args.timeout,
    )
    if res["status"] != "completed":
        print(f"BLOCKED: All CLI agents unavailable ({', '.join(res['reasons'])}). Hand off to Google Antigravity.")
        return 2
    print(f"=== PRIMARY ({res['primary']}) ===\n{res['primary_output']}")
    print(f"=== INDEPENDENT REVIEW ({res['review_status']}) ===\n{res['review_output']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
