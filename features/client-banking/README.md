# Can a bank customer check a claim without confirming it to the caller?

**Phase 17 · 1 January 2027 · UK retail banking · Synthetic research only**

[Four-page report](Trust-Exchange-Phase-17.pdf) · [Offline exercise](Banking-Rehearsal.html) · [Model and tests](experiment/README.md) · [Recorded results](experiment/results.txt) · [Sources](sources.md)

**Yes, if the customer checks privately through a bank channel they already trust.** They can end the call without identifying its source. Checking an account or moving money requires an existing bank relationship. A matching fact gives the stranger no authority.

[Phase 16](../progressive-exchange/README.md) let people risk one useful piece at a time. A single banking detail can already be too much. Here the permitted response to an unsolicited request is zero disclosure and zero payment. There is no first instalment of trust.

## The £42 call

You arranged a £42 repair with Lime Repairs. Someone claiming to be from your bank knows the amount and asks you to read out a code to stop a transfer. The name on the phone looks familiar.

1. **End contact.** Share no code, payment confirmation or statement. Ignore caller-provided links, numbers and instructions. If you already acted or disclosed information, contact your bank immediately using the details on your card or statement. Preserve the correspondence. Use a different trusted device if you suspect compromise.
2. **Check privately.** Independently use your bank’s established channel. In this exercise the customer sees the saved payee, amount, currency and status. Nothing goes back to the caller. A real debit cannot identify the speaker, establish a debt or prove final settlement.
3. **Resolve uncertainty.** If you see an unfamiliar debit, report it promptly to the bank. If a confirmation went missing, check the original attempt. Do not pay again to find out. If the bank cannot confirm the result, keep it unknown and seek help.
4. **Separate any legitimate payment.** The customer must already have an independent reason to pay. Check the recipient and destination using a previously established route. Changed details, uncertainty or pressure mean stop. A name match cannot establish an obligation. A payment grants no access to account history.

The [FCA’s advice on bank impersonation](https://www.fca.org.uk/consumers/banking-online-account-scams) and [fraudulent payments](https://www.fca.org.uk/consumers/fraudulent-payments) informs these steps. No real account or transfer is needed for this project.

**Try it.** Download the HTML exercise and open it locally. Expand answers in four fictional situations. It has no sign-in, data entry, scripts, links or bank connection. It is a training aid. The separate Python experiment tests decisions on synthetic records. Neither is banking software.

## What changed in the design

| Specialist | Decision |
| --- | --- |
| Identity | A caller can know the amount of a real debit. Only the customer’s established bank channel can answer the account question here. |
| Privacy | Give the unsolicited handler no account input, lookup right or reply method. Even “yes” discloses a private fact. |
| Security and recovery | Recheck exact terms when deciding. Bind freeze and recovery to the particular incident. Keep the result of each payment attempt. |
| Human behaviour | Give the customer a clear exit. Never describe a missing response as a failure or a later freeze as a refund. |
| Adoption | Start with a useful read-only status check. Compare it with plain advice before considering any payment integration. |

## What the experiment showed

| Test | Result in the synthetic model |
| --- | --- |
| 160 unexpected requests across four private states | One fixed local message. No output to the caller. A deliberately leaky comparison distinguished two groups of states. |
| 11 individual review-field changes | Every changed review was refused. Separate checks covered changed bank records, expiry, consent, account isolation and read-only scope. |
| 360 orderings of six actions on one review | 216 ended without a debit and 144 with exactly one. No ordering produced two. These counts are not incident probabilities. |
| Two forced process exits | Both callers of the bank function lost the response. The bank had recorded zero debits in one case and one in the other. An attempt-specific read distinguished them. |
| 12 competing process pairs per run | A competing approval, cancellation or freeze never produced a second debit on one bill. |
| Two recovery cycles | A stale recovery could not lift the later freeze. A cancelled attempt stayed distinct from a later successful one. |

The final Python results matched across three successive reruns. These checks assume honest bank-side code, an intact database, trusted customer interaction and correctly authenticated bank events. They do not test real authentication, compromise of the device or bank, social pressure, external settlement or human comprehension.

## Where the design failed

**Two bill references can describe one obligation.** The initial version authorised two £42 debits when each had its own review and reference. The revised simulation holds an additional debit to the same destination for the same amount and currency for that customer during the exercise. This also holds a genuine second £42 repair. A £42.01 variant under a new reference can post after separate approval. The policy needs independent review of the underlying obligation. It cannot infer intent.

**An old recovery could lift a new freeze.** The first design checked only whether the account was frozen. The revision checks the account version at the bank and advances it for every incident transition. Old sessions and pending approvals stay invalid after recovery. A debit that committed first remains recorded.

## Decision

Proceed only to supervised testing of the fictional read-only exercise. Do not connect the model to a bank, use real customer records, solicit credentials or initiate payments. The [evaluation plan](trial.md) defines what would justify further work and what would stop it.
