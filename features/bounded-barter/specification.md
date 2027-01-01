# Two private limits for a voluntary exchange

[Phase 15](README.md) · Proposed interaction for small, pre-existing pieces of work

## Choose

Each person controls their own device and durable record. Assume the stranger can abandon the interaction, use many aliases, resend old material, offer worthless work or keep every item. No shared ledger, name, shared secret, reputation service or third party supplies fairness. A disposable exchange label associates turns locally. It does not authenticate the peer.

Before making contact, decide whether disclosure itself is tolerable. Use only work that can stand alone and that the sender is prepared and entitled to share. Assume copying is irreversible. Exclude secrets, exclusive designs and pieces which, when combined, disclose something sensitive. Include time spent on setup, inspection and preparation in the loss decision. Avoid custom work in this profile. The software does not meter labour.

Choose two private limits for the whole local budget, across every conversation.

- **Total releases G.** The maximum number of pieces the person can afford to give away even if every return proves worthless. Choose zero to decline. There is no automatic refill.
- **Unmatched releases U.** Choose zero or one. A zero means receive and approve a useful piece before releasing. One allows a single outstanding advance across all encounters. If both require receipt first, neither should send.

For unequal items, a conservative test is to consider every subset the application could release under G. Can the person tolerate the worst combined loss from any such subset, plus overhead, with no compensation? If not, restrict the inventory or lower G. A per-piece estimate is unsafe if a collection reveals more together. No payment, exclusivity or market value is inferred from a piece count.

## Check each turn

Each local record tracks committed releases S and distinct, explicitly accepted pieces R in each encounter. Include stopped encounters. Enforce both inequalities after every local decision.

- Sum of S over all encounters ≤ G.
- Sum of max(0, S − R) over all encounters ≤ U.

Taking the positive part separately prevents a surplus in one trade from masking an abandoned advance elsewhere. These are counts, never a claim of equal economic value. A mistaken acceptance can reduce the second count. It cannot reduce the first.

1. Choose roles locally. The first sender can lead by one piece. The responder may only answer a piece already kept. A peer cannot change a local role or give itself another allowance.
2. Inspect a proposed release. Show “They can keep this design even if they send nothing. Releasing it uses one of your remaining slots.” Give **Release one tile** and **Stop** equal access. A return never causes an automatic release.
3. Use one local transaction to recheck the turn, consent, remaining limits, available tile and stop state. Mark the tile released and commit its charge before returning the payload. The handoff contains only a temporary label, turn number and 64 palette indices.
4. For an incoming tile, check the expected label, turn and exact format. Inspect the proposed work locally. Keep and count it only after explicit approval. Reject byte-identical prior returns and copies of locally inventoried work. A near-copy can still look new. No promise, acknowledgement or endorsement counts.
5. A recipient can copy a tile as soon as it is shown. Rejecting or failing to keep it cannot protect the sender. The receiver's judgements and private totals need not be shared.

## Stop and recovery

| Situation | Decision |
| --- | --- |
| Stop before reservation | No new release. Use a terminal local record to reject further turns. |
| Stop after a committed reservation | Block later reservations. The current payload may already have escaped. Keep its debit. |
| Exit immediately before commit | No returned payload and no committed debit. Require a fresh explicit decision to try again. |
| Exit after commit, before or after handoff | Keep the debit even if delivery cannot be established. Do not resend automatically. |
| Abandoned advance | Keep the outstanding count across aliases, restarts and stopped chats. A separate exchange may proceed only on a receive-first basis and within the remaining total. |
| Missing or uncertain local state | Suspend further releases. The experiment raises an error on missing storage. It cannot detect every stale restore. |
| Other device, reinstallation or database rollback | A fresh or old budget can admit additional losses. The protection covers a single continuous local history. |

The experiment keeps temporary labels, stopped records, released flags, inventory and accepted tiles in local SQLite databases for its run. A deployed version should retain only the aggregate debits and the minimum data needed to prevent reuse, with explicit handling of deletion and loss of continuity. A fresh installation cannot reconstruct a forgotten limit from anonymous contacts.

The lab uses fixed data, sequential turn numbers and local transactions. It does not protect transport, bound arbitrary incoming traffic, verify authorship or control decisions made outside the application. If either person requires guaranteed repayment or cannot tolerate an exposed first step, decline this exchange.
