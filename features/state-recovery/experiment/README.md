# Reproduce Phase 24

[Findings](../README.md) · [Proposed rules](../recovery-rules.md) · [Signed schedules](results.txt) · [Finite model](model.txt)

Use a full repository checkout, Linux, Python 3.12.16, SQLite and the Python package `cryptography` 50.0.0 as tested. Keep assertions enabled. From the repository root run

```sh
cd features/state-recovery/experiment
python3 -B model.py
python3 -B verify.py
```

The programs generate temporary signing and encryption keys, start local worker processes through pipes, interrupt test transactions and remove synthetic files. No live service or external record is used. The signed schedules replay longer histories repeatedly and take longer than the finite model. CONTROL, LIMIT and STALL are expected observations. Compare the output with the linked transcripts.

## Implementation

| File | Responsibility |
| --- | --- |
| [marker24.py](marker24.py) | Pins the recovery reader to a distinct starting root, verifies the signed request and advances the ordered history without affecting grants. |
| [recovery.py](recovery.py) | Polls only for the negative control. Verifies a supplier’s learned history, exports an encrypted prefix, validates incoming evidence, checks existing continuity and installs a sealed archive. |
| [verify.py](verify.py) | Runs the withholding, delayed reply, corruption, restart, lost voter and supplier-selection schedules. |
| [model.py](model.py) | Separately enumerates quorum intersections and relative event order without importing the worker implementation. |

Two opt-in hooks in the Phase 23 [validator](../../view-recovery/experiment/protocol.py) and [worker](../../view-recovery/experiment/replica.py) enable the new profile when the locally provisioned key map contains R. A network request cannot add that key. Existing Phase 23 fixtures retain their original root and message format. The tests reuse the [coordinator scheduler](../../view-recovery/experiment/testbed.py) and [reduced grant policy](../../dishonest-voter/experiment/history.py). A new recovery command shares the established preparation and commit checks.

To regression-test the original profile run the three programs in [Phase 23](../../view-recovery/experiment/README.md). The signed, timing and bounded-model transcripts matched after adding the hooks.

## How to interpret the schedules

- **Hidden stop.** The harness holds back the final certificate assembled by A. B and C have committed locally but have never received a full receipt. B, C and D sign their current learned positions. Their answers all point to genesis. The normal change of coordinator recovers the stop before the new request. This would not follow from counting matching heads alone.
- **Delayed reply.** Compare the position 1 snapshot to the live decision after a stop at position 2. Historical replay describes an open grant at the earlier position. The active group denies use at position 3. A new marker at position 4 includes that denial.
- **Untrusted transport.** Even a peer without voting credentials can encrypt arbitrary contents to the public recipient. Nine well-encrypted invalid histories are refused. Separate checks cover transport changes, recipient substitution, missing or foreign trust information, oversize packets, replay and duplicate challenges.
- **Interruption.** A test exception is raised inside a SQLite transaction after staging the new archive. Reopening checks the previous archive. Starting over requires a new request even with a saved file. A later run deletes the complete observer file while retaining independently provisioned keys. This simulates storage loss, not a power fault during a filesystem write.
- **Membership.** D’s journal is deleted. D does not sign again. ABC certify a replacement and ABE confirm installation before BCE certify a new request. Missing readiness, a skipped replacement and a retired signer fail validation. A different run leaves D offline and A withholding. The remaining pair cannot proceed.
- **Source order.** For each of four choices of missing voter, the remaining three decide a stop followed by 24 successive recovery requests. Before each request the observer file is removed. The test tries every permutation of the four supplier names, stopping on the first complete verified response. The missing voter is represented by a stale encrypted prefix. A separate pass first tries timeout, stale and absent responses with no complete supplier. The adapters are synchronous fixtures. A production transport needs its own deadlines and cancellation.
- **Privacy.** Check an allowlist for the progress fields and eight literal strings against the encrypted transport, observer database and progress response. The observer can read aliases inside the decoded history. A marker scan cannot establish confidentiality. Voter files, process memory, test pipes, key custody, metadata and the actual record service are outside this check.

## Scope of the finite model

There are four choices each of faulty seat, minimal commit group and minimal report group. For each of the 64 combinations count their shared honest seats. This supports the Phase 23 witness argument. It does not establish that anyone holds a complete transferable history.

The ordering model uses S for the effective stop, Q for request creation, M for the committed marker and I for installation. It enumerates all four orders with Q before M before I. Only QMSI has an open grant at M and a stopped grant by I. This assumes a single certified history. It does not estimate the likelihood of the race.

## Security boundary and references

The report uses the term “complete” for all certified positions through the marker under this reduced policy. It excludes incomplete votes, future positions and the outside world. In this lab R is authorised for the whole synthetic institution. Its identity and separate storage key survive loss of the observer database. The transfer uses the library’s one-shot HPKE suite with X25519, HKDF-SHA256 and AES-256-GCM, with distinct transfer and archive contexts. Only the verified decision signatures establish authority. The packet limit is 1,000,000 bytes. The test does not implement segmentation, automatic key revocation, remote admission, concurrent observer ownership or hardening of the local test controls.

- [Castro and Liskov, Practical Byzantine Fault Tolerance, §§4.3–4.5](https://www.usenix.org/legacy/events/osdi99/full_papers/castro/castro_html/node4.html) for checkpoint evidence and carrying earlier decisions through coordinator changes.
- [Berger, Reiser and Bessani, Making Reads in BFT State Machine Replication Fast, Linearizable, and Live](https://arxiv.org/abs/2107.11144) for why read progress needs independent evaluation. The learned-head test is a separate local counterexample.
- [Kuznetsov and Tonkikh, Asynchronous Reconfiguration with Byzantine Failures](https://doi.org/10.4230/LIPIcs.DISC.2020.27) for the problem of superseded configurations and delayed clients. The lab assumes one fixed faulty seat over the lifetime of the keys.
- [RFC 9180](https://www.rfc-editor.org/rfc/rfc9180.html) and the [cryptography HPKE API](https://cryptography.io/en/latest/hazmat/primitives/hpke/) for the encryption interface. Encryption to a public key does not authenticate the supplier.
