# Reproduce Phase 22

[Findings](../README.md) · [Rules](../history-rules.md) · [Process results](results.txt) · [Enumeration](sets.txt)

Tested on Linux with Python 3.12.16, SQLite and the Python package `cryptography` 50.0.0. Use a local checkout with this dependency installed. From the repository root, with assertions enabled, run

```sh
cd features/dishonest-voter/experiment
python3 -B sets.py
python3 -B verify.py
```

There is no network listener, account or live data. The driver launches local child processes as needed, kills its own workers, deletes synthetic state and cleans up temporary directories. The final transcript should match the linked results. CONTROL, STALL and LIMIT are expected observations. A failed assertion or unexpected exception fails the run.

## What runs

| Component | Responsibility |
| --- | --- |
| [history.py](history.py) | Reconstructs the verified chain from pinned keys, validates scoped caller intent, applies a small deterministic policy and checks signatures with Ed25519. |
| [member.py](member.py) | One child process per active seat. Honest workers commit the exact request and prefix plus decision digest under a unique SQLite lock before replying. The designated faulty worker may sign conflicting commands. |
| [lab.py](lab.py) | Provisions temporary keys, starts workers, transports JSON through local pipes, withholds and reorders evidence and can discard a worker file. |
| [verify.py](verify.py) | Drives signed decisions, restarts, stale evidence, candidate competition and negative controls. Checks the independent observer’s interpretation of a stop. |
| [sets.py](sets.py) | Enumerates signer intersections and first-divergence assignments without importing the protocol. |

## Interpret the controls

- **Two-of-three baseline.** Check genuine signatures on two different values with only the dishonest signer in common. Count the signatures under a weaker threshold for comparison. No Phase 20 or 21 program is invoked.
- **Hidden stop.** The driver retains the certificate while omitting it from other proposals. A and B have saved their votes. C and D cannot produce enough votes for use or replacement. The driver later supplies the original evidence. This tests safety while it is hidden and recovery upon disclosure. It does not guarantee future retrieval.
- **One faulty seat.** The faulty worker skips its durable vote restriction. The scheduler can drop, delay or edit messages. Other tests check caller substitution, duplicate keys and signatures, changed scopes, old memberships, different signature subsets and invalid history. The driver can inspect all keys but does not forge votes for honest workers.
- **One lost journal.** The driver removes a continuing worker’s entire SQLite file after a completed successor action and restarts it with the same key. It obtains signed minority votes at three positions. The original chain still verifies and can advance. This is a simulated loss of state after completed writes.
- **Two effective faults.** After ABD sign stop, A loses its journal while D is dishonest. ACD then sign use. Separately, the stall test splits the three honest votes while D stays silent. These schedules exercise different limits.
- **Privacy.** A byte scan checks five known case, protocol and status markers in one completed chain and worker files. The test contains no protected payload. It cannot measure leakage through aliases, access patterns, memory or side channels.

## Scope and message semantics

The initial trust fixture pins four voters ABCD, two alternatives E and F for D, and two scoped caller keys. Everyone uses the same policy and state. Two grants share an allowance, and another has its own. A use records consumption without issuing a reply. The caller signs the institution-bound intent with operation, grant, destination, version and unique attempt. A proposed replacement selects a pre-approved alternative. A real deployment would need independent admission checks, channel binding, expiry and policy distribution.

A certificate carries the request and a list of signed votes. Each verifier derives the signed body by replay. The parent is a digest of the semantic decision. The digest of the derived state in that decision is calculated before updating its head pointer. A terminal change enters a waiting state. Readiness verifies that exact state under a separate signature role. It occupies no new decision position. There is no independent mechanism to reset membership or the starting state.

The control program has no deciding vote. It can suppress progress. All workers share a host, runtime, validator and harness. SQLite stores whole prefixes for simplicity. The experiment makes no performance, independent implementation, crash-during-commit, secure storage or resource exhaustion claims. JSON is a local fixture format. The artificial key controls and fault switches must never be exposed as a service.

## Finite model

Fix the faulty seats by symmetry. At one position, each honest member withholds or supports one of stop, use, replace with E, replace with F. Each faulty member can support any subset, including all or none. This gives 5³ × 16 = 2,000 possibilities for three honest and one faulty. Count how many commands meet the threshold. No decision means too few votes in that assignment. Some can be completed later. The enumeration covers neither multi-position schedules nor probabilities.

The separate signer-pair check enumerates ordered pairs of minimal quorums. Old and new groups considered in isolation can lack an honest overlap. The terminal entry in the old group removes the need to trust such a cross-group overlap.

## Design references

- [Castro and Liskov, Practical Byzantine Fault Tolerance, §§3–4](https://www.usenix.org/legacy/events/osdi99/full_papers/castro/castro_html/castro.html). Compare [fault assumptions](https://www.usenix.org/legacy/events/osdi99/full_papers/castro/castro_html/node3.html) and [changes of view](https://www.usenix.org/legacy/events/osdi99/full_papers/castro/castro_html/node4.html). This experiment omits their full agreement and recovery protocol.
- [Malkhi, Lamport and Zhou, Stoppable Paxos](https://www.microsoft.com/en-us/research/publication/stoppable-paxos/). A terminal command motivates the boundary between configurations. The paper’s proof does not transfer to this design.
- [Kuznetsov and Tonkikh, Asynchronous Reconfiguration with Byzantine Failures](https://doi.org/10.4230/LIPIcs.DISC.2020.27). Addresses superseded configurations and slow clients under a different model. This experiment assumes one fixed faulty identity and does not implement their protections for later key compromise.
- [NIST SP 800-207, Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final). Background on policy decisions and enforcement at the resource. The protected delivery path is outside this experiment.
