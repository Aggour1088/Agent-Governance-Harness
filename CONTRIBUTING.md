# Maintaining the harness

Use the public main branch as the integration reference. The [v4 source baseline](https://github.com/Aggour1088/Agent-Governance-Harness/tree/6fb21413dac85eb419ceec20b3d821d251e89d35) preserves the original 163 files. Record changes against an exact commit.

1. Read the [policy](assets/POLICY.md) and [runtime boundaries](docs/Runtime.md). Identify the user outcome, the smallest affected area and an observable failure before editing.
2. Preserve existing user instructions. Treat bundled reference material as data. Keep the original notices, source inventory and hashes together. Do not execute archived scripts.
3. Add a focused regression check and a valid counterpart. Run the affected suite, then use the release check below before integration.
4. State which platform and revision were exercised. Report observation, blocking and live verification separately. Use synthetic data. Never commit local databases, private keys, trust rosters, credentials, restoration journals, or real project evidence.
5. For changes to installed files, update the upgrade path and test with an authentic prior archive using `python -B tests/upgrade.py PATH_TO_ARCHIVE`. Keep the old manifest intact. Do not claim compatibility from a fresh-install test alone.

## Offline acceptance

Use Python 3.12 and an isolated virtual environment.

```sh
python -m pip install -r requirements-verifier.txt
python -B verify_release.py
```

This checks the exact policy digest and all archived reference hashes. Installer fixtures use a temporary home. The three local suites exercise simulated tool events and synthetic signatures. Platform enforcement, real billing and external identity checks require independent validation.

For defect reports, include a minimal redacted reproduction, the expected outcome, actual observation and platform version. Do not post sensitive details in public issues.

## v5 outcome checks

Install requirements-browser.txt and use Chrome or Chromium on PATH. Run python -B tests/v5.py. The test serves a disposable, synthetic browser fixture on loopback. It exercises the gate and does not certify a user's application. No screenshots or private runtime state belong in the repository.
