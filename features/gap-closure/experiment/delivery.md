# What happens at the record service?

[Resource experiment](delivery.py) · [Recorded output](delivery.txt) · [Draft 0.1](../../../specification/specification.md) · [Open questions](../../../specification/unknowns.md)

**A reply can be lost after a use has committed.** The safe result here is “Approved, delivery unknown”. The service refuses a second release. Restoring *both* local files to an older, mutually consistent state still lets the same grant return the status twice. That control blocks production use.

This standalone experiment tests a local ordering point at the record service. It does not use the checkpoint experiment as a live authorisation service. A checkpoint cannot authorise a read. The [joined experiment](joined.py) separately adds a live consumption check for a single grant. The two stores have no integrated transaction or shared deployment guarantee.

## Reproduce

Tested on Linux with Python 3.12.16, SQLite 3.55.0 and the Python package `cryptography` 50.0.0. From the repository root, with assertions enabled, run

```sh
cd features/gap-closure/experiment
python3 -B delivery.py
```

The program runs offline, forks a test child that deliberately exits before replying, races two threads using distinct connections and rewrites only temporary synthetic files. The LIMIT line is an expected failure of the security property under joint rollback. Ten repeated runs matched the transcript.

## Decisions and limits

| Question | Tested behaviour | Evidence still needed |
| --- | --- | --- |
| U01 · Can the application bypass the service? | The application-facing closure accepts one case reference. The resource parser independently checks exact bytes. SQL selects the status and internal grant alias. Unknown fields, operations and status values fail closed. | Inspect deployed identities and demonstrate denied table, backup, replica, cache, index, reporting and support access on every route. |
| U02 · Is the interaction trusted? | The simulated issuer signs tenant, principal, service, session, destination, assurance, generation and validity. The platform checks the response against the pinned service key, exact request, context and fresh nonce. Substitution tests include another tenant with the same case reference. | Real identity verification, independent key custody, credential revocation, authenticated confidential channels, recipient verification and safe device recovery. |
| U03 · Can a release repeat? | The resource locks before reading state and sampling the test clock. A committed use, budget decrement, audit event and matching update stamps are written in one local transaction. Audit failure rolls back the attempt. After the child exits, an opened connection rejects the old grant. Either file alone restored to its previous state causes refusal. | Independently durable continuity for all restrictions, live replication, trusted time, maximum commit age, service failover and power-loss tests. A common rollback defeats both files. |
| U04 · What is disclosed? | A successful frame contains one enumerated status. Refusals have one body. The success event contains an opaque grant alias, operation, policy revision, outcome and random event reference. | Assess status sensitivity, event linkability, timing, refusal monitoring, retention and deletion. No traffic analysis, rate limiting or production audit pipeline is tested. |
| U09 · Can an external effect be reconciled? | The test-only observer links a committed local use to its original one-use grant and returns no record. A missing result remains unknown. The payment-shaped request is refused. | Payments and external writes remain disabled. A local use record cannot establish receipt, settlement, cancellation or reversal. |
| U10 · Did risk fall? | One of two simultaneous attempts returned the status. An independent session was then refused because the two-unit allowance was exhausted. The deliberately unsafe restoration repeated a release. | Compare against ordinary deployments with identical tasks, independent reviewers, positive controls, legitimate refusals, incident detection and recovery measurements. |

## Assumptions

The issuer, channel, authority and testing controls share one Python runtime. The trusted fixture issues contexts and uses generated signing keys. A caller in that same runtime could reach privileged test functions. The closure is an interface demonstration only. The expiry check uses two synthetic clock samples with no permitted change between them. No bound is established on the final disk write. The two SQLite files share a host, transaction and administrator. Their stamps cover the tested uses. The injected stop, freeze and policy changes are setup conditions, not a complete administrative protocol.

The interface performs one exchange. There is no automatic retry, public receipt endpoint or replacement grant. Explicit replay in the test checks the authority's refusal. At-most-once release under intact state can sacrifice an undelivered response. An earlier committed response may also arrive after a later stop.
