# Optional CLI dispatch from VS Code

Keep a trusted **full checkout** outside the target. Run Python 3.12 from the project terminal, replacing HARNESS with that checkout path. A single copied Python file in the journal directory is insufficient. This host uses the original policy, project database, workflow and recovery modules. The project installer and hooks stay offline.

```powershell
python -I -B "HARNESS/orchestrator.py" --task "Review the heading change and propose a fix"
```

With a task alone the output is a **proposal**. It does not modify the project or certify delivery. Claude has priority, then Antigravity CLI in plan mode, then Codex. Codex normally reviews. Claude reviews Codex. A rejected candidate gets one repair attempt. A vendor unavailable in this invocation is skipped through the rest of it. To conserve a known exhausted quota use e.g. `--exclude claude`. Select one proposing agent with `--agent codex`. A VS Code panel alone does not install a CLI. No extension session is taken over.

Only use trusted workspaces and providers authorized to receive the task and source. All providers receive the task and may receive prior proposals, feedback and scoped file contents. Never include secrets. CLI calls consume account quotas. A reduced child environment and account status checks cannot establish a billing guarantee. Disable overage and automatic credit purchases at the account before use. The configured CLIs, authentication stores, hooks and external tools are part of the trust boundary. Read-only CLI options are defense in depth, not OS isolation. For mandatory host isolation use the [protected broker](Enforcement.md). This optional local mode must not be used to substitute for it.

## Applying an authorized change

A trusted host can supply `--package ABSOLUTE_EXTERNAL_JSON_PATH` along with the task. Use this only for approved, non-sensitive text edits. The JSON object contains:

- `files` with the exact list of existing project-relative UTF-8 targets, 128000 bytes total at most.
- `record` and `proofs` per the [existing checkpoint protocol](Runtime.md). Use a unique record task identifier, a fix or build contract and explicit implementer assignments covering the exact files. Include real A observations before invoking the task. Keep the contract, root and scope fixed.
- At final verification, `attestation` as the existing attest request with the same record task, ordered files, all evidence paths and distinct signed role claims from the trusted operator.

The caller authorizes sending those files and applying reviewed replacements by supplying the package. CLI agents propose text. The local host checks A, inspects the scoped fingerprint, requires a structured second-provider approval, rechecks A and applies only the reviewed replacements using the recovery journal. Remote actions, creates, deletes and protected changes are outside this mode. Modification remains pending until observed. The package and signing authority must remain outside agent control.

## Resume

Use `--status` to see the latest local record and `--resume ID` instead of `--task` in the same project. Include the same package option for a change. Pending review retries only review. A blocked request retries from Claude at the next invocation. There is no background polling. Supply updated cumulative B and CLOSE observations on resume and use the existing outcome checks where required. If claims are absent the task remains pending. Never invent evidence. Rechecking a completed task revalidates evidence and claims. Completion is a local workflow status only. It never grants deployment clearance.

Exit 0 for a completed task, 2 for a proposal or outstanding work and 3 for invalid input or a hold. Status inspection and reconciliation commands return 0 on success. Timeouts stop automatic transfer. After an interruption inspect processes, files and journal first. Only once prior execution is stopped and effects reconciled, use `--reconciled ID`. An interrupted apply is never replayed. Inspect the recovery journal and start a fresh scoped task if necessary. The lock coordinates participating processes using the same canonical root and user home. It cannot stop unrelated editors. The project database stores task content and output in plaintext outside source control. Restrict access accordingly.

The release suite uses simulated CLI replies, disposable project files and synthetic signing identities. Live account support, tool confinement, billing and Windows behavior need separate local validation.
