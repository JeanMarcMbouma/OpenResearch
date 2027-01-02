"""One local research process per seat. Trusted test driver controls fault mode."""
import json
import sqlite3
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from history import Refused, digest, propose, ready, require, signed, verify, wire


def respond(message):
    chain, request = message
    state = verify(pins, chain)
    if request == ["ready"]:
        role, body = "ready", ready(state)
        slot = state["height"]
    else:
        role = "vote"
        body, _ = propose(pins, state, request)
        slot = state["height"] + 1
    require(seat in set(state["roster"]))
    if not dishonest:
        # Serialize competing requests. No signature leaves before commit.
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT OR IGNORE INTO locks VALUES (?,?,?,?)",
                       (role, slot, digest(body), wire([chain, request])))
            stored, = db.execute("SELECT id FROM locks WHERE role=? AND slot=?",
                                 (role, slot)).fetchone()
            require(stored == digest(body))
    return [seat, signed(key, role, body)]


if __name__ == "__main__":
    seat, secret, pins, dishonest = json.loads(sys.stdin.readline())
    key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(secret))
    require(key.public_key().public_bytes_raw().hex() == pins[seat])
    db = sqlite3.connect(sys.argv[1])
    db.execute("PRAGMA synchronous=FULL")
    db.execute("CREATE TABLE IF NOT EXISTS locks(role,slot,id,evidence,PRIMARY KEY(role,slot))")
    for line in sys.stdin:
        try:
            response = respond(json.loads(line))
        except Refused:
            response = None
        print(json.dumps(response), flush=True)
