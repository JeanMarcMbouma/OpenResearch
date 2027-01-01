# Can an independently written service preserve the same security guarantees?

**Phase 18 · 1 January 2027 · Choose, Check and Stop · Synthetic evaluation only**

[Printable report](Trust-Exchange-Phase-18.pdf) · [Reproduce the comparison](experiment/README.md) · [Initial results](experiment/baseline.txt) · [Revised results](experiment/results.txt) · [Draft 0.1](../../specification/specification.md)

**Yes for the rules we tested. Full equivalence remains unproven.** A specialist working from the written rules and a storage fixture implemented the authority in Node.js without seeing or invoking the Python implementation. It made four more conservative decisions than the original Python service. We kept the Node.js service unchanged and corrected the Python lab. Both services still permit a repeat release after restoration of stale state.

## Why an independent implementation mattered

Consider the resident who checks a case status. Their app loses the reply. They try another service running a different language. If the first service already consumed permission, the second must refuse the same use. If a different session attempts to spend the last unit of a shared allowance, only one can succeed.

A client library cannot settle those questions. We tested the service where the release happens. The search for agreement started with explicit expected outcomes. No service received the other service’s decision as input. Refusing every request would fail the legitimate reads.

## What changed after the first run

| Synthetic condition | Original Python | Independent Node.js | Revised Python |
| --- | --- | --- | --- |
| Three units appear where at most two are authorised | Released | Withheld | Withheld |
| Grant identifier is empty | Released | Withheld | Withheld |
| Two grants match after removing a schema constraint | Released | Withheld | Withheld |
| Decision stalls for 1.1 seconds before commit | Released | Withheld | Withheld |
| Previously used state is replaced by an older snapshot | Released again | Released again | Released again |

The duplicate case deliberately removes the normal uniqueness constraint. It tests the service’s response to damaged assumptions. The normal schema prevents that particular duplication. The one-second decision deadline and two-unit ceiling are research settings. Draft 0.1 required a bound on decision age without choosing its value. Timing differences here expose a missing common parameter.

We preserved the [first comparison](https://github.com/JeanMarcMbouma/OpenResearch/tree/3a65f6e94b8f792b6cf53b7437cd9bb58a36fab8/features/enforcement-portability/experiment). The revised suite requires refusal and unchanged state for each of the four disagreements. It also requires a successful audit insertion and tests an interruption after commitment.

## What the second run established

| Evidence | Observation |
| --- | --- |
| Independent execution | The Node service ran with its local smoke test and SQL fixture alone. The full Node-specific comparison also ran without the Python authority present. |
| Exact input and output | Each service refused 25 invalid inputs and all 232 single-bit changes to one request. Legitimate reads returned exactly the expected bytes, including different statuses for the same reference in different agencies. |
| State and disclosure | Each passed 43 state or storage refusal cases. A test view made evaluating a private note fail. Both services still returned the authorised status. |
| Stop, use and allowance | Each passed 512 four-step sequences, covering 2,048 transitions apiece. The checks include unchanged records belonging to other residents. |
| Concurrent use | All 90 paired-start trials satisfied the allowed outcomes. Thirty used two Node workers, 30 used Python twice and 30 paired the languages. |
| Reply loss | Both returned the same unavailable result before and after commit. Only the committed use reduced the allowance and created an audit event. |

These are counts of defined experiments. They provide no incident rate or guarantee about untested schedules.

## What the five specialists contributed

| Perspective | Decision |
| --- | --- |
| Identity | Test the same reference in different agencies, a sibling session and a changed account generation. Refuse ambiguous authority. |
| Privacy | Check exact response bytes and unrelated stored rows. Make evaluation of a private field fail so a successful narrow read supplies additional evidence. |
| Security and recovery | Build an independent enforcement service with bounded decisions. Separate rollback before commitment from a lost committed reply. |
| Human behaviour | Treat an unavailable reply as uncertainty. A failed stop confirmation cannot establish whether the permission was already used. |
| Adoption | Run the new service alone. Make porting teams reproduce the same observable effects and disclose the database dependency. |

**Suggested resident message after a missing reply**  
“Status unavailable. We can’t confirm whether this permission was used. Pause and contact the agency through its usual support channel.”

A confirmed stop prevents future use. A status already committed might still arrive. The exercise did not test how residents understand this distinction.

## Decision for U07

Keep [U07](../../specification/unknowns.md) open. The two implementations share a fixture layout, SQLite transaction semantics and a test team. A separate authoring context demonstrates implementation independence within this study. It cannot establish independent organisational assurance. Neither service verifies a real resident, authenticates a network peer or proves that direct database access is impossible.

**Next research question.** After recovery, can an institution establish that its stored permissions are current before releasing any data, even when the restored database looks internally consistent? The acceptance test should cover spent permissions, confirmed stops and changed policy. If continuity is unknown, the affected operation must remain closed. A separate storage design would help reveal assumptions shared by both implementations.
