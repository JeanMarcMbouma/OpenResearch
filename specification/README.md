# Choose, Check and Stop · Security layer

**Draft 0.1 · 1 January 2027 · Offline research only**

[Specification](specification.md) · [Printable draft and questions](Choose-Check-Stop-0.1.pdf) · [Evidence by requirement](evidence.md) · [Open questions](unknowns.md) · [Recorded results](lab/results.txt)

If a team copies a code sample, skips the SDK or ports only half the checks, what can its application still do?

The design puts one enforcement service in front of each protected resource. It accepts a small set of operations. The institution controls the service, grants and policy. Application credentials cannot read the underlying records. If that isolation is missing, **the profile stays disabled**. The lab models the decision inside this boundary. It cannot establish that the boundary exists in a deployed system.

## Follow-up evidence

[Phase 18](../features/enforcement-portability/README.md) compares an independent Node.js authority with the original and revised Python lab. It records four differences, clarifies test limits and preserves the original run. The 0.1 text and PDF describe the initial study. The Python lab now incorporates the Phase 18 checks. Run both suites to evaluate the revision.

[Phase 19](../features/recovery-continuity/README.md) tests a common recovery control around both Phase 18 services. Its [proposed recovery rules](../features/recovery-continuity/recovery-rules.md) extend the experiment. Draft 0.1 remains unchanged.

[Phase 20](../features/partition-safety/README.md) explores replacing a single control writer with three voting processes. See the [proposed decision rules](../features/partition-safety/decision-rules.md) for the safety conditions and the limits of the reduced profile.

[Phase 21](../features/voter-replacement/README.md) tests a single membership change. The [proposed replacement rules](../features/voter-replacement/replacement-rules.md) distinguish failure, stale restoration and suspected compromise.

[Phase 22](../features/dishonest-voter/README.md) tests four voters with one dishonest member. The [proposed history rules](../features/dishonest-voter/history-rules.md) cover competing decisions, withheld evidence and one membership change. A split can still block the service.

[Phase 23](../features/view-recovery/README.md) tests a separate two-stage protocol for recovering progress after disagreement. The [proposed coordinator change rules](../features/view-recovery/view-rules.md) preserve hidden decisions. They cannot unlock a stalled Phase 22 group.

[Phase 24](../features/state-recovery/README.md) tests a nonvoting observer after storage loss. The [proposed state recovery rules](../features/state-recovery/recovery-rules.md) distinguish a complete history through a verified position from authority to approve a new use.

[Phase 25](../features/gap-closure/README.md) adds compact state, independent verification and a live resource test under a separate profile. See the [ten-gap decision record](../features/gap-closure/decisions.md) and [operator study](../features/gap-closure/study.md).

[Phase 26](../features/distributed-lab/README.md) tests two-stage voting over authenticated connections and records when a restored group can repeat a release. The [five-host field trial](../features/distributed-lab/field-trial.md) remains open.

[Phase 27](../features/witness-continuity/README.md) tests whether separate witnesses can preserve restrictions through voter rollback. The [proposed rules](../features/witness-continuity/rules.md) distinguish compact evidence from the state needed to resume.

## One useful operation

A resident opens their agency’s established service and selects case C-0001. Two agencies in the exercise use that same reference. Neither the reference nor the fact that a caller knows it identifies the resident or selects the agency.

| Step | What happens |
| --- | --- |
| Choose | The institution verifies the person, their intent and relationship to this case. It authorises one status check on their existing channel. The lab starts with this permission already issued. |
| Check | The service matches the request against current state and selects only the status. It commits the use, shared allowance and minimal audit entry together before sending a result. |
| Stop | An authorised stop that commits first prevents use. An earlier committed use may still arrive. A lost reply leaves the outcome uncertain. |
| Refuse | A request for more fields, an unsupported version, an expired grant or an unavailable policy yields no status. There is no fallback to search, export or a cached record. |

The only status values are RECEIVED, IN_REVIEW and DECIDED. The final value reveals no decision details. Even these values can be sensitive. Public access requires separate approval of exactly what can be published.

## What a developer should copy

The application should receive a platform-bound operation. The only input it chooses is a case reference. These examples run against the lab adapters when a test harness provides the exchange. The platform must keep the exchange private and supply it independently of form data, URLs and request headers. There is no production transport in this draft.

C# · [SDK preview](../sdk/dotnet/README.md) · [Compiled example](../sdk/dotnet/samples/ResidentView.cs) · [Conformance evidence](../sdk/dotnet/evidence.md)

Inject the bound `ICaseStatusClient` for the current resident context. Call `await cases.CheckAsync(reference, cancellationToken)` once per explicit request. Treat `CaseStatus.Unavailable` as an unconfirmed result even after cancellation.

Python · [adapter](lab/client.py)

```python
from client import case_status

def resident_view(bound_exchange):
    def show_status(reference):
        status = case_status(reference, bound_exchange)
        if status is None:
            return "Status unavailable. Contact the agency through its usual service."
        return {"RECEIVED": "Received", "IN_REVIEW": "In review",
                "DECIDED": "Decision made"}[status]
    return show_status
```

Node.js · [adapter](lab/client.mjs)

```javascript
import { caseStatus } from './client.mjs'

export function residentView(boundExchange) {
  return async function showStatus(reference) {
    const status = await caseStatus(reference, boundExchange)
    if (status === null) {
      return 'Status unavailable. Contact the agency through its usual service.'
    }
    return { RECEIVED: 'Received', IN_REVIEW: 'In review', DECIDED: 'Decision made' }[status]
  }
}
```

The integration includes no database account, administrator flag, selectable fields, callback address or retry loop. A client could still lie about a result or copy one it receives. The service must independently limit the data it releases. Never expose the [fixture](lab/authority.py) as a server.

## Reproduce the checks

From the repository root, use Python 3 with SQLite and Node.js. No third-party packages, network access, accounts or private data are needed.

```sh
cd specification/lab
python3 -B verify.py
```

Run with assertions enabled. A failed assertion or missing runtime fails the check. The last line labelled LIMIT records two deliberately reproduced failures. A successful run means the experiment behaved as documented. **Production approval remains blocked.**

The [runner](lab/verify.py) uses [shared vectors](lab/vectors.json), calls the authority directly, changes trusted state, races two connections and interrupts the operation on either side of commit. It also checks that an adapter returning nothing useful cannot pass.

### Adding a language

Run a trusted local test program through the same runner. This example uses the existing [Node harness](lab/node-test.mjs) to demonstrate the interface.

```sh
python3 -B verify.py --adapter node node-test.mjs
```

The runner supplies one JSON array on standard input. Each item is a pair of a reference and simulated reply bytes in lowercase hexadecimal. A null reply simulates a timeout. Invoke the real adapter once per item, collecting every outgoing frame. Write one JSON array of pairs in order, each containing the array of sent frames in lowercase hexadecimal and the status string or null. No diagnostics on standard error. The harness has a 15-second deadline. JSON is only the test interface.

A team can omit a profile. A team implementing it must meet every applicable requirement. Run the service tests against each replacement authority, independently verify the actual deployed permissions, and record evidence for the precise build before any future release. A passing adapter cannot substitute for these steps.
