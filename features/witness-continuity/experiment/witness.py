"""Fixed-roster witness. Verifies a single transition and persists one compact head."""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "distributed-lab" / "experiment"))
import transport
import voting
from voting import SEATS, c, digest, fixed, need, wire

NAMES = "JKLM"
LARGE = "JKLMNUV"
VOTE, OBSERVE = "27/advance", "27/observe"


def threshold(witnesses):
    # These are distinct trust roots at enrolment. Never infer a threshold from replies.
    need(type(witnesses) is dict)
    if set(witnesses) == set(NAMES):
        return 3
    need(set(witnesses) == set(LARGE))
    return 5


def scope(pins, witnesses):
    count = threshold(witnesses)
    for public in witnesses.values():
        c.hex32(public)
    need(len(set(witnesses.values())) == len(witnesses) and set(pins.values()).isdisjoint(witnesses.values()))
    return digest(["CCS/27", c.anchor(pins), witnesses, count])


def stamp(domain, state):
    return [domain, state[1], digest(state)]


def encode(head):
    root, pos, tag = fixed(head, 3)
    c.hex32(root)
    c.integer(pos)
    c.hex32(tag)
    return bytes.fromhex(root) + pos.to_bytes(8, "big") + bytes.fromhex(tag)


def decode(blob):
    need(type(blob) is bytes and len(blob) == 72)
    head = [blob[:32].hex(), int.from_bytes(blob[32:40], "big"), blob[40:].hex()]
    need(encode(head) == blob)
    return head


def verify_votes(witnesses, head, votes):
    encode(head)
    c.group(witnesses, witnesses, threshold(witnesses), VOTE, head, votes)


def provision(folder, pins, witnesses):
    path = folder / "head.db"
    path.touch(mode=0o600, exist_ok=False)
    initial = stamp(scope(pins, witnesses), c.genesis(pins))
    db = sqlite3.connect(path)
    try:
        with db:
            db.execute("CREATE TABLE current(id INTEGER PRIMARY KEY CHECK(id=1), body BLOB NOT NULL)")
            db.execute("INSERT INTO current VALUES(1,?)", (encode(initial),))
    finally:
        db.close()


class Witness:
    def __init__(self, folder, name, key, pins, witnesses):
        self.domain = scope(pins, witnesses)
        need(name in witnesses and key.public_key().public_bytes_raw().hex() == witnesses[name])
        self.name, self.key = name, key
        self.pins, self.witnesses = pins, witnesses
        path = (folder / "head.db").resolve().as_uri()
        self.db = sqlite3.connect(path + "?mode=rw", uri=True)
        self.db.execute("PRAGMA synchronous=FULL")
        self.current()

    def current(self):
        row = self.db.execute("SELECT body FROM current WHERE id=1").fetchone()
        need(row is not None)
        head = decode(row[0])
        need(head[0] == self.domain)
        return head

    def validate(self, packet):
        before, previous, entry, learned = fixed(packet, 4)
        fixed(before, 9)
        c.integer(before[1])
        parent = stamp(self.domain, before)
        if before[1] == 0:
            need(previous == [] and wire(before) == wire(c.genesis(self.pins)))
        else:
            verify_votes(self.witnesses, parent, previous)
        proof, commits = fixed(entry, 2)
        # Recompute the policy, caller signature and exact decision from the certified parent.
        body, after = voting.prepared(self.pins, before, proof)
        c.group(self.pins, SEATS, 3, "26/commit", body, commits)
        c.group(self.pins, SEATS, 3, "26/learn", after[:3], learned)
        return parent, stamp(self.domain, after)

    def handle(self, request):
        op, packet = fixed(request, 2)
        if op == "observe":
            c.hex32(packet)
            head = self.current()
            return [self.name, head, c.sign(self.key, OBSERVE, [packet, head])]
        need(op == "advance")
        parent, child = self.validate(packet)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            saved = self.current()
            if saved != child:
                # A certified parent can supersede an incompatible *partial* vote.
                # Sign only at a strictly higher position, never again at the old one.
                # For position zero require the exact provisioned genesis.
                need(saved == parent or (parent[1] > 0 and saved[1] <= parent[1]))
                self.db.execute("UPDATE current SET body=? WHERE id=1", (encode(child),))
        # Sign only after durable commit. Repeating the same decision repairs lost replies.
        return [self.name, c.sign(self.key, VOTE, child)]


if __name__ == "__main__":
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key

    folder = Path(sys.argv[1])
    name, pins, witnesses, certs, port = json.loads((folder / "setup.json").read_bytes())
    need(set(witnesses) == set(NAMES))
    key = Key.from_private_bytes((folder / "witness.key").read_bytes())
    service = Witness(folder, name, key, pins, witnesses)
    transport.server(folder, SEATS[NAMES.index(name)], certs, "127.0.0.1", port,
                     service.handle, lambda p: print("ready", p, flush=True))
