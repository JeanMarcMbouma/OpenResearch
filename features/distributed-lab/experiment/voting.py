"""Phase 26. Fixed roster, bounded synthetic histories, one active slot at a time."""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gap-closure" / "experiment"))
import compact as c
from compact import digest, fixed, integer, need, wire

SEATS = "ABCD"
MAX = 32


def context(state):
    return [state[0], state[1]+1, state[2]]


def view(v):
    integer(v, 0, 63)
    return v


def ballot(pins, state, v, event):
    after, result = c.step(pins, state, event)
    return [context(state), view(v), event, result, digest(after)], after


def prepared(pins, state, proof):
    v, event, votes = fixed(proof, 3)
    body, after = ballot(pins, state, v, event)
    c.group(pins, SEATS, 3, "26/prepare", body, votes)
    return body, after


def verify(pins, chain):
    need(type(chain) is list and len(chain) <= MAX)
    state = c.genesis(pins)
    for entry in chain:
        proof, commits = fixed(entry, 2)
        body, state = prepared(pins, state, proof)
        c.group(pins, SEATS, 3, "26/commit", body, commits)
    return state


def required(pins, state, v, reports):
    if view(v) == 0:
        need(reports == [])
        return None
    need(type(reports) is list and 3 <= len(reports) <= 4)
    seen, values = set(), {}
    for report in reports:
        who, proof, sig = fixed(report, 3)
        need(who in set(SEATS) and who not in seen)
        seen.add(who)
        c.check(pins[who], "26/report", [context(state), v, proof], sig)
        if proof is not None:
            prepared(pins, state, proof)
            prior, event, _ = proof
            need(prior < v and wire(values.get(prior, event)) == wire(event))
            values[prior] = event
    return values[max(values)] if values else None


def proposal(pins, state, v, reports, event):
    carry = required(pins, state, v, reports)
    need(carry is None or wire(carry) == wire(event))
    body, _ = ballot(pins, state, v, event)
    return [body, digest(reports)]


def vacant():
    return dict(floor=0, highest=None, report=None, propose=None, prepare=None, commit=None)


def provision(folder, name, pins):
    # Only a new enrolment creates a journal. Serving never creates missing state.
    path = folder / "journal.db"
    path.touch(mode=0o600, exist_ok=False)
    db = sqlite3.connect(path)
    try:
        with db:
            db.execute("CREATE TABLE log(id INTEGER PRIMARY KEY CHECK(id=1), record BLOB)")
            db.execute("INSERT INTO log VALUES(1,?)", (wire([name, c.anchor(pins), [], vacant()]),))
    finally:
        db.close()


class Voter:
    def __init__(self, folder, name, key, pins):
        need(name in set(SEATS) and key.public_key().public_bytes_raw().hex() == pins[name])
        self.name, self.pins, self.key = name, pins, key
        self.db = sqlite3.connect((folder / "journal.db").resolve().as_uri()+"?mode=rw", uri=True)
        self.db.execute("PRAGMA synchronous=FULL")
        self.load()

    def load(self):
        record, = self.db.execute("SELECT record FROM log WHERE id=1").fetchone()
        name, root, chain, row = fixed(json.loads(record), 4)
        need(name == self.name and root == c.anchor(self.pins) and set(row) == set(vacant()))
        state = verify(self.pins, chain)
        for key in ("highest", "report"):
            if row[key] is not None:
                prepared(self.pins, state, row[key])
                need(row[key][0] <= view(row["floor"]))
        return chain, row, state

    def handle(self, request):
        op, chain, arg = fixed(request, 3)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            saved, row, state = self.load()
            if op == "inspect":
                c.hex32(arg)
                need(chain == [])
                return [saved, row["floor"], c.sign(self.key, "26/inspect",
                        [arg, digest(saved), row["floor"]])]
            after = verify(self.pins, chain)
            need(len(chain) >= len(saved) and verify(self.pins, chain[:len(saved)]) == state)
            if len(chain) > len(saved):
                # Only a verified final decision may retire a position's locks.
                row = vacant()
            state = after
            if op == "learn":
                need(arg is None)
                body = state[:3]
            elif op == "checkpoint":
                need(chain and wire(chain[-1][0][1]) == wire(["request", *fixed(arg, 2)]))
                body = [state, arg]
            else:
                need(len(chain) < MAX)
                body = self.transition(op, state, row, arg)
            self.db.execute("UPDATE log SET record=? WHERE id=1",
                            (wire([self.name, state[0], chain, row]),))
        # The transaction exits successfully before the vote is signed.
        role = "checkpoint" if op == "checkpoint" else "26/" + op
        sig = c.sign(self.key, role, body)
        if op == "report":
            return [self.name, body[-1], sig]
        return [self.name, sig]

    def transition(self, op, state, row, arg):
        pins = self.pins
        if op == "report":
            v = view(arg)
            need(v >= row["floor"] and v > 0)
            if v > row["floor"]:
                row.update(floor=v, report=row["highest"], propose=None, prepare=None, commit=None)
            return [context(state), v, row["report"]]
        if op == "commit":
            body, _ = prepared(pins, state, arg)
            need(arg[0] == row["floor"])
            row["highest"] = arg
        else:
            need(op in ("propose", "prepare"))
            v, reports, event, sig = fixed(arg, 4)
            need(view(v) == row["floor"])
            leader = SEATS[v % 4]
            envelope = proposal(pins, state, v, reports, event)
            if op == "propose":
                need(sig is None and self.name == leader)
                body = envelope
            else:
                c.check(pins[leader], "26/propose", envelope, sig)
                body = envelope[0]
        need(row[op] in (None, digest(body)))
        row[op] = digest(body)
        return body
