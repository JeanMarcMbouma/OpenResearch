# Proposed rules for witness continuity

**Phase 27 · Research profile · [Evidence](experiment/README.md)**

## W01. Define the failure boundary

Voters propose an ordered state change. Witnesses independently recompute it and keep their latest signed position. The record service enforces both decisions. Each role must have a separate credential and the witness roster must be pinned outside the recoverable voter state. Protect enrolment, software changes, signing state, service routing and disaster recovery as part of the trust boundary.

The test pins four voters and a fixed witness roster of four or seven. The scope binds the prior policy and key root, witness keys, threshold and revision. The same signing key cannot count as two members or appear on both rosters. Different keys do not establish different operators. A single person, host administrator, update pipeline or backup policy can defeat several nominally separate members.

Treat a signer that lost a previous vote, was cloned, signed conflicting states or exposed its key as faulty for the affected interval. Count distinct affected identities over the interval. A limit on the number offline at one instant is insufficient.

## W02. Require a certified parent and one valid step

A witness receives the compact state before the command, the previous witness signatures, one voter decision and the voter installation receipts. Accept only the pinned initial state at position zero. At every later position require the full witness threshold for the exact parent. Independently check caller or custodian authorisation, compute the transition and validate the voter preparation, commitment and installation quorums. Refuse changes to policy state, command association, grant outcome, remaining budget or terminal status that do not follow from that transition.

The signed witness statement commits to the scope, next position and digest of the complete resulting security state. That state includes the evolving history head, policy restrictions, reader generation, grant states, remaining units and caller sequence and command bindings. The persistent witness record is 32 bytes of scope, 8 bytes of position and 32 bytes of state digest. The application record stays at the resource. Transient inputs still contain linkable security metadata.

## W03. Persist before signing

Serialize each local change. Write and commit the witness record before returning its signature. An identical current statement can be signed again to replace a missing reply. Never sign a second digest at the same position or move backwards. A witness may skip ahead only with a certified parent. A witness that previously signed a different partial proposal can sign a strictly later child of the certified winner. It never signs the winner at its old position.

A missing database cannot initialise itself on startup. If signing state is uncertain, quarantine the identity. The deliberate rollback tests restore old databases under the same keys to measure the failure. Real operators must prevent this. Replacing or re-enrolling a member requires a separately verified transition. There is no reset on timeout or majority of responding endpoints.

## W04. Enforce the decision where data leaves

A voter decision alone is provisional for this profile. Require the witness certificate for its exact resulting state. For release, recompute the outcome of the exact pending use, including a new resource event bound to the local grant, verified session and request. Check both groups before local commitment and return no protected bytes before commit. A carried stop, an earlier use or a fresh inspection report cannot satisfy a new request.

Do not announce a confirmed stop, freeze or use without both decisions. An interruption can consume a permission without delivering its status. Never retry a disclosure or reset a budget automatically. Repairing missing evidence for the same decision is separate from delivering a second response. Treat partial or contradictory evidence as unresolved and hold the operation.

## W05. Recover from current state

Keep protected copies of the latest compact state and signature set in separate failure domains. Verify the complete state against its certificate. Query witnesses with a new challenge in a separate signature domain. The network lab’s observation check requires a threshold of matching reports and refuses any supplied disagreement. A report shows the signer's stored commitment. It cannot serve as a vote, rule out later hidden activity or grant access.

A stale but authentic checkpoint cannot establish freshness on its own. Each subsequent operation still requires a new certified child. Lost state contents cannot be recovered from a digest alone. Preserve evidence for unfinished voting, required audit, incident review and data retention separately. Do not promise reconstruction of discarded transactions or deletion from physical storage.

## Why the thresholds matter

With n fixed witnesses and q distinct signatures per certificate, two signer sets overlap in at least 2q − n identities. If at most f identities can contradict themselves or lose their records during the interval, require 2q − n > f. To collect signatures while f seats withhold, also require q ≤ n − f. The latter is a count of available seats, not a progress guarantee.

| Witnesses | Required signatures | Minimum overlap | Faults covered by both inequalities |
| --- | --- | --- | --- |
| 4 | 3 | 2 | 1 |
| 7 | 5 | 3 | 2 |

Two different certified states at the same position would require a continuing honest witness to sign both. The local persistence rule forbids that. Starting at the unique initial state, every certified child also requires a certified parent and a checked transition. Under these assumptions a longer chain cannot silently omit a certified stop. This argument assumes correct checks, trusted keys, consistent scope and durable non-equivocation. It gives no assurance of fair ordering, eventual progress, honest data delivery or the truth of an external identity claim.

## Basis and alternatives

- [Malkhi, Reiter and Wool, The Load and Availability of Byzantine Quorum Systems](https://doi.org/10.1137/S0097539797325235) motivates checking overlap against the faulty set. The [enumeration](experiment/model.txt) is specific to the fixed rosters here.
- [Transparency Dev witness](https://github.com/transparency-dev/witness/blob/main/README.md) illustrates independent checkpoint cosigning. [RFC 9162 §2.1.4](https://www.rfc-editor.org/rfc/rfc9162.html#section-2.1.4) describes consistency proofs over an append-only log. This profile checks a semantic transition and retains a compact commitment. It provides no public log or arbitrary historical inclusion proofs.
- [Castro and Liskov, Practical Byzantine Fault Tolerance, §4](https://www.usenix.org/legacy/events/osdi99/full_papers/castro/castro_html/node4.html) informs the underlying two-stage voting and the distinction between safety and progress. The additional witness layer has no view-change protocol.
- A single external receipt store simplifies operation but concentrates trust. A public history improves retrospective inspection at a privacy and retention cost. Hardware protection may help preserve a single signing record but does not independently establish custody or survival across replacement.
