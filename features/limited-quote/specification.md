# One unverified price, one local decision

[Phase 14](README.md) · Proposed behaviour for a fictional blue mug

## Choose the protection

Assume every external party coordinates, invents convincing endorsements, controls the selected offer key and chooses when to respond. A signature binds an amount to the selected key and agreement. It says nothing about the operator or the truth of the offer.

For fixed user choices, the buyer wants three protections.

1. No report can initiate an enquiry or expand the authority granted by the local user.
2. In one authorised attempt the inbox records at most one well-formed amount for the exact terms. It cannot turn a claim into a transaction.
3. A private comparison never changes the application's outbound messages. A user who already has a price can compare it without contacting anyone.

These protections rely on the local application, its interface, private storage and clock. If an attacker also controls those components, this design cannot enforce them. If the user cannot risk even one false number, the appropriate action is to leave.

## Choose before contact

**Compare offline** is the first option. Enter a price and a private limit. Use integer pence. Display their signed difference in pounds with two decimals, including equality. Show “Final cost unknown” next to the result. Do not infer discounts, availability, affordability, delivery, seller identity or desirability.

**Ask for one unverified price** is a deliberate alternative. Explain before sending anything that the respondent learns the item of interest, the enquiry and temporary reply details. They may save the request or submit a false amount. Show the fixed action and currency. A request requiring a particular verified person, stock confirmation or independent corroboration cannot continue under this option. A new enquiry requires an explicit new choice.

The respondent should likewise assume the recipient may be anyone. A sensitive or personalised quote is outside scope. A one-way permission cannot stop someone copying information already received.

## Check the offer and the action

1. After the local request choice, create a fresh buyer key, enquiry and destination. Bind them to the selected seller key using the [phase ten agreement](../first-contact/experiment/README.md#laboratory-format). The item is blue-mug, the action is quote-GBP, the use count is one and the duration is 60 seconds. The selected key can belong to the dishonest party. The application sends no private budget or address.
2. The seller can sign readiness for the exact terms. Readiness grants nothing. The local buyer can choose **Allow one unverified price for 60 seconds** or **Stop**. Missing or mismatched readiness and refusal close the waiting attempt. The local pending limit is 300 seconds.
3. Commit the opening before releasing its signed receipt. The inbox clock starts at the ordered opening decision. A delayed receipt cannot extend the deadline. The seller can withhold or sign a price separately.
4. At the ordered delivery decision, require an open, unexpired slot and the exact two-element packet. Accept integer pence from 1 to 999999 and a matching signature for the exact agreement and amount. This fixed public format bound is independent of the buyer's budget. A larger-than-budget quote is still admitted. Reject booleans, floats, links, extra fields, text and attachments. The lab receives already decoded objects.
5. Record and consume the price in one transaction. Ignore subsequent prices, including identical retries. The terminal state returned by the lab is visible to the local caller only. The respondent receives no delivery, reading, budget or comparison acknowledgement. There is no seller status service in this profile.
6. Display the result as an unverified claim. The user can leave. The experiment contains no order, payment, ranking, navigation, contact import, follow-up subscription or arbitrary message action. Do not hand the number automatically to another workflow.

## Stop and recover

| Situation | Required behaviour |
| --- | --- |
| Stop takes effect before receipt | Close the slot. Later prices have no effect. |
| Price takes effect before Stop | Show the recorded claim. Stop cannot undo the earlier record. |
| Stop requested but the commit is uncertain | Show “Closure pending” or “Outcome unknown”. A request alone is insufficient. Recheck locally and close again if still open. |
| Restart with an intact open slot and reliable time | Preserve the original deadline. An interruption after committing the opening can leave an unused open slot even if no receipt was sent. |
| Restart before opening with lost temporary key | Close the waiting attempt. Never restore consent from an incoming message. |
| Deadline reached | Refuse receipt at or beyond the cutoff. The experiment evaluates expiry on the next ordered action or recovery. |
| Missing storage, clock discontinuity or unrecognised reference | Reject further use. Treat the earlier result as unknown. Never silently recreate the old slot. |
| Restored or forked copy of earlier state | The one-use guarantee can fail. Deployments need a single authoritative local history and a way to reject stale restores. |

A local status read reports the last committed state and has no delivery side effect. A recorded amount remains on the local device for the experiment. Temporary tests delete their files on exit. A real application would need an explicit retention policy, crash-safe cleanup, bounded input parsing, traffic limits and authenticated confidential transport. These are open engineering requirements.

## What the result cannot protect

The source may fabricate any amount, embed a recognisable pattern in that number, withhold material costs or coordinate every outside endorsement. The buyer may act on a lie elsewhere. An application can keep its own budget private while subsequent repeated enquiries, timing or user choices disclose it indirectly. If those consequences matter, prefer offline entry or stop.
