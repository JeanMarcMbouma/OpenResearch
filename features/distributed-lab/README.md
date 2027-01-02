# Can the service remember a use after failover?

**Phase 26 · 2 January 2027 · Choose, Check and Stop · Synthetic network experiment**

[Four-page report](Trust-Exchange-Phase-26.pdf) · [Results](experiment/results.txt) · [Local and multi-host instructions](experiment/README.md) · [Independent field trial](field-trial.md) · [Open questions](../../specification/unknowns.md)

**A surviving voter made the difference in the tested handover.** A, B and C approved one status. D was offline. We restored both record databases and moved to A, B and D with C unavailable. When only A had lost its history, B supplied the decision. The repeat failed. When A and B both lost their histories under their original keys, the new group approved the same status again.

A separately retained receipt caught both stale groups. It also detected the conflicting history after the second release in a deliberate control that skipped the check. The receipt was a file on the test host. Independent custody and protection against a stale copy remain open.

## What changed

[Phase 25](../gap-closure/README.md) gave every member the same ordered input. Here four voter services have real TCP sockets, their own transport and voting keys, and separate SQLite journals. They order the Phase 25 commands using a version of [Phase 23’s two-stage voting and coordinator change](../view-recovery/view-rules.md). T runs the synthetic record service and relays messages. It can withhold messages but holds no voter key in its role directory.

Each operator can enrol a role on a separate private host. **All measured runs used one Linux host, one account and loopback connections.** The field trial remains unrun. Process termination, TLS failures, database restoration and socket timeouts were real. Hardware loss, independently controlled credentials and inter-site routing were outside this experiment.

## What the tests established

| Exercise | Observed outcome |
| --- | --- |
| Stop each voter in turn | Four of four paths returned one status. After restoring both record files, the old approval and a fresh repeat failed. Another caller’s eligible use succeeded. The returning voter caught up. |
| Delay the old reader’s recovery across rotation | In four of four paths the leader rejected the pending old request and S recovered. A packet approved for R before rotation remained readable afterwards. |
| Interrupt two pairs of voters in succession | Neither pair approved a new use. A later coordinator completed unrelated work with connectivity restored. This exercised successive outages, not simultaneous site partitions. |
| Start two copies of T with separate resource databases | One returned the status and one refused. The losing copy recovered and could not return it on another attempt. Both shared the same test credentials. |
| Hide a stop or use after three commits, restart B and remove A | Three fresh reports of learned history showed no decision. B’s retained preparation forced completion of the earlier command. Neither outcome released a status to the new call. |
| Terminate T after group use and before local commit | Local consumption and audit rolled back. The group still refused another use. Delivery remains unknown to an operator relying on the group alone. |
| Stall a voter on a live socket | Three peers completed the use. The resumed voter accepted the verified history. Startup with a missing journal failed separately. |
| Misroute or substitute credentials | All 12 wrong voter routes and four untrusted driver connections failed. Four correctly addressed peers answered afterwards. |
| Restore every journal under the same keys, plus both record files | The status was released twice. Internally valid signatures alone could not reveal the missing interval. |

The [transcript](experiment/results.txt) matched on two full runs. Expected failures are controls. These counts describe selected scenarios and give no estimate of incident frequency.

## Proposed recovery rule

Before resuming after suspected rollback, obtain the latest required receipt from independently protected evidence. Verify its three signatures on the trial root, position and history head. Ask for fresh signed histories and require at least three that include that exact prefix. Hold the operation if evidence is missing or histories conflict. Catch up only from verified final entries and recheck the restored service. Never treat confirmation of a prefix as approval for the next use.

In the A-only rollback control, a strict three-copy check initially paused despite B retaining the proof. Relaying B’s verified final evidence restored three matching copies. That recovery step is experimental. The field CLI intentionally requires three matching copies before sync. If they are unavailable, stop for independent recovery review.

The receipt bounds how far the service can roll back undetected. It cannot reveal a later hidden decision. The lab preserves the first receipt across the two-file restore and checks it at recovery. It does not ensure every operation deposits a fresh receipt outside the failure domain. Where one actor can restore the voters, T and the receipt together, the check offers no independent guarantee.

## What still blocks release

- **Custody and progress.** The lab assumes at most one faulty voter for the intended profile. Shared rollback controls exceed that assumption. T remains a single relay and holds synthetic client, custodian and recovery keys. There is no automatic coordinator election, permanent delivery queue, general recovery after voter loss or deployed replacement protocol.
- **Disclosure.** A committed use can leave a resident without a reply. A reader can retain an earlier packet. T can inspect the full pseudonymous history even after reader rotation. Five literal case, status, note and session markers and their hex encodings were absent in scanned frames and 16 journals. This cannot establish anonymity, route isolation or safe deletion.
- **Scope.** Fixed identities, at most 32 entries and one synthetic case. The experiment retains full voting history even though the observer receives a compact encrypted checkpoint. It uses a fixture issuer and clock. There is no bank transfer, human trial, automated release decision or production approval. Draft 0.1 remains unchanged.

## Design references

The lab adapts ideas from [Castro and Liskov, §§4.2–4.5](https://www.usenix.org/legacy/events/osdi99/full_papers/castro/castro_html/node4.html). It does not inherit the published protocol’s guarantees. [RFC 8446 §4.4](https://www.rfc-editor.org/rfc/rfc8446.html#section-4.4) and the [Python TLS documentation](https://docs.python.org/3.12/library/ssl.html) inform the transport. The [field protocol](field-trial.md) defines separate criteria for control, availability and evidence.
