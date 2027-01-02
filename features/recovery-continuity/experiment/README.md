# Reproduce the recovery experiment

[Phase 19 findings](../README.md) · [Proposed controls](../recovery-rules.md) · [Controller](continuity.py) · [Checks](verify.py) · [Transcript](results.txt)

Use a local Linux checkout with Python 3.12, Node.js 24 with built-in SQLite and writable temporary storage including `/dev/shm`. Tested with Python 3.12.16 and Node.js 24.24.0. No network, packages, real accounts or service credentials are needed. The harness starts local subprocesses and deliberately terminates some of its own child processes. It creates synthetic temporary directories. Never expose these test interfaces to application callers.

From the repository root run

```sh
python3 -B features/recovery-continuity/experiment/verify.py
```

Assertions must remain enabled. A zero exit means the experiment reproduced both the protective behaviour and the failure labelled LIMIT. It cannot approve deployment.

## Where authority lives

| Location | Contents and treatment |
| --- | --- |
| `site/cases.db` | Fictional agency records. Only the selected projection is read. The private note serves as a sentinel. |
| `site/state` | Replaceable local security snapshot. Its contents must agree with the committed record on every use. |
| `archive/<digest>` | Staged and committed versions of restricted metadata. A filename gives no permission. Only the exact version selected by the control database can restore the site. |
| `control/head.db` | One trusted row stores the worker generation, suspended flag, committed sequence, digest and last accepted tick. The ordinary restore procedure cannot replace it. |
| `control/key` | Temporary random test key for binding the exact case projection. Real key management is outside the lab. |

These are separate directories on one machine. Independence is an assumed boundary simulated by selectively restoring files. An operator who can replace the control row as well as the application can violate that assumption. The last test intentionally does so.

## How one decision works

1. A common Python controller opens the pre-existing control database for writing and obtains an immediate SQLite write transaction. It checks the worker’s expected generation, suspension mode and trusted fixture clock. It checks the local and archived metadata against the exact digest and sequence.
2. For a read, the controller selects the requested projection in the bound agency. The fixture uses a standard HMAC over the agency, reference, owner, revision and status to compare the projection with the current catalogue. The archive contains the tag, without the plaintext status. The independent control record selects the current catalogue. An intact old tag would otherwise still describe an old record.
3. The unchanged [Python](../../../specification/lab/authority.py) or [Node.js](../../enforcement-portability/experiment/service.mjs) engine runs on a private disposable database. The [common fixture](../../enforcement-portability/experiment/store.sql) defines the schema. The [Node harness](../../enforcement-portability/experiment/bridge.mjs) is an internal test component. Both engine output and work files are inside the trusted boundary. The engine’s local commit is only a proposal.
4. The controller writes the next version to the archive and site using replacement files and synchronisation. It then updates the control row under the write lock. Only this final transaction commits the decision. A failure can leave unselected files. Reconciliation selects the recorded digest even if another file has a larger sequence.
5. The controller withholds late results. A fresh worker must observe the current authority. A pause advances the worker generation. Recovery while paused installs the selected snapshot and advances the generation again. Reconciliation of individual records happens on access. Missing case data blocks the affected read even after control recovery.

The shared controller deliberately serialises the entire exercise. A hot path that stages copies and spawns a process per Node operation is unsuitable for production. Worker generations, clock samples, control actions and administrative mutations are trusted test inputs. No code authenticates a real operator or isolates the local filesystem. The test includes no production grant issuance, real record ingestion, distributed transaction, signed release or region failover.

## Test interpretation

- **Paired controls** reproduce the original failure on the unwrapped Python service. The protected tests cover all four ordered engine pairs and both use and stop. A separate agency has the same case reference and must retain the correct access.
- **Histories** use four actions, use or stop on either of two grants. Three steps with repetition give 64 sequences. Four possible snapshot positions and two starting allowances give 512 histories. They check the full committed metadata against pre-restore evidence and verify terminal states, budget and audit against a simple expected-state model.
- **Process exits** occur after acquiring the lock, after writing the archive, after replacing the local snapshot, just before the authoritative commit and just after it. Each point is exercised for both operations and engines. A child process exits abruptly. Another engine recovers. These are process failures on one live host, not power cuts during physical writes.
- **Restrictions and outages** cover missing or inconsistent evidence, deletion of catalogue authority, changed ownership, policy, frozen accounts, stale recovery, inactive sessions, lost acknowledgements and invalid time. The administrative helper modifies fixtures inside the same ordered decision. It is not an administrative API.
- **Concurrency** uses synchronised starts with separate connections. The tests permit either valid ordering. A separate deterministic case holds a committed response until after recovery. The sentinel check covers specified files and values only. It cannot establish complete absence of leakage.
- **Shared failure** restores the control database to its earlier state as well as the site. The archive still contains later versions. Neither their presence nor their timestamps prove which one committed. Both a stopped permission and a used permission return. This is the experiment’s central limit.

## Sources and design context

- [SQLite transaction control](https://www.sqlite.org/lang_transaction.html) and [atomic commit](https://www.sqlite.org/atomiccommit.html) explain the local writer and recovery model.
- [etcd recovery guidance](https://etcd.io/docs/v3.6/op-guide/recovery/) describes lost history and revision handling on snapshot restoration. [etcd API guarantees](https://etcd.io/docs/v3.6/learning/api_guarantees/) distinguish ordered operations from delayed observations. No etcd cluster was used here.
- [NIST SP 800-184, Guide for Cybersecurity Event Recovery](https://csrc.nist.gov/pubs/sp/800/184/final) informs recovery planning and exercises. The proposed rules and measured results are project work.
