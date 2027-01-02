# Can a service recover a current history when peers conceal decisions?

**Phase 24 · 2 January 2027 · Choose, Check and Stop · Synthetic research only**

[Printable report](Trust-Exchange-Phase-24.pdf) · [Proposed rules](recovery-rules.md) · [Reproduce](experiment/README.md) · [Signed tests](experiment/results.txt) · [Ordering model](experiment/model.txt) · [Phase 23](../view-recovery/README.md)

**Yes, through a specific position agreed during recovery.** A service that loses its local history can ask the voting group to record a fresh, one-time request. It can then verify every decision from a trusted starting point through that request. A later stop can take effect before the answer arrives. The restored copy cannot authorise a new use.

This result applies to an authorised **nonvoting observer**. It assumes the observer retains independently provisioned trust information and the group retains its signing records. Restoring a voting service under its old key is a separate, unsafe operation if its outstanding votes have been lost.

## Why asking three honest peers failed

A, B and C signed a stop. A assembled the final certificate and withheld it. B and C remembered signing but had never received the complete result. D had also never seen it. When the observer asked B, C and D for the last decision each had fully learned, all three signed fresh, accurate answers pointing to the earlier history.

**A recent answer can describe an old state.** Counting matching answers missed a genuine stop. This counterexample concerns polling what each peer has *learned*. It does not imply that other quorum read protocols fail.

## How the observer recovered

| Step | Evidence required |
| --- | --- |
| Start without voting | The observer has trusted starting keys, a separate recovery identity and no authority to sign votes. It generates a new challenge and a temporary encryption key. |
| Order the request | Members treat the signed recovery request as an ordinary position in the two-stage history. It changes no grant or allowance. |
| Recover the hidden decision | B, C and D carried the earlier stop through the coordinator change. The stop took position 1. The recovery marker took position 2. |
| Retrieve and verify | One peer supplied an encrypted copy. The observer checked the request, every decision, membership change, signature and resulting state. Missing or invalid evidence left it pending. |
| Install and continue | The observer stored the verified history in a transaction. The active group denied another use of the stopped permission and approved an unrelated eligible use. |

Three votes establish each decision. **One complete supplier can be enough to transport the evidence.** A supplier cannot make an invalid history acceptable merely by encrypting it for the correct recipient. When no supplier returned a complete history, recovery remained pending.

## The result can be stale before delivery

In a separate test, the marker committed at position 1 while the grant was open. A stop committed at position 2 before the observer installed the reply. The position 1 snapshot was genuine. A live use at position 3 was denied. A second recovery request at position 4 included the stop and denial.

An operator may see *Verified through position 1*. The resident must never see *Permission active* on the strength of that result. A previously verified stop remains effective. If there is no confirmed result, the suggested wording is “We can’t confirm the current permission. Check again or contact the agency through its usual service.”

## Results and boundaries

| Test | Outcome |
| --- | --- |
| Four faulty-seat choices × 24 contact orders | All 96 recovered when a complete supplier was reachable. The stale source came first in 24. |
| Missing, stale or timed-out suppliers only | No installation. The observer stayed pending. |
| Nine invalid histories encrypted to the correct key | All rejected, including missing entries, reordered history and insufficient commit signatures. |
| Interrupted write, restarted observer and full file loss | The failed transaction preserved the previous archive. A new challenge was required after reopening. The wiped observer recovered again. |
| Loss of voter D’s journal | D stayed offline. Three continuing members admitted E. The observer verified the new roster and inherited stop. |
| Loss of D while A withheld votes | Two remaining voters could not confirm recovery. No emergency promotion occurred. |
| 64 combinations of a faulty seat, commit group and reporting group | Every combination had at least one honest witness in common. Exactly one remained in 24 cases. |

The finite model checks intersections and event order. The signed tests exercise separate local processes and generated keys on one machine. The counts are test coverage, not reliability estimates.

## What the five reviews changed

| Specialist | Decision |
| --- | --- |
| Identity | Start from independently pinned trust information. A restored address, disk or old voting credential cannot confer voting rights. |
| Security and recovery | Put the challenge in the decision order. Reproduce the failure of polling and preserve the hidden stop. |
| Privacy | Require a separately authorised reader. Encrypt the history in transit and the observer archive. Expose only progress and position to the support interface. |
| Human behaviour | Distinguish historical verification from current permission. Preserve a verified stop when a delayed snapshot arrives. |
| Adoption | Try alternative suppliers, retain the previous archive on interrupted installation and keep all live decisions on the normal voting path. |

## Release decision

Keep [U03](../../specification/unknowns.md) open. The experiment uses one synthetic policy scope. Its authorised observer sees the whole replayed security history, including linkable aliases, outcomes and attempts. The lab contains no real status payload. The test harness holds all keys and voter journals remain local test files. This provides no assurance against a compromised reader or source, shared administrative access, real credential loss or leakage from a production record store.

**Next question.** Can a service recover from a compact, certified checkpoint and the decisions that follow it, while proving that no stop, spent allowance or change of membership was omitted and avoiding transfer of every historical interaction?
