# Reproduce Phase 18

[Findings](../README.md) · [Service](service.mjs) · [Shared fixture](store.sql) · [Test runner](compare.py) · [Recorded run](results.txt)

Offline, synthetic records only. Linux, Node.js 24.24.0 with SQLite 3.54.1 and Python 3.12.16 with SQLite 3.55.0 were used. No third-party packages are required. The comparison uses POSIX pipe polling. Keep assertions enabled. Run only trusted local copies. The test bridge accepts fixture paths, synthetic identity context and fault instructions. Never expose it as an API.

## Run from the repository root

```sh
cd features/enforcement-portability/experiment
node standalone.mjs
python3 -B compare.py --node-only
python3 -B compare.py
python3 -B ../../../specification/lab/verify.py
```

1. [Standalone](standalone.mjs) requires only Node.js, the service module and the storage fixture. Copy those three files into an empty directory to repeat the isolation check.
2. Node-only mode adds a Python standard-library test driver, [bridge](bridge.mjs) and [shared vectors](../../../specification/lab/vectors.json). The driver never imports the reference service in this mode. We also ran it in a temporary tree with the reference absent.
3. The default comparison adds the [Python service](../../../specification/lab/authority.py) and mixed-runtime trials. Compare the transcript with [results.txt](results.txt). A zero exit means the observations reproduced, including the known unsafe restore. A LIMIT line blocks deployment.
4. The original draft lab separately checks its client adapters and fixture. It includes a substituted transport test. This study adds no authenticated transport.

## Preserve the first result

The [initial commit](https://github.com/JeanMarcMbouma/OpenResearch/commit/3a65f6e94b8f792b6cf53b7437cd9bb58a36fab8) records the initial runner, original Python authority and [baseline transcript](baseline.txt). To rerun without modifying the current worktree, use a checkout containing that commit. From the repository root run

```sh
git worktree add --detach ../openresearch-phase18-start 3a65f6e94b8f792b6cf53b7437cd9bb58a36fab8
python3 -B ../openresearch-phase18-start/features/enforcement-portability/experiment/compare.py
```

The initial runner records four observed discrepancies. The revised runner enforces the stricter result as a regression check. The Node.js authority retains the same Git blob `91d97aaa2b8242ea21e646f76420bca9539abb7c` in both runs. We added further tests and fault plumbing after the baseline. The initial transcript therefore has fewer cases.

## Scope of independence

The second author received the [written draft](../../../specification/specification.md), a synchronous function interface, the SQL schema and seed data, policy revision 7 and explicit stop semantics. The author had a separate context and no reference source, baseline decisions or comparator. The fixture mirrors the Python lab’s storage conventions and contains no release or stop procedure. The Node implementation owns parsing, database queries, ordering, state transitions, response construction and failure handling. It has no Python dependency.

The coordinator had access to both sources and wrote the comparison. The two services use the same SQLite design and simulated identities. This leaves common assumptions and potential common errors. The study did not test a separate database family, remote transport, hardware failures or independent certification.

## Proposed test conditions for this profile

These settings clarify the exercise. Reassess them for any future production profile.

| Rule | Expected behaviour |
| --- | --- |
| C02, C05, C08, C09 | Require a bound session and channel, a non-empty grant identifier and one eligible grant. Use exact 29-byte request frames. In the ambiguity test remove the normal unique constraint and insert two eligible grants. Refuse both together. |
| C09, C10 | Acquire the SQLite write transaction, sample the clock and check elapsed time before commitment and after commitment. The lab allows less than one second from lock acquisition. Precommit overrun rolls back. A late response is withheld even when the use committed. Neither implementation guarantees a hard deadline during a blocked commit. |
| C11, P02 | The allowed remaining counts are zero, one or two per resident and agency. Only one or two permit a release. New sessions share the balance. |
| C12, C13, P03 | An active unexpired grant can be stopped by its bound live session even before its use window. Stopping consumes no unit. A false result conveys no confirmation. No automatic retry. |
| C15, C17 | Require an approved status and one successful minimal audit insertion. Check refusal when an insertion raises or is silently ignored. No release if either accounting change is missing. |

The clock is a trusted fixture input. Use exact integer ticks in the shared safe range, with an inclusive start and exclusive end. Fractional ticks, strings, missing values and booleans are tested separately. JavaScript cannot distinguish the number 120 from 120.0 after parsing. The bridge deliberately excludes such ambiguous float tags. A production binding must define canonical types before conversion. Lock wait settings also differ between the labs. These experiments make no claim of identical latency or availability.

## How results are checked

- Expected replies come from fixed examples and explicit rules. The driver checks the exact result type and value and reads all logical fixture table rows after each step. No service acts as the expected-answer generator for the other.
- The single-bit cases flip each of eight bits at each of 29 positions. A changed reference can be valid syntax while lacking permission. All 232 must withhold in this fixture.
- An extra view gives the private note an expression that fails when evaluated. A control query confirms failure. The allowed read must still succeed. This tests that projection on one path. It cannot prove absence of timing or logging leaks.
- Four choices per step cover use or stop for each of two grants. Four steps with repetition and two starting budgets give 512 ordered traces. A separate expected-state model tracks which grants remain active and how many units remain.
- Each pairing runs ten trials each of repeated use, spending the last shared unit and stopping during use. Starts are synchronised in the driver. Either legal ordering can win. The losing call, resulting stored rows and subsequent refusals must agree. No scheduler coverage guarantee is implied.
- A local snapshot is restored only after connections close. Both services accept a previously used grant after the replacement. This is a counterexample to continuity, even though every ordinary replay test passes.

## Technical references

[SQLite transactions](https://www.sqlite.org/lang_transaction.html) cover writer ordering. [SQLite core functions](https://www.sqlite.org/lang_corefunc.html#abs) describe the failing projection control. [Node.js SQLite](https://nodejs.org/api/sqlite.html) documents the runtime interface. [OWASP authorisation guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) informs the default-deny and per-operation checks. Test outcomes and limits come from this repository.
