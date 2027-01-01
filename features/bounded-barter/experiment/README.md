# Reproduce the tile exchange

[Question](../README.md) · [Decision rules](../specification.md) · [SQLite ledger](ledger.py) · [Model](model.py) · [Runner](run.py) · [Results](results.txt)

## Try the choices

Download [rehearsal.html](rehearsal.html) and open the file locally. It contains the six [sample patterns](tiles.py). Choose who goes first and set each designer's total. Release one tile, keep it as the other person and stop. Then replay with both totals at three. A designer may always leave, including after seeing a tile.

This is a single-screen rehearsal in which one person plays both roles and sees both limits. Each designer's choices would be private in a real exchange. Reloading clears the rehearsal. It does not implement the database or transfer files off the page.

## Check the persistent limits separately

From this directory on a POSIX machine with Python 3.10 or newer and fork support, run the following. The experiment uses the Python standard library. Tested with Python 3.12.16 and SQLite 3.55.0.

```sh
python3 -B run.py > observed.txt
diff -u results.txt observed.txt
```

The [optional rehearsal check](rehearsal-check.cjs) uses Node.js with no packages. Run `node rehearsal-check.cjs` to exercise the page's event handlers with a minimal simulated document. The 416 paths cover 16 pairs of totals, two starting orders and 13 requested stopping points including early termination. These are logic checks. They do not test browser layout, assistive technology or human understanding.

## Test design

Each programmatic party has a different SQLite file and three exact 64-character tiles using a four-colour palette. The runner passes the temporary exchange label, turn number and tile between the two local stores. The runner is a test harness. No shared referee decides the release. Programmed acceptance substitutes for a real designer's assessment. Only the current local party can trigger a release or approve an incoming tile.

- **Local state exploration.** Each of two encounters can start first or second. Four role assignments, four total limits and two advance allowances produce 32 configurations. The model considers release, keep, stop, duplicate and restart in either encounter. It visits 1,456 states counted across configurations and 14,560 transitions. It checks turn order, terminal behaviour, nondecreasing release counts and both limits at every prefix. It assumes valid local approval and preserved state. It abstracts away the actual packet format.
- **Bilateral trials.** For each starting order, stop after zero through six handoffs. Compare the exact received tile sets against the other inventory. In 32 additional runs vary both private totals from zero to three. Separately test that no exchange starts if both insist on receiving first.
- **Re-entry and validation.** Reject malformed, old, duplicate and unapproved inputs. After an abandoned advance, reopen the same ledger under 100 fresh encounter labels. A useful item retained in another exchange cannot erase the earlier unmatched release. An answer in that second exchange is still possible.
- **Concurrency.** Race two different first releases against the same local allowance using separate SQLite connections and a thread barrier. Across 20 trials require exactly one returned payload. The writer checks and charges the shared allowance within one transaction.
- **Interruption.** Exit a child process before commit, after commit but before writing to a local pipe, and after the handoff. The parent checks both pipe contents and local debits. The middle case intentionally wastes capacity rather than risking a second release.
- **Limits.** Two different flat-colour tiles receive mistaken approval. Both count as retained, even though the scenario assigns them no benefit. A gross limit of two still stops a third release. Separate fresh ledgers and a copied pre-release snapshot demonstrate why the bound requires a single current history. A missing database raises an error without silently creating one.

Three runs matched the recorded output. The phase ten through fourteen runners also matched their earlier results. The harness uses temporary local files and does not contact any person, run a public service, transfer money or assess the commercial value of designs.
