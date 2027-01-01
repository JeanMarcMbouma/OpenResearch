# Reproduce the client banking experiment

[Phase 17](../README.md) · [Bank model](model.py) · [Unsolicited handler](inbox.py) · [Tests](checks.py) · [Reference output](results.txt)

Use Python 3.12 with SQLite in this directory. No extra packages, network, credentials, accounts or payment systems are needed. All fixtures are invented. The checker creates temporary local databases and starts child processes. Do not supply personal data.

```sh
python3 -B checks.py
python3 -B rehearsal_check.py
```

Compare the first command with results.txt. The second statically checks four cases and eight answers, a restrictive content policy and the absence of form fields, links, scripts or referenced assets. It does not certify browser behaviour, visual rendering or accessibility. The HTML exercise is separate from the Python model. No choices are sent to it.

## Boundaries and assumptions

The simulated bank owns a saved bill, a versioned customer record, a payment review, a posted debit and a recovery notice queue. Customer A has a £42 bill with Lime Repairs. Customer B has a different bill with the same short reference. Every lookup is scoped by the bank session’s owner.

The bank process, database, operating system, clock, session provenance, independent entry, authentic display, fresh authentication and incident decisions are trusted premises. A Python Session value and two Boolean flags stand in for trusted bank events. They would be forgeable if exposed as a public API. There is no network listener, credential collection, production authentication or external settlement. No test exercises a connected institution.

The stranger may know genuine details and control all messages and apparent corroboration. The untrusted handler never receives a bank object. It discards its input and returns fixed advice locally. It cannot open an account view, prefill a payment or send a reply. This is an architectural choice to remove authority, not a test of whether a message is fraudulent. A customer can still be manipulated outside this boundary.

## Permission model

| Decision | Required context | Limited effect |
| --- | --- | --- |
| Dismiss | None | Local guidance. No lookup, reply, report or payment. |
| Check status | Current read session for this owner | Payee, amount, currency and status of a bill or a specified attempt. No balance, destination, other transactions or write access. |
| Review | Separate payment session, known saved bill | Show one review. Reuse a current open review. No debit. |
| Decide | Current owner and account version, exact open review, fresh approval and explicit confirmation | Recheck the bank’s bill, apply duplicate hold, consume the review and record one local debit in the same write transaction. |
| Cancel | Exact open review and current payment session | Void that review. No reversal of prior debits. |
| Freeze | Separate bank incident decision at the expected account version | Increase the version, stop reads and payments, invalidate open reviews. |
| Recover | Independent bank recovery decision for that frozen version | Increase the version again and queue a notice. Prior sessions remain invalid. No delivery of notices is simulated. |

Review fields are the intent ID, owner, bill reference, payee, destination, integer pence, currency, frequency, bill revision, account version and expiry. Only one-off GBP fixtures are used. The illustrative session lasts 300 logical seconds. A review lasts at most 60 and cannot exceed the issuing session’s expiry. Time is checked at authorisation inside the write transaction. There is no guarantee about physical commit time. These numbers are test inputs, not banking standards.

## What the checks measure

- **Data leakage.** Four temporary contexts represent no account, no debit, a posted debit and a disputed debit. Four request types are repeated ten times each. The tests compare database snapshots, capture stdout and stderr, use synthetic markers, check the response is constant and observe Python audit events during dismissal. An additional opaque object signals accidental inspection. A deliberately leaky test compares debit existence and divides the four states into two pairs. The audit hook covers Python events in this function only. Timing, screen capture, external messaging metadata, system logs, backups and network side channels are outside the measurement.
- **Decisions.** Mutate each review field separately, vary confirmation and freshness, change the saved destination, try the wrong owner or purpose and check the exact expiry boundary. A posted receipt remains tied to the original terms even when the directory changes.
- **Ordering.** Enumerate all 6! / 2 = 360 permutations of two approval attempts for one review, cancellation, freeze, recovery and read. Freeze precedes recovery. The first valid approval, cancellation or freeze determines the debit outcome. Each prefix is compared with an independent rule for the live session, open review and posted count. No new review is created in this enumeration. It is exhaustive only over these six events and this starting state.
- **Competing writers.** Four races each against a second approval, cancellation and freeze use two spawned processes joining a barrier. SQLite serialises the decisions. These races sample scheduling, they cannot exhaust machine interleavings.
- **Interrupted responses.** Terminate a child just before and just after commit. Reopen the bank with a new read session and the original attempt ID held by the harness. Querying does not change the record. Missing or inaccessible storage raises an error and never creates a new record. Treat missing results as unknown. No durable customer outbox, automatic retry, power failure or recovery of a lost attempt ID is tested.
- **Repeated incidents.** An old incident command must fail after a later transition. After recovery a new bill review can post, while the original attempt still reads closed without debit.
- **Duplicate policy.** A unique owner and bill key prevents duplicate posting on that key. The added comparison also holds matching owner, destination, amount and currency under another bill key throughout this short exercise. It raises a review signal without creating a pending money movement. There is no automatic override or review service. Similar but unequal records can evade this comparison, and legitimate equal bills can be held.

## Data safety limits

The fixtures use unencrypted SQLite in temporary folders. Normal cleanup does not guarantee secure erasure. The separate HTML file contains only fictional text. A real application would require bank-controlled access enforcement, protected transport and storage, key management, a scoped audit and retention policy, privacy assessment, recovery assurance, accessible independent support and reconciliation with the payment rail. A stale restored ledger, fraudulent bank record, compromised customer environment or deceived customer can invalidate the model’s conclusions.
