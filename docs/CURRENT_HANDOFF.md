# Handoff

## Request

Active request, 1 Jan 2027: fix the real curriculum task's routing deadlock, then resume the Excel-to-database-to-pages-to-download path. The owner approved fixing the original Harness and corrected the branch plan: use the main/live publishing path. `fix/cooperative-recording` was created empty, then left untouched; work resumed on main.
Audit and develop the Harness for the owner, who is an end user, not a programmer. Talk plainly, in Arabic. No random development: every change must answer a problem seen in real use and save the owner effort, time or risk. Propose first; the owner approves before building.

Owner's aim: one manager he talks to (Claude in VS Code; Codex takes over when Claude runs out), which picks one or more agents (Claude, Codex, Antigravity). The Harness governs how all of them execute. A new agent told "كمّل" knows how to continue. He should not have to track limits, models or who continues whose work.

## Done (main, up to 09fcd83, CI passed)
- Current investigation: `route` classifies production work as enhanced and blocks both execution clearance and local checkpoint recording. `checkpoint` repeats that unconditional hold, so the v8 live outcome path cannot record an honestly classified production task. No application changes or publishing yet. Original Harness has no installed `Governance/harness.py`; no local lifecycle receipts are claimed for this repair.
- Repair implemented on main, pending verification/review/publication: explicit `record_only` contracts preserve the risk track and verification requirements but permit local checkpoint recording. Guard activation and enforced mandates remain blocked. The live-path regression now declares production honestly. Installer v9 recognizes the authentic v8 manifest and preserves existing owner instructions. Targeted recording/live checks and three-host v8 upgrade passed. The generic upgrade fixture exposed Windows path normalization in its test setup; normalized its fixture root and will rerun. Full offline release check is running.
- Verification finished: `verify_release.py` passed on Windows (including its 41 orchestrator tests), plus `tests/recording.py`, `tests/upgrade.py .agh-private/v8-cfc620d.zip` and `tests/hosts.py .agh-private/v8-cfc620d.zip`. The archive is `git archive` of exact baseline cfc620de54784978e0e5b2aeb03d6420ec6d0a6a, never executed. The prescribed read-only orchestrator produced an Antigravity static reading of 13 actual source snapshots with no actionable code defects. Its wrapper remains `pending_review`: the Codex reviewer rejected the stronger authentic-upgrade assurance because it had no shell/file tools to verify the diff or hashes. Do not describe this as an independently verified release; direct upgrade checks above are the implementer's evidence. No extra review round requested.
- Owner supplied the actual open curriculum task: seven reconciliation items (3,418 unaccounted rows; term corrections for 147 outcomes; analysis then term correction for seven Arabic outcomes; three speaking outcomes assigned term 2 but owner-editable; grade-scoped student expectations for Arabic grades 9-11; coverage counter/upload refusal; 57 levels and their note). All figures are carried-over claims, not newly verified totals. Live health matches the application's current release. A remote browser reached its login page; owner sign-in is pending. Native Edge launch was rejected by tool policy; no bypass attempted.
- Confined proposal workers, reviewer fallback, `--ask`, `--continue`, `--read-only`. See docs/Dispatch.md.
- Manager and continuation rules in the three global instruction files. Instructions only, nothing enforces them.

Known gaps, from the last session:
- No manager program; the manager is an agent following instructions.
- Workers inside the Harness have no tools: they cannot explore, run commands or create files, so code fixes usually stay proposals.
- No model choice by task, no quota known before it runs out, no certification signer.
- Never tried: Claude delegating to the others; Codex under the new confinement; continuation from Codex or Antigravity (Antigravity headless stopped on a command permission).

Audit session, 1 Jan 2027 (no program changed):
- Owner's main worry: not sure the agents actually adopt the Harness. Rejected per-tool gates as not easy, strategic or sustainable. Asked for the whole Harness to be read first; done.
- Cause found: the global instruction files did not tell agents to use the Harness, no project folder checked on this computer had it, and the curriculum repo had only version 1 (policy text, no stages).
- Done on the owner's order: version 7 installed in `Aggour1088/curriculum-intelligence` for Claude, Codex and Gemini, without hooks or guard, published after independent readings; decision 13 in the owner's register updated first; a Harness section added to the three global files (previous copies in `~/.agent-governance-v1/backups-2027-01-01-harness-rule`).
- `Governance/binding.json` is per folder and ignored by git there. Each new clone runs install.py once.
- Real sessions given an ordinary one-line request that never named the Harness: Codex and Claude each recorded A, B and CLOSE in order. With no command tool Claude first edited and then reported it; the rule now says stop, and on repeat it stopped. Antigravity started stage A but ran out of the 5 minutes allowed, so it is not proven.
- Measured on that request: about 3 minutes with a record, about 20 seconds without.
- Trial in a throwaway project: Claude, Codex and Gemini installs share one Governance folder. Caught: skipped stage B, change after a check, behavior change with no approved outcome, wrong measured result. Not caught: editing before stage A; writes through the terminal when the guard is on.
- The optional guard, fed simulated Claude events, refused a legitimate edit with an absolute path and blocked the edit after it. Do not enable it for Claude as is.
- Suites passed on Windows: verify, v3, v4, outcome_cases, test_orchestrator (41). Not run: v5, v6, isolation, worker, upgrade. No real agent session was run with the Harness installed.
- Worktree conflict settled: the owner's rules win over the Harness in the global files and in the curriculum repo.

Version 8, 1 Jan 2027, on the owner's order ("all work on production as I said, and fewer reviews to save the limit"):
- A journey with an https entry is verified from what the agent saw on the live site after publishing. No local server is run. CLOSE still holds without that look, before the commit is on the remote branch, or with any fault listed. It is the agent's own declaration.
- Installed block: one reading per change at most; a second agent only for stored data, sign-in, money, deletion or what cannot be rolled back. The policy is read once in a session, its checklist at closure.
- Installer: v7 to v8 with --upgrade, also for a project shared by several hosts. v7 manifest kept in assets/v7.json.
- Suites passed on Windows: verify, v3, v4, outcome_cases, live, hosts, upgrade from v7. test_orchestrator was not seen to finish. Not run: v5, v6, isolation, worker. Nobody else read this change.

Earlier detail: `~/.agent-governance-v1/integration-2026-12-31/CURRENT_HANDOFF.md`.

## Next step
Record the real curriculum installer upgrade from the original repaired helper before applying it; upgrade via install.py only, publish with the curriculum's approved command and verify live. Resume the owner's seven reconciliation items after the owner signs into the remote live browser. Do not edit installed Governance files by hand or claim any of the seven closed without current live evidence.

Earlier follow-up:
Watch the next real curriculum tasks: check the recorded stages against what each agent claims, and the time added. Then decide with the owner about a lighter path for very small edits and about other projects. Complete one Antigravity run with more time.

## Where
`C:\AGGOUR\Agent-Harness`, branch main. Keep this folder and GitHub identical: commit and push approved work, this file included.

## Waiting for the owner
- Drive C: five approved items deleted, about 20 GB free now. The large ministry books folder in Downloads was compared with the owner's Drive by name and size, not content: 2,920 of 2,953 files are there, 33 (2.2 GB) are not in original form. List: `~/.agent-governance-v1/moe-missing-from-drive-2027-01-01.txt`. With the owner's approval the 2,920 local copies that are on Drive were deleted and the 33 kept in place. Deleted list: `~/.agent-governance-v1/moe-deleted-local-2027-01-01.json`. The owner then asked to put the 33 in their right places on Drive. The Drive connector cannot carry files this large but can copy inside Drive, so the 21 distinct files are staged in `Desktop/MOE_Upload` (hard links: never edit them) for the owner to upload once. After that, check sizes, create the missing Teacher Files folders and copy by `~/.agent-governance-v1/moe-drive-upload-2027-01-01/copies.json`, then verify. Removing the uploaded folder from Drive or the staged one needs the owner's word.
- Which other projects should get the Harness, after the curriculum results.
