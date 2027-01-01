# Reproduce the limited quote experiment

[Research question](../README.md) · [Inbox](inbox.py) · [Finite model](model.py) · [Runner](run.py) · [Expected results](results.txt)

## Try the offline interaction

Run from this directory in the intact repository. The [comparison utility](compare.py) shares the lab's amount validation and uses the existing Python dependency. Use fictional amounts. The terminal can retain what you type.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r ../../first-contact/experiment/requirements.txt
.venv/bin/python -B compare.py
```

Enter 12.50 and 15. The stated item price is £2.50 below the limit. Try a limit of 10 instead. The result is £2.50 above the limit. A blank entry stops. The comparison reads terminal input and prints to the terminal. It creates no enquiry or database and contains no remote mode.

## Run the checks

Use Linux or another suitable POSIX environment with fork support, a writable temporary directory and Node.js on PATH. Tested with Python 3.12.16, SQLite 3.55.0, cryptography 50.0.0 and Node.js 24.24.0.

```sh
.venv/bin/python -B run.py > observed.txt
diff -u results.txt observed.txt
```

After dependency installation the tests run locally. The runner fails on an unexpected outcome. All SQLite files, including the deliberately stale copy, are synthetic and live in a temporary directory. Three runs matched the saved output. Separate runs of phases ten through thirteen matched their original output.

## What was checked

**Finite model.** The runner visits each newly reached combination of inbox state, clock index, opening time and count of recorded prices. It applies 14 events at each of 222 reachable combinations for 3,108 transitions. The six inbox outcomes are waiting, open, closed, expired, recorded and unknown. The model includes valid and invalid amounts, a local allow event, stop, restart, clock progression, clock loss, status, report and silence. Absolute test times are 0, 1, 59, 60, 61, 299, 300 and 359 seconds. Checks cover terminal stability, at most one stored price, a prior opening, unchanged deadlines and refusal at expiry. The model treats report and status events as inert by construction. It covers this discrete abstraction only. It does not prove the implementation correct.

**Real signatures and local persistence.** A Python buyer and the existing [Node.js seller](../../first-contact/experiment/seller.mjs) complete one signed £12.50 exchange. Other cases give a Python fixture the genuine selected seller key, including authority to sign a lie. The inbox rejects 27 unsuitable price inputs, including a separately signed alteration to each agreement field. It also exercises refusal, incorrect readiness, the exact cutoff, absent or regressing clocks, missing storage and a price from an old enquiry.

**Interruption and ordering.** Each decision starts a SQLite write transaction before sampling the test clock. The runner exits a child process immediately before or after commit for each of opening, recording and closure. The parent reopens the database and calls recovery. Two connections compete in 20 two-price trials and 20 price-versus-Stop trials. Tests check consistency of the terminal state. They do not require a particular thread to win. The phase reported by a repeated call is the existing state, not an acknowledgement of the second input.

**Limits.** One authorised signer submits a false one-penny claim and then tries 100 replacements. It cannot overwrite the claim. A copy of an earlier open database, deliberately preserved before receipt, can record a different amount. This is a counterexample to global one-use enforcement across stale copies. No stale-restore detection is implemented. The forced process exits do not test a power failure, storage corruption or an unreliable operating system.

**Disclosure comparison.** Two fictional private profiles and four report sets give eight cases. Report sets include silence, 100 fabricated endorsements, an alleged display confirmation and a purported withdrawal. The runner holds the public terms, time, consent and random material fixed only within this comparison. It compares the proposal and signed opening receipt and checks that the planted address is absent from the captured messages and database file. The private value is never handed to the request function. The comparison differs by budget. This tests separation of those application fields, not a network capture, memory inspection, proof of anonymity or observation of later human choices. Normal enquiries use fresh material.

This lab shares the [phase ten wire agreement](../../first-contact/experiment/README.md#laboratory-format). It changes the local policy to an explicit unverified quote and adds a local SQLite inbox. It never labels a person or a source as verified.
