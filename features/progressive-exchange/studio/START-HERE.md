# Pattern Studio

A disposable demo, a one-collection desktop pilot and a separate paper layout experiment. Extract the entire archive. Open a terminal inside the extracted folder containing demo.py. Use Python 3.12 or 3.13 with SQLite support. On Windows, substitute py for python3 if needed.

## Try three outcomes first

```sh
python3 demo.py
```

No installation or network access is needed beyond Python. Open the new pattern-demo folder. The six PNG files show exactly what each person can keep in each outcome. A sends first. The sample patterns are public.

| File prefix | A keeps | B keeps | Why they stopped |
| --- | --- | --- | --- |
| protected | 2 | 2 | A withholds the final pattern |
| walk-away | 2 | 3 | A volunteers the final pattern and B leaves |
| complete | 3 | 3 | B chooses to return the last pattern |

The demo uses temporary records. It never reads or resets the desktop studio. For a separate test of whether an offer beats what you can do locally, run `python3 workshop.py`.

## Try it with another person

Only use work you can freely share and can afford to give away in full. Reuse and redistribution are possible immediately. A sender may receive nothing. Public examples are training materials. No one needs a swap to obtain them.

1. On each computer, use an environment with PySide6 or PySide2. If needed, create a virtual environment using `python3 -m venv env`. Activate it with `source env/bin/activate` on Linux or macOS, or `env\\Scripts\\activate.bat` in Windows Command Prompt. Then run `python3 -m pip install PySide6`. Installation may require internet. Start with `python3 studio.py`. The desktop was tested offscreen with PySide2 on Linux. The PySide6 route remains unverified.
2. Agree who starts before locking the collection. For the protected trial, A chooses Tide, total 3 and “I can give one tile first”. B chooses Citrus, total 3 and neither box. Leave “I can risk the final tile” off. Edit patterns before setup. Both people should use different designs. Review all three together. Each computer stores one fixed collection and can keep three incoming patterns across all exchanges.
3. A reviews one tile, chooses a new local filename and passes only that .mug file to B. Saving consumes a slot before writing. Use a private, unsynchronised folder. B chooses “Review incoming file”. B can decline, or keep the tile and save the PNG immediately. Keeping never replies. Once a file is shared it can be copied even if it is declined.
4. If B wishes, B releases one tile. A reviews it. Repeat once. At two each, save the PNG on both devices. Use “Stop exchange” on each. Stop is local. Tell the other person you have stopped. Keeping two patterns is a successful outcome. Neither person owes a third.
5. If one person disappears, stop. A failed save may already be counted. To recover, check the totals and save the identical last file again only for the same recipient before stopping. An already approved save can still finish after Stop. Do not start another studio to reclaim a lost slot.

If both wait there is no trade. If both start, both spend a slot in different exchanges. If one party cannot answer, tell the other person before they send. Never rely on a name, a file label or a screenshot as evidence of delivery, value or permission to reuse.

## Terminal alternative

These commands share the desktop record. Use them instead of initialising through the window. No Qt packages are required. Run only one init command per person. Type the confirmation words when prompted.

| Person | Command |
| --- | --- |
| A | `python3 desk.py init tide --cap 3 --lead` |
| B | `python3 desk.py init citrus --cap 3` |
| A | `python3 desk.py send 1 a1.mug` |
| B after receiving a1.mug | `python3 desk.py keep a1.mug` |
| B | `python3 desk.py send 1 b1.mug` |
| A after receiving b1.mug | `python3 desk.py keep b1.mug` |
| Both, separately | `python3 desk.py export first.png` |

Repeat with tile 2 and new filenames. Run `python3 desk.py status`, `python3 desk.py export two.png` and `python3 desk.py stop`. The command `python3 desk.py copy same.mug` copies the last approved release during an active exchange.

## Boundaries

The record at ~/.openresearch-pattern-studio/studio.db contains designs, limits and encounter history in plain form. Keep it private. Losing, restoring, copying or modifying the record can invalidate the limits. The --store option is for disposable tests only. Never send the database. Delivery channels, timing and artwork may identify you. Use no private data, money, physical goods, exclusive rights or commitments. This research pilot offers no value guarantee, escrow or recovery from a dishonest peer.
