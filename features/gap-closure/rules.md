# Proposed rules for compact recovery and live consumption

**Phase 25 · Separate synthetic profile · [Draft 0.1](../../specification/specification.md) remains unchanged**

## G01. Keep roles and paths separate

Require independently pinned institutional trust, a closed versioned contract and an authenticated platform-supplied caller, service, session and destination. A reference selects a case only. Never accept the issuer, clock, endpoint, policy or approval as an application input. Give the application no access to the underlying records or recovery material. Keep votes, change approval, data access and recovery distinct.

## G02. Preserve every restriction that affects a future decision

The signed checkpoint contains the scoped root, position, semantic history head, policy, freeze state, reader identity and generation, export sequence and request binding, terminal grant states, shared remaining allowances and the latest sequence, command binding and outcome for each scoped caller. The root fixes the institutional scope, schema and key set. Unknown fields, actors, states, revisions or unsupported membership changes fail closed.

For this fixture g1 and g4 share one unit for p. Grant g2 has one unit for q. Used and stopped grants stay terminal. Consuming one grant cannot create capacity on another. A freeze or restrictive policy blocks further use. Only stop remains available for an open grant. The policy has no unfreeze, renewal or grant-creation path.

Use a separate increasing sequence for each pinned caller. Only the exact next number is eligible. Commit the latest binding and outcome even on an ordered policy denial. Reject older, altered or skipped commands. At most one command per caller can be outstanding. Reconcile the latest result before issuing the next command. No sequence reset or wrap is allowed. A caller that loses its position needs authenticated recovery. New sequences cannot turn an existing approval into an entitlement to receive another reply.

This changes the semantics of the earlier arbitrary attempt identifiers. Converting a live legacy log requires a separately approved transition that permanently retires old request generations and accounts for outstanding outcomes. The fixture starts fresh.

## G03. Certify an exact recovery point

Order a request containing the institution root, active reader, reader generation, reader sequence, fresh challenge, temporary recipient key and one-time supplier challenge. Check the reader signature and active generation under the same ordering rules used for decisions. Every signer must reconstruct its own state and verify that the request is the latest ordered event before signing. A supplier may transmit only the exact certified point bound to its outstanding challenge.

Require three distinct current voter signatures over the same state and reader request. Verify the pinned root, reader signature, shape, numeric bounds, grant and budget invariants, message roles and freshness against the locally outstanding request. Encrypt the package for that recipient. Consume the outstanding request on acceptance. Never let a verified historical state authorise a live use or restore signing rights.

An honest quorum can vouch for state that an observer can no longer reconstruct independently. A quorum attesting the wrong state defeats this model. Require separate audit evidence, independent operators and more than one reviewed implementation of the state transition before trusting it for sensitive data.

## G04. Protect changes, retention and recovery

Require two distinct custodians from the three pinned roles to authorise the exact governance action against the current root, position and parent head. The action still needs ordinary ordering. The fixture supports one-way policy restriction, freeze and a single reader rotation from R to S. Cancel unapproved old requests. A previously authorised response can arrive after rotation. Notify affected parties through a verified channel when required and investigate earlier exposure.

Require durable installation receipts from three distinct members over the exact certificate before pruning a local prefix. Retain subsequent entries, integrity checks, replay counters and required audit evidence. In a complete voting system, preserve the voting floor, unfinished preparations, unacknowledged outcomes and roster proofs separately. An ordinary recovery snapshot cannot recreate these. Block recovery when the evidence is incomplete or inconsistent.

## G05. Couple use to the record service

Hold the resource decision lock while checking the current binding, grant, policy, record revision, ownership, time, freeze and allowance. Stage limited audit and consumption updates before any reply. For the joined fixture, also require a fresh, separate consumption receipt signed by three members over the exact operation, local event, recipient context and decision. Never accept an old receipt as a substitute for current consumption. Recheck time before committing. Release only the approved status after local commitment.

Failure after group consumption may leave an externally consumed grant without a locally delivered result. Treat the result as unresolved until independently reconciled. Do not retry or refund automatically. This tradeoff protects against repeat disclosure in the tested rollback case. It does not establish an atomic external transaction, single delivery, bank settlement or the correctness of data copied before the incident.

## G06. Keep release separate from testing

Distinguish an accepted decision, a delivered reply and a resident’s understanding. Preserve the evidence needed for each claim. A passed test, a protected file, a verified certificate or a second implementation proves only the property measured. Require independent environment verification and explicit approval before enabling a profile. No mode in this study authorises release.
