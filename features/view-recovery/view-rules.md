# Proposed rules for recovering progress

**Phase 23 · 2 January 2027 · Experimental alternative to [Phase 22](../dishonest-voter/history-rules.md)**

Applies to four authenticated seats, one unresolved position at a time, one fixed faulty identity at most, and at most one roster change. Distinct signers, durable honest state, common policy, deterministic replay and trusted initial admission are prerequisites. The [draft](../../specification/specification.md) remains unchanged.

## V01. Separate old and new authority

Start with an agreed history under the new rules. Never reinterpret legacy votes as provisional. An eventual migration would require a unique terminal decision authorised under the old rules, verified state transfer and fresh admission. A blocked old group cannot be reset by a new coordinator. This lab starts fresh and demonstrates no migration.

For each message bind the protocol, institution, active roster, position, parent, view and role as applicable. Bind the scoped caller intent, resulting decision and state for votes. Keys and roles must be unambiguous. Use a semantic parent identifier independent of the view or signer subset used to confirm the same action.

## V02. Separate proposal, preparation and commitment

The coordinator for a view is the member at the view number modulo four in the ordered current roster. Begin each new position at view zero. The designated coordinator signs a proposal over the exact action and supporting report set. Every preparing member independently verifies the caller, chain, coordinator, evidence, action and deterministic result.

Serialize the following steps with local recovery and view changes.

1. Persist at most one proposal as coordinator and one preparation vote as participant per position and view. Return the corresponding signature only after persistence.
2. To sign a commit, verify three distinct preparations for the same decision in the current view. Durably retain the scoped request, proof and local commit choice before returning the signature. Never sign a second outcome in that view.
3. Accept a final decision only with the matching preparation proof and three valid commit signatures in one view. Do not mix different views, positions, rosters or stages. A denial can be final. Preparation alone never confirms a stop or approves a use.

Assume an adversary can assemble three commits privately even when no honest participant has a complete receipt. Receipt absence never revokes a possible decision.

## V03. Change coordinators without relaxing validation

On a local timeout for pending work, advance one view. Two distinct valid reports for a higher common target may bring a lagging member forward. A single peer cannot force rotation. Persist the new minimum signing view and the report snapshot before responding. Reject delayed preparation and commit requests for earlier views, including after restart.

Each report signs its scope, target view and highest locally retained earlier preparation proof, or explicitly records none. Include the scoped request needed to verify any proof. Later retries of the same report must describe the same snapshot. Never send the complete resident record or unrelated history as a report.

For every view above zero require three distinct valid reports for the same target. Verify every reported preparation and require its view to be strictly earlier. Select the request at the highest proven view. Reject contradictions at the same view. A single report with valid three-member evidence is sufficient to constrain the choice. If every report is empty, choose an eligible pending request. Repeat both voting stages. Peers must check the selection independently.

## V04. Preserve a completed decision across timeouts

Verify complete commit evidence even from an earlier view. An honest member should relay its final proof to peers and make authorised catch-up possible if a relay is lost. Persist a verified extension before acknowledging local learning. Reject truncation or divergence from known history. Require positive retrieval evidence after restart. A different set of signatures for the same semantic decision is acceptable.

A fully certified replacement terminates the old roster. Require three separate readiness signatures over the installed successor state, including the entrant, before subsequent decisions. The new group inherits the prior history. A nonresponsive entrant can still block this step.

## V05. Keep recovery separate from disclosure

Use the same scoped operation and attempt ID when checking a pending result. Verify saved evidence before retrying. If another request wins and the stop is absent, it remains unconfirmed. A previously approved use does not imply delivery. Escalate conflicting verified outcomes as an incident. Never select whichever arrived last.

Keep evidence retrieval restricted. Even scoped aliases can link activity. Require a separate protected resource service to enforce recipient, current restrictions and duplicate delivery controls. No recovery step, historical approval or view timeout authorises a new disclosure.

## Why the safety argument works within this model

- **One view.** Any two sets of three out of four share at least two members. At least one is honest and cannot prepare different values at that position in the same view.
- **A hidden commitment.** Three committers include at least two honest members who saved the preparation before signing. Every three-report set includes at least one of those honest members. It cannot report first and then sign a lower-view commit because the view floor is durable.
- **Further changes.** Consider the first later view that could prepare a different value. Its reports include a proof at least as recent as the hidden commitment’s preparation. Every intervening preparation at that view or later must carry the same value by uniqueness and the choice of first divergence. The selection rule therefore rules out the different value.
- **Across positions.** Final decisions uniquely determine policy state and any new roster. Apply the same argument from the first disputed position. A timeout alone never settles a position.

Progress additionally requires that three honest members can exchange messages long enough in a common view with a responsive coordinator, or recover an existing final proof. No deadline, fairness under continuous load, indefinite retention, independent deployment or tolerance of a second fault follows from this argument.
