# Reproduce the replacement experiment

[Phase 21 findings](../README.md) · [Candidate rules](../replacement-rules.md) · [Process transcript](results.txt) · [Set calculations](sets.txt)

Tested on Linux with Python 3.12.16, SQLite and the Python package `cryptography` 50.0.0. Use an isolated development checkout with the dependency installed, assertions enabled and loopback sockets available. From the repository root run

```sh
cd features/voter-replacement/experiment
python3 -B sets.py
python3 -B verify.py
```

The suite creates temporary signing keys and SQLite files, starts five Python processes on loopback and intentionally stops some of its own child processes. It uses no external endpoints or real records. Never expose these test controls. Successful completion includes reproducing the unsafe LIMIT case.

## Components

| Component | Purpose |
| --- | --- |
| [transition.py](transition.py) | Durable retirement, signed approvals, prefix verification, installation and activation. Extends the [Phase 20 replica](../../partition-safety/experiment/voter.py) and reuses its [decision model](../../partition-safety/experiment/decisions.py). |
| [member.py](member.py) | One process per identity. Receives test controls and signed peer ballots on loopback. |
| [lab.py](lab.py) | Creates the fixture, gives each process its own directory, filters links, restarts workers and relays signed evidence. No authority decision is accepted solely because this driver requested it. |
| [verify.py](verify.py) | Tests delayed messages, omitted or altered evidence, takeover, interrupted actions, conflicting decisions and rollback. |
| [sets.py](sets.py) | Independently enumerates which voter pairs overlap, which groups can still decide after retirement and which candidate approvals match. |

## What the trust boundary includes

A and B continue, C retires and D or E can take the vacancy. The initial roster and both candidate public keys are trusted fixture inputs. A candidate signs a cluster-specific statement with its own key. Every member checks its own pinned identity. Application callers do not choose the trust roots.

The harness provisions all test identities and controls all processes on one host. The test therefore demonstrates separate signing decisions at the protocol level, not independent organisations, safe bootstrap or resistance to a hostile harness. Test keys are stored unencrypted in temporary directories. The lab uses the standard Ed25519 implementation from the Python cryptography package. It has no production key custody, protected networking or external incident verification.

The test runner routes the transition evidence. It can delay or omit it and thereby block progress. Each survivor verifies signed reports locally and signs an exact manifest. Each installer independently checks both endorsements. Normal proposal traffic runs directly between voter processes. The driver supplies no signature that can substitute for a member’s approval.

## State and ordering

The old and successor journals are separate SQLite files per process. Each survivor writes a retirement marker in both, using the old voting transaction to order the change. Either marker blocks old voting. The two writes are sequential. A crash can leave the service suspended. The experiment interrupts completed steps and does not simulate a power failure inside a filesystem write.

The old journal reports accepted positions, prior acceptances and learned history. Phase 20 used the evidence table only for observation. Phase 21 makes that retained evidence a required input to replacement. Both survivors check for consistent positions, earlier values and learned prefixes. The candidate receives the approved ordered commands and replays them. An unconfirmed acceptance present on a survivor may become effective during recovery. An unchosen acceptance held only by absent C need not survive. A chosen effect must survive even without an acknowledgement.

The manifest commits to the old group identity, version, removed identity, exact new group keys, history length, history digest and replayed state. Activation requires readiness signatures from all three intended members. Later requests use the Phase 20 majority rule with configuration-specific signed requests and responses. Only positions beyond the installed prefix can get new votes. Replaying the same transfer after an additional use must not reset the state.

## How to read the evidence

- **Six replacements** cover a spent or stopped grant with the retired member absent, reachable or restarted from earlier storage. A distinct eligible grant verifies service after handover.
- **Ten interruption points** cover two seals, two approvals, three installations and three activations. The driver obtains each response, restarts that worker and repeats the step as if confirmation had been lost. This tests persistent idempotence after each step.
- **Hidden history** includes a crash after one acceptance and after a majority acceptance, with either a survivor or C proposing. Delayed old proposals and replies are distinct tests.
- **Competing candidates** race for each approval. Either one candidate obtains both approvals or neither does. Four controlled assignments separately force both split outcomes and both matching outcomes. The set calculation includes missing approvals too.
- **Privacy** checks selected markers in the transfer package and D’s successor SQLite file. The history contains restricted, linkable aliases, decisions and attempts. No conclusion follows about process memory, raw transport, filesystem remnants or prior disclosure.
- **Contradictory histories** reproduce two earlier decisions after the overlapping voter loses its voting state. The test compares an unsafe selection based on ballot number alone with refusal by the stricter rule. A dispute flag is an explicit input, not automatic compromise detection.
- **Retirement loss** restores each journal separately, then both on A. With both restored, AC and BD can release the same status. This deliberately violates the durable-retirement assumption. The set counts enumerate possible marker patterns, not risk probabilities.

## Design references

[Stoppable Paxos](https://www.microsoft.com/en-us/research/publication/stoppable-paxos/) motivates terminating one membership before another takes over. [etcd runtime reconfiguration](https://etcd.io/docs/v3.6/op-guide/runtime-configuration/) illustrates catching up a learner before promotion. [Practical Byzantine Fault Tolerance](https://www.usenix.org/conference/osdi-99/practical-byzantine-fault-tolerance) describes a stronger fault model. This local experiment implements none of those complete systems and inherits no correctness proof from them.
