# What must survive a rollback?

**Phase 27 · 2 January 2027 · Choose, Check and Stop · Synthetic research**

[Four-page report](Trust-Exchange-Phase-27.pdf) · [Proposed rules](rules.md) · [Reproduce the experiments](experiment/README.md) · [Network results](experiment/results.txt) · [Open questions](../../specification/unknowns.md)

**A second group can preserve a spent permission or a stop even if every voter loses its history.** The record service must require evidence from that group before release. Enough witnesses must retain their signing state under genuinely separate control. A witness can store a small commitment to the current state, but it cannot reconstruct deleted records or explain every past decision.

The [Phase 26](../distributed-lab/README.md) experiment caught a rollback by consulting a separately retained receipt. That left two questions. Who keeps the latest evidence? How do we ensure it exists before the first disclosure? Here the record service requires three of four witnesses to record and sign the exact resulting state **before** it can return a status. A stop also needs both groups before anyone can call it confirmed.

## What changed in the failure that mattered

Voters A, B and C accepted the first use. Witnesses J, K and L confirmed it. We restored the record files and voters A and B. C went offline. D joined without the earlier decision. Voters A, B and D now approved a second, different request for the same status. The second witness group consisted of J, K and M.

| What the returning witnesses remembered | Outcome |
| --- | --- |
| J and K both remembered | No second release |
| J lost its history and K remembered | No second release |
| J and K both lost their histories under their old keys | **Second release** |
| All four voters lost history, all four witnesses retained it, separate run | No second release |
| The record service skipped the witness check after voter rollback | **Second release** |

This experiment isolates the final check. A refusal counted only after the restored voters produced an otherwise usable approval. The negative controls show that a compromised resource with direct access to the data, or common control of too many witnesses, defeats the design.

## What the evidence supports

| Question | Finding | Remaining condition |
| --- | --- | --- |
| Can a longer fork erase a restriction? | Witnesses rejected longer voter histories that omitted a stop or freeze. They required a valid certificate for the exact preceding state. | All protected routes must enforce the same rule. |
| Can the voters lie about the result? | In the compact experiment all four voter keys signed a fabricated use after a stop. Witnesses independently applied the policy and refused it. | Witnesses share policy code with voters. A common bug or a compromised issuer remains material. |
| Must every witness keep a transaction ledger? | Each retained a 72-byte logical record. The separate current state and four signatures occupied 840 bytes after 256 transitions in a fixed scope. | The network voters still kept their bounded histories. Current state, operational audit and recovery copies have separate storage costs. |
| Can the system survive two witness failures? | In a separate five-of-seven exercise, two restored overlapping witnesses could gather only four signatures for a conflicting use. Losing all three overlapping histories allowed it. | Seven stores ran in one process. Only the three-of-four design used separate witness processes and TLS. |
| Can it always make progress? | A certified stop let all seven witnesses advance to a legitimate successor. A two-against-two split with no certificate stayed blocked. | A timeout cannot resolve a split. No general progress guarantee is established. |

## Recommended direction

Retain the **three-of-four** configuration for integration tests. Where the requirement includes two independent witness failures, take **five-of-seven** into the next network trial. Assign independent operators, storage, restore rights and release controls. Provision a fresh scope. There is no safe live membership change in this fixture. Verify custody using the [field review](../distributed-lab/field-trial.md) for both groups.

The design requires no single witness to approve every operation. It still relies on a trusted record service, one relay in the network test, a pinned initial configuration and available recovery data. If all evidence can be restored to the same earlier point, the system cannot distinguish that world from one in which the first use never happened. Reopening automatically would allow another disclosure.

**Release remains blocked.** All tests used synthetic data on one Linux host under one account. No deployment, independent custody, production stop control, permanent erasure, reduction in incident rates or banking outcome was verified. The [C# client](../../sdk/dotnet/README.md) and [draft 0.1](../../specification/specification.md) remain unchanged. The application receives no witness keys, receipts or new authority.
