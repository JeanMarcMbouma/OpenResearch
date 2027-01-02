# Which security gaps can we reduce together?

**Phase 25 · 2 January 2027 · Choose, Check and Stop · Research only**

[Printable findings](Trust-Exchange-Phase-25.pdf) · [All ten gaps and alternatives](decisions.md) · [Proposed engineering rules](rules.md) · [Run the experiments](experiment/README.md) · [Study and operator scripts](study.md) · [Open questions](../../specification/unknowns.md)

**Recommendation.** Put a narrow operation at the record service. Require a live, independently retained decision for each use. Restore from a fresh, certified snapshot that preserves restrictions, shared allowances and replay protection. Keep the ability to read records separate from the ability to vote, recover or change policy.

The strongest result was a controlled comparison. Restoring both the resource database and its local protection record allowed the same status to be returned twice. With a separate group retaining the earlier consumption, the same local rollback failed to produce a second status. A replayed approval also failed. A checkpoint by itself never authorised the read.

## What the experiments changed

| Earlier gap | Result in this study | Limit that remains |
| --- | --- | --- |
| Full-history recovery exposed every past interaction | After 1,004 ordered events, the signed input trace occupied 308,466 bytes. A fresh signed checkpoint occupied 1,179 bytes, or 1,227 bytes encrypted. | The trace is an in-lab comparison, not a measurement of Phase 24 traffic. Audit storage still grows. |
| Removing old attempts could permit replay | Per-caller counters, terminal grant states and shared budgets survived pruning. All 1,548 follow-up comparisons matched full replay. | One in-flight command per caller. Fixed grant and caller sets. The comparison shares a policy function. |
| A revoked reader might request a new export | Two custodians rotated the reader. A new request under the old identity failed. A fresh supplier challenge defeated archive replay. | A previously authorised release could still arrive. No recall of copied data. |
| Language-specific implementations could disagree | Python and an independent Node.js verifier agreed on 59 cases, including 52 refusals. | Both accepted an internally consistent false state signed by three trusted keys. Node verifies certificates only. |
| An ordinary app could open local copies | The baseline process opened eight synthetic files. Restricted Node permission mode refused all eight opens while one legitimate status request still succeeded. | Six paths are file stand-ins. Runtime permissions cannot establish isolation from hostile code or a production route inventory. |
| A crash or race could repeat a status | Two concurrent connections produced one status. Losing a reply after commit did not reactivate the grant. | A use can be consumed with no reply. The joined group and local record store share no atomic transaction. |

The study uses synthetic inputs, generated keys and one host. Tests assume a common ordered stream. We did not run a production consensus service, contact residents, change a live deployment or handle financial transactions.

## Why the compact design differs from Phase 24

[Phase 24](../state-recovery/README.md) could replay every signed decision. A checkpoint can establish what three voters attest today, but cannot reconstruct discarded interactions independently. This study has each signer rebuild state from its retained checkpoint and subsequent entries, then certify the state at the fresh export decision itself. That choice removes the need to send a suffix to the observer. The local replicas still replay later entries after a restart.

A full replay of the retained test trace serves as the comparison. The verifier receives no such trace. The test that signs a false state deliberately exceeds the trust assumption and shows exactly what evidence is lost. Keep separate restricted audit records where accountability requires them.

## How the reviews affected the work

- **Security and recovery** required comparing future decisions, retaining replay limits, testing missing entries and separating audit retention from recovery.
- **Identity** introduced separate custodian, recovery and voter keys, explicit reader replacement and a second implementation of certificate verification.
- **Privacy** required a supplier challenge, encrypted delivery and an explicit limit on revocation after an authorised export.
- **Adoption** tested the record service at the point of use, including clock uncertainty, missing audit evidence, simultaneous reads and loss of a committed reply.
- **Human behaviour** produced an offline comparison and fallback script covering the earlier encounter and banking work as well as the resident profile.

## Release decision

**No deployment approval.** The ten questions remain open at deployment level. Six have new executable evidence in this study and four have restricted or proposed evaluation paths. [The decision register](decisions.md) identifies what would justify changing each status. Draft 0.1 and earlier experiments remain intact.

The first deployment experiment should use an isolated, synthetic tenant with separately administered record, voting and recovery services. Restore the record store while withholding one voter, disable a reader during transfer, and demonstrate that all direct application routes remain closed. Require both a successful eligible task and a denied duplicate.
