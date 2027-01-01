# What if every source lies?

**Phase 14 · 1 January 2027 · Research draft**

[Report](Trust-Exchange-Phase-14.pdf) · [Interaction rules](specification.md) · [Try the offline comparison](experiment/README.md) · [Results](experiment/results.txt) · [Proposed study](study.md) · [Sources](sources.md)

**Yes, if the promised protection is narrow enough to enforce locally.** One dishonest party can control every listing, endorsement, camera, relay and seller key. Give that party at most one opportunity to supply an unverified number. The buyer's device can compare the number with a private limit. It cannot establish whether anyone will sell the item for that price.

[Phase thirteen](../source-independence/README.md) found that even truthful responses could leave common control unresolved. Here we assume common control from the start, including the ability to sign a completely invented offer. We ask what a buyer can still safely do.

## What the buyer sees

> **Blue mug · Unverified price £12.50**
>
> The stated item price is £2.50 below your £15 limit. The final cost is unknown. The seller, stock and delivery have not been checked.
>
> No order or payment was made.

The arithmetic holds even if every report is false. It concerns the stated item price. A buyer who needs a reliable total, a genuine stallholder or delivery assurance must stop. A seller should release only a price safe for any recipient to copy.

| Buyer chooses | What the application sends | Maximum intended effect |
| --- | --- | --- |
| Compare a price already available | Nothing | Local subtraction. No inbox. |
| Ask for one unverified price | A proposal for the fixed item with temporary reply details, then a signed opening receipt if explicitly allowed | One amount can be recorded for that enquiry before the 60-second deadline. |
| Require a verified seller or independent sources | Nothing | Withhold the interaction. Never switch automatically. |

## What a dishonest party can still do

The respondent can return a convincing lie, use up the reply with a one-penny price, withhold a response, copy the enquiry or influence the buyer's next decision. Repeating an enquiry may reveal more. A number can itself be a tracking tag. Neither the budget nor the result is part of the quote messages. A live provider could still see timing and network addresses.

The experiment gives the respondent no command for opening the inbox, extending time, replacing the stored amount, initiating contact, publishing a recommendation, reserving stock or paying. Even unanimous endorsements have no role in those decisions. The guarantee assumes a trustworthy local interface, ordered storage that has not been rolled back, a reliable clock and a buyer who can tolerate the information already disclosed. It does not prevent an independently chosen payment elsewhere, human manipulation or denial of service.

## What the programs did

| Test | Observed result |
| --- | --- |
| Finite model | Explored 222 reachable combinations of state and history and 3,108 transitions across six inbox outcomes. |
| Input limits | Rejected 27 unsuitable price packets, including a change to each of the eleven agreement fields. |
| Dishonest signer | Accepted a signed one-penny claim. All 100 later attempts to replace it left the price unchanged. |
| Interrupted decisions | Six child processes exited immediately before or after committing an opening, a price or a closure. Recovery reflected the committed decisions. |
| Concurrent decisions | Twenty competing-price trials and twenty Stop-versus-delivery trials each left a single consistent outcome. |
| Disclosure comparison | Eight paired-input cases produced identical proposal and opening messages with fixed test randomness. Two budgets gave opposite local comparisons. |
| Deliberate limit | A stale copy of an open database accepted a different amount. One-use enforcement fails when earlier state can be restored. |

Three full runs reproduced the recorded output. The experiments from phases ten through thirteen also matched their saved results. The remote exchange ran locally with injected time. The comparison utility runs offline. We did not test human decisions, live transport, infrastructure logs or hardware failures.

## Five specialist decisions

| Review | Decision |
| --- | --- |
| Identity | Call the number a claim. A genuine signature can accompany a fictitious offer. |
| Security and recovery | Commit the price and consume the permission together. Treat missing state as unknown. Test a stale copy explicitly. |
| Privacy | Prefer offline comparison. Disclose interest only after a separate choice and keep the budget local. |
| Human behaviour | Describe the arithmetic and unknown final cost together. Avoid approval marks, rankings or checkout prompts. |
| Adoption | Compare against manual entry. Add remote intake only if it helps people without increasing mistaken reliance. |

**Next question** — Can a buyer use a correct comparison of an unverified claim without treating it as advice to proceed? [Proposed human study](study.md)
