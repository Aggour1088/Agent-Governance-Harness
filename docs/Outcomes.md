# OUTCOME-001 — Outcome over compliance

A checklist, screenshot, file hash, successful command or signed report alone cannot establish user success. Withhold the affected claim until the intended role reaches the approved outcome on the actual target. If a required check cannot run, state the missing evidence. Never redefine success to fit an implementation. Keep records internal and do not ask users to populate JSON.

## Existing product workflow

Use `python -I -B Governance/harness.py COMMAND` from the installed project root. Input is JSON on stdin except for discover and audit. Obtain authorization before any write, browser interaction, capture or retention.

1. **Discover.** Run discover for a new project or changed scope. Inspect suggested entry points, role hints, local imports and requirement locations against the real project. Candidates are unapproved. Inspect routes, authorization, data, API consumers and existing tests that heuristics missed. Do not run project code during discovery.
2. **Derive journeys.** Group by actor and desired result. Compare the current path with approved requirements. Reuse known values. Remove avoidable steps while preserving review, informed consent, recovery and accessible return paths. The agent drafts the shortest safe journey. Ask only about unresolved owner choices. Obtain owner approval of the first critical journey before adopting it. Never mint approval on the owner's behalf.
3. **Audit.** Run audit. HTML hints include missing labels, ambiguous disabled controls, duplicate IDs, missing relative HTML destinations and inconsistent field lengths. Inspect referenced files and confirm shared meaning. Dynamic frameworks, inclusive design, server limits and business semantics require additional evidence. Exit 2 signals findings or incomplete scan. An empty list cannot certify usability.
4. **Remediate.** Pass an audit or verify-outcome report to repair-plan. Grouped locations indicate candidates for a shared cause. Investigate the first divergence, compare valid and invalid inputs, locate shared components and dependencies, and confirm impact. Repair the minimal authorized slice on the primary target using the agent's editing tools. Never enable controls by removing permissions. Exercise the corrected case and a valid counterpart before extending changes to other consumers. The planner never edits application files.
5. **Verify.** Apply the baseline and runtime protocol below. Recheck under the actual role, relevant language, viewport, permissions and dataset. Compare visibility, effort, consequences and recovery. Never label a DOM text check as a visual quality review.
6. **Prevent recurrence.** Preserve the confirmed failure as an approved contract in journeys/*.journey.json. Include every materially relevant dependency in targets. Use ["*"] for unknown dependencies. Run affected on every scope change. The gate rejects omission of a registered affected journey. Feed confirmed, redacted UX or membership pairs into the existing memory review protocol where applicable.

## Contract examples

The approved requirement is a separate nonempty project-relative file. Contracts are JSON data. The executing agent must check authority and that the requirement actually supports the assertions. Hashes detect change, not authorship. Do not include credentials, secrets or personal information.

```json
{"kind":"ui","id":"item","goal":"Carry the selected item into its detail view","authority":"docs/approved-flow.md","targets":["index.html","item.js"],"entry":"http://127.0.0.1:8080/index.html","role":"Operator","role_selector":"#role","width":1280,"steps":[{"selector":"#selected","equals":"A12","remember":"item"},{"click":"#details","selector":"#result","equals":"A12","same_as":"item","path":"/details"}]}
```

```json
{"kind":"artifact","id":"summary","goal":"Preserve exact membership","authority":"docs/approved-flow.md","targets":["summary.json"],"file":"summary.json","keys":["members"],"equals":["A","B"]}
```

The artifact file must be in scope and valid JSON. The optional keys traverse an object or list. Equality compares canonical JSON, including array order. UI and workflow changes require at least one rendered journey. For non-UI behavior, use an observable JSON artifact produced by the real operation. Do not write expected data into the observed artifact. If unsupported, hold this assurance and use a separate trusted verifier. A local reversible text-only edit or explanatory question does not need a journey unless a registered dependency applies.

## Production as the only place of work

Use this where the owner's rules forbid a local copy. Give the ui contract an https entry on the live site. Order of work: A, the change, B, publish, open the live site, verify-outcome, CLOSE. The helper opens no browser and uses no network here. The agent looks with its own browser tool, changes no live data, and writes what it saw.

```json
{"entry":"https://example.com/app/?view=models","commit":"FULL_COMMIT_SHA","problems":[],"states":[{"text":"Operator","capture":".private/harness/t1/0.txt"},{"text":"A12","capture":".private/harness/t1/1.txt"}]}
```

One state on entry, whose text is the visible text of role_selector, then one after each step. A capture is a picture or the page text taken at that state. List every fault seen in problems. Send verify-outcome the usual task, contract and files plus live, a map from the contract path to this file. The folder's commit must already be on its remote branch. A different text, a listed problem or an unpublished commit holds CLOSE: mend or roll back, publish, refresh B and look again. The live look is the review of the screen, so no second review-outcome is needed. It remains the agent's own declaration and proves no independence. The owner's order for the change is the approval of its journey.

## Run and review

These steps concern a local entry.


- Feed a list of affected file paths to affected. Copy the returned outcomes map into contract.outcomes before A. For additional paths to approved contract documents use bind with a JSON array of contract paths and merge its result. Freeze the map for the task. Never disable a regression by changing its registration. Do not place the contract or its authority in the edited target list. Use a separate authorized decision to revise the baseline.
- Run A, implement the approved change, then run B. For verify-outcome send the exact task, contract and files used by the gate. Include --local-origin http://127.0.0.1:8080 only for a trusted and explicitly authorized local primary application, safe synthetic data and read-only interactions. Never start a substitute application. The optional browser needs Playwright and Chrome or Chromium on PATH. The runner opens a fresh session and checks visible role text. It does not authenticate the role or prove the server is serving the intended build. Verify those separately. External origins, sessions requiring login, complex inputs, mutation requests and production operations are not supported. A method filter cannot guarantee that a GET or script has no side effects. Do not run against untrusted applications.
- The browser records the entry and each step, checks exact visible text, role continuity, optional destination and equality across screens, horizontal overflow and action availability. Screenshots under .agh-private are sensitive. Exclude them from version control, restrict access, redact before any authorized sharing and follow retention rules. Never publish them automatically.
- If findings are present, fix the cause, refresh B for the current target, and rerun. A pending visual review also yields exit 2. Inspect every frame at full size, check the entry point, unwanted work, navigation, legibility, realistic states, return and recovery. For the first journey obtain the owner's actual approval. Subsequent observations can follow existing delegated authority. Record an actual observed review with run, reviewer, approved (true) and observation. Submit review-outcome with the original task, contract, files and review (path to that JSON). Local review is a declaration and cannot attest identity. A failed or superseded run cannot be accepted.
- Run CLOSE with the same contract and current revision. Its integrity result includes the outcome files. When requesting independent signatures, include all ordinary evidence, authority, contract, screenshots and review paths. A successful local gate does not grant release authority.
