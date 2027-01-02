# Can separate services maintain one security decision during a network split?

**Phase 20 · 1 January 2027 · Choose, Check and Stop · Synthetic research only**

[Three-page report](Trust-Exchange-Phase-20.pdf) · [Proposed decision rules](decision-rules.md) · [Experiment](experiment/README.md) · [Process results](experiment/results.txt) · [Model results](experiment/schedules.txt) · [Phase 19](../recovery-continuity/README.md)

**Yes for the loss of any one voting process under the tested conditions.** Three voters can maintain one authoritative sequence of decisions without requiring a particular voter to stay online. Two must agree. An isolated service must withhold protected data and cannot confirm a withdrawal. No majority means no new protected decision.

This is a trade-off. The institution preserves the security decision during a partition by limiting where residents can be served. The experiment does not establish that the entire institution has no single point of failure.

## A resident withdraws permission

An agency has three voting services, A, B and C. Each has its own durable record. A handled the last request. Its links to B and C fail. B and C can still communicate.

| What happens | Safe outcome |
| --- | --- |
| A receives a request to view the case | A cannot establish a new decision. It returns unavailable, even when its local grant looks active. |
| B receives a withdrawal and C agrees | B can confirm the stop once it is chosen and applied in order. |
| A reconnects and receives the old request | A must respect the stop. Its old local copy cannot authorise a release. |
| A had already committed a use before losing contact | The committed use survives. Its reply may arrive late. A later withdrawal cannot reverse that effect. |
| All three are isolated | None can make a new protected decision. The agency must provide a support route without using a weaker data path. |

A stop request received only by A during isolation is **unconfirmed**. B and C can still authorise a valid use. The interface must explain this risk.

## How the experiment worked

[Phase 19](../recovery-continuity/README.md) relied on one surviving control record. Here each of three Python processes proposes and votes through direct loopback TCP connections. Each writes to its own SQLite file. The test driver can cut links, delay messages and stop processes. It cannot vote or choose a winning command.

We used a small fixed-membership Paxos model. Each position in the history has its own vote. During takeover a proposer must carry forward the highest previously accepted proposal it learns from a majority. Every pair of voters shares at least one member with every other pair. That shared voter must remember its earlier decisions.

The replicas can temporarily hold different lengths of history. The safety condition is that they cannot choose different commands at the same position. A lagging service must recover earlier decisions before acting. The experiment gives every process proposal rights. It does not depend on a permanent leader or test a production leader election mechanism.

## What we measured

| Test | Result |
| --- | --- |
| Six two-against-one partitions | Every isolated service withheld data and refused to confirm a stop. Each surviving pair could decide. |
| Six complete splits with different reconnect orders | No isolated voter made a new decision. The first reconnected pair progressed and the next pair retained its decision. |
| Each process taken offline in turn | The other two could confirm a stop and serve an unrelated permitted read. |
| 24 abrupt exits | Four interruption points across all six assignments of proposer, partner and replacement preserved the allowed outcomes. |
| 36 competing takeovers | Exactly one protected effect survived each trial. No trial produced two positive replies. |
| 90,720 schedules in a separate bounded model | Zero conflicting choices with the adoption rule. Removing that rule produced 4,752 conflicting schedules. |

**One correction to our test matters.** We first required exactly one positive reply during a race. The test failed when both callers saw unavailable despite one durable use. We changed the check to verify the chosen history, accounting and replies separately. In the recorded run, two of the 36 races had no positive reply. Separate fault tests deliberately discarded the acknowledgement after the second durable vote. The use or stop remained effective.

## A single stale disk can still break safety

A and B record a stop. B then restarts with its old disk and its original voting identity. A is unreachable. B and C can now agree to use the grant because B has forgotten the stop. We reproduced this for a stopped grant and for a spent grant.

A missing voter is safer than a voter that silently loses history. Keeping each known suspect voter offline worked while the other two could communicate. The lab cannot automatically detect a plausible stale disk or prove when a replacement may safely vote.

## Decisions from the five specialists

| Review | Design consequence |
| --- | --- |
| Identity | Bind each decision to its institution and specific permission. A majority cannot prove identity, ownership or channel authenticity. |
| Privacy | Replicate scoped permission metadata. Keep case status and the resident’s request out of vote payloads. Treat access history as sensitive. |
| Security and recovery | Persist promises and votes before replying. Recover prior decisions in order. Never treat restored voting history as current merely because the file opens. |
| Human behaviour | Explain uncertain outcomes. A missing reply cannot establish whether a permission was consumed or stopped. |
| Adoption | Test each voter’s loss, successful access after repair, stale-state counterexamples and the cost of suspending service. |

**Suggested wording when a stop is uncertain**  
“Stop not confirmed. This permission may still be used. Please contact the agency through its usual support channel.”

## Decision for the specification

Keep [U03](../../specification/unknowns.md) open. This reduced experiment tests ordering with three processes on one host. It assumes honest voters, fixed membership, durable storage, correct software and private test bindings. It cannot demonstrate separate infrastructure, trusted time, resilience to dishonest voters, operational recovery or full draft 0.1 compliance.

**Next research question.** Can an institution safely replace a failed or restored voter, preserving prior decisions without allowing an old copy and its replacement to vote at the same time?
