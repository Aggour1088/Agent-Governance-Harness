# Agent Governance Harness v9

Version 9 separates owner-authorized cooperative recording from protected execution clearance. An explicit `record_only` contract can record honestly classified production work through A, B and CLOSE, including the v8 live outcome check. Risk labels and required verification remain visible; guarded writers and enforced hosts refuse this mode. Existing execution contracts retain their restrictions. See [cooperative recording](docs/Runtime.md#cooperative-recording-without-execution-clearance).

[Ask in plain language from VS Code](docs/Dispatch.md) · Optional subscription CLI workflow with reviewed, locally verified edits from the full checkout.

[REALITY-001 and the v7 protocol](docs/Reality.md) · Measured UI states, signed observations and optional isolated offline proposals.

[Prevent unauthorized writes and handoff](docs/Enforcement.md) · [Host protocol test](tests/v6.py)

Version 6 adds a separate POSIX broker and optional proposal-only hooks. Enforcement requires a protected host and destination. Local installation does not grant or prove isolation.

A local, experimental outcome-first governance toolkit for coding agents. The 24-procedure index resolves focused instructions on demand. A project-scoped SQLite journal tracks checkpoints, guarded operations, reservations, decisions and selected regression rules.

[ابدأ هنا بالعربية](START_HERE_AR.md) · [Runtime interface](docs/Runtime.md) · [Validation boundaries](docs/Status_AR.md) · [Plan](docs/Plan_v4_AR.md)

## Verify actual outcomes

[OUTCOME-001 and worked contracts](docs/Outcomes.md) · [Development and tests](CONTRIBUTING.md)

Discover candidate journeys, audit existing markup, prioritize related defects, and test approved user-visible outcomes. A complete checklist cannot close a governed UI task without current rendered evidence and recorded review. Static discovery is heuristic. The agent performs authorized repairs. The harness verifies supported outcomes and selects registered regression cases by affected paths.

## Start locally

Use Python 3.12 with SQLite. Review the source and inspect the installation preview from outside your project. Replace PROJECT with your existing project root. The supported configuration generators are codex, claude, gemini and copilot.

```sh
python -B install.py PROJECT --host codex
python -B install.py PROJECT --host codex --apply
```

In the target project run python -I -B Governance/harness.py doctor. Inspect runtime discovery separately. No default hook blocking, cloud upload, extra checkout or automatic publishing. Review conflicts before choosing --append or --upgrade. Keep the recovery ID. A rollback also defaults to preview.

## Boundaries

This repository includes experimental host adapters. Adapter tests use local event fixtures. No end-to-end platform enforcement is certified. The caller supplies usage counts, approvals and observations. A cooperative local guard can be bypassed by tools or users outside its path. Never use this as the only protection for sensitive operations.

## Checks

Run python -B verify_release.py. For the synthetic browser journey install requirements-browser.txt with Chrome or Chromium on PATH and run python -B tests/v5.py. The last suite uses the optional verification dependency in requirements-verifier.txt. For isolated installer tests use a temporary user home. Use tests/upgrade.py with an authentic v2 or v3 archive. No real credentials are required.

## Source material

Read-only reference material from the [Governed Multi-Agent Skill Suite](https://github.com/Aggour1088/governed-multi-agent-skill-suite/tree/a9853084658ca5f8d0e768e59ffa59f9a745231b) is stored as plain text with its Apache 2.0 notice and license in assets/depth. These terms apply to that upstream material. No separate reuse license is granted here for newly authored code or policy. The archive contains no private signing keys or local databases.
