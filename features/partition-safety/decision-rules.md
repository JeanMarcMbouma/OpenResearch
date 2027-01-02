# Proposed rules for distributed enforcement

**Phase 20 · Candidate extension to [draft 0.1](../../specification/specification.md) and [recovery rules](../recovery-continuity/recovery-rules.md)**

These requirements express the desired guarantees. The lab tests a subset with fixed membership and no hostile voters. There is no approved production binding.

## Q01. Define who can decide

For the three-voter profile, require two distinct, eligible voters from the current institutional membership. Bind votes to the same authority, membership, position, preceding history, proposal number and exact command. Identify each voter independently of its address. A retry, second endpoint or restored copy of one voter cannot count as an additional vote.

Every path to the protected effect must be governed by the same ordered authority. A cache, read replica, support tool or old leader cannot substitute a local decision. Verify the actor, service, session, destination, purpose and resource under the applicable profile. Voting cannot establish these facts.

## Q02. Preserve earlier choices

Persist the information needed to honour promises and prior acceptances before sending an acknowledgement. A proposer taking over a position must collect a majority and carry forward the command with the highest accepted proposal number reported by those voters. Never reuse a proposal number for a different value. Refuse gaps and contradictory history.

Count a choice only when two different voters durably accept the same command at the same position and proposal number. Apply the selected operations in order. A service may have to learn earlier commands before evaluating its own. Learning an old result must never send a fresh copy of the data.

## Q03. Order decisions and their effects

Order use, stop, freeze, recovery, policy changes and membership changes under a reviewed consistency model. Derive the permission state, aggregate allowance and required audit event from the same chosen effect. Validate current profile, identity, revision, deadlines and channel before returning protected data. A lost or delayed reply cannot undo a committed use.

The model covers a single synthetic read and limited control transitions. Real expiry, verified resource contents, revocation across additional stores and eventual external settlement need their own tests. No unsupported payment or external write can rely on this evidence.

## Q04. Suspend service without sufficient evidence

| Condition | Required behaviour |
| --- | --- |
| Two eligible voters can communicate | They may order a decision if all other checks succeed. |
| Only one voter is reachable | Withhold new protected outputs. Never confirm a stop locally. |
| No stable majority or prolonged contention | Preserve safety even if requests time out. Offer verified support. |
| A prior proposal may have committed | Preserve uncertainty. Do not resubmit automatically, grant replacement authority or infer unused budget. |
| An old worker returns | Require fresh evidence of the current ordered history. Do not replay earlier replies. |
| A voter may have forgotten decisions | Quarantine that identity. Do not shrink membership, start an empty voter in its place or allow an old copy to rejoin. |

If a stop cannot be confirmed during isolation, another site may still authorise a use. Distinguish that risk from a confirmed stop followed by a delayed reply to an earlier use.

## Q05. Protect voter identity and recovery

A restart with intact voting history differs from a restored disk. Re-admission after suspected loss must require independent evidence of continuity or a separately verified membership transition that excludes the old identity. If a trustworthy majority no longer exists, suspend affected operations. Two copies agreeing on a stale state are insufficient.

The experiment tests quarantine of a known failure only. It does not solve detection of silent rollback or replacement. A production evaluation must cover current and previous memberships, simultaneous restoration, duplicate identities, lost credentials and interruption during replacement.

## Q06. Verify independence beyond the voter count

Test loss of each physical failure domain and each supporting dependency. Include power, hosting, routing, name resolution, identity services, key management, clock, case records, audit delivery, software distribution, administrative control and the recovery procedure. A common dependency may still suspend all sites or corrupt all decisions.

Keep the replicated record minimal and restrict its retention, retrieval and deletion. The experiment checks selected markers only. It does not establish confidentiality of the transport, absence of timing leaks, unlinkability of permission history or safe deletion.

Before release, assess a maintained consensus implementation and rehearse real partitions, slow storage, leadership changes and restored voters in independent environments. Require measured recovery times, review of degraded access for residents and independent scrutiny of the complete release path.
