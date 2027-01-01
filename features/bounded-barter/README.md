# What if the other person takes the first item and leaves?

**Phase 15 · 1 January 2027 · Research draft**

[Four-page report](Trust-Exchange-Phase-15.pdf) · [Try the rehearsal](experiment/rehearsal.html) · [Decision rules](specification.md) · [Reproduce the experiment](experiment/README.md) · [Results](experiment/results.txt) · [Study](study.md) · [Sources](sources.md)

**Two strangers can exchange useful work when each can tolerate the loss at every point where the other might leave.** Each sets a private limit, checks what they actually received and can stop. The design needs no referee, identity register or prior relationship. It cannot guarantee repayment, equal value or completion.

[Phase fourteen](../limited-quote/README.md) admitted a price claim without releasing money or goods. Here the first sender really gives something up.

## Where the answer changes

Suppose a mug must be handed over separately from its payment. Whoever makes the first irreversible transfer can face the other person walking away. If the seller cannot risk the mug and the buyer cannot risk the money, neither order is acceptable. Waiting for both sides to receive first means the exchange never starts.

This argument concerns independently controlled irreversible handoffs with no mechanism that delivers both together. Merely asking both to press Send at the same time does not couple the outcomes. A receipt documents what happened. It cannot retrieve the mug.

## A useful smaller exchange

Two designers each have three original, non-sensitive 8 × 8 patterns for a blue mug. Either would like more options for a mockup. Every tile works on its own. The files contain only palette indices, with no executable content. The designers start with work they can afford to see copied and reused.

1. A privately permits up to three releases in total and one release ahead of what A has received. B permits three in total and chooses to receive first.
2. A approves one tile. B can copy it and leave. That is the risk A accepted.
3. B inspects the tile, keeps it if useful, then separately decides whether to release a tile. A checks the return before considering a second release.
4. Either can stop. A complete exchange leaves each with three additional patterns. If B leaves after A's first release, A has given up one tile for nothing. The application blocks a second advance, even to a fresh alias.

**Try it.** Save [rehearsal.html](experiment/rehearsal.html) locally and open it in a browser. Play both roles. Let B keep the first tile, then stop. Repeat with the other person starting. This is a resettable simulation with sample data. The [SQLite experiment](experiment/README.md) separately tests the persistent limits.

## Why one at a time is insufficient

A designer can approve two attractive returns and later discover both are useless. The counter now says “balanced” while the designer has given up two valuable pieces. For this reason every release counts towards a separate lifetime limit for that local budget. A return, a new chat and a restart never refund it.

The software counts pieces. People must decide what those pieces could cost them, including time, possible redistribution and the combined value of the whole set. If losing all permitted pieces for nothing would be unacceptable, lower the total before starting. With a total of one, the first release is also the last.

## What we measured

| Test | Result |
| --- | --- |
| Two concurrent encounters | 1,456 reachable local states and 14,560 transitions across 32 configurations stayed within the count limits. |
| Either party goes first | All 14 stopping points across both orders retained the expected copies. Both complete runs delivered three distinct tiles to each local store. |
| Different private totals | All 32 combinations of limits from zero to three and starting order stayed within the chosen limits. |
| Re-entry and contention | 100 fresh aliases and restarts yielded no second outstanding advance. Only one first release succeeded in each of 20 concurrent races. |
| Process interruptions | An exit after charging but before handoff consumed capacity even though nothing arrived. No uncertain release was automatically refunded. |
| Limits exposed | Mistaken approvals hid real loss. Independent fresh budgets and an old database snapshot each allowed an extra first release. |

All results reproduced in three runs. The two stores used real pattern data on one computer. No human valuation, remote delivery, money or physical-goods exchange was tested. The five earlier experiments from phases ten through fourteen also reproduced.

## Five specialist decisions

| Review | Decision |
| --- | --- |
| Identity | Decide what can be lost at the first irreversible step. Neither a name nor a promise delivers the return. |
| Security and recovery | Charge locally before disclosure and preserve the debit after an uncertain send. |
| Privacy | Assume every released piece can be copied and combined with earlier ones. Keep limits local across aliases. |
| Human behaviour | Show total releases beside the next decision, including the possibility of receiving nothing. |
| Adoption | Compare the swap with choosing an existing pattern locally or sharing just one unconditionally. |

**Next question** — Can people set a tolerable total before they know whether a return is useful, especially when the pieces become more valuable together? [Proposed study](study.md)
