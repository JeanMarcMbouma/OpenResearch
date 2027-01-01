# Can anonymous sources prove they are independent?

**Phase 13 · 1 January 2027 · Research draft**

[Four-page report](Trust-Exchange-Phase-13.pdf) · [Decision rules](specification.md) · [Reproduce the experiment](experiment/README.md) · [Recorded results](experiment/results.txt) · [Proposed study](study.md) · [Sources](sources.md)

**Remote reports alone cannot establish that different people control the sources.** A verifier can sometimes establish a much smaller fact without names, a registry or a lasting record. With direct control of a test, the verifier can check whether one view keeps working when a particular lens is covered. Even that result can reveal information about the setup.

[Phase twelve](../corroboration/README.md) asked what follows if a buyer knows the causes that could affect each view. This phase removes that knowledge from the decision rule. The buyer sees two views of a market stall. Can the buyer work out which dependencies they share?

## What exactly needs to be independent?

| Question | What is observable? | What remains open? |
| --- | --- | --- |
| Are these two reports different? | One changes while the other stays visible. | One program can produce two different messages. |
| Do both views require the same lens? | With direct control, cover one lens, change the marker, then reverse the test. | Shared software, power, location errors and later changes |
| Can one party direct both reports? | A common operator can relay two genuine views throughout the test. | Separate control remains unconfirmed. |
| Are the errors statistically independent? | A test exposes particular responses in a chosen setting. | The distribution of errors in other settings and whether one predicts the other |

**The distinction holds even when both reports are true.** Imagine two people faithfully forwarding one view each. Now one person forwards both, following the same instructions for each view. For any new question that reaches both setups, the one person can produce the same pair of answers. A verifier receiving the same history has no basis for choosing between these explanations. Randomising the next question cannot resolve this if one controller can process both questions just as the two would. A physical constraint or independently held fact would change what the verifier knows.

## What the test added

The offline lab used two simulated lenses, the chosen display and a neighbouring display. It tried 12 possible layouts. Each was run with one worker handling both views and with two workers handling one each. The verifier received no operator identities, source registry or wiring map.

| Evidence available in this model | Distinct observable patterns across 12 layouts | What changed |
| --- | ---: | --- |
| Both displays show the same marker | 1 | Ordinary agreement tells us nothing about the wiring. |
| The two displays show different fresh markers | 4 | We can distinguish which display each view follows. |
| The verifier also covers lens A | 12 | Each ordered layout now behaves differently within this model. |
| Cover B, cover both and restore | 12 | These controls test consistency without adding another distinction. |

**One worker and two workers produced identical readings in all 12 pairs.** Two target-facing layouts passed the limited test in each worker arrangement, giving four findings in 24 runs under direct-control assumptions. The same readings justified zero such findings from remote reports alone. A scripted source with no lens reproduced the expected sequence when it knew the cues. Falsely treating the script as a controlled fixture made it pass.

The workers are processes in a simulation. These results demonstrate a counterexample, not an estimate of real-world deception. No physical cameras or participants were tested.

## The privacy cost

Sharing the complete sequence, even after replacing marker values with simple categories, singled out each of the 12 layouts in this small catalogue. Removing the lens and view labels left five recognisable patterns. Sharing only the limited result divided the layouts into groups of two and ten. Keeping everything local gave a recipient of no output no additional distinction through that channel.

These are **counts of equipment layouts, not people**. A person familiar with a distinctive setup might know more. Timing, logs and the decision to proceed can also reveal information. The verifier who ran the test already saw the sequence. Deleting it afterward cannot undo that knowledge.

## Five specialist decisions

| Review | Decision |
| --- | --- |
| Identity | State the specific failure tested. Leave separate control and independent error rates unresolved. |
| Security and recovery | Separate direct interventions from reports about interventions. Never let the diagnostic open a quote inbox. |
| Privacy | Prefer no external result. If disclosure is necessary, give only the narrow finding and its limits. |
| Human behaviour | Say what changed and who could check the cause. Avoid an independence badge. |
| Adoption | Use a controlled fixture only when surviving a particular failure matters. Keep the saved-offer check for ordinary quotes. |

**Next question** — Can the buyer make a useful decision that remains safe even if one person controls every remote view? A [physical and human comparison](study.md) is still needed to test whether people understand the narrower claim.
