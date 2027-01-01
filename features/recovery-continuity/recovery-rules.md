# Proposed recovery rules for CASE-STATUS/1

**Phase 19 · Candidate extension to [draft 0.1](../../specification/specification.md) · No production binding**

These requirements describe properties an institution would have to demonstrate. The [lab](experiment/README.md) exercises only the listed local behaviours. The implementation technique is illustrative. A service may use another storage design if it demonstrates the same effects.

## R01. Establish a current authority · C02–04, C14

One institution-controlled authority must order all grants, uses, withdrawals, freezes, policy changes and recovery decisions within the protected scope. No stale worker, cached decision or restored replica may commit outside that order. The authority must survive the failure being recovered from. Identify any shared infrastructure, administrators, backup schedules and credentials that could roll back both sides.

Reopening requires evidence that every previously acknowledged decision is represented. A successful integrity check, a signed old snapshot, a higher local counter or a majority of copies restored from the same old backup cannot establish freshness alone. If freshness or exclusive authority is uncertain, suspend affected releases.

## R02. Define the commitment · C09–13, C17

Prepare a proposed state privately. Include the exact grant transition, remaining aggregate budget and required audit event. Persist a recoverable copy, then authorise that exact state with a single conditional commit under the current worker generation and preceding state. No protected byte or successful stop confirmation may leave the boundary before this commit. Prepared copies have no authority.

A lost acknowledgement is ambiguous to the caller. Resolve the outcome from independently authorised committed evidence where permitted. A client must never retry automatically or issue another grant to resolve uncertainty. A later cutover cannot recall a committed reply.

## R03. Fence workers and recover · C12–14

| Step | Decision and evidence |
| --- | --- |
| Suspend | Use a separately authorised control path. Advance the worker generation and persist suspension in the same order as use and stop. If the control response is lost, verify the current generation and mode through the trusted control path. |
| Restore | Isolate the affected site. Restore records and obtain the exact committed security state. Reject missing, corrupt, older or uncommitted copies. Never select a file solely by date or largest sequence number. |
| Reconcile | Account for terminal grants, current policy, sessions, ownership, revisions, freezes, budgets, required evidence and accepted time. Do not recover by resetting any of them. Recheck the current case projection before each disclosure. |
| Resume | Require incident-specific approval, current evidence and an exclusive transition out of suspension. Advance generation again. Stale approval cannot resume another incident. No privileged route may bypass the same decision. |
| Verify | Prove that a known use and a confirmed stop stay closed. Prove an unrelated eligible operation can succeed. Record the reviewer, evidence, current generation, outstanding limitations and time to recovery. |

A worker generation controls the right to serve requests. An account generation controls old sessions and grants. A resource revision identifies the reviewed data. None substitutes for another. Recovery cannot unfreeze a person or reissue a permission. When the incident also compromises accounts, apply C14 separately.

## R04. Verify data, time and dependencies · C09, C15–17

The authoritative evidence must bind the institution, resource, owner, revision and permitted content. Withhold on missing or inconsistent data, including an altered status under the same revision. Use trusted time at the ordered decision. Withhold if time is uncertain or the decision expires. A late commitment may already have consumed the permission.

The lab’s time floor rejects a sample below a previously accepted tick. It cannot detect a clock that stalls, or goes backwards without crossing that floor. The one-second deadline withholds slow decisions or replies. It cannot forcibly stop a blocked storage commit.

## R05. Limit recovery data · C01, C11, C16–17

Classify and protect the recovery store, identifiers, keys and audit events as restricted. Do not include documents, case outcomes, plaintext status or private notes in the continuity archive. Require separate key custody, access control, restore testing and a deletion schedule. Preserve sufficient terminal and budget evidence while an old authorisation could return. Retirement of backups, worker generations and old credentials must be demonstrable before deleting evidence that prevents their reuse.

The experiment keeps all synthetic versions until the temporary directory is removed. It has no retention policy, key rotation, durable deletion, approved audit regime or supported credential recovery.

## R06. Define the limit of recovery · C14, C19–20

If all independent history is lost, quarantine the affected service. A new deployment must exclude all old writers and permissions. Re-establish authority, obligations and limits through separately approved evidence before any new grant. If that cannot be done, remain closed and provide assisted support. Starting a new generation alone cannot establish whether a previous use occurred.

Do not apply this read-only result to money movement, external effects or other services. They need their own executor reconciliation. Demonstrate regional partitions, simultaneous promotion, clock uncertainty, write durability, loss of the controlling system and operator mistakes before deployment. The accepted recovery time and the evidence required for an authorised restart remain open decisions.
