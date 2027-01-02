# Reproduce the three-voter experiment

[Findings](../README.md) · [Proposed rules](../decision-rules.md) · [Process transcript](results.txt) · [Schedule counts](schedules.txt)

Use Python 3.12 on Linux with SQLite, local loopback sockets and assertions enabled. The recorded run used Python 3.12.16. All programs use the standard library. From the project root run

```sh
cd features/partition-safety/experiment
python3 -B schedules.py
LAB_COUNTS=1 python3 -B verify.py
```

The process suite opens ephemeral loopback listeners, creates temporary voter databases and stops its own child processes. It contacts no external service. Run in an isolated local development environment with synthetic data only. The lab contains fault controls and test-only credential handling. Never expose it to application callers.

A zero exit indicates that the specified observations, including the negative controls, were reproduced. The OBSERVED line counts races with no positive reply and varies with scheduling. Omit the environment variable to print only deterministic check labels. LIMIT marks an unresolved failure.

## Components

| File | Responsibility |
| --- | --- |
| [voter.py](voter.py) | One process can propose, durably accept and learn commands. Each has its own TCP listener, SQLite file, ballot counter and local proposer lock. |
| [decisions.py](decisions.py) | Small deterministic permission model. Two grants compete for one unit. A different agency can use the same reference with a separate permission. |
| [cluster.py](cluster.py) | Creates three independent process instances. Controls link availability, starts and stops processes, and reads evidence after decisions. It never relays a vote or assigns a winner. |
| [verify.py](verify.py) | Drives interruption, restart, concurrent takeover, stale-state and disclosure checks. |
| [schedules.py](schedules.py) | Separate finite model with no imports from the process implementation. Counts possible choices for two proposals at one position. |

## Scope of the implementation

The processes run the same Python code on the same host. Each stores promises, accepted values and learned positions in a separate database. They communicate directly over loopback. The harness pre-binds ports and closes its copies after startup. It sets link filters inside the processes and can discard an acceptance acknowledgement after a durable vote. These are controlled communication failures, not router outages or a regional deployment.

There is no fixed leader, shared control database or election coordinator. A takeover means another service tries to complete the next position. Each proposal uses two Paxos phases. First collect promises, then propose the highest prior accepted value if one was reported. Otherwise propose the new command. The ballot combines an increasing persisted round and the proposer index. The machines count distinct voters and compare the complete accepted value. A failed prepare may be superseded before submitting the operation. An uncertain accept round cannot trigger a second client submission.

Each chosen value includes a digest of the preceding history. A proposer catching up may have to finish a previous command before proceeding to the next position. Local learned histories can lag a majority choice, especially after a lost response. State is reconstructed by deterministic replay. The service emits a result only for its own attempt after choice and evaluation. Catch-up is bounded to 64 rounds. Repeated contention or a long backlog can prevent progress.

The process experiment is a reduced model of the Phase 18 and 19 decision rules. It does not run the complete Python and Node.js engines or the Phase 19 controller. A local fixture supplies trusted bindings, constant case projections and scoped handles. Voters assume honest proposers. The test transport uses temporary loopback credentials. It has no production peer authentication, confidential transport, trusted time, resource integrity service, independent vote admission or automatic voter replacement. The replicated event list is a test of accounting, not a complete audit system.

## Evidence and acceptance criteria

- Each voter records accepted values for a read-only test observer. After activity stops, the harness groups these records by position, ballot and value. Two distinct durable acceptances establish a choice. It checks for conflicting choices and gaps, verifies the preceding history and compares the learned prefixes after catch-up. The voters never consult the observer.
- For simultaneous takeover the checks bind each successful return to a prior majority choice and require one surviving effect, the right grant, budget and event, no second release and a successful unrelated read. The first test incorrectly expected a positive reply in every race. A lost acknowledgement test establishes why an unknown outcome must be allowed.
- For each of six assignments of the original proposer, partner and replacement, the original voter exits after prepare, after one vote, after majority acceptance or after learning. The sole partner restarts before the replacement takes over. A separate schedule lets the lone accepting voter rejoin the next majority. A single accepted value can still be adopted later.
- A delayed former proposer resumes after a stop has won elsewhere. A separate case delays only a reply to an already chosen use. The first must withhold the status. The second can deliver the earlier reply once.
- The privacy check scans the three SQLite files and decoded vote payloads for selected status values, request markers and test credentials. The capture excludes the test transport envelope. Permission handles and operation history remain linkable. There is no claim about packet confidentiality, backups, timing or external logs.
- The negative controls evaluate stale local permission and replace one known member’s durable history with an earlier copy under the same identity. This deliberately breaks the durable storage assumption. The known-loss test leaves a suspect voter offline. No automatic rollback detector is claimed.

## Bounded model

The model has one position, two distinct ballots, one use and one stop. Each proposer has six ordered pairs for prepare and six for accept. It sends two prepare messages and conditionally two accepts. There are 70 interleavings of the two four-step paths that preserve each proposer’s own order. Unsent steps are counted as idle. The total is 36 × 36 × 70 = 90,720 labelled schedules. They are neither equally likely real incidents nor an exhaustive test of the process code.

The higher ballot is always assigned to stop in this enumeration. The counts do not establish a priority rule. The comparison removes adoption of previously accepted values while retaining majority votes. Two conflicting choices become possible. A simple majority counter alone is insufficient.

## Primary references

- Leslie Lamport, [Paxos Made Simple](https://lamport.azurewebsites.net/pubs/paxos-simple.pdf), especially proposal selection, progress and stable storage. The model uses the single-position rule repeatedly.
- [etcd failure modes](https://etcd.io/docs/v3.6/op-guide/failures/) illustrates majority and minority behaviour during partitions in a maintained system. [Disaster recovery](https://etcd.io/docs/v3.6/op-guide/recovery/) illustrates the importance of lost history when restoring snapshots. This experiment did not run etcd.
- [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html) describes the local transaction model. The experiment tests process exit and simulated link failure, not physical power loss.
