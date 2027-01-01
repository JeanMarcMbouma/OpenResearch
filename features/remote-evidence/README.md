# What can a stranger prove from a distance?

**Phase 11 · 1 January 2027 · Research draft**

[Report](Trust-Exchange-Phase-11.pdf) · [Rules and assumptions](specification.md) · [Run the experiment](experiment/README.md) · [Results](experiment/results.txt) · [Proposed study](study.md) · [Sources](sources.md)

Can we establish confidence in a remote stranger through independently observable evidence without a central authority, persistent identity or shared secret?

**Yes, when the decision turns on something we can check now.** A buyer can establish that the temporary key in an offer they independently chose authorised a specific price for their enquiry. They can separately observe a requested change on a particular display. Neither observation tells them who is typing or whether the mug will arrive.

## The blue mug

A buyer saves a public offer for a blue mug before starting a conversation. The offer contains a temporary public key. The seller separately picks a request that identifies one temporary reply destination without publishing its address. The buyer receives a signed £12.50 quote tied to that enquiry, destination and one-use agreement. Anyone could have copied the offer. A copy alone cannot sign the new quote.

Now the buyer asks for a fresh random marker on the stall's public display. The buyer watches through a view they chose independently of the chat. The marker appears. This rules out a simple old picture under the stated assumptions. It supports a second, narrower claim about what appeared on the display.

**Could one person have signed and another changed the display?** Yes. Imagine the same stall, key, display and exchange. In one case the stallholder does both. In the other, an assistant relays the request, the stallholder approves the price and a colleague updates the display. The buyer could see exactly the same messages and pixels. Any rule using only those observations must return the same answer in both cases, even if it randomises with the same probabilities. An honest seller and one who plans to disappear can also behave identically until delivery is due.

This is a limit on what the evidence distinguishes. Estimating how likely delegation or dishonesty is would require additional evidence about those alternatives. Counting matching pages or successful checks cannot supply that estimate.

## What changed since [first contact](../first-contact/README.md)?

Phase ten depended on recognising the device a person operated. Here the parties choose **records** before acting. The reference can be public and disposable. A distributor need not certify anyone. Each party still relies on the integrity of its own choice, observation and software. An independently saved counterfeit can pass every subsequent check.

| Intended decision | Evidence that bears on it | What remains open |
| --- | --- | --- |
| Let anyone reply once | Deliberately transferable invitation | Another holder may reply first. |
| Admit the price authorised by my selected offer | Fresh enquiry and signed price checked against its saved key | Authorship, inventory and fulfilment |
| Send to my selected request | Match its saved reference, then verify the buyer's signed opening for that destination | Who reads the inbox |
| Require a visible update | Observe a fresh marker at the selected display through a reliable separate path | Who caused it, whether they acted alone and whether they control the key |
| Require a named owner or guaranteed delivery | None of these checks resolves that question | Stop or obtain evidence addressing that requirement directly. |

## What the programs did

| Set | Outcomes per run |
| --- | --- |
| 49 combinations of offer and request evidence | 42 stopped before readiness, 6 before opening and 1 recorded a quote |
| 12 changes, time boundaries and recovery cases | All produced the expected states, including an open inbox with no price and a delivery unknown to the sender |
| 6 cases requiring the display | Only the current marker on the chosen display for the same attempt and inside the time limit passed |
| 4 deliberate limits | The wrong seller, wrong buyer, both wrong and a relayed marker all led to recorded quotes |

All 71 scenarios reproduced in three runs with fresh keys. The programs compared local data, checked real signatures and read a temporary file standing in for a display. The runner supplied source labels, user choices and time. **No live public feed, remote participants or fraud rates were measured.** The [phase ten field study](../first-contact/study.md) remains open.

## Five specialist decisions

| Review | Decision and reason |
| --- | --- |
| Identity | Name the exact offer and action. A delegate can produce the same evidence. |
| Security and recovery | Check both directions and distinguish permission, delivery and knowledge of delivery. A lost receipt is ambiguous. |
| Privacy | Keep the marker optional. It makes an interaction observable even when the quote stays private. |
| Human behaviour | Test whether people infer a verified person from a correct result. Give Stop equal prominence. |
| Adoption | Start with a saved offer where one already exists. An update adds work and requires a reliable view. Use it only if the update itself matters. |

**Next question** — Can people distinguish “this offer authorised the price” from “I know who replied” when both the signature and the public change match? [Proposed study and pause criteria](study.md)
