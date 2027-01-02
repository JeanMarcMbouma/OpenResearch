# Proposed rules for replacing one voting service

**Phase 21 · Research extension to [Phase 20](../partition-safety/decision-rules.md) and [draft 0.1](../../specification/specification.md)**

These proposed requirements apply to one change from ABC to ABD. They assume two independently trusted continuing members, A and B. No central approval service, emergency override, automatic member replacement or permission to operate through an unresolved dispute is defined.

## M01. Classify the incident before granting new authority

Distinguish an unavailable member, a stale copy, lost credentials, suspected misconduct and evidence of contradictory decisions. Isolate the old instance from operational routes and protect evidence. Do not rely on its cooperation to complete an ordinary replacement. If current authority or the integrity of either survivor is uncertain, suspend the affected decisions.

Establish the candidate’s eligibility independently. Verify its new identity, proof of control, software version and deployment boundary. A copied disk, restored private key, familiar network address or self-declared role cannot confer eligibility. Select a different incarnation even when reusing hardware.

## M02. Close the old membership before activating another

Order each survivor’s retirement of the prior membership with every vote it could issue. Persist retirement before acknowledging it. Cover delayed messages and positions that have not yet been proposed. A process restart cannot remove this restriction. Require evidence from both A and B. Every possible old majority must include an honest voter that now refuses new old-group decisions.

A partial closure is not a completed cutover. If A has stopped voting, B and C may still decide. Include their final choices. A single surviving voter plus a candidate cannot authorise the change. The institution must protect retirement evidence outside any rollback event within its stated safety guarantee.

## M03. Recover the exact decision boundary

Verify the cluster, membership, member identities, ordered positions, prior history and retained votes. Account for choices made without a confirmation, including operations still absent from a local applied history. Reject gaps, conflicting reports, missing evidence and unresolved incident flags. In this conservative profile any disagreement between retained accepted values at one position blocks transfer.

Preserve consumed and withdrawn grants, active restrictions, budgets, policy and account generations, resource versions, ownership, deletion markers and required audit evidence. Apply a pending decision conservatively when required by the recovery protocol. Replaying history must never deliver protected data again. The lab models a subset of this state.

## M04. Authorise exactly one successor

Each continuing voter must durably approve at most one identical change for the predecessor. Bind it to the institution, old group, removed identity, successor membership and keys, new generation, decision model, last included position and exact history and state. Verify separately issued approvals. Two copies of one signature count once.

The candidate’s proof of key possession is distinct from approval to join. No client or coordinator can replace a missing approval. If the survivors approve different candidates, keep new voting disabled. This proposal intentionally has no timeout that discards an approval.

## M05. Stage, verify and activate

Install the exact approved state on all three intended voters before promotion. Require separate durable readiness evidence from A, B and D. Verify the installed history again at activation. A restarted operation may confirm the same transition but cannot overwrite later decisions.

Count votes only within the same activated configuration and only beyond the transfer boundary. A delayed response to a previously chosen action may still arrive. A late vote from the old group cannot authorise a new release. Confirm that the old member cannot receive new voting traffic and that a fresh eligible operation can complete without it.

## M06. Respond to suspected compromise separately

If one voter could have contradicted earlier promises, two-of-three agreement alone is insufficient. Require a separate incident review of the period at risk. Preserve disputed evidence, withdraw affected credentials, isolate old connections and investigate earlier data exposure. Do not tell a resident that replacement proves previous confidentiality or restored permission.

The experiment does not solve arbitrary misconduct, shared administrator compromise, hidden rollback, loss of both survivors, replacement of a replacement or safe expiry of retirement records. Before deployment demonstrate independent recovery domains, availability targets during suspension, protection of keys, an authorised dispute process and continuity of all dependent services.
