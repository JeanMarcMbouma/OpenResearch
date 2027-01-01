# When does another observation help?

**Phase 12 · 1 January 2027 · Research draft**

[Four-page report](Trust-Exchange-Phase-12.pdf) · [Decision rules](specification.md) · [Reproduce the experiment](experiment/README.md) · [Results](experiment/results.txt) · [Next study](study.md) · [Sources](sources.md)

Can multiple independent observations progressively increase confidence in a stranger while preserving anonymity and preventing artificial corroboration without a permanent reputation system?

**Yes for a particular action, under explicit assumptions about what could go wrong.** A buyer can learn more about one exchange without learning the seller's name or looking up a history. A second observation helps when it rules out a plausible explanation for the first. Copies add no such evidence. No rule using anonymous reports alone can guarantee that their sources have separate controllers.

## What changes as evidence arrives?

In [phase eleven](../remote-evidence/README.md), a buyer checked that the key in a saved offer signed a £12.50 quote for a blue mug. A separate test asked if a fresh marker appeared on a selected stall display. Here we examine the display question before opening the inbox. The buyer may skip the entire display requirement when choosing an ordinary quote.

Suppose the buyer has good reason to believe **at most one cause can make views wrong during the observation window**, and has accounted for all relevant common causes. This is a deliberately narrow model. It needs no statistical independence or error rates.

| What arrives | What could still explain agreement if the display was blank? | Decision |
| --- | --- | --- |
| First view shows the marker | A faulty camera or a wrong stall map | Unresolved |
| A hundred sites repeat that camera | The same camera | Unresolved |
| A second camera agrees but uses the same stall map | The wrong map | Unresolved |
| A third view independently locates the stall and shares neither camera | No single listed cause affects every matching view | Event supported under the assumption |
| Later we learn all views pass through one editor | The editor could alter them all | Withdraw support before acting |

Even a perfectly observed display can be changed by an assistant. The signed price and the display answer different questions. Neither establishes personal identity, honesty or future delivery. If one source can control every view and conceal that fact, a blank display and a genuine event can produce identical inputs. Any decision based solely on those inputs treats the two cases alike.

## What did we measure?

We enumerated 40,480 possible configurations and report sequences, including missing views. Both rules blocked a qualified contradiction. One accepted any two positive views. The other also asked whether a single known cause could explain every match.

| True display state | Cases | Two matches accepted | Shared causes checked and accepted |
| --- | ---: | ---: | ---: |
| Marker absent | 20,240 | 1,200 | 0 |
| Marker present | 20,240 | 5,488 | 1,704 |

**The stricter rule withheld 3,784 additional genuine cases.** It also accepted a blank display in both deliberate tests outside the assumptions, one with hidden common control and one with two failures. These are counts from a finite model. They do not estimate fraud, uptime or a person's trustworthiness.

The programs reproduced these counts, 24 checks of the decision rules and 7 signed quote scenarios in three runs. [Detailed interpretation and limits](experiment/README.md)

## Anonymity has a cost

The verifier can compare temporary observations locally and discard them after deciding. No account, public witness list, shared secret, central identity service or lasting score is required. But an outside observer might recognise an encounter from the stall, time and unusual item. In a toy population of eight candidates, three clues each matched four. Combining them left just one. The result illustrates how gathering evidence can reduce anonymity even without a name.

## Five specialist decisions

| Review | Recommendation |
| --- | --- |
| Identity | State exactly what appeared, where and when. Keep the operator unconfirmed. |
| Security and recovery | Reconsider shared dependencies before acting. Withhold on credible conflict and distinguish a request for closure from actual closure. |
| Privacy | Keep comparisons local, avoid publishing witness identities and discard the temporary evidence. |
| Human behaviour | Explain why a copy adds nothing. Keep Stop visible and avoid a score that looks like a personal rating. |
| Adoption | For an ordinary quote, use the saved offer. Add another view only when it addresses a real decision and a specific possible mistake. |

**Next research question** — How often can a verifier discover shared control before relying on two views, and how much information would that discovery expose? [Proposed controlled study](study.md)
