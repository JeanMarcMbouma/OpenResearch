# Reproduce the witness experiments

[Findings](../README.md) · [Proposed rules](../rules.md) · [Phase 26 baseline](../../distributed-lab/experiment/README.md)

Run from the repository root with the previous experiments present. Tested on Linux x64 with Python 3.12.16, SQLite 3.55.0, OpenSSL 3.5.10 and the Python package `cryptography==50.0.0`. No credentials, external services or real records are needed.

```sh
python3 -B features/witness-continuity/experiment/check.py
```

The [runner](check.py) compares the four new transcripts and the original Phase 26 run with their saved text. A mismatch, nonzero exit or timeout fails the check. CONTROL, LIMIT and STALL describe expected counterexamples or constraints. These are synthetic exercises. Run only in a disposable environment. The network tests bind ephemeral loopback ports, terminate child workers and replace files under new temporary directories.

## Four studies with different claims

| Program | What runs | What it cannot demonstrate |
| --- | --- | --- |
| [verify.py](verify.py) · [results](results.txt) | The original four voter subprocesses, four separately keyed witness subprocesses, two sets of pinned mutual TLS connections and a synthetic record service. | Separate operating systems, independent custody, production transport, reliable delivery or real partitions. |
| [rolling.py](rolling.py) · [results](rolling.txt) | One process with four SQLite witness stores. Signed candidates are generated directly. A fixed-size witness head and a rolling certified state replace historical replay in this experiment. | Full voter restart without vote locks, physical erasure, general state-size bounds or independent implementations. |
| [seven.py](seven.py) · [results](seven.txt) | Seven local SQLite stores, five signatures required. Compares two and three overlapping losses, plus recovery from a signed parent. | A seven-host implementation or safe migration between rosters. |
| [model.py](model.py) · [results](model.txt) | Enumerates ordered pairs of minimum signer sets and every fixed faulty set of the stated size. | Protocol execution, probabilities, recovery over time or liveness. |

## Network schedules

[ensemble.py](ensemble.py) creates a fresh witness roster J, K, L, M with credentials distinct from voters A, B, C, D. Its isolated TLS configuration reuses the earlier transport’s four labels with different pinned certificates. The harness controls every directory. The driver contacts both groups and also holds the caller and test governance roles. It is a common point of failure. The voter layer retains the Phase 26 limit of 32 entries.

The [witness](witness.py) accepts only an observation challenge or a proposed advance. Each advance includes one compact parent, previous witness votes, one prepared and committed entry and voter installation receipts. It uses the [prior policy](../../gap-closure/experiment/compact.py) and [voter verification](../../distributed-lab/experiment/voting.py). Each process checks the transition independently, but the code is shared. The caller must discard a driver whose transition failed to obtain both certificates. There is no general repair service or automatic retry.

1. Stop a different voter and witness at each of four successive positions. Confirm a first status, three shared-budget denials and an eligible use by a different caller. Each returning witness can advance from the next certified parent.
2. Use ABC and JKL, then ABD and JKM. Roll back A and B plus both resource files. Repeat with no witness rollback, J alone and both J and K. Verify that the replacement voters actually signed a different successful use. Only the last control produces a second status.
3. Restore every voter and the record files. Require the joint check, then run a deliberately unguarded comparator. Check longer voter histories missing a witnessed stop or freeze.
4. Interrupt after the witness quorum but before local commit. Restart the witnesses. Regenerate the exact vote evidence using retained voter data and installation receipts. A new attempt cannot reveal the status.
5. Reject duplicate identities, wrong signature domains, wrong scope, reused keys, old inspection responses and missing transition evidence. A fourth invalid signature does not invalidate three genuine votes.
6. Give JK and LM different valid voter candidates at the same position. Race both candidates again with all witnesses reachable. Neither can obtain three votes. This is a deliberate availability failure.

## Compact and seven-store schedules

The rolling test keeps three grant slots, two caller counters and a fixed roster. The first transition stops g1. The next 255 uses are denied. Four voter keys also sign an invented successful outcome. Every witness refuses that false result. The measured bytes are canonical JSON for the latest security state and four signatures, excluding SQLite overhead, TLS, certificates for transport, keys, audit data and any record payload. A 72-byte logical row is not a whole database. The counter is bounded by the inherited policy.

At position 256 the test writes three current-state copies, removes two, closes the witness stores and verifies the remaining copy after reopening them. It then confirms another denial and a valid g2 use. The state copies are unencrypted synthetic files within the temporary directory. No production storage claim follows. The test does not restore voter software from these files.

The seven-store comparison uses JKLMN and JKLUV. J and K losing their earlier votes permits four signatures for a false alternative. With the prior certified stop supplied, all seven can sign a valid next step without changing a previous signature. If J, K and L all lose their histories, both proposals become certified. The trial starts with a new roster each time. Limits apply to the set of identities affected throughout a decision’s lifetime, including sequential loss under unchanged keys.

## Interpretation

The empirical claim is conditional preservation of compact restrictions. The exercises do not prove general agreement, survival of simultaneous compromise of both groups, anonymity of command metadata or removal of all single points of failure. Service and witness logic must be isolated, authorised and independently reviewed before deployment. No release mode exists.
