# Proposed rules for recovering authoritative state

**Phase 24 · 2 January 2027 · Optional research profile built on [Phase 23](../view-recovery/view-rules.md)**

These requirements concern a single institution and policy scope, four eligible voters, at most one fixed faulty voting identity and one optional membership change. They assume authenticated keys, durable honest voting journals, deterministic replay and a common starting state. The [draft](../../specification/specification.md) stays unchanged.

## R01. Recover trust separately from data

Provision the starting policy, institution, voter and candidate keys, and an authorised recovery identity independently of the supplier. Bind all of them to the starting state. Missing or uncertain starting trust blocks recovery. A peer cannot bootstrap its own credibility by supplying a replacement roster. The lab uses a distinct Phase 24 root. It cannot convert a Phase 23 history automatically.

Recover as a nonvoting observer. A lost journal may contain outstanding votes and minimum signing views absent from the committed history. Never recreate a signer from a verified history under a key whose promises may have been lost. Isolate it and require a separately certified replacement with a fresh identity. If the remaining members cannot form a quorum, suspend.

## R02. Bind the request to this recovery

Create an unpredictable single-use challenge and a fresh recipient key. Sign the operation, scope, authorised observer, challenge and recipient public key under the pinned starting root. Reject reused challenges in the decision order. Permit only one active attempt per observer instance in this fixture. Cancel its in-memory state on restart or supersession. Do not infer eligibility from knowledge of the challenge.

## R03. Order the marker with security decisions

Require the same three preparation signatures and three commit signatures used for grant decisions. Validate the parent, position, roster, view, exact request, policy and resulting state. A marker advances history without consuming, renewing or stopping any grant. A replacement remains subject to the old group’s terminal decision and the successor group’s readiness check.

A report of a peer’s last learned certificate cannot alone satisfy this requirement, even if freshly signed. An unresolved choice at the same position must pass through the ordinary recovery rules first. If an earlier command wins, resubmit the same pending marker at the next eligible position. Never discard an earlier preparation on timeout.

## R04. Separate transport from authority

A supplier must check requester eligibility and the exact committed marker before releasing the authorised history. Bind the encrypted package to the institution, request and temporary recipient key. Treat all transported contents as untrusted. Decryption alone cannot prove origin, completeness or authority.

Verify from the pinned starting state through the exact marker, with no omissions, reordering, duplicate positions or unverifiable transitions. Recompute outcomes including refusals, spent grants and shared allowances. Reject extra entries after the requested marker in this package format. Never combine unrelated partial copies or choose a supplier by asserted height. An incomplete source may be skipped. If none succeeds, keep recovery pending.

## R05. Install only after complete validation

Require any saved authenticated history to match the candidate’s corresponding prefix. Preserve the existing archive until the entire replacement transaction commits. Store protected history under a separate local storage key. Do not place plaintext, votes or request details in the progress response. Report only pending or verified through the specific position. After reopening, a saved result is historical evidence. Require another challenge before indicating successful recovery for the new session.

## R06. Bound the freshness claim

The position of the marker is the point at which the recovered state is defined. A request generated after a completed decision cannot precede it in the unique certified chain. The marker requires a fresh signed challenge, and the established agreement rules prevent it from replacing the earlier decision. Any intervening positions must verify because each decision binds its predecessor. Replaying an earlier prefix cannot produce the exact final marker.

A concurrent operation can be ordered on either side of the marker. A later decision may already exist when the response arrives. The marker provides no lease, proof of inactivity, age bound or permission to release records. Every live use must pass the active authority’s normal checks. Never replay a data delivery during installation. Escalate contradictory verified terminal evidence rather than allowing an operator to select a convenient copy.

## R07. Keep the confidentiality claim narrow

Limit each recovery identity to its authorised scope. The experiment grants access to one full synthetic history. Replayed commands and aliases can reveal relationships even without sensitive record contents. Separate recovery from ordinary support, restrict access to keys and enforce retention, expiry, revocation, audit and rate limits before deployment. These production controls remain untested.

The full-history fixture has a fixed packet limit. Over-limit, unavailable or unverifiable history must cause suspension. Introducing checkpoints, deletion, partial disclosure or multiple recovery operators requires separate evidence of continuity and data minimisation.
