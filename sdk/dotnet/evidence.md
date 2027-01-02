# C# client evidence · 2 January 2027

**Client tested on synthetic inputs.** This record covers `OpenResearch.ChooseCheckStop` 0.1.0-preview.1 built for net10.0. The [Markdown draft](../../specification/specification.md) controls. No production binding, security review or deployment approval is claimed. [U07](../../specification/unknowns.md) remains open.

## Reproduction

Use `python3 -B verify.py` from this directory. Compare the output to [results.txt](results.txt). The [runner](verify.py) exits nonzero on a failed check. The recorded run used Linux x64, .NET SDK 10.0.405, .NET runtime 10.0.16, Python 3.12.16, SQLite 3.55.0 and Node.js 24.24.0. MSBuild ran with one worker because this environment restricted its named pipes.

The specification, [vectors](../../specification/lab/vectors.json), [shared runner](../../specification/lab/verify.py) and [Python resource model](../../specification/lab/authority.py) came from OpenResearch commit `69ab40135d5e96db93fbe5dc6bd65ef2321a1476`. The test combination was core 0.1, CASE-STATUS/1, B01–B03 laboratory bytes and the authority’s synthetic policy revision 7. No client signal selects a policy or version.

## What was measured

| Scope | Required observation | Observed |
| --- | --- | --- |
| C18–C20 · Package | Consume the actual local package with no access to the SDK source in the consumer directory. Include no test program, tool or runtime package dependency. | A new feed and empty cache resolved the preview. The loaded output assembly matched the packaged DLL byte for byte. The documented application example matched the compiled source. |
| C08, C18, B01–B02 · Contract | Match expected frame bytes, number of exchanges and typed results. | The C# adapter passed all 40 shared cases. The original Python and Node.js clients also passed. JSON belongs only to the test harness. Non-string test inputs map to an absent selector, without conversion to text. |
| B01 · Selectors | Accept exactly the narrow selector grammar. | All 10,000 valid references produced the expected 29 bytes each. All 393,174 invalid single UTF-16 code-unit substitutions of C-0001 sent nothing. The shared cases cover other lengths and compound inputs. |
| C15, B02 · Replies | Return only a closed status or unavailable. | All 12,240 possible single-byte substitutions of the three valid frames, appended NULs and an oversized reply were refused. No claim about bounding allocation inside an exchange follows. |
| C13 · Interruptions | Avoid resubmission and accidental reuse. | Pre-cancelled inputs made zero calls. Cancellation during a call and a five-second local deadline returned unavailable. Overlapping calls completed in reverse order with their own results. A multicast exchange was rejected at binding. |
| C09–C13 · Integrated calls | The authority refuses a wrong owner, consumes one eligible use, and refuses a separate deliberate repeat. | Two isolated pipe runs used the real C# package and the synthetic Python authority. One delivered a status and one discarded it after commit. Both ended with one spent grant, one audit entry and one remaining unit. The scripted third call was a separate test invocation. |
| C02, C16 · Trust limit | Demonstrate what happens if the host lies. | A substituted C# exchange fabricated a valid status. The client accepted it. This confirms the requirement for a trusted host and a separate authenticated binding. |

The shared runner also tests direct malformed requests, service policy, stop, rollback and 30 SQLite races **against the Python model**. The C# code implements no enforcement service. The pipe test exchanges synthetic bytes over a local test process boundary. It offers no authenticated deployment route. The project’s other distributed experiments are separate.

## Decisions to revisit

- The five-second wait is a local choice for this preview. It is independent of the authority’s decision deadline. A future binding must specify timeout budgets, message association and meaningful recovery after a lost reply. See the .NET documentation on [waiting with cancellation](https://learn.microsoft.com/en-us/dotnet/api/system.threading.tasks.task.waitasync?view=net-10.0) and [cooperative cancellation](https://learn.microsoft.com/en-us/dotnet/standard/threading/cancellation-in-managed-threads).
- `Unavailable` is deliberately the default enum value. The draft provides no reason codes, proof of non-use, grant issuance, application-level stop verb or payment operation. Do not add any by convention.
- An independent reviewer and release owner have not been appointed. Rebuild and rerun after any change to the contract, runtime, host, dependencies, packaging, vectors or authority. Verify endpoint binding, bypass isolation, operational recovery and accountable release approval separately before enabling real data. The local package is unpublished.
