# Reproduce Phase 23

[Findings](../README.md) · [Proposed rules](../view-rules.md) · [Signed tests](results.txt) · [Timing results](timing.txt) · [Finite search](model.txt)

Run from a repository checkout with assertions enabled. Tested on Linux with Python 3.12.16, SQLite and the Python package `cryptography` 50.0.0. The synthetic workers use local pipes, temporary keys and temporary databases. The scheduler starts and kills only its own test workers. No network connection or real record is needed.

```sh
cd features/view-recovery/experiment
python3 -B verify.py
python3 -B timing.py
python3 -B model.py
```

Compare the three outputs with the linked transcripts. CONTROL and STALL record expected limits. An unexpected exception or failed assertion fails the check.

## Components and trust boundary

| File | Role |
| --- | --- |
| [protocol.py](protocol.py) | Validates signed reports, highest preparation, coordinator selection, final chains and resident outcomes. |
| [replica.py](replica.py) | Runs an honest worker using its own SQLite journal. Persists a signing floor, frozen report, local vote digests, latest preparation supporting a commit and any learned history. |
| [testbed.py](testbed.py) | Creates scoped caller requests and schedules workers. The designated faulty identity can sign directly. |
| [verify.py](verify.py) | Exercises deception, delayed evidence, changes of coordinator, stale attempts, policy outcomes, replacement and restart. |
| [timing.py](timing.py) | Simulates local timer events, network delays, loss, early catch-up and distribution of final evidence. |
| [model.py](model.py) | Searches an abstract one-position state space independently of the signing code. |

The lab imports the [Phase 22 decision policy and signature helpers](../../dishonest-voter/experiment/history.py) and [temporary worker fixture](../../dishonest-voter/experiment/lab.py). A new root scopes caller intents. New roles distinguish coordinator proposals, reports, preparations, commits and installation from Phase 22 messages. The test rejects a legacy intent and checks that the old verifier cannot accept new evidence. There is no upgrade path in this fixture.

The controller provisions all keys and can inspect all state. The protocol confers no deciding vote on it. Each active honest worker runs separately on one host. The harness models the fourth seat as silent or signs selected contradictory messages on its behalf. Local control events, unrestricted proof lookup and temporary key handling are lab conveniences. Never expose them to applications. All participants share code and initial trust assumptions.

## Signed fault schedules

An equivocating coordinator sends different proposals to B and C versus D. Two preparation votes cannot authorise a stop. After changing views the three agree and complete an unrelated use without A. A separate schedule hides a completed ABC stop, then supplies reports from A, B and D. Only B reports the preparation. The next selected request must still be that stop, even if the old receipt arrives after view 3.

Other schedules include two different preparations at different views, three preparations that never reached a committer, early advancement with two reports, invalid report sets, mismatched roles, duplicate signers, a two-to-two split and an interrupted change to ABCE. The marker test checks five literal case, frame and status strings in one set of worker files and reports. It cannot establish absence of private information. The history contains linkable aliases and the experiment never processes a real status.

## Simulated time and the failed control

The queue advances virtual time separately for each worker. The timeout for view v is 4 × 2^v ticks plus an offset of zero or three ticks times that worker’s index among the three honest seats. Messages between members are dropped before healing. Afterwards every scheduled message takes one to three ticks. Four choices of silent voter, four healing ticks (0, 10, 27, 55) and two offset settings produce 32 schedules. Every run has one fixed pending stop. The test stops after all three learn the result or at tick 300. Every successful worker is killed and restarted to verify its own retained evidence.

In the control, D is silent and the network works from tick zero. With unequal timeouts and final relaying disabled, A advances before receiving enough individual commits. B and C finish and cease voting. In the revised run a complete certificate can arrive even after A changes views. The output counts learners receiving a relay, not incidents prevented. The separate isolation control drops cross-member messages throughout the observation window.

This finite simulator drives local events centrally for reproducibility. It does not implement a production synchroniser, persistent message retransmission, fairness, resource bounds or autonomous network discovery. Relay loss after finalisation, unreachable history holders, a dishonest entrant and indefinite partitions remain material risks.

## Independent bounded search

For each of five successive views, explore no preparation or a single valid preparation for stop or use. Each new report quorum includes at least two of the three honest members. The faulty reporter may omit evidence or show any genuine earlier preparation. Enumerating each honest pair plus that optional proof also covers a third honest report for the purpose of finding the highest view. Represent each preparation as reaching any subset of honest committers. Two honest committers and the faulty seat suffice for a possible hidden decision. Record this possibility even if nobody learned the final certificate.

The search merges identical states within a depth. Counts describe generated transitions and distinct end states. The control ignores the highest-proof requirement. The model assumes unique preparations per view, durable reports and a fixed roster. It omits signature parsing, implementation races, storage faults, multiple positions, time and disclosure. It is neither a general proof nor an outage estimate.

## Design references

- [Castro and Liskov, Practical Byzantine Fault Tolerance, §§4.4–4.5](https://www.usenix.org/legacy/events/osdi99/full_papers/castro/castro_html/node4.html). Basis for carrying prepared evidence through changes of coordinator and distinguishing a timeout from a decision.
- [Bravo, Chockler and Gotsman, Making Byzantine Consensus Live](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.DISC.2020.23). Basis for treating overlap in a sufficiently long honest view as a separate progress condition.

This is a reduced research construction. It implements neither published protocol in full and inherits no published correctness or timing guarantee.
