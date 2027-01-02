# Reproduce the gap-closure experiments

[Findings](../README.md) · [Design rules](../rules.md) · [Alternatives and blockers](../decisions.md) · [Controlled study](../study.md)

Use Python 3.12.16, SQLite 3.55.0, the Python package `cryptography` 50.0.0 and Node.js 24.24.0 as tested on Linux. Assertions must be enabled. From the repository root run

```sh
cd features/gap-closure/experiment
python3 -B run.py
```

The runner launches four local tests and compares stdout with the saved transcripts. A mismatch, error, unsupported runtime or timeout fails the run. `python3 -B run.py --check-release` additionally exits with code 2 after successful tests because no deployment approval exists. This is a research-only guard, not an independently enforced production release system.

The scripts generate ephemeral keys and temporary databases, spawn local processes, deliberately interrupt a child and restore or prune synthetic files. No external service, user identity, bank account or real record is used. Do not expose fixture controls or transfer test keys into applications.

| Program and transcript | What it exercises |
| --- | --- |
| [delivery.py](delivery.py) · [output](delivery.txt) · [details](delivery.md) | Status projection, signed context and replies, expiry, stale sessions, races, audit failure, lost reply and deliberate dual rollback. |
| [joined.py](joined.py) · [output](joined.txt) | Joins the record service to a live external consumption check for one prebound grant. Restores both local files while the other group retains its state. |
| [routes.py](routes.py) · [output](routes.txt) | Compares opening eight test files with and without Node permission mode, then requests one narrow response using pipes. |
| [verify.py](verify.py) · [output](results.txt) | Compact certificates, replay, governance, installation, pruning, encrypted transfer and cross-runtime acceptance. |

## What the checkpoint covers

[compact.py](compact.py) contains the deterministic policy, certificate checks, SQLite projections and one-shot encrypted transfer. [fixture.py](fixture.py) provisions the pinned roles and supplies a single ordered trace. Four local projections verify each event and update separate databases. They reconstruct from their own saved state and subsequent signed events before attesting. A fresh export is itself an ordered event. A successful import therefore requires no historical suffix over the wire. Local restart still checks entries after the last retained certificate against a separate position and head in the same database.

This test assumes an ordered stream. It does not integrate Phase 23’s coordinator and view changes, tolerate arbitrary process scheduling or prove state agreement from scratch. All keys and the oracle trace share the test harness. The audit table and test trace are separate from the transfer. SQL deletion is logical pruning, with no disk sanitisation claim. A shared rollback can include the local integrity check. Existing voting services must never resume from an observer checkpoint alone.

Signed data uses compact ASCII JSON arrays, sorted pin names and bounded non-negative integers. The profile pins ABCD for voters, p and q for synthetic caller scopes, R and S for recovery and XYZ for custodians. Ed25519 signatures carry a distinct role. The independent [Node verifier](check.mjs) consumes decoded test tuples through stdin. Application traffic never uses this format. Node does not execute the grant policy or perform HPKE decryption. The encryption uses the library’s X25519, HKDF-SHA256 and AES-256-GCM suite. Reader material is exposed inside the authorised process. There is no persistent encrypted observer installation in this phase. [Phase 24](../../state-recovery/experiment/README.md) tested an earlier storage format.

## How to read the results

- **Future behaviour.** From six starting states, compare full replay with the transferred checkpoint. Each state explores six operations at every depth through three steps. There are 6 × (6 + 36 + 216) = 1,548 transition comparisons. Both sides use the same policy function. The agreement checks information retention rather than independent correctness of that function.
- **Certificate corpus.** Six valid controls, 52 expected refusals and a false but properly signed state are evaluated in both runtimes. The last case deliberately gives three signing keys false input. It demonstrates the need for signer integrity. A signature verifier cannot rediscover a discarded stop if trusted signers deny it.
- **Growth.** Begin with a stop and append 1,000 denied use commands with distinct sequences. Export at 10, 100 and 1,000 denials. Count serialised signed input envelopes, signed state certificates and HPKE packet bytes. The final trace includes the stop and three export requests. Counts exclude database overhead, audit storage, channel headers and ordering traffic. The trajectory holds callers, grants, scope and roster constant.
- **Joined path.** The lab binds only the first local grant to g1. The resource checks the application context, then a signed external use is ordered before local commit. A failed or partial receipt prevents a reply. The external state can remain consumed. This profile does not provide an atomic commit across both stores.
- **Route checks.** The child attempts read-only opens of a fixture database, guard file and six copies. No real caches, support systems or network policies are exercised. Linux Landlock was unavailable in the test environment. Node permission mode guards against accidental access by trusted integration code. It cannot establish isolation from hostile code. See the [Node permissions documentation](https://nodejs.org/api/permissions.html).
- **Limits.** No key escrow, live identity service, independent administrators, protected transport, customer study, clock service, backup deletion, deployment benchmark or payment executor was verified.
