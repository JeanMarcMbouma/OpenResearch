# Run the network lab

[Findings](../README.md) · [Local transcript](results.txt) · [Field trial and review criteria](../field-trial.md)

Only use disposable synthetic records on a private test network. The software exposes no record endpoint. The driver exercises one fixed status operation internally. There is no deployment mode, production issuer, real clock check, payment operation or public listener configuration.

## Reproduce the one-host experiment

Use a Linux checkout of the full repository. The tested environment had Python 3.12.16 with SQLite 3.55.0, OpenSSL 3.5.10 and the Python package `cryptography==50.0.0`. Each machine needs the same reviewed source, including [the Phase 25 modules](../../gap-closure/experiment/README.md). Create a private environment and install the dependency from an approved package source. From the repository root run

```sh
cd features/distributed-lab/experiment
python3 -B run.py
```

Compare all lines with [results.txt](results.txt). A command error or failed invariant exits nonzero. CONTROL and LIMIT are expected observations. The runner binds ephemeral loopback ports and uses SIGKILL, SIGSTOP and SIGCONT only on child processes that it owns. It deliberately replaces or removes disposable files inside new temporary directories. Never adapt those fault controls to a live service. No remote access is required.

## Prepare five private hosts

Use a new trial for each independent scenario. Assign A, B, C and D to separate voter hosts and T to the record host. Only T needs outbound access to each voter’s designated private TCP port. Restrict access at both ends. The voters never accept a command to erase, restore, pause or terminate a service. The field reviewer must establish independent custody using the [control matrix](../field-trial.md).

### 1. Generate each role locally

Run the following on **each** host from the experiment directory, setting ROLE to its single assigned letter. The example uses A. Set a different fresh directory for each new trial. Keep the private working directory outside the checkout, off shared storage and outside automatic backup or synchronisation.

```sh
umask 077
ROLE=A
ROOT="$HOME/ccs26-run01"
PRIVATE="$ROOT/private"
EXCHANGE="$ROOT/exchange"
mkdir -p "$EXCHANGE"
python3 -B lab.py init "$PRIVATE" "$ROLE"
cp "$PRIVATE/$ROLE.json" "$EXCHANGE/"
```

Exchange **only** A.json, B.json, C.json, D.json and T.json between the private hosts over an authenticated channel. Verify each origin with its operator. Each file contains the role, transport certificate and public signing pins. T also generates synthetic caller, reader and governance keys on its own host. Those roles share T’s administrator. Do not distribute private directories, journals or secrets. Transport certificates last seven days. Rehearse expiry with a fresh trial scope.

### 2. Agree on the manifest

Each exchange directory needs the same five public files and `routes.json`. Replace the example addresses with the assigned private IPv4 addresses of the four voter interfaces. Do not use public addresses or a wildcard. Loopback is reserved for the local lab.

```json
{"A":["10.42.0.11",18443],"B":["10.42.0.12",18443],"C":["10.42.0.13",18443],"D":["10.42.0.14",18443]}
```

Run `python3 -B lab.py manifest "$EXCHANGE"` independently on every host. Compare the digest, individual public files, route owners, trial ID and exact Git revision out of band. The digest covers schema, public keys, certificates and routes. It excludes the build, operator identities and trial ID. Stop on any discrepancy. Paste the independently agreed digest at the prompt on each host.

```sh
read -r AGREED_DIGEST
python3 -B lab.py bind "$PRIVATE" "$ROLE" "$EXCHANGE" "$AGREED_DIGEST"
```

Binding is one-time. A partial setup, missing journal or lost key requires quarantining that trial. Never regenerate a blank journal for an existing voting identity. The experiment has no migration or key replacement procedure.

### 3. Start and verify

On each voter, run `python3 -B lab.py serve "$PRIVATE"` in the foreground. On T, run `python3 -B lab.py inspect "$PRIVATE"`. Expect four matching genesis heads, position zero and no missing peers. Inspection signs a fresh nonce and reports learned history and the current view floor. A completed decision may still be hidden. An inspection alone authorises no use.

### 4. Run one scenario per enrolment

For the baseline run `python3 -B lab.py trial "$PRIVATE"` on T. For the outage case, start a fresh trial through step 3. Have A’s operator stop its own voter locally and confirm the interruption. On T run

```sh
python3 -B lab.py trial "$PRIVATE" --offline A
```

The flag sets the expected missing peer and selects B to coordinate when A is absent. It never disables a voter or filters a connection. Repeat with a fresh enrolment for B, C and D. The six positions are use, denied repeat after a local restore, R export, rotation, S export and an unrelated use. The stale approval and old pending request must fail without adding positions. The run records the committers, final head and elapsed time. A second invocation on the same folder is refused.

A successful first release produces `first-receipt.json` on T with the scoped root, position, head and voter signatures. The built-in restore preserves this file. Give a protected copy to the reviewer using the approved evidence channel. Actual independent retention and freshness require separate review. If interrupted, preserve evidence and inspect the original trial. Never infer delivery, restart the trial or reissue permission automatically.

### 5. Reconcile and retire

After confirming the missing voter retained its journal, its operator restarts the same serve command. On T, set RECEIPT to the protected copy supplied by the reviewer. For local rehearsal only the example uses the original copy.

```sh
RECEIPT="$PRIVATE/first-receipt.json"
python3 -B lab.py check "$PRIVATE" "$RECEIPT"
python3 -B lab.py sync "$PRIVATE" "$RECEIPT"
python3 -B lab.py inspect "$PRIVATE"
```

Check requires three fresh signed reports whose verified histories include the receipt. A conflicting prefix stops the check. Sync repeats the check, relays a verified history and requires four matching learned heads. Each voter operator can run `python3 -B lab.py local "$PRIVATE"` to compare its own learned position, head and view floor with T. Retain independent observations. A receipt gives a minimum position only. A stale receipt cannot exclude a later hidden decision.

Stop each voter locally. Retire credentials and remove private working material according to the trial retention plan. None of these commands certifies operator independence, erasure or production readiness.

## Implementation boundary

- [roles.py](roles.py) provisions separate private directories. [transport.py](transport.py) uses mutually authenticated TLS 1.3, a unique exact certificate pin per role, labelled peer names, one canonical length-prefixed JSON request per connection and a 1 MiB frame cap. The client has a three-second socket budget per call and the server uses five seconds. Neither bounds an entire operation.
- [voting.py](voting.py) replays at most 32 final entries under a fixed roster. It applies the [Phase 25 policy](../../gap-closure/experiment/compact.py) within a separate prepare and commit protocol derived from [Phase 23](../../view-recovery/experiment/protocol.py). Views range from 0 to 63. Full histories remain on voters. No journal pruning or automatic view synchronisation occurs.
- [driver.py](driver.py) relays proof sets, checks fresh inspection replies, signs fixture commands and invokes [the record transaction](../../gap-closure/experiment/delivery.py). The local clock and issuer are synthetic. Only the exact committed command for the pending operation can return a status. The driver may block progress. A malformed or unavailable reply may stop the whole attempt.
- [lab.py](lab.py) supplies the operator commands. [run.py](run.py) adds local-only fault controls, including a shadow copy of T for racing calls. The multi-host CLI automates the baseline and one-voter outage scenarios. Simultaneous partitions, reviewer custody, live operator interventions and independent incident attribution need separate evidence.
