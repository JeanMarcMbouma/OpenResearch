"""Fixed-scope checkpoint lab. The caller supplies an ordered stream, never live records."""
from copy import deepcopy
import hashlib
import json
import re
import secrets
import sqlite3

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.hpke import Suite, KEM, KDF, AEAD

LIMIT = 2**31 - 1
BOX = Suite(KEM.X25519, KDF.HKDF_SHA256, AEAD.AES_256_GCM)


class Refused(ValueError):
    pass


def need(condition):
    if not condition:
        raise Refused("unavailable")


def wire(item):
    return json.dumps(item, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(item):
    return hashlib.sha256(wire(item)).hexdigest()


def fixed(x, n):
    need(type(x) is list and len(x) == n)
    return x


def integer(x, low=0, high=LIMIT):
    need(type(x) is int and low <= x <= high)


def hex32(x):
    need(type(x) is str and re.fullmatch("[a-f0-9]{64}", x))


def anchor(pins):
    need(type(pins) is dict and set(pins) == set("ABCDpqRSXYZ"))
    for v in pins.values():
        hex32(v)
    need(len(set(pins.values())) == len(pins))
    return digest(["agency25", pins])


def sign(key, role, item):
    return key.sign(wire(["CCS25", role, item])).hex()


def check(pin, role, item, signature):
    need(type(signature) is str and re.fullmatch("[a-f0-9]{128}", signature))
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(pin)).verify(
            bytes.fromhex(signature), wire(["CCS25", role, item]))
    except InvalidSignature as exc:
        raise Refused() from exc


def group(pins, seats, count, role, item, votes):
    need(type(votes) is list and count <= len(votes) <= len(seats))
    seen = set()
    for vote in votes:
        who, proof = fixed(vote, 2)
        need(type(who) is str and who in set(seats) and who not in seen)
        check(pins[who], role, item, proof)
        seen.add(who)


def genesis(pins):
    return [anchor(pins), 0, "0"*64, 1, 0, ["R", 1, 0, "-"], ["open"]*3,
            [1, 1], [[0, "-", "none"], [0, "-", "none"]]]


def validate_request(pins, request):
    cmd, sig = fixed(request, 2)
    root, who, gen, seq, nonce, recipient, supplier_nonce = fixed(cmd, 7)
    need(root == anchor(pins) and who in ("R", "S"))
    integer(gen, 1)
    need((who, gen) in (("R", 1), ("S", 2)))
    integer(seq, 1)
    for v in (nonce, recipient, supplier_nonce):
        hex32(v)
    check(pins[who], "request", cmd, sig)
    return cmd


def verify(pins, expected, certificate):
    state, request, votes = fixed(certificate, 3)
    need(wire(request) == wire(expected))
    cmd = validate_request(pins, request)
    root, position, head, policy, frozen, reader, grants, left, last = fixed(state, 9)
    need(root == cmd[0])
    integer(position, 1)
    hex32(head)
    integer(policy, 1, 2)
    integer(frozen, 0, 1)
    need(wire(reader) == wire(cmd[1:4] + [digest(cmd)]))
    for g in fixed(grants, 3):
        need(g in ("open", "used", "stopped"))
    for b in fixed(left, 2):
        integer(b, 0, 1)
    need(left == [1 - (grants[0] == "used") - (grants[2] == "used"),
                  1 - (grants[1] == "used")])
    for item in fixed(last, 2):
        seq, binding, result = fixed(item, 3)
        integer(seq)
        if seq:
            hex32(binding)
            need(result in ("used", "stopped", "denied"))
        else:
            need([binding, result] == ["-", "none"])
    need(sum(row[0] for row in last) + cmd[3] <= position)
    group(pins, "ABCD", 3, "checkpoint", [state, request], votes)
    return deepcopy(state)


def step(pins, before, event):
    """Pure transition for an already ordered input. One in-flight intent per caller."""
    state = deepcopy(before)
    root, position, parent, policy, frozen, reader, grants, left, last = state
    need(root == anchor(pins))
    integer(position, 0, LIMIT-1)
    kind, cmd, sig = fixed(event, 3)
    if kind == "intent":
        scope, caller, seq, op, grant, dest, revision, association = fixed(cmd, 8)
        hex32(association)
        need(scope == root and grant in ("g1", "g2", "g4") and op in ("stop", "use"))
        index = ("g1", "g2", "g4").index(grant)
        owner = 1 if index == 1 else 0
        need(caller == "pq"[owner] and dest == "d"+grant[1] and revision == "v5")
        integer(seq, 1)
        need(seq == last[owner][0] + 1)
        check(pins[caller], kind, cmd, sig)
        outcome = "denied"
        if grants[index] == "open":
            if op == "stop":
                grants[index] = outcome = "stopped"
            elif policy == 1 and frozen == 0 and left[owner]:
                grants[index] = outcome = "used"
                left[owner] -= 1
        last[owner] = [seq, digest(cmd), outcome]
    elif kind == "govern":
        scope, prior, height, action = fixed(cmd, 4)
        integer(height)
        need([scope, prior, height] == [root, parent, position])
        group(pins, "XYZ", 2, kind, cmd, sig)
        if action == "freeze" and not frozen:
            state[4] = 1
        elif action == "restrict" and policy == 1:
            state[3] = 2
        elif action == "rotate" and reader[0] == "R":
            state[5] = ["S", 2, 0, "-"]
        else:
            raise Refused()
        outcome = action
    elif kind == "request":
        validate_request(pins, [cmd, sig])
        need(cmd[1:4] == [reader[0], reader[1], reader[2] + 1])
        state[5] = cmd[1:4] + [digest(cmd)]
        outcome = "checkpoint"
    else:
        raise Refused()
    state[1] += 1
    state[2] = digest([parent, state[1], kind, cmd, outcome, state[3:]])
    return state, outcome


def replay(pins, events, base=None):
    state = genesis(pins) if base is None else deepcopy(base)
    for event in events:
        state, _ = step(pins, state, event)
    return state


class Member:
    """Independent state projection of a test stream. No consensus or production key custody."""
    def __init__(self, path, pins, name, key):
        self.pins, self.name, self.key = pins, name, key
        need(name in set("ABCD") and key.public_key().public_bytes_raw().hex() == pins[name])
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS log(n INTEGER PRIMARY KEY, event BLOB);
        CREATE TABLE IF NOT EXISTS audit(n INTEGER PRIMARY KEY, operation TEXT, policy INTEGER,
                                         outcome TEXT, reference TEXT);
        CREATE TABLE IF NOT EXISTS checkpoint(id INTEGER PRIMARY KEY, data BLOB);
        CREATE TABLE IF NOT EXISTS floor(id INTEGER PRIMARY KEY, position INTEGER, head TEXT);
        """)
        self.state = self.rebuild()

    def rebuild(self):
        row = self.db.execute("SELECT data FROM checkpoint WHERE id=1").fetchone()
        if row:
            cert = json.loads(row[0])
            state = verify(self.pins, cert[1], cert)
        else:
            state = genesis(self.pins)
        for n, data in self.db.execute("SELECT n,event FROM log WHERE n>? ORDER BY n", (state[1],)):
            need(n == state[1]+1)
            state, _ = step(self.pins, state, json.loads(data))
        floor = self.db.execute("SELECT position,head FROM floor WHERE id=1").fetchone()
        need((floor is None and state[1] == 0) or floor == (state[1], state[2]))
        return state

    def apply(self, event):
        after, outcome = step(self.pins, self.state, event)
        with self.db:
            self.db.execute("INSERT INTO log VALUES(?,?)", (after[1], wire(event)))
            self.db.execute("INSERT OR REPLACE INTO floor VALUES(1,?,?)", (after[1], after[2]))
            op = event[1][3] if event[0] == "intent" else event[0]
            self.db.execute("INSERT INTO audit VALUES(?,?,?,?,?)",
                            (after[1], op, after[3], outcome, after[2]))
        self.state = after
        return outcome

    def receipt(self, event):
        need(event[0] == "intent" and event[1][3] == "use")
        row = self.db.execute("SELECT event FROM log WHERE n=?", (self.state[1],)).fetchone()
        need(row and row[0] == wire(event))
        last = self.state[8]["pq".index(event[1][1])]
        need(last[1:] == [digest(event[1]), "used"])
        return [self.name, sign(self.key, "live", [event[1], self.state[1], self.state[2], "used"])]

    def attest(self, request):
        state = self.rebuild()
        need(self.state == state)
        cmd = validate_request(self.pins, request)
        need(state[5] == cmd[1:4] + [digest(cmd)])
        row = self.db.execute("SELECT event FROM log WHERE n=?", (state[1],)).fetchone()
        need(row and json.loads(row[0]) == ["request", *request])
        return [self.name, sign(self.key, "checkpoint", [state, request])]

    def install(self, certificate):
        state = verify(self.pins, certificate[1], certificate)
        need(state == self.state == self.rebuild())
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO checkpoint VALUES(1,?)", (wire(certificate),))
        return [self.name, sign(self.key, "installed", digest(certificate))]

    def prune(self, certificate, acknowledgements):
        group(self.pins, "ABCD", 3, "installed", digest(certificate), acknowledgements)
        row = self.db.execute("SELECT data FROM checkpoint WHERE id=1").fetchone()
        need(row and row[0] == wire(certificate))
        state = verify(self.pins, certificate[1], certificate)
        need(self.rebuild() == self.state)
        with self.db:
            self.db.execute("DELETE FROM log WHERE n<=?", (state[1],))


class Supplier:
    """Local single-owner control. A fresh supplier nonce is mandatory for every release."""
    def __init__(self, pins):
        self.pins = dict(pins)
        self.pending = None

    def begin(self):
        self.pending = secrets.token_hex(32)
        return self.pending

    def send(self, cert):
        _, request, _ = fixed(cert, 3)
        verify(self.pins, request, cert)
        cmd = request[0]
        need(self.pending is not None and cmd[-1] == self.pending)
        self.pending = None
        return BOX.encrypt(wire(cert), X25519PublicKey.from_public_bytes(bytes.fromhex(cmd[-2])),
                           wire(["transfer25", request]))


class Observer:
    def __init__(self, pins, who, key):
        self.pins, self.who, self.key = dict(pins), who, key
        need(who in ("R", "S") and key.public_key().public_bytes_raw().hex() == pins[who])
        self.pending = self.private = None

    def begin(self, generation, sequence, supplier_nonce):
        self.private = X25519PrivateKey.generate()
        cmd = [anchor(self.pins), self.who, generation, sequence, secrets.token_hex(32),
               self.private.public_key().public_bytes_raw().hex(), supplier_nonce]
        self.pending = [cmd, sign(self.key, "request", cmd)]
        return deepcopy(self.pending)

    def receive(self, packet):
        need(self.pending is not None and type(packet) is bytes and len(packet) <= 4096)
        try:
            data = BOX.decrypt(packet, self.private, wire(["transfer25", self.pending]))
            cert = json.loads(data)
            need(wire(cert) == data)
            state = verify(self.pins, self.pending, cert)
        except (ValueError, InvalidTag, RecursionError) as exc:
            raise Refused() from exc
        self.private = self.pending = None
        return state
