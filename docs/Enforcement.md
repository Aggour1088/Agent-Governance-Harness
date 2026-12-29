# ENFORCE-001 • Prevent unauthorized writes and handoff
**v7 hosts must also follow [REALITY-001](Reality.md).** Use challenge after successful observation and review. Pass the independent sample to freeze. An adapter-bound plan also requires worker before apply.


This is an experimental, host-operated control plane for one authoritative POSIX project. Use it only with an independent host. A local AGENTS.md, a client hook or a green local CLOSE cannot confer authority. Installation alone leaves enforcement **unverified**.

## The boundary

1. A project owner approves OWNER-PRINCIPLES.md and the first reusable pattern. Keep them short. Identify what is automatic, where a person must decide, when work appears, its next destination, the exception route and the evidence of success. Evaluate the first example against real scenarios. Resolve conflicting decisions before enrollment. A trusted operator pins approved content. A hash alone cannot prove consent.
2. Run the worker with a separate unprivileged identity. Provide only read access to necessary non-sensitive sources or a curated input. Give it no direct write access, signing keys, sockets to privileged tools, shell as the host, network publishing path, Git credentials, CI secrets, settings access or direct final delivery channel. Run untrusted builds separately without broker credentials. Keep the real project under one exclusive host writer. Do not use a live auto-deploy directory. Protect parent directories, ACLs, Git metadata, evidence, policy, runtime and task database from the worker. The broker does not provision these OS controls.
3. Supply proposals as data. The trusted integration selects the command and all parameters except the proposed file and text. Never accept agent-supplied commands, environment, approvals, project paths or plans as trusted control inputs. Do not expose the broker as a general worker tool. Broker stdout goes only to the host. Discard free-form claims of completion. Only a successful deliver response can feed the protected destination. Require that destination to reject all other writers. Never publish the working tree or auto-execute a packet.
4. Optional client defense for a context-only worker, after reviewing the install preview

```sh
python -B install.py PROJECT --host claude --hooks --proposal-only
python -B install.py PROJECT --host claude --hooks --proposal-only --apply
```

Use codex for Codex. Select this mode only when the host supplies context and receives text proposals. It denies **all** intercepted pre-tool calls including reads. Do not combine it with a workflow requiring agent tools. Existing conflicting configs are preserved. Verify actual interception for each client and version. Missing hooks, a crashed interpreter or bypassed configuration must leave the OS and destination controls intact. A regular installation retains cooperative mode.

## Trusted integration

Use the external repo with requirements-verifier.txt installed. Use a fixed absolute Python path and broker path. Start from a private service HOME (0700) with stable local storage. Set AGH_TRUST_ROSTER to an absolute protected JSON file outside the target. Use one project root and one stable host identity. Run as a non-root service user. Every invocation takes one JSON document on stdin.

```sh
python -I -B /opt/agh/enforce.py /absolute/project open < trusted-request.json
python -I -B /opt/agh/enforce.py /absolute/project status < empty-object.json
```

The roster maps principal IDs to objects with role and public_key (base64 raw Ed25519). Use distinct preflight, implementer, tester and reviewer keys under independent custody. Bind the preflight role to a policy service or independent authorized reviewer. Routine edits matching an approved rule may be signed automatically by that service. Require actual owner judgment for new design decisions. No built-in signer grants approval. Never sign arbitrary proposals automatically. The protocol uses the existing convention of sorted compact JSON with ASCII escaping, no NaN, encoded as UTF-8.

[Executable protocol example](../tests/v6.py) in the source repository builds every message and signature using disposable identities. Never import its keys or simulate authority in a real task.

| Host command | Required input and effect |
|---|---|
| open | plan, record and proofs. Runs real A. One active task per project. Persists scope across sessions with a fresh nonce. |
| status | Empty object. Returns bound request, phase, revision and remaining budget. |
| preview | Exact file and complete proposed UTF-8 text. Returns a signing message without writing. Rejects invalid scope, stale inputs and predictable JSON outcome mismatches. |
| apply | Same file and text plus approval containing principal, expires and signature. Sign the preview object extended with principal and expires. Maximum lifetime remaining is 900 seconds within the mandate. Recompute before writing. Each successful edit consumes one sequence and invalidates verification for the resulting revision. |
| B | record and proofs for current B. Reuse unchanged evidence under existing dependency rules. |
| observe | Empty object for artifact checks or origin for authorized loopback observation. Inspect findings even when the command ran successfully. |
| review | review path per OUTCOME-001 when screenshots are required. The independent final reviewer must evaluate the actual evidence. |
| freeze | record and proofs including CLOSE. Rechecks receipts and outcomes. Freezes writes. Returns delivered=false. |
| statement | evidence list containing all exact closed proof paths. Send the resulting statement and underlying evidence to independent signers. |
| deliver | Same evidence list and claims per attestation.py. Verifies three distinct signed roles, expiry and current evidence, then consumes the mandate and returns only scoped file bytes as base64 with the statement. Protect this output. It contains source code. The destination must enforce idempotency by statement and compare the base before integration. |
| revoke | Empty object. Invalidates the active mandate. Does not revert files. Start a fresh task after reconciling the target. |

The trusted plan includes root, unique task, files, baseline from workflow.fingerprint, contract per Runtime.md with bound outcomes, owner SHA-256, pattern path, dependencies mapping approved paths to SHA-256 including the pattern, expires in Unix seconds, max_writes from 1 to 100, prepared, decision, next and rationale. Include all material dependencies. For UI, supply max_clicks and decisions keyed by journey ID. Each decision has facts per controls.judgment and the corresponding action AUTOMATE, APPROVE_OR_EDIT or CONFIRM_FACT. An unresolved conflict, avoidable prompt, missing decision or excess declared clicks stops enrollment. The host must check that the declared journey covers the real one. Build these inputs from approved project policy, never ask the end user to fill JSON.

On any HOLD, missing response, crash or uncertain file state, withhold delivery and reconcile. A failure after file replacement can leave an applied change without a receipt. Do not blindly retry. Store a successful packet durably before downstream processing. Loss after consumption requires fresh verification. Use a new task ID after revocation. No implicit unlock, reset or rollback.

## Boundaries and acceptance

- Only scoped existing non-executable text files up to 1 MiB per proposal are supported. No creates, deletes, migrations, elevated routes, production releases or linked paths. A blocked case stays blocked. No fallback to direct writes.
- The broker checks declared dependencies and targets. It cannot detect every undeclared dependency, discern design quality from prose or prevent a dishonest authorized signer. Preflight must inspect the actual diff including unrelated changes. Click budgets cover declared click steps. UI observation retains the loopback and authentication limits in Outcomes.md.
- Before enabling a real host, verify forbidden direct writes and side channels under the actual worker identity. Confirm missing or stale evidence cannot reach the destination. Repeat after changing permissions or clients. A running test fixture proves only its own boundary. A chat message outside host mediation can still falsely claim success.
