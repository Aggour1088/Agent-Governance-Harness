# Daily use from VS Code

**Ctrl+Shift+P, Tasks: Run Task, Harness: Ask**, then describe the work in one sentence. Use **Harness: Continue** after a quota pause or interruption, and **Harness: Status** to inspect without a model call. You never prepare JSON.

The equivalent command from a full checkout, with HARNESS replaced by its path:

```powershell
python -I -B "HARNESS/orchestrator.py" --ask "Fix the spelling mistake in the README"
python -I -B "HARNESS/orchestrator.py" --continue
python -I -B "HARNESS/orchestrator.py" --ask "Double-check calc.py" --read-only
```

## What one request does

1. Picks the files and has the first available provider assess checks A1 to A6 from real facts: instructions, branch, uncommitted changes, file contents and the test result before any change. An unsupported check stays unverified and stops before writing.
2. Gets replacement text, then approval from a different provider.
3. Writes only the chosen existing files through the recovery journal, keeping line endings.
4. Runs the project's declared tests (`verify_release.py`, `npm test` or `tests/test*.py`, preferring the project's `.venv`). If tests that passed before now fail, the originals are restored.
5. Has a provider other than the author assess B1 to B6 and CLOSE1 to CLOSE6 from the actual diff and test output.

The best automatic outcome is `pending_attestation`: applied and checked, **not certified**. `completed` still requires distinct role signatures from a trusted operator. Evidence is written to `.agent-evidence/` in the project and excluded from git.

A request stays a reviewed **proposal** with no file changes when it needs new or deleted files, has no identifiable existing target, touches its own verification files, or carries an impact that governance says needs more than local review. That includes behavior and defect fixes without a registered [approved outcome](Outcomes.md), UI, API, money, identity, security and production work.

Project tests execute the reviewed change on your machine with a reduced environment. This is not a sandbox. Use trusted projects only.

## Providers, leadership and failover

Claude leads, then Antigravity, then Codex. Every request and continuation starts from Claude again, so leadership returns at the next safe checkpoint once it is available. A rate limit, sign-in failure or failed confinement check moves to the next provider. Any other provider may review, never the author. Timeouts are not transferred automatically. There is no background polling.

## Worker confinement

Workers run in an empty temporary folder and receive project text as data.

| Provider | Control | Checked |
| --- | --- | --- |
| Claude | `--safe-mode`, no tools, strict MCP config | Each run: no tools, no MCP servers, no API key source |
| Codex | User config ignored, features off, restricted model catalog | Before each run: a loopback stand-in for the model records the offered tools. After: no tool item executed |
| Antigravity | Strict permissions, deny rules for commands, files, URLs and MCP; `useG1Credits` off | After each run: no tool other than search and step notes executed |

Antigravity still lists tools that its permission rules cannot name, such as sub-agents and schedules. Their use is detected after the fact, not prevented.

Sign-in must be a subscription: Codex through ChatGPT, Claude `claude.ai` Max or Pro, Antigravity through Google OAuth with no cloud project or API provider configured. API key variables are not passed to workers. Antigravity does not report its plan name, so the tier is not verified; credit spending is turned off per session. These checks cannot establish a billing guarantee. Keep overage and automatic credit purchases disabled on each account.

Only use providers authorized to receive the task and source. Never include secrets. Read-only CLI options are defense in depth, not OS isolation. For mandatory host isolation use the [protected broker](Enforcement.md). The project database stores task content and output in plaintext outside source control.

## Applying an authorized change

A trusted host can supply `--package ABSOLUTE_EXTERNAL_JSON_PATH` along with the task. Use this only for approved, non-sensitive text edits. The JSON object contains:

- `files` with the exact list of existing project-relative UTF-8 targets, 128000 bytes total at most.
- `record` and `proofs` per the [existing checkpoint protocol](Runtime.md). Use a unique record task identifier, a fix or build contract and explicit implementer assignments covering the exact files. Include real A observations before invoking the task. Keep the contract, root and scope fixed.
- At final verification, `attestation` as the existing attest request with the same record task, ordered files, all evidence paths and distinct signed role claims from the trusted operator.

The caller authorizes sending those files and applying reviewed replacements by supplying the package. CLI agents propose text. The local host checks A, inspects the scoped fingerprint, requires a structured second-provider approval, rechecks A and applies only the reviewed replacements using the recovery journal. Remote actions, creates, deletes and protected changes are outside this mode. Modification remains pending until observed. The package and signing authority must remain outside agent control.

## Lower-level commands

`--task` makes a proposal or, with `--package`, applies a change. `--resume ID` continues it and `--reconciled ID` acknowledges an interruption after you have inspected processes, files and the recovery journal. An interrupted write is never replayed. `--exclude` and `--agent` restrict providers. Exit 0 means reviewed, applied or completed for `--ask` and `--continue`; `--task` returns 0 only for completed. Exit 2 is outstanding work and 3 is a hold.

The release suite uses simulated CLI replies, disposable files and synthetic signing identities. Live account behavior needs separate local validation.
