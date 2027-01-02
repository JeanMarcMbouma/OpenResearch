# Can we replace a voter without reviving its authority?

**Phase 21 · 2 January 2027 · Choose, Check and Stop · Synthetic research only**

[Printable report](Trust-Exchange-Phase-21.pdf) · [Proposed replacement rules](replacement-rules.md) · [Run the experiment](experiment/README.md) · [Process results](experiment/results.txt) · [Membership calculations](experiment/sets.txt) · [Phase 20](../partition-safety/README.md)

**Yes for a failed or quarantined voter if two trustworthy survivors can preserve their decisions and permanently retire the old membership. A suspected compromise requires a separate judgement about the integrity of the earlier history.** Replacement alone cannot establish that the old service behaved honestly or recover information it may have disclosed.

The protocol prevents old and new votes from counting together. An isolated old service may still send messages or record a local vote. It must be unable to form a deciding majority.

## Why a new identity is insufficient

Services A, B and C normally decide by two votes. We want D to replace C. Simply changing a list can leave A and C acting under the old rules while B and D act under the new rules. Those two pairs have no member in common. Both might approve use of the same permission.

We tested a deliberately conservative handover. The institution needs both continuing voters during replacement, even when one would normally be allowed to fail. A and B each make and persist their own decision. Neither C nor D can authorise the change. No central signing service chooses the winner.

## The handover

| Stage | Condition for progressing |
| --- | --- |
| Retire the old group | A and B each permanently stop voting under the old rules before reporting their histories. One retirement alone leaves a possible majority. |
| Check history | Reconcile earlier votes, including work committed without a reply. Reject gaps, disputes and conflicting records. Replay may consume a pending permission. It never sends data to the resident. |
| Approve a replacement | Both survivors sign the same membership, fresh candidate identity, history and resulting state. A competing candidate cannot reuse either signature. |
| Install without voting | A, B and D independently install the agreed history, verify the result and acknowledge readiness. D has no voting rights yet. |
| Activate | Each service requires all three readiness acknowledgements. It accepts only votes for the new membership and subsequent decisions. Two active members can then decide. |

This handover pauses service. If A chooses D while B chooses E, neither replacement activates. Waiting longer cannot make either approval safe to discard. Resolving that deadlock is an open problem in this design.

## What the five-process experiment showed

| Evidence | Result |
| --- | --- |
| Six replacements | Used and stopped grants stayed closed with C absent, still online or returning from an old snapshot. A separate eligible read succeeded. |
| Ten transition checkpoints | After a restart and repeated acknowledgement, the same change continued. Replaying earlier installation evidence did not reset a later use. |
| Four interruption histories | Decisions chosen without a reply survived. A pending use found on a survivor was conservatively counted without redisclosure. |
| Six candidate races and four explicit approval combinations | At most one successor was admitted. Split approvals blocked both candidates. |
| Three mixed pairs | C could not count alongside A, B or D in the new group. |
| Earlier disputed history | Both a reported incident and detectable contradictory votes blocked replacement. |
| After activation | With each new member offline in turn, the remaining two preserved the earlier stop and served an unrelated eligible request. |

The experiment uses the [Phase 20 voting code](../partition-safety/experiment/voter.py) with persistent membership checks and signed messages. Five local processes represent A, B, C, D and competing candidate E. They share one host and test harness. The harness provisions trusted identities and can request actions at every member. It has no separate approval vote. This does not demonstrate independent administration or secure identity enrolment at a real institution.

## Two failures changed the design

**A later ballot can conceal a previous stop.** We reproduced an old voting disk losing its state. A and C had accepted a stop. After restoration B and C accepted a use. Choosing only the higher ballot would have retained the use and lost the stop. The revised check examines retained acceptance records and suspends handover on conflict. It can also block legitimate contention. It cannot repair damage already done.

**One survivor can undo retirement if its entire history rolls back.** A records its retirement in both the old and successor journals. Restoring either one alone left the old group unable to decide. Restoring both brought back A’s old authority. A and C then released the same status that B and D released. Two journals on one host still share a failure domain.

## What to do about compromise

| Situation | Decision |
| --- | --- |
| C failed without evidence of prior misconduct | Require complete, consistent surviving evidence and independent approval of a fresh D. |
| C returns with stale storage | Keep it outside the new membership. Do not reuse C’s identity, voting credentials or local history to bootstrap D. |
| C’s credentials may have been misused | Quarantine C, assess earlier decisions and disclosure, rotate affected credentials and suspend the transition if continuity is uncertain. The lab models a dispute flag and conflicting records. |
| A or B is untrusted, or both retirement records can be restored together | The safety conditions fail. This three-voter method cannot establish a safe replacement. |

A separate calculation illustrates the limitation. In a two-of-three group, two majorities can share only one dishonest signer. In a three-of-four group, any two majorities share at least two members. With at most one dishonest signer, at least one shared signer is honest. That arithmetic alone does not implement a Byzantine-fault-tolerant service.

## Specialist decisions

| Perspective | Contribution |
| --- | --- |
| Identity | Give the candidate its own pinned key. Bind each endorsement to the exact preceding and succeeding memberships. |
| Privacy | Transfer scoped permission history, excluding status values, raw requests and predecessor credentials. Investigate earlier exposure separately. |
| Security and recovery | Close the old voting path first, recover unfinished decisions and test the loss of retirement evidence. |
| Human behaviour | Treat missing confirmation as uncertainty. Do not announce that an earlier incident is resolved merely because a new service is online. |
| Adoption | Require a working permitted read after recovery. Record the availability cost of unavailable survivors and conflicting approvals. |

**Suggested resident message during an unconfirmed stop**  
“Stop not confirmed. This permission may still be used. Contact the agency through its usual support channel.”

Keep [U03](../../specification/unknowns.md) open. The next test should examine whether a replacement remains safe when one voting service deliberately gives incompatible accounts of the past, including during membership change.
