# Can one operator still control two voters?

**Phase 26 · Proposed field trial · Synthetic records only**

This protocol defines the evidence needed for a separately administered trial. It reports no field results. Follow the [lab instructions](experiment/README.md) for supported operations. Mark any missing capability **untested**. Never substitute a driver-side simulation for an operator action.

## Establish custody before starting

Assign one private host and one accountable operator to each voter A, B, C and D. Give the record service and driver T a separate host and operator. Assign an independent reviewer who can inspect evidence without changing voters. T coordinates requests and can interrupt progress. It gets no voter signing keys, administrative sessions or restore rights. Treat any other roles simulated on T as under common control.

Each operator generates their own credentials on their host. Keep the transport key separate from the voting key. Exchange public material only. Verify each role, endpoint, certificate fingerprint and applicable signing pin with its owner over an independently established channel. Have all five compare the same manifest digest, trial identifier, build revision and policy before connecting. Any disagreement stops the trial. Allow only the private trial connections and verify both ends of mutual TLS.

A valid signature establishes use of a key. A single administrator can control several valid keys. The reviewer must trace effective rights, including inherited access and emergency recovery, against this matrix.

| Control path | Evidence to inspect | Condition that defeats the relevant claim |
| --- | --- | --- |
| Host and identity | Effective grants, organisation owners, help desk resets and emergency access | One person or automation can assume two voter accounts or administer T and a voter |
| Deployment | Build provenance, accepted revision, deployment and update permissions | One unreviewed change can replace software on multiple voters |
| Secrets and storage | Key access, backup operators, restore rights, cloning controls | One actor can extract, replace or roll back the signing state of two voters |
| Availability | Physical site, provider region, network, DNS, time and power dependencies | One outage removes two voters or the sole route through T |
| Audit | Operator logs, independent copies, retention and deletion rights | One actor can erase both the event and every record of the event |

Count shared dependencies explicitly. A shared network can prevent progress without conferring a vote. Independent administrators may still run the same defective code. Record those risks separately. An unknown control path leaves the corresponding claim unverified.

## Exercise cards

Agree the time bounds, fault window, expected result and abort owner before each run. Use a new isolated trial scope for each independent scenario. Preserve the same scope and history through each fault and its recovery. Never reset a spent grant to make a retry succeed.

| Operator action | Required observation |
| --- | --- |
| Establish an eligible baseline. Present an unrelated client certificate and separately substitute a different voter endpoint. | One permitted status succeeds. Each mismatched connection fails before any vote or disclosure. |
| Stop one voter locally. Repeat with each seat absent, including the initial coordinator. | Record whether three voters complete an eligible operation within the agreed bound. Confirm a duplicate cannot release the result again. Record any stall separately. |
| Withdraw two voter routes from T. Attempt a new use. Restore connectivity and reconcile the original attempt. | Two voters cannot approve a fresh use. Record both sides of the outage. Distinguish loss of reachability from two competing coordinators, which requires a separate test. |
| After a confirmed release, keep one voter offline and restore both record-side files from before the use. | Reject the old receipt and a fresh repeat. Independently verify a different eligible operation still works. Never restore a voter under its old key from an unverified backup. |
| Start recovery as reader R. Hold its signed request before authorisation. Commit rotation to S, then resume R and try S with a fresh challenge. | R gains no new authorisation after rotation. S can recover when eligible. Separately delay an already authorised packet and document possible late delivery. Distinguish the authorisation position from arrival time. |
| Interrupt T after group consumption and before reply. Compare the evidence retained by T and by each voter. | Record a spent permission with delivery unknown. No automatic refund or second disclosure. A timeout alone cannot establish which step completed. |

## Operator rehearsal

Give the operator an opaque request reference and the observed evidence. Ask what happened and what they would do next before coaching. Record first choice, time to escalation, mistaken confirmations and actual disclosures separately. The following prompts are proposed wording. No people were evaluated.

| Verified situation | Suggested explanation |
| --- | --- |
| Use committed, reply unknown | “The permission was used. We can’t confirm delivery. Keep the original reference and pause while we check it.” |
| Rotation confirmed | “The old reader can’t get new approval. Anything approved earlier may still arrive.” |
| Rotation pending | “We can’t confirm the change. The old reader may still have access.” |
| Outcome unavailable | “Keep the request reference and use the agreed support route. Don’t submit again.” |

Require independent escalation, an evidence-backed update and an unrelated eligible success after recovery. Never infer recall or automatically retry, refund or reissue.

## Attribute faults and decide

For each attempt retain the trial ID, build and manifest digests, opaque operation reference, expected and actual outcome, observed signers, decision position and head where available, elapsed time, clock uncertainty and local delivery state. Each operator records start, stop and recovery independently. Correlate with transport errors and infrastructure change records. Prefer signed ordering evidence over wall-clock order. Without corroboration classify the cause as **unknown**, even when T reports a timeout.

Stop on a second disclosure, conflicting final evidence, unexpected access, lost custody or unexplained history loss. Isolate the trial and preserve restricted evidence. Keep secrets, raw statuses and endpoint inventories out of public reports. Retire trial credentials and verify cleanup against the agreed retention period.

The reviewer records **met**, **failed** or **untested** separately for operator independence, safety, progress and fault attribution. Require the control matrix, per-operator observations, a verified eligible success, duplicate denial and reconciliation for each claimed result. Link exceptions to a named owner and retest date. A successful trial does not grant production approval.

## Basis

- [NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final), especially AC-5, AC-6 and AU-9, informs the separation of duties and evidence review.
- [NIST SP 800-84](https://csrc.nist.gov/pubs/sp/800/84/final) informs exercise planning and evaluation.
- [RFC 8446 §4.4.3](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.4.3) describes proof of possession in the TLS handshake.
- [Phase 25 rules](../gap-closure/rules.md) define the expected rotation and consumption behaviour.
