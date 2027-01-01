# First contact for one price

[Phase 10](README.md) · Proposed behaviour for a low-risk quote

The buyer wants one price for a blue mug from the seller they have chosen. The seller wants that price to reach the buyer they have chosen. They need no prior shared secret, identifying account, shared contact service or permanent user identifier. Each holds a new private key locally. Public material may be observed by others.

## Assumptions

Each person can independently identify the device being operated by their counterpart and observe its genuine current output. Both applications enforce their own checks honestly. The buyer controls the receiving inbox and its clock. The delivery path may delay, duplicate, misdirect or discard messages. No intermediary decides who the parties are.

A dishonest app, a borrowed or remotely controlled display, a relay presented as local output, pressure to confirm or simply choosing the wrong person can invalidate those assumptions. A peer's signed statement establishes what that key asserted. It cannot prove the signer performed a human check. These rules do not measure distance or identify a legal person.

## Choose

1. Start with **Person unconfirmed**. Distinguish “This seller only” from “Anyone with this link”. Never switch between them automatically. Opening a link, previewing an invitation or scanning a code grants nothing.
2. The buyer's app creates a fresh key, enquiry reference and reply destination. The seller's app creates a fresh key. Each app presents its own public data from its local exchange view. It must not display another party's forwarded data as its own.
3. Each person observes the other operating the device they selected. For a proposed visual handoff, each scans the live public data on the other's device. Each app compares the complete observed data against the proposed exchange, locally. The buyer checks the seller key. The seller checks the buyer key, enquiry reference and destination. A peer-supplied “already checked” flag is insufficient.
4. Show both roles, the item and the scope in accessible text. Ask independently, **“Is this the buyer you chose?”** and **“Is this the seller you chose?”** Offer **Stop** alongside confirmation. Do not ask anyone to memorise, dictate or retype a code. A camera-free route needs the same assurance of source and direction. Until tested, let people leave safely.
5. With absent or inconsistent evidence, withhold a person-specific grant. Discard the attempt on decline, mismatch or timeout. Start a new attempt with new material. Where no independent observation exists, allow a separate, deliberate open invitation only if a stranger answering is acceptable.

## Check

The agreement contains the version, ordered roles and two temporary public keys, enquiry reference, exact reply destination, item, action and currency, one-use limit and duration. Unknown terms fail closed. Each app checks against its own role, key, local observations and expected terms. Any change requires new choices.

1. The seller confirms the buyer and the terms. The seller's app signs readiness for this exact agreement. This neither sends a price nor commits the seller to respond.
2. The buyer's app verifies readiness against the observed seller key. The buyer chooses **Allow one price for 60 seconds**. Only then may the inbox record an opening and issue a signed opening receipt for the identical agreement. The 60 seconds start at the inbox. A delayed receipt does not extend them.
3. The seller's app verifies the receipt against the observed buyer key and the agreement it approved. An opening receipt reports a past event. The inbox may have closed since. The seller chooses **Send £12.50** or **Leave**. The signature covers the amount and the same agreement.
4. At delivery, the inbox verifies the selected seller, exact agreement, amount, current permission and time. It records the first accepted price and consumes the permission in one ordered decision. No return access, payment permission or further contact follows.

Use **“You checked this exchange together”** only after the local choice and matching evidence of the other app's decision. Never imply that both screens updated simultaneously. Avoid verified-person, verified-business and proximity badges.

## Stop and recover

| Situation | Behaviour |
| --- | --- |
| No permission issued and attempt abandoned | Discard pending data. Show “No permission opened” only when known locally. |
| Seller leaves after readiness | Discard unsent material. Readiness already sent might still result in an unused open inbox. |
| Buyer requests closure | Show “Closure pending” until the inbox reports its decision. If receipt came first, report delivery. A late closure cannot recall the price. |
| Opening or delivery acknowledgement lost | Show “Opening unknown” or “Delivery unknown”. A read-only status check is preferable. Retrying a send can cause first delivery. |
| Same accepted request retried | During a declared retry window, acknowledge the previously recorded result without adding a price. Never reopen a consumed permission. |
| Retry evidence lost or purged | Keep an uncertain outcome unknown. Refuse unknown references. Never create a replacement automatically. |
| Lost device or restart | No inherited rights. Reconcile old state if possible. A deliberate fresh enquiry cannot reactivate or cancel the old one. |

An actual service needs durable ordering of delivery, expiry and closure, a safe status interface and authenticated encrypted transport. The experiment models sequential decisions in memory.

## Privacy and scope

Process direct observations locally. Discard scan frames immediately and comparison data once the decision is made. Keep no name, biometric, location, contact list, trust score or public relationship history. Avoid identifiers in browser URLs, analytics, notifications and crash logs. Use fresh, limited routes. Real network addresses, timing, item details and operator logs can still correlate activity.

Keep retry evidence separate from the price a buyer chooses to retain. The experiment uses 120 seconds after acceptance for a request digest and five minutes for a pending introduction. These are test parameters. No retention policy for real transactions has been selected.

This profile is limited to a fictional quote. A payment, account recovery, transfer of goods or sensitive disclosure would require separate evidence, controls and review.
