# Corroborating one event

[Phase 12](README.md) · Proposed rules for one encounter · [Existing quote rules](../remote-evidence/specification.md)

## Choose

Decide in advance whether the display event matters. If it does, the question is whether the fresh marker appeared on the selected physical display at any point in a defined window. Fix the attempt, complete agreement, display, fresh marker, observation window and decision deadline locally. A different target, price action, inbox or enquiry belongs to a different attempt. Never silently switch to an easier requirement.

Choose observation paths independently of the respondent. For each, document what could produce a false match, including capture devices, operators, delivery infrastructure, clocks and the method of locating the display. Distinct cameras can still share a wrong location record. Different websites, keys, accounts and screen names give no assurance of separate control. Count a single controller able to influence several paths as one common cause.

**Prerequisite.** The verifier has defensible grounds for a complete account of relevant dependencies and for ruling out more than one failing cause during this attempt. Both are external assumptions. A controlled lab might arrange this by construction. Ordinary remote browsing rarely supplies those grounds. If either is unjustified, leave the stronger conclusion unavailable. A claimed source label is never itself evidence of independence.

## Check

For each eligible matching view, keep the set of causes that could make that view falsely report the event. Compare the sets locally. Start with every cause in the first set. For each additional match, keep only causes also present in its set. A copy cannot eliminate its own upstream error. If no single cause remains, the display event is supported **under the stated one-failure assumption**.

**Reasoning.** Suppose the display was blank. Every positive view would then have to be wrong. Under the assumption, the same failed cause would have to affect every positive view, so it must occur in every set. If their intersection is empty, that explanation is impossible in the model. A nonempty intersection leaves the event unresolved. This is a sufficient test and gives no probability of correctness.

The finite experiment includes a useful example with three views. Their possible causes are {X, Y}, {Y, Z} and {X, Z}. Every pair has a shared cause. The first two positives leave Y as an explanation. The third excludes Y. Requiring two completely disjoint views would miss this case. Allowing two simultaneous causes would invalidate the inference.

| Input | Treatment |
| --- | --- |
| Wrong attempt, agreement, display or marker | Ignore the unrelated observation. Refuse a changed agreement at decision time. |
| Missing view, incomplete window or unknown dependencies | No additional positive support. Never treat a gap as proof of absence. |
| Unselected report, even a contradiction | Ignore. An uninvited message cannot veto an exchange. |
| Selected view credibly shows absence for the entire agreed window | Stop this attempt. Do not outvote the contradiction. |
| Newly discovered shared source | Recompute with the new dependency before acting. If the failure bound itself is in doubt, stop. |
| Deadline reached, local clock regresses or selection withdrawn | Clear evidence and close this attempt. Start again with fresh material if desired. |

A single still image that omits the marker is insufficient to assert absence over a window. The program receives preclassified observations from its local comparator. It cannot decide if an upstream service, camera or clock deserves trust.

## Act only within the existing permission

- The seller selects the request and checks the destination. The buyer selects the offer. The additional display check applies only to the buyer's local decision before opening. It cannot replace either selection.
- Require an explicit **Allow one price for 60 seconds** and verify the seller's signed readiness. No number of observations signs, opens or extends anything. The seller still decides whether to send. The inbox enforces amount, deadline and one use.
- If new evidence arrives after opening, the buyer can request closure. Show **Closure pending** until the inbox confirms ordering. A previously recorded price remains delivered. Follow [existing uncertainty and recovery rules](../first-contact/specification.md#stop-and-recover). There is no continuous monitoring.
- Keep **Person unconfirmed** throughout. Example updates include “Both sites use the same camera”, “These views disagree. No permission opened” and “The views support the display change. We cannot tell who made it.” Announce meaningful changes in text without requiring image or key comparison. Keep **Stop** alongside the choice.

## Minimise what survives

Use new local labels per encounter. Keep only the active scope, deadline, source dependencies and local results for comparison. Discard raw observations immediately. Clear these data on decision, withdrawal or expiry. Recheck expiry after interruption before considering any new input. The model enforces expiry on the next call. A live service would also need scheduled cleanup and a policy for interrupted sessions.

The quote app keeps its own short-lived inbox and retry state. Clearing display evidence cannot cancel or reopen an inbox. Do not export a witness list, combine receipts into a personal profile or carry prior support into a fresh decision. External services may retain traffic, public markers and camera footage. A shared device, timing or rare item may identify someone. No general anonymity or secure-erasure guarantee follows.
