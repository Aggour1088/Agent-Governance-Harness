# Handoff

## Request
Audit and develop the Harness for the owner, who is an end user, not a programmer. Talk plainly, in Arabic. No random development: every change must answer a problem seen in real use and save the owner effort, time or risk. Propose first; the owner approves before building.

Owner's aim: one manager he talks to (Claude in VS Code; Codex takes over when Claude runs out), which picks one or more agents (Claude, Codex, Antigravity). The Harness governs how all of them execute. A new agent told "كمّل" knows how to continue. He should not have to track limits, models or who continues whose work.

## Done (main, up to 09fcd83, CI passed)
- Confined proposal workers, reviewer fallback, `--ask`, `--continue`, `--read-only`. See docs/Dispatch.md.
- Manager and continuation rules in the three global instruction files. Instructions only, nothing enforces them.

Known gaps, from the last session:
- No manager program; the manager is an agent following instructions.
- Workers inside the Harness have no tools: they cannot explore, run commands or create files, so code fixes usually stay proposals.
- No model choice by task, no quota known before it runs out, no certification signer.
- Never tried: Claude delegating to the others; Codex under the new confinement; continuation from Codex or Antigravity (Antigravity headless stopped on a command permission).

Earlier detail: `~/.agent-governance-v1/integration-2026-12-31/CURRENT_HANDOFF.md`.

## Next step
Audit against real use: ask the owner what went wrong or felt tiring since starting, check the gaps above, then propose at most three changes, ranked by benefit to him, each in one plain sentence with its cost. Include what should be removed or simplified.

## Where
`C:\AGGOUR\Agent-Harness`, branch main. Keep this folder and GitHub identical: commit and push approved work, this file included.

## Waiting for the owner
Approval of any proposed change.
