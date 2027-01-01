# Reproduce the first-contact experiment

[Research question](../README.md) · [Proposed rules](../specification.md) · [Expected output](results.txt)

The question is whether a selected-party inbox can require two consistent introductions, and what happens when that consistency hides a human mistake. A Python buyer and a Node.js seller exchange real Ed25519 signatures in separate processes. The runner supplies fictional local observations and decisions. It never needs either private key as a message. The Python runner shares a process with the buyer. There is no deployed service or network traffic.

## Run locally

Tested with Python 3.12.16, cryptography 50.0.0 and Node.js 24.24.0. Put Node on PATH. From this directory on a POSIX system, run the following.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B run.py > observed.txt
diff -u results.txt observed.txt
```

On Windows use `.venv/Scripts/python.exe` and compare the text with `results.txt`. The checks run offline once dependencies are present. No key, reference or destination appears in the expected output. The runner exits with an error for unexpected results.

## Interpretation

- **Nine observation combinations.** Each side receives a local observation matching the proposal, a different device's public data, or no observation. The runner checks opening, seller verification and recording separately. Only two matches together allow delivery. An absent observation models a remote claim with no independent evidence.
- **44 further checks.** These include changes to each of eleven fields presented to each app, a decline, an old approval, a different opening, late delivery, withdrawal, retries and a new empty inbox. The clock is injected separately on each side. These are deterministic examples.
- **Three limits.** The runner picks an intended buyer and seller before starting. It substitutes a different live seller, buyer or both as the people whose devices were actually selected. Both checks now correctly describe the selected devices. In each case the selected inbox records £12.50, despite the external mismatch. The runner verifies the actual key and which inbox received the quote. These are expected failures of the intended-person goal.

The 56 rows per run matched the saved output in three consecutive runs. Repetition checks reproducibility with fresh keys. It gives no estimate of human error or fraud.

## Laboratory format

This is a disposable test format separate from phase nine's q1. It uses the platform libraries for signatures. It has no public API. Standard input to the seller represents privileged local events, including observations and user decisions. Exposing those controls to a peer would invalidate the experiment.

The ordered agreement is a JSON array of eleven ASCII strings.

```json
["fc-lab-1","buyer","<buyer-key>","seller","<seller-key>","<enquiry>","local/<destination>","blue-mug","quote-GBP","1","60"]
```

The two public keys use 64 lowercase hexadecimal characters each. The enquiry and destination use 32 random hexadecimal characters each. The destination is an inert local label. The runner passes a packet to an inbox explicitly. The signature binds the label even though the runner does no network routing.

| Step | Signed JSON array | Checked by |
| --- | --- | --- |
| Readiness | `["ready",agreement]` | Buyer using the directly observed seller key |
| Opening | `["open",agreement]` | Seller using the directly observed buyer key |
| Price | `["price",agreement,"1250"]` | Inbox using the selected seller key |

Each `agreement` stands for the full nested array. Use compact JSON without extra spaces, encoded as UTF-8. Signatures are hexadecimal. The price packet contains integer pence and the signature. The receiver reconstructs the signed amount as a decimal string. The sender and receiver accept 1 to 999999 pence. The 300-second pending limit, 60-second permission and 120-second receipt window exclude their upper boundaries. Only the buyer's inbox decides whether delivery is on time.

After recording the price, the inbox holds a SHA-256 digest of the compact price packet for retry recognition. Advancing its simulated clock by 120 seconds drops the digest while leaving the price in memory. An unavailable result after that does not tell the sender whether earlier delivery succeeded. Dropping references is no guarantee of physical erasure.

## Evidence still needed

Both roles were written for this study and use fixed roles. They do not test independent teams, a camera, a live source, mobile accessibility, human consent, encrypted transport, concurrent writes, storage after crashes, browser traces or a real read-only outcome query. The runner can supply false observations. No claim of protocol security, standard conformance or production suitability follows. See the [next study](../study.md).
