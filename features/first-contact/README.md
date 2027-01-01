# First contact

**Phase 10 · 1 January 2027 · Research draft**

[Report](Trust-Exchange-Phase-10.pdf) · [Proposed rules](specification.md) · [Reproduce the experiment](experiment/README.md) · [Results](experiment/results.txt) · [Next study](study.md) · [Sources](sources.md)

How can two strangers establish that they are interacting with the intended parties for the first time without shared secrets, a trusted intermediary or a permanent identity?

**They can choose each other in the moment if each has a reliable way to associate the chosen person with the current exchange.** At a market, each person can watch the other operate their own device and directly check what it presents. The information can be public and temporary. The trust assumption is that each person can recognise which device the other controls and that each device presents its own live exchange faithfully.

**With only an untrusted remote conversation, they cannot establish an independently intended person.** Imagine a buyer who wants the author of a particular advert. In one case the author answers. In the other, someone else gives the same description and produces a fresh key. Either can answer a challenge with their own key. Without an independently obtained fact connecting the advert to a key, the buyer has no test that singles out the author. The seller faces the same problem in reverse. More messages along that path leave the missing connection unresolved.

## What does “intended” mean?

| What the person means | What could support it | Limit |
| --- | --- | --- |
| Anyone who can give me a price | A deliberately transferable one-use invitation | A different holder can use up the reply. |
| Whoever controls the temporary key in this exact offer | Proof of control of the key in the independently selected offer | No proof of who posted it or whether the offer is genuine. |
| The seller I am choosing here | Direct observation of that seller's device and its fresh exchange details | A mistaken choice or relayed display can defeat the assumption. |
| An employee entitled to act for my bank | Evidence from the bank obtained independently of the caller | Requires an additional institutional trust relationship. |

A public reference can be authentic without being secret. A second app, a second message or two matching screens supplied by the same stranger do not establish independence. A person who needs evidence of employment, authority, honesty or freedom from coercion must ask a separate question.

## What changed

Phase eight distinguished an open invitation from a permission for one selected seller. In phase nine the test harness supplied the seller key and buyer inbox. When it supplied the wrong seller, the inbox accepted £19.95. Checking a valid reply could not repair the introduction.

Phase ten makes **both selections explicit**. The buyer checks whose quote to admit. The seller checks where it will go. The buyer can open the inbox only after both local decisions, and the seller makes a separate choice to send the amount. This introduces no reciprocal inbox or permanent contact. The earlier one-way format remains unchanged.

| Evidence from three repeat runs | Observed in each run |
| --- | --- |
| Nine combinations of matching, different and absent observations | One quote recorded, eight withheld |
| 44 additional checks, including all eleven agreement fields on both sides | All matched the expected behaviour |
| Three deliberately mistaken selections with internally consistent evidence | All three recorded a quote with at least one unintended participant |

These are programmed scenarios. No humans, cameras or physical channels were tested. A matched observation is a local input to the experiment. Software cannot infer its provenance from the data itself.

## Decision record

| Review | Decision for this draft | What could change it |
| --- | --- | --- |
| Identity | Describe the exchange checked and leave identity unconfirmed. | An independently established role or person would support a separate claim. |
| Security and recovery | Bind both choices to the same terms. Preserve uncertainty after lost acknowledgements. | Durable, independently tested reconciliation could improve recovery. |
| Privacy | Use disposable keys and destinations. Keep the reason for choosing someone local. | A justified dispute process could require a separate, limited record. |
| Human behaviour | Give both parties a clear exit and test a camera-free route. | Observe whether people spot the wrong neighbour without coaching. |
| Adoption | Compare against a simple invitation and reuse established implementations where possible. | Prefer the simpler option for any use case where transfer is acceptable. |

**Open decision for phase 11** — Can two people reliably identify the intended device in a busy setting, including when neither can use a camera? [Study design and stopping rules](study.md).
