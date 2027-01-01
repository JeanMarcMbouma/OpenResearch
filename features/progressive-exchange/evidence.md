# Evidence, assumptions and failure cases

[Phase 16](README.md) · [Exact counts](analysis/README.md) · [Recorded tests](tests/results.txt) · [Layout results](analysis/workshop.txt)

## What is enforced

One honest installation has one intact SQLite record, three outgoing designs, three places for received designs and one active encounter. Assume a trustworthy local device, ordinary private files and a filesystem that honours SQLite locking and durable writes. The peer may control every identity, recommendation and channel message, including the first encounter label. No peer statement is treated as independent corroboration.

Let G be all distinct releases charged, T the chosen total, D the sum of positive unmatched balances when encounters closed, and s and k the release and keep counts in the active encounter. The initial values are zero. The studio enforces G ≤ T ≤ 3 and D + max(0, s − k) ≤ L, where L is zero or one. These inequalities count local decisions. They say nothing about delivery or monetary loss.

1. An opener may advance one item if the unused allowance permits it. A responder must first keep a valid opening. Subsequent moves alternate. A new item is never required.
2. A kept return can close an active count gap. It never lowers G or D. Stopping adds the active positive gap to D, closes that label and clears the encounter. Renaming the peer cannot restore the allowance. An excess incoming tile in one encounter cannot fund a new advance elsewhere.
3. Unless the user volunteers early release, the third outgoing design requires three returns in the current encounter. Two returns in a previous encounter cannot satisfy this condition. A person who keeps their third design can still answer if they have a permitted reply. Filled incoming slots block further advances.
4. Each review captures a record revision. A competing update invalidates the review. A write transaction rechecks outgoing permission and commits before creating the external file. Existing files are never overwritten. A failure after commit can consume a slot even if no file exists. While active, an exact copy of the most recent release is possible. Stop blocks new approvals. Already approved writes may finish.
5. A keep reopens the selected path and checks that its bytes still describe the reviewed proposal before recording it. A preview already discloses the design to the recipient. Declining a file cannot make it disappear. Manual forwarding, repeated copies and screenshots are outside the count.

The default record is ~/.openresearch-pattern-studio/studio.db. A missing file with its containing folder still present pauses the desktop. Total loss of both is indistinguishable from first use. An old copy, a second device or altered software can defeat the local limits. The private record holds the inventory, kept designs, decisions and closed labels in plain form. No remote backup or lookup service is provided.

## What crosses the boundary

One 105-byte ASCII record contains MUG1, 32 lowercase hexadecimal label characters, a turn from 0 through 5 and 64 palette indices from 0 through 3, separated by single spaces and terminated by LF. Two colours are required. The parser reads at most 128 bytes and rejects trailing material. Exact copies of local stock and previously kept tiles are refused. There is no authorship, channel or rights verification.

The fixed-label test varies unreleased inventory and limits while producing identical bytes. A sender can deliberately reuse a label across recipients. Replies echo it. Artwork, timing, filenames and the transport may link people. A hand-written reply with a one-pixel change passed review when approved. It permitted another turn. This is why the total is set assuming every return might be useless.

## Second experiment

The CUT1 harness uses the same release rules with a separate local record. A digit assigns the corresponding length in the recipient's ordered job to strip 0, 1, 2 or 3. Unused digits must be zero. Labels appear in order of first use. The recipient rechecks that every length fits, every strip holds at most 100 units and the strip count is strictly smaller than their locally fixed best. The workshop uses six prepared independent jobs with nine lengths each, no extra losses and no shared offcuts. The local control receives only the lengths. Each job sums to 300 units, so three strips is a lower bound and the local solution attains it.

The harness compares two baseline choices explicitly. Its illustrative trial starts with first fit decreasing and later tests an improved baseline. A deployed tool would first compute the better baseline locally, reject redundant work and recheck any newly available option before sharing. Inputs themselves might be sensitive. No private job-discovery service was tested.

## Reproduction

Run from this feature directory using Python with SQLite. The schedule, workshop and non-graphical tests ran on Linux with Python 3.12.16. The offscreen desktop test used Python 3.13.5 with PySide2 and Qt 5.15.15. File selection and user confirmations were automated. The PySide6 alternative and physical devices remain untested.

```sh
python3 -B analysis/schedules.py
python3 -B studio/workshop.py
python3 -B tests/safety.py
python3 -B tests/policies.py
python3 -B tests/pilot.py
python3 -B tests/desktop.py
python3 -B package_studio.py
```

Three successive runs gave matching results. The six earlier experiments from phases 10–15 also reproduced, including 416 phase 15 browser-rehearsal paths checked by its Node runner.

| Scope | Result | Important limitation |
| --- | --- | --- |
| All 16 settings per side, both proposed starters | 512 cases. Counts for 0 through 6 completed deliveries were 320, 48, 48, 32, 48, 8 and 8. | Includes redundant flags. These are counts under scripted choices, never completion probabilities. |
| CLI, both roles and final settings | 20 successive exports after file deletion and four exports after removing the peer record matched every expected pixel. | One computer, separate records and processes. |
| Ten safety groups | Three forced process exits and five competing process pairs per run. A writer charged before Stop could still finish. | No power cut, malicious operating system or old-backup protection. |
| Desktop | Two windows exercised refusal, exact retry, both stopping outcomes and PNG loading. | Automated choices cannot establish comprehension. |
| Layouts | Six verified receipts. All 24 changes after preview were refused. All six offered layouts failed against the stronger local option. | Deliberately constructed jobs. No measured economic saving. |

## Sources and scope

- [Vogt, Pagnia and Gärtner, Modular Fair Exchange Protocols for Electronic Commerce, pp. 1–2](https://www.acsac.org/1999/papers/wed-a-1030-vogt.pdf) discuss gradual delivery and why comparable increments matter. Our three benefit curves and counts test what changes when that condition fails.
- [Lohr et al., Formalizing Cost Fairness for Two-Party Exchange Protocols](https://mkonersmann.de/perm/publications/Lohr2022extended.pdf) distinguish the cost of initiating a transaction from the goods exchanged. Our count limits omit time, creative labour and channel fees. These require separate limits.
- [SQLite transactions](https://www.sqlite.org/lang_transaction.html) explain one-writer behaviour. This supports the local ordering decision only.
- [Qt for Python installation](https://doc.qt.io/qtforpython-6/gettingstarted.html) describes the optional PySide6 installation route.

The final-handoff argument is confined to independently stoppable deliveries. An arbiter could resolve disputes under added trust. A genuinely simultaneous mechanism changes the delivery model. A signed promise or a good prior experience alone cannot force a future delivery. No claim of universal impossibility or novel cryptographic protection is needed.
