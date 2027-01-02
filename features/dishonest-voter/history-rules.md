# Proposed rules for one dishonest voter

**Phase 22 · Research extension to [draft 0.1](../../specification/specification.md) · 2 January 2027**

These requirements define a conservative test profile for one four-member group and one replacement. They change the voting assumptions used in [Phase 21](../voter-replacement/replacement-rules.md). They do not amend the draft or establish a safe way to convert a disputed history.

## H01. Fix the trust boundary

Pin a common institution, initial state, policy version, four distinct voting identities and an authorised admission policy. Reject duplicate keys, aliases for the same seat, foreign scopes and unsupported versions. Verify a candidate’s identity and eligibility independently before making it selectable. The lab assumes both candidates are already eligible.

Assume at most one faulty voting identity over the entire time its credentials can affect accepted evidence. Count copied keys, lost votes after restoration and control of multiple signers against that limit. A shared administrator, mobile compromise or common implementation defect may exceed it. Suspend decisions when there is evidence that this bound no longer holds. The service cannot detect all such failures.

## H02. Require a single ordered decision

Verify the caller’s intent, grant, recipient, operation, resource version and stable attempt ID. Every signer independently validates the complete preceding certificate chain, reconstructs the state and computes the outcome. Reject reused attempts as new proposals. A retry may recover the evidence for the original operation.

Before signing, persist an exclusive vote at the next position in the institution’s history. Serialize this check with every competing proposal. Never clear it on timeout, change of coordinator or restart. An identical request can recover the same vote. A minority voter may extend a different fully certified value at the next position without changing its earlier vote.

Count three or four distinct signatures from the active roster over the identical scoped decision. Bind the prior decision, position, roster, operation, outcome and resulting state. Use the decision content as the parent identifier so alternative valid signature subsets cannot split the history. Any client or relay may present evidence. Independently verify it before relying on it.

## H03. Make replacement the final old decision

Reserve no independent emergency path. A change of membership must compete at the same next position as use and stop. Require a three-member old certificate naming the exact successor roster, keys and inherited state. A competing proposal at an earlier or equal position must never override certified history.

After a certified change, allow only readiness for that exact successor and state. Require three successor members including the entrant to acknowledge verified replay and durable installation. Separate readiness signatures from decision signatures. If the entrant cannot acknowledge, suspend. Every new decision must extend the certified cutover in the new membership. Never count removed seats, mix rosters or admit a second independent starting point.

## H04. Interpret evidence narrowly

A certified entry establishes an ordered historical decision. It does not establish that a presented prefix is current. A gap, stale prefix, missing certificate or assertion from a single service cannot prove permission to use a record. An invalid proposal or delayed response cannot undo verified history. Keep genuine signed contradictions for restricted incident review. A missing reply alone does not establish misconduct.

| Evidence for this resident and permission | Suggested display |
| --- | --- |
| Stop submitted without a matching effective certificate | Stop not confirmed. This permission may still be used. Check again or contact the agency through its usual support channel. |
| Matching effective stop independently verified | Stopped. No new use can be approved. An earlier authorised response may still arrive. |
| Earlier use independently verified | Use was approved before your stop. We cannot confirm delivery. |

Keep the last verified terminal result with the exact request. Never equate receipt of a request with confirmation. Retry using the same intent. Only authorised staff may investigate a stalled request. They cannot lower the threshold, discard a vote or issue a substitute permission to clear a queue. The wording needs user testing.

## H05. Separate a decision from disclosure

Voting services must have no direct access to protected plaintext, export tools or record-store credentials. The record service must independently validate the decision, its applicability to the live operation and its recipient. It must enforce current restrictions and durably prevent duplicate delivery across replicas and recovery. Never send data by replaying history or presenting an old approval alone. Restrict and minimise the history itself because aliases, timing and operations can be sensitive.

The experiment ends before disclosure. This rule remains unverified. No claim covers a dishonest plaintext holder, exactly-once delivery, or the confidentiality of a previous response.

## H06. Keep availability and recovery explicit

Three aligned honest voters can act with one silent incumbent. Disagreement can halt the whole log indefinitely. Do not provide an operator shortcut. A future recovery protocol must show that each potentially certified earlier choice survives a change of leader, even if the previous coordinator withheld the evidence. Test separated failure domains, stale clients, complete restoration, multiple changes, protected key custody, deletion and service recovery objectives before deployment.
