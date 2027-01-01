# Checking one remote quote

[Phase 11](README.md) · Proposed decision rules · [Underlying one-price agreement](../first-contact/specification.md)

## Choose the claim before the evidence

Each side states what would justify its next action. For the strict experiment the buyer wants only the key in one particular offer and the seller wants only the destination committed to by one particular request. Either can stop. A required individual, employment relationship, payment or promise to deliver is outside this profile.

A public reference means data that need not be confidential. Each side may keep a local copy of a short-lived record obtained through its own search or selection. The record need not be globally indexed. No directory vouches for a human. Neither party shares a private key or password. Each uses a fresh local signing key for this encounter. A temporary key still links messages within it.

| Local decision | Selection before the conversation | Check when acting |
| --- | --- | --- |
| Buyer admits one quote | Choose the offer with its one-use seller key and terms. | Verify signed readiness against the saved key before opening. Verify the signed price against the same agreement at receipt. |
| Seller sends one quote | Choose a request with a public digest of the buyer key, random enquiry and one-time destination. | Recompute the digest before readiness. Verify the signed opening from that buyer key for those terms before sending. |
| Buyer also requires a visible change | Choose the display and a reliable way to observe it independently. | Match a fresh public marker to that attempt on that display before opening. |

The digest is a comparison value. Anyone with the three fields can recognise it. A person who introduces a counterfeit request can choose all three. A matching digest says nothing about the request's author.

If only the buyer has independent evidence, the seller could deliberately choose to answer any requester in a separate design. The seller could then check that a key approved a destination, while lacking evidence of a previously intended buyer. The reverse limitation applies to an open invitation. Neither decision upgrades the other person's evidence. The experiment requires both records.

## Independence is a question about a particular error

Ask **“If the conversation came from the wrong party, could it also determine what I compare it with?”** A saved offer obtained without using the caller's directions can guard against replacing its key in chat. It cannot establish the offer was originally genuine. Two people reading the same upstream page may corroborate what the page shows while learning nothing independent about the publisher.

For a visible event, the verifier must be able to recognise the selected display and observe its current output through a path the conversation cannot replace. A screenshot supplied by the respondent, a chat-controlled camera or a momentarily convincing overlay fails this requirement. A privately operated display and a separate direct view could suffice without a central authority. Where all views depend on a platform's integrity, record that dependency. If no such view exists, withhold the display claim.

Generating a fresh marker helps distinguish old material. Treat it as public immediately. Keep a local one-use association with the exact agreement and selected display. A delegated update, a public input anyone can edit or a relay can produce the same event. Inferring exclusive editing rights would require additional evidence about access. The marker alone never authorises a price.

## Check and stop

1. Before readiness, reject missing, contradictory, expired or conversation-only request evidence. A recipient cannot send its own “independent” flag. Verify the proposed buyer key, enquiry and destination together.
2. Before opening, reject bad offer evidence or readiness. If an update was required and is absent, late or tied to another attempt, stop. Never downgrade to a less restrictive choice automatically.
3. The buyer explicitly opens for one price for 60 seconds. The seller checks the opening, rechecks its request evidence and chooses whether to send. If that evidence changed, withhold the price. An already opened permission may remain unused until closure or expiry.
4. At delivery the inbox enforces the signed agreement, amount, deadline, one use and any prior closure. The offer check refers to the moment of opening. It does not promise continuous monitoring. New information may prompt the buyer to close. A change on an external source cannot itself recall a quote or synchronously close an inbox.
5. Preserve the [phase ten recovery rules](../first-contact/specification.md#stop-and-recover). Report uncertainty when acknowledgements are missing. Avoid resending as a status check. A new enquiry cannot resolve an old one.

## What users should see

- Before opening, **“The key matches your saved offer. Person unconfirmed.”** Show the item, source and **Allow one price for 60 seconds** alongside **Stop**.
- Before sending, **“This inbox matches your saved request. Person unconfirmed.”** Show **Send £12.50** and **Stop**.
- After recording, **“The key in your saved offer signed £12.50 for this enquiry.”** Report any display result separately as **“The marker appeared on the display you chose.”**
- If a required reference is unavailable, say which one is missing. Never display a verified-person badge, aggregate percentage or implied reciprocal check.

Keep the buyer key, enquiry, destination, amount and receipts off the public display. Expose only the marker when required. Remove it promptly and discard local comparison data when no longer needed. Shared timing, distinctive offers, digests, retained public copies and network logs can still link activity. Test for leakage before live use. No anonymity, secure deletion or deployment assurance is claimed.
