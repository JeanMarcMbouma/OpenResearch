# Can honest services resume after a split vote?

**Phase 23 · 2 January 2027 · Choose, Check and Stop · Research only**

[Printable report](Trust-Exchange-Phase-23.pdf) · [Proposed recovery rules](view-rules.md) · [Run the experiment](experiment/README.md) · [Signed tests](experiment/results.txt) · [Timer tests](experiment/timing.txt) · [Bounded search](experiment/model.txt) · [Phase 22](../dishonest-voter/README.md)

**Yes for a group using two-stage voting from the start, provided three honest services can communicate for long enough.** The tests recovered a split, preserved a stop hidden by a dishonest coordinator, and completed an unrelated eligible operation without that coordinator. An isolated group cannot promise a recovery deadline.

**An existing Phase 22 split must stay locked.** That protocol used one voting stage. A third signature could have completed an earlier decision in private. Relabelling the first two signatures as provisional could erase that decision. Phase 23 uses a distinct starting state and signing roles. No migration tool or override is provided.

## What changed

A coordinator proposes one operation at a position in the history. The other services verify the evidence themselves. A coordinator’s turn is called a *view*. Coordinator selection follows the agreed roster. No coordinator can make a decision alone.

| Evidence at one position | What it permits |
| --- | --- |
| One or two preparation votes | No final decision. A later view may resolve the split. |
| Three matching preparation votes | A service can save this proof and sign a commit. The resident still has no confirmation. |
| Three matching commits and their preparation proof | A verifier can accept this exact decision. It may remain hidden from other participants. |
| Three signed reports for a later view | The next coordinator must propose the request with the highest verified earlier preparation in those reports. With none, it may choose a valid pending request. |
| A complete decision received late | Verify and learn it even after advancing. Never sign another vote for a view already left. |

The services retain the previous history throughout recovery. A new vote concerns the next position only. Replacement of a voter remains an ordered decision and requires a separate readiness check.

## The single witness that mattered

A, B and C sign a stop. A hides the completed result. In the next view A submits an empty report, B supplies the preparation proof and D has none. **B alone carries the evidence, but that evidence contains three signatures.** An honest coordinator must preserve the stop. Counting how many reports mention it would lose the decision.

The test then skipped further progress until view 3. B, C and D certified the identical stop. The original and recovered receipts produced the same decision identifier. The next operation could extend either history and was denied because the grant was stopped.

## What failed and what fixed it

In the first timer experiment, B and C finished while A had already moved to the next view. A correctly refused to sign for the old view. With D silent and the other members finished, A could wait indefinitely for a quorum.

We changed the receiver to accept complete final evidence independently of the current signing view and made finishing members relay that evidence. In the same schedule A then learned the stop. Each worker checked and saved the decision locally. Restarting all three preserved it.

| Evidence | Observed result |
| --- | --- |
| 32 simulated schedules with one silent voter | All three honest members retained the same stop after restart in every schedule. Six individual learners finished by receiving a relayed decision. |
| Two groups of two | Neither could form a new quorum. A third reachable member allowed progress after healing. |
| No cross-member delivery through simulated tick 300 | No confirmed stop. |
| One dishonest coordinator and a two-to-one split of honest preparations | A new coordinator obtained three votes for stop and the group approved an unrelated use. |
| Two different preparations in different views | The higher valid one prevailed. A pending stop did not erase an earlier approved use. |
| Replacement interrupted before confirmation | The successor was recovered from evidence. The retired member stayed excluded and the earlier stop remained effective. |
| Independent search across five views | 63,023 transitions and 19,223 distinct final states with no conflicting decisions. Ignoring earlier proof produced a conflict by the second view. |

The timer runs use a silent member and one pending stop. The signed fault schedules separately exercise deception and conflicting actions. The search has two commands and one position. None of these counts estimates real availability, proves unrestricted progress or describes live traffic.

## What a resident can rely on

| Verified evidence | Suggested message |
| --- | --- |
| Missing result, preparations only or a different request wins | Stop not confirmed. This permission may still be used. Check again or contact the agency through its usual service. |
| Effective stop for this exact request | Stopped. No new use can be approved. An earlier approved response may still arrive. |
| Prior use approved | Use was approved before the stop took effect. Delivery is unknown. |

Keep the original request ID and check the evidence before retrying. The verifier accepts a complete earlier decision and ignores stale or incomplete replies. Staff can investigate missing evidence and restore connectivity. They cannot clear votes or lower the threshold. This wording has not been tested with residents.

## What the five reviews changed

| Specialist | Resulting decision |
| --- | --- |
| Security and recovery | Persist the preparation before signing a commit. Preserve even a single report carrying the decisive proof. |
| Identity | Require the designated coordinator’s signed proposal, distinct identities, role-specific messages and a separate protocol version. |
| Privacy | Report only evidence for the affected position. Never deliver records from history or recovery. |
| Human behaviour | Distinguish an unconfirmed stop, an effective stop and a previously approved use. Keep the same attempt across retries. |
| Adoption | Count success only when peers can recover the evidence, survive restart and continue useful work. Retain the failed relay control. |

## Deployment decision

[U03 remains open](../../specification/unknowns.md). The workers share one host and test harness. One fixed faulty voting identity is the limit. A second compromised or rolled-back voter can invalidate the safety argument. The experiment assumes durable honest journals, independent keys and authorised membership. It provides no production clock, guaranteed message delivery, data-store enforcement or release of confidential records.

**Next question.** Can a recovering service retrieve a complete, current decision history after losing local state when peers selectively withhold evidence, without treating a stale but valid prefix as current or exposing protected information?
