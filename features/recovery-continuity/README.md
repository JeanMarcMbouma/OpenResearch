# Can a restored service keep used and revoked permissions closed?

**Phase 19 · 1 January 2027 · Choose, Check and Stop · Offline research only**

[Printable report](Trust-Exchange-Phase-19.pdf) · [Proposed recovery rules](recovery-rules.md) · [Reproduce the experiment](experiment/README.md) · [Recorded results](experiment/results.txt) · [Phase 18](../enforcement-portability/README.md)

**Yes, if a current record of the decision survives outside the restored system and every worker must consult it.** A restored application cannot determine from its own valid backup whether a later use or stop occurred. If the institution cannot establish continuity, it must suspend the affected operation.

## One backup, two possible histories

At 09:00 the agency backs up an unused permission. At 09:05 a resident might use it or withdraw it. At 09:10 the agency restores the 09:00 backup. The restored bytes look exactly the same whether the resident acted or did nothing.

A service that sees only those bytes must treat both histories alike. Allowing use can repeat a disclosure or reverse a stop. Denying use protects against that risk at the cost of legitimate access. A valid backup or a newly assigned version number cannot tell the service which decision was made.

## What changed

Phase 18 kept all permission evidence in the same database. This experiment treats the restored site as a copy. A separate control database records the exact committed security state and which generation of workers may serve requests. A recovery archive retains the state needed to rebuild that copy. Neither the old worker nor the restored site can declare itself current.

The Python and Node.js services from Phase 18 run unchanged inside a common Python controller. Each computes a proposed result privately. The controller commits permission use, allowance, audit and the reference to the exact state together by publishing one new authoritative pointer. Only then can it return the result.

| Event | What a resident can receive | What the agency must preserve |
| --- | --- | --- |
| Crash before the authoritative commit | No status | Earlier committed state. Discard uncommitted work. |
| Crash after commit, before reply | Possibly no status | One use, one allowance deduction and one audit event. No replay. |
| Stop commits first | No later use of this permission | The exact stopped grant and unchanged allowance. |
| Site backup is stale | Unavailable until reconciled | The current authority and its matching recovery copy. |
| Old worker resumes after cutover | No new release | Its previous generation is rejected. A reply committed earlier may still arrive. |
| Authority unavailable or current copy unrecoverable | Unavailable for the affected operation | No new permissions or reset budgets. Keep the service suspended. |

## What the lab measured

| Test | Result |
| --- | --- |
| Original Python service without the recovery control | Restoring a previous database reactivated both a used and a stopped grant. |
| Eight guarded recovery paths | All four Python and Node.js pairings preserved both outcomes. A separate eligible resident could still read their status after repair. |
| 512 ordered recovery histories | All retained the expected grant states, allowance and audit after restoration. These histories used the Python engine. |
| 20 abrupt process exits | Five interruption points for use and stop in each language. Recovery used the other language. Only committed effects survived. |
| 40 mixed-language paired starts | Repeated use, the last allowance unit, stop and pause all respected the allowed orderings. |
| Missing or inconsistent data | Nine outage cases withheld the affected release. Additional checks covered restrictions, clock regression and changes to status under the same revision. |
| **Control record also rolled back** | **Both forbidden reuses became possible.** This deliberately violates the core assumption and limits the claim. |

The counts describe specific synthetic executions. They do not establish a production failure probability. The three storage locations are directories on one host. No actual independent region, distributed consensus system, real identity provider or live government database was involved.

## Five specialist decisions

| Perspective | Decision |
| --- | --- |
| Identity | Keep worker generation, account generation and case revision separate. A change of owner and a later return must not revive an old review. |
| Privacy | Exclude case status and private notes from recovery snapshots. Treat scoped identifiers and permission history as restricted. |
| Security and recovery | Stage changes privately, commit one authoritative record, reject former workers and demonstrate the failure when independent history is lost. |
| Human behaviour | Distinguish a confirmed stop from an unknown outcome. An outage cannot imply cancellation, successful delivery or restoration of a use. |
| Adoption | Pair a failing unguarded control with a successful authorised read after repair. A system that refuses everyone cannot pass. |

## What residents should hear

**Missing status reply**  
“Status unavailable. We can’t confirm whether this permission was used. Please pause and contact the agency through its usual support channel.”

**Missing stop confirmation**  
“We can’t confirm whether the stop took effect. A status may still arrive. Please contact the agency through its usual support channel.”

A service reopening does not resolve the outcome of a particular request. These messages need testing with residents, including people using assistive technology and shared devices.

## Decision

Keep [U03](../../specification/unknowns.md) open. The result supports a conditional recovery rule for one read-only profile. It depends on current independent evidence, exclusive control of every release, trusted time and storage that preserves acknowledged commits. The controller is a research fixture. It does not supply those guarantees in a deployed environment.

The next question is whether two sites that lose contact can ever both believe they have the right to release the same data. Test a real coordination system under partition, leader replacement and simultaneous recovery. Require that at most one side can commit, even when an old worker resumes with valid-looking local data.
