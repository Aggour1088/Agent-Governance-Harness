# REALITY-001 • Evidence for material claims

Before changing a product, the host derives assertions from the owner's decisions and the real user journey. Bind an approved pattern once. Ask the owner only about unresolved decisions or a material change of direction. During work, compare the current proposal and the actual screen with that contract. After work, accept only measured results for the current target. A missing measurement leaves the claim unverified. The host must suppress any extra completion claims in worker prose.

## Operating modes

- A cooperative installation uses the v5 local checks. Include states in UI contracts to enable the new screen checks. A local CLOSE has no independent authority.
- The external broker requires v7 plans. Use [Enforcement](Enforcement.md) for identity separation, protected destinations and the base protocol. Finish or revoke v6 mandates with the original trusted host before upgrading. Do not carry over receipts as fresh evidence. The v7 broker rejects legacy mandates. Write approvals use AGH7-WRITE.
- For an isolated proposal on Linux, a trusted host adds an adapter argument array to the plan, then invokes worker with {"context": ...}. By default it launches the fixed /usr/bin command via Bubblewrap, without a shell supplied by the worker, using an empty working directory, read-only /usr, isolated namespaces and a cleared environment. The adapter reads one JSON context and emits one file/text proposal. Only its latest successful preview may reach apply, with the existing independent signature. A failed launch invalidates the previous proposal. No direct fallback. Keep /usr free of project files and secrets. Require a non-root service identity, /usr/bin/python3, /usr/bin/bwrap, working user and network namespaces and external resource limits. Only trusted, bounded-output adapters are supported. This is an offline adapter, not an automatic sandbox for existing cloud clients. Without adapter, the host must already enforce an independently isolated submission path.

## Observed UI contract

Example additions to a UI journey with one action

```json
{
  "states": [
    {"controls":["#approve","#edit"],"visible":{"#summary":"Order 40 units","#reason":"5 days remaining"}},
    {"controls":[],"visible":{"#result":"Queued for dispatch"}}
  ],
  "steps":[{"click":"#approve","label":"Approve","selector":"#result","equals":"Queued for dispatch"}]
}
```

Provide one state on entry and one after each step, including observation-only steps. Use unique plain CSS selectors for visible interactive controls in DOM order. Include shared navigation. Use visible facts for prepared work, reasons, consequences and handoff. The host checks visibility, button text, viewport, result change, successful Playwright clicks and screenshot continuity. An extra required input, substituted action, already-visible success result or repeated unexplained confirmation must fail. Match decision records to facts via zero-based state and fact (the visible selector). Human decisions also need click matching the step at that state. Automated work cannot declare a click. For example the first decision above binds state 0, fact #summary and click #approve. Include the facts and action from the base protocol. Verify edit and recovery through separate journeys when material.

The browser observes sampled states and completed automation clicks. It does not measure cognitive effort, every possible branch, delayed prompts, custom canvas controls or the truth of a backend success message. Frames are rejected. Keep the trusted reviewer responsible for semantics, visual quality and any unsupported behavior. UI remains limited to explicitly authorized local read-only sessions. A label cannot prove server permissions.

## Independent observations

Required test and review assertions must expect true. The trusted plan includes assertions keyed by stable claim ID. Require an independent test for every task. UI also requires build identity and review. Data and performance impacts require their own measurements when routable. Add explicit permission, persisted-state, code and other claims where relevant. For example

```json
{
  "assertions": {
    "task": {"kind":"test","subject":"Submit the approved order once","equals":true},
    "site": {"kind":"build","subject":"Observed deployment ID","equals":"approved-release-id"},
    "clarity": {"kind":"review","subject":"Decision clear without instructions","equals":true},
    "rights": {"kind":"permission","subject":"Read-only role can submit","equals":false},
    "saved": {"kind":"data","subject":"Queue item count after submission","equals":1},
    "latency": {"kind":"performance","subject":"p95 over approved workload","max":400,"unit":"ms"}
  }
}
```

1. Run B, observe and any required visual review. Inspect the actual outcome report, trace and proof files. Invoke challenge with an empty object. The host binds the observation run, proof hashes, approved assertions, task mandate and revision.
2. An independent tester obtains measurements from its own trusted sources. Never copy expectations as observations. Retain raw logs in controlled storage and associate them with the challenge. Construct a sample with principal, issued, expires and values keyed exactly as the assertions. Use the actual value directly except for performance where the result has value and unit. The tester signs the canonical object containing challenge and those four fields using the base Ed25519 convention. Add signature to the sample. The validity window cannot exceed one hour or the mandate.
3. Add sample to freeze. Missing, extra, expired, contradicted or replayed measurements from a different run block acceptance. The existing reviewer, tester and implementer then sign the v7 statement including measurement. Revalidation runs at handoff. If a frozen sample expires, reconcile and start a new task. No automatic extension.
4. Use tests/v6.py in the repository as an executable broker protocol example and tests/v5.py for Chrome. The test keys and measurements are synthetic. The signature attributes a report to a key holder. It cannot establish the honesty of the tester, the sufficiency of the chosen assertions or the absence of unreported behavior. The broker has no universal connector for arbitrary CI, database or live agent sessions.

When a check fails, repair the earliest cause within scope. Re-run only affected checks and dependent claims. Escalate a conflicting owner decision, never a routine failed test.

### Container-backed proposal worker

For hosts that select Docker explicitly, bind worker_image to a trusted local immutable image ID (sha256 and 64 lowercase hex digits) and adapter to an absolute program plus arguments in that image. The image must contain /usr/local/bin/python3 and no secrets, VOLUME directives, embedded services or sensitive environment. Only the trusted host controls the local daemon. Do not give Docker access to the agent. No project or socket mounts are requested. The adapter runs with no external network, a read-only root, a small scratch directory, dropped capabilities, no new privileges and process, CPU and memory limits. CI uses a disposable Python image resolved to its local ID before the test. Use a vetted preinstalled ID on a real host. No automatic runtime switch on failure. Without worker_image, adapter uses Bubblewrap and requires host support for user and network namespaces.
