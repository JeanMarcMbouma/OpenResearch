# When can both people stop with something useful?

**Phase 16 · 1 January 2027 · Research pilot**

[Four-page report](Trust-Exchange-Phase-16.pdf) · [Pattern Studio download](Pattern-Studio.zip) · [Quick start](studio/START-HERE.md) · [Delivery orders](analysis/README.md) · [Evidence and limits](evidence.md) · [Proposed field trial](trial.md)

**Two strangers can exchange independently useful pieces under private loss limits. Neither can force a fair finish.** If a useful first piece would be too costly to give away, decline the trade. If the last piece would make the whole collection too valuable to lose, keep it. A partial exchange can be the intended outcome.

[Phase 15](../bounded-barter/README.md) tested what happens when someone disappears. Here two separate installations can create designs, pass individual files and export what they received at any turn. The application requires no shared account, secret, registry, arbiter or reputation. The channel is chosen by the participants. The application cannot promise anonymity on that channel.

## Try the interruption first

Extract [Pattern-Studio.zip](Pattern-Studio.zip). Inside the extracted folder run `python3 demo.py`. It uses just Python and SQLite. Compare the six PNGs in the newly created folder. These are complete pattern strips made from the actual files that arrived. The demo closes both exchanges and removes the transfer files before rendering from the retained designs.

| What A allows | What happens after two each | A keeps | B keeps |
| --- | --- | --- | --- |
| No early last release | A's third release is blocked | 2 | 2 |
| Risk the last tile | B keeps it and walks away | 2 | 3 |
| Risk the last tile | B voluntarily replies | 3 | 3 |

B can also leave after the very first file, leaving A with zero. Even two patterns might be everything B wanted. Protection applies to the third distinct release from this collection. It cannot protect the value someone gets from any subset.

![The actual desktop dashboard after both people have kept two useful bands. The third release is blocked and PNG export remains available.](studio-preview.png)

For an exchange between two people, use the [desktop or terminal instructions](studio/START-HERE.md). Agree on one starter. Choose different collections. The default allows two releases and requires receiving first. Each person privately reviews the entire collection, permits zero to three releases in total and decides whether to allow a single advance. Both may refuse to start. No timer resolves that situation.

## Why ordering alone fails

Consider the instant before the final delivery. The person who still owes it has already received all of their items. They may leave. This argument applies to every positive number of separate irreversible deliveries in each direction, even if the order adapts. It assumes each sender can still withhold their own final item. A mechanism that genuinely couples both outcomes changes that assumption.

Every one of the [17,576 orders](analysis/results.txt) for one through eight pieces per person contains this opportunity. At three each, eight of 20 orders keep the lead within one piece. All eight retain the final risk. The studio deliberately uses a stricter alternating order. With both last pieces guarded, a three-for-three exchange cannot finish. If two each were the entire obligation, the fourth delivery would itself be vulnerable.

## What counts as a worthwhile return?

A one-pixel imitation passes the format check. A human may approve it even if it adds nothing. The private gross limit remains essential. Treat every released design as permanently copyable, including several designs that together reveal a much more valuable collection.

A second experiment replaces judgement with a measurable requirement. Run `python3 workshop.py` in the extracted folder. Two workspaces exchange six layouts for paper strips. Every return must assign each required length once, stay within the available width of 100 units per strip and beat the recipient's recorded plan.

| Method | Strips across six independent jobs |
| --- | ---: |
| Place longest lengths first into the first strip with space | 24 |
| Use the six proposed layouts | 18 |
| Try all three-strip assignments locally until a fit is found | 18 |

The local solution matches all six offers. Once the local baseline is updated, the checker rejects them all. **Do the work locally when it is this easy.** The [fixtures](studio/workshop.py) deliberately favour improvement over a simple method. No money, material or labour saving was measured. This is a test harness for validating useful results, separate from the desktop art pilot.

## Five specialist decisions

| Review | Design decision |
| --- | --- |
| Identity | Test every delivery order. Count releases against one local record even if the other side changes aliases. |
| Security and recovery | Commit the release before writing. Preserve the charge on failure and allow only an exact retry while active. |
| Privacy | Exchange only one pattern, a turn and a temporary label. Treat the label, artwork and delivery channel as potentially linkable. |
| Human behaviour | Separate keeping, sending and volunteering the last item. Make stopping with partial work explicit. |
| Adoption | Export a usable result after every turn and compare the result with working alone. |

Reviewer retesting exposed a fourth accepted design across separate encounters that made export fail. The studio now limits the whole collection to three incoming designs, preserves all three and refuses a fourth. [Automated tests](tests/results.txt) cover this case.

**Decision.** Ready for a supervised, low-stakes trial with freely shareable work. Decline uses involving money, scarce goods, exclusive rights, confidential data or mandatory reciprocal delivery. No human participant, physical transfer or two-device field trial was part of this phase.
