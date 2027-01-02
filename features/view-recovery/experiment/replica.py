"""A local signing worker. No protected record access. Test clock advances via a local event."""
import json
import sqlite3
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from protocol import (Refused, check, context, digest, leader, number, policy,
                      prepared, proposal, reports_for, require, signed, vector, verify, wire)


def transition(state, row, event):
    action, view, arg = vector(event, 3)
    number(view)
    require(seat in set(state["roster"]))
    if state["waiting"]:
        require(action == "ready" and view == 0 and arg is None)
        row["installed"] = digest(state)
        return "ready", policy.ready(state)
    if action in ("timeout", "catchup"):
        require(view > 0 and view >= row["floor"])
        if action == "timeout":
            require(arg is None and view <= row["floor"] + 1)
        else:
            reports_for(pins, state, view, arg, minimum=2)
        if view > row["floor"]:
            # Freeze the report exactly once, before any vote for this view.
            row.update(floor=view, reported=row["highest"], prepare=None,
                       commit=None, proposal=None)
        return "report", [context(state), view, row["reported"]]

    require(view == row["floor"])
    if action == "propose":
        reports, request = vector(arg, 2)
        require(seat == leader(state, view))
        body = proposal(pins, state, view, reports, request)
    elif action == "prepare":
        reports, request, signature = vector(arg, 3)
        envelope = proposal(pins, state, view, reports, request)
        check(pins[leader(state, view)], "23/propose", envelope, signature)
        body = envelope[0]
    elif action == "commit":
        body, _ = prepared(pins, state, arg)
        require(arg[0] == view)
        # Three prepares imply that honest signers validated the proposal.
        # Even a non-preparer can learn this proof and commit the unique value.
        row["highest"] = arg
    else:
        raise Refused()
    field = "proposal" if action == "propose" else action
    require(row[field] in (None, digest(body)))
    row[field] = digest(body)
    return action, body


def respond(message):
    chain, event = vector(message, 2)
    state = verify(pins, chain)
    if "R" in pins and type(event) is list and event[:1] in (["export"], ["poll"]):
        from recovery import answer
        result = db.execute("SELECT record FROM journal WHERE id='final'").fetchone()
        saved = json.loads(result[0]) if result else []
        return answer(pins, seat, key, saved, event)
    if event == ["learn", 0, None] or event == ["lookup", 0, None]:
        require(not state["waiting"] and seat in set(state["roster"]))
        with db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute("SELECT record FROM journal WHERE id='final'").fetchone()
            saved = json.loads(old[0]) if old else []
            saved_state = verify(pins, saved)
            if event[0] == "lookup":
                # A local evidence retrieval control for the harness only.
                return saved
            require(len(chain) >= len(saved))
            require(verify(pins, chain[:len(saved)]) == saved_state)
            db.execute("INSERT OR REPLACE INTO journal VALUES ('final', ?)", (wire(chain),))
        return state["head"]
    slot = state["height"] + 1
    # Installation has its own record separate from the next decision slot.
    key_id = ("install" if state["waiting"] else "slot") + str(slot)
    with db:
        db.execute("BEGIN IMMEDIATE")
        saved = db.execute("SELECT record FROM journal WHERE id='final'").fetchone()
        if saved:
            prefix = json.loads(saved[0])
            require(len(chain) >= len(prefix))
            require(verify(pins, chain[:len(prefix)]) == verify(pins, prefix))
        result = db.execute("SELECT record FROM journal WHERE id=?", (key_id,)).fetchone()
        row = json.loads(result[0]) if result else dict(
            scope=context(state), floor=0, highest=None, reported=None,
            prepare=None, commit=None, proposal=None)
        require(row["scope"] == context(state))
        role, body = transition(state, row, event)
        if role == "ready":
            row["chain"] = chain
        db.execute("INSERT OR REPLACE INTO journal VALUES (?,?)", (key_id, wire(row)))
    signature = signed(key, "23/" + role, body)
    if role == "report":
        return [seat, body[-1], signature]
    return [seat, signature]


if __name__ == "__main__":
    seat, secret, pins = json.loads(sys.stdin.readline())
    key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(secret))
    require(key.public_key().public_bytes_raw().hex() == pins[seat])
    db = sqlite3.connect(sys.argv[1])
    db.execute("PRAGMA synchronous=FULL")
    db.execute("CREATE TABLE IF NOT EXISTS journal(id TEXT PRIMARY KEY, record BLOB)")
    for line in sys.stdin:
        try:
            reply = respond(json.loads(line))
        except Refused:
            reply = None
        print(json.dumps(reply), flush=True)
