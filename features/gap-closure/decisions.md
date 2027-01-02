# Decisions, alternatives and evidence still needed

**Phase 25 · 2 January 2027 · Decision record for [U01–U10](../../specification/unknowns.md)**

The comparison covers the main architectural choices for the current one-status profile. It is not an exhaustive list of possible systems. Evaluate each choice against disclosure, replay, recovery, availability, independent operation and the ability to demonstrate a legitimate task. A design that always refuses fails the last criterion.

## Ten gaps, each with a release condition

| Gap and accountable reviewer | Preferred approach and alternatives | Evidence now | What would permit a decision |
| --- | --- | --- | --- |
| U01 · Platform security | Narrow record-side operation, separate workload identity and no broad credentials. Database views or row policies can add defence. A gateway alone misses direct routes. | [Local file and operation checks](experiment/routes.txt) | Inventory every origin, queue, cache, index, backup and support tool. Use the actual application identity in an isolated deployment to show narrow success and refusal on every alternative route. Repeat after access changes. |
| U02 · Identity and accessibility | Institution-bound channel, signed session context and reply bound to caller, destination, request and challenge. Consider device-bound authentication or assisted in-person enrolment according to risk. | [Binding substitutions](experiment/delivery.txt) | Independently validate enrolment, expiry, lost devices, session handover, wrong endpoint, changed destination, credential revocation and an accessible alternative. The local issuer is a fixture. |
| U03 · Reliability | Live external consumption plus fresh checkpoint. Retain full replay if independent historical review is essential. An isolated witness is simpler when one trusted writer is acceptable. | [Joined rollback](experiment/joined.txt) and [checkpoint results](experiment/results.txt) | Test real independent storage, failover, partitions, stale restore, voter loss, time uncertainty and loss of all checkpoint copies. Measure decision age and recovery time against approved bounds. |
| U04 · Owner and privacy | Keep record values at the resource. Use purpose-scoped state and a separate audit store. Consider smaller independently budgeted scopes. Shared budgets must survive every split. | [Transfer size and pruning](experiment/results.txt) | Classify the status, test timing and repeated inference, measure all stores, set retention ownership and prove deletion across caches, replicas, snapshots and recovery. |
| U05 · Service owner and assurance | Require separate custodians and current voters for policy changes. Pin versions and release artefacts. An emergency stop can reduce permissions only. | [Freeze, rotation and stale change tests](experiment/results.txt) | Demonstrate separate operators, role removal, protected build provenance, expiring approvals, independent rollback controls and measured incident response. Exercise loss of a custodian without a privilege shortcut. |
| U06 · Safeguarding | Accessible self-service, assisted use without credential sharing and a private exit. Avoid proxy rights by default. | [Proposed study](study.md) | Complete accessible trials, including an unsafe device, a coerced interaction and an unavailable principal. Review task success and harm separately. |
| U07 · SDK and assurance | Keep enforcement at the resource and make adapters narrow. Where independence matters, verify the closed contract in a second runtime. | [Node certificate verifier](experiment/check.mjs) plus Phase 18 | Reproduce the whole service, failure and storage suite with another implementation, independent dependency chain and deployed configuration. Certificate parity alone is insufficient. |
| U08 · Governance | Keep staff, proxy and cross-agency access disabled. If needed, introduce a separate, explicitly limited profile with dual review, purpose, expiry, revocation and cumulative budgets. | [Operator exercises](study.md) | Obtain appropriate institutional authority and test indirect bulk access, coercion, onward disclosure and redress. No ordinary user credential becomes a staff credential. |
| U09 · Banking operations | Keep transfers disabled. A future executor should bind an obligation to its original attempt and provide authenticated status reconciliation. Consider an outbox plus idempotent executor or conditional reservation where supported. | [Unknown-outcome exercise](study.md) and local read analogue | In an explicitly authorised sandbox, test equal but distinct obligations, lost reply, partial settlement, reversal, reconciliation and duplicate suppression at the actual executor. |
| U10 · Independent evaluation | Predefine comparison tasks, baseline, safety outcomes and minimum legitimate completion. Run controlled tests before considering a limited pilot. | [Unrun comparative protocol](study.md) | Independent reviewers reproduce results, report denominators and uncertainty, measure setup and repair time, and document residual harm. No incident-rate claim follows from these fixtures. |

## Recovery and authority options

| Option | Main advantage | Failure or cost | Disposition |
| --- | --- | --- | --- |
| Single transactional resource store | Simple local accounting | A consistent rollback can restore spent permission | Useful baseline for comparison |
| Separate monotonic witness | Detects stale local restores | Writer availability, trust and disaster recovery concentrate at that witness | Viable for an explicitly trusted institution |
| Crash-tolerant replicated log | Survives a failed writer and many partitions | An overlapping dishonest voter can contradict itself | Limit to a documented crash-only model |
| Four voters with three-member evidence | One faulty identity cannot supply conflicting quorums alone | Requires independent administration and reachable honest members | Preferred group model under the existing assumptions |
| Signed full history with an ordered marker | Reader can recompute every retained decision | Traffic, replay cost and linkability grow with history | Retain for controlled investigations when justified |
| Certified checkpoint plus short verified suffix | Reuses earlier work and supports lagging replicas | Requires contiguous evidence, freshness and careful membership transitions | Tested for local restart. Candidate for incremental transfer |
| Fresh checkpoint at the export decision | No replay suffix or past requests sent to the observer | Each recovery needs a live decision. Trust shifts to signers | Tested recovery choice |
| Append-only evidence log and independent monitors | Helps detect divergent histories and investigate abuse | Monitoring can lag. Publishing identifiers would increase exposure | Consider only restricted commitments with separate retention |
| Hardware-backed counters or signing infrastructure | Can make vote rollback and key copying harder | Hardware replacement, custody and shared control remain risks | Additional protection after independent recovery testing |
| Scoped snapshots or selective evidence | Limits what each reader sees | Omitted shared restrictions can make a partial answer unsafe | Partition only with explicit cross-scope budget enforcement |
| Offline cached permission | Low latency during disconnection | Cannot account for an unseen stop | Disable for restricted reads |

## Deployment sequence

1. **Define the trust roots.** Provision the institution, scope, policy, initial roster and role keys through a controlled route independent of suppliers. The test uses four voter keys, two eligible readers, two caller keys and three custodians. Assign custody across distinct failure domains. Map every person or automation able to change more than one domain.
2. **Close the data paths.** Put the status projection behind a separate service account. Run the application with no database, backup, search or signing credentials. Allow only its authenticated channel. Limit failure logging to non-sensitive evidence and test application, support and background roles separately.
3. **Exercise the recovery boundary.** Integrate the full two-stage voting protocol with the new state format before any pilot. Restore while one signer is unavailable. Compare the restored state with an independently retained test trace. Require fresh authority for every use. Stop if independent evidence is unavailable.
4. **Handle membership and key changes.** This experiment has fixed voters. For changing rosters, retain a separate chain of terminal predecessor decisions and successor readiness proofs anchored to trusted genesis. Require predecessor and successor approval for root changes. Never let a new roster certify its own authority. A lost trust threshold requires controlled re-enrolment.
5. **Verify retention and audit.** Define expiry and legal holds separately for records, recovery history, minimum audit events, support traces, caches and backups. Use encrypted stores, narrow access and witnessed deletion tests. Rehearse a restore after expiry. Logical row removal cannot establish erasure of storage media.
6. **Require positive evidence for release.** Bind approval to the tested build, policy, infrastructure revision, test results, operator roles, incident process, expiry date and review owner. Missing or stale evidence blocks release. People, financial writes and institutional delegation require their own approvals and tests.

## Sources and scope

The experiments provide the project-specific results. These references inform the design alternatives and review criteria. They provide no certification of this implementation.

- [Castro and Liskov, Practical Byzantine Fault Tolerance, §§4.3–4.5](https://www.usenix.org/legacy/events/osdi99/full_papers/castro/castro_html/node4.html) on checkpoint evidence, retained messages and recovery.
- [Kuznetsov and Tonkikh, Asynchronous Reconfiguration with Byzantine Failures](https://doi.org/10.4230/LIPIcs.DISC.2020.27) on superseded configurations and delayed clients.
- [NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final) and [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html) for enforcement boundaries and authentication lifecycle.
- [The Update Framework specification](https://theupdateframework.github.io/specification/latest/) and [NIST SSDF](https://csrc.nist.gov/pubs/sp/800/218/final) for threshold approval, role separation and software release controls.
- [RFC 9162](https://www.rfc-editor.org/rfc/rfc9162.html) as a transparency-log example, [RFC 9180](https://www.rfc-editor.org/rfc/rfc9180.html) for public-key encryption and [NIST SP 800-88 Rev. 2](https://csrc.nist.gov/pubs/sp/800/88/r2/final) for media sanitisation.
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/) and [OWASP Transaction Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) for accessible interaction and transaction-specific controls.
