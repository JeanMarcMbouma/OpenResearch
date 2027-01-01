"""Offline, one SQLite file per locally chosen attempt. No network listener."""
from dataclasses import dataclass, replace
import json
from pathlib import Path
import re
import sqlite3
import sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "first-contact" / "experiment"))
from buyer import Buyer, encode  # noqa: E402

KEY = re.compile("[0-9a-f]{64}")
SIG = re.compile("[0-9a-f]{128}")
MAX = 999999


def amount_ok(value):
    return type(value) is int and 1 <= value <= MAX


def comparison(pence, budget):
    """Private, conditional arithmetic. No path from here back to the peer."""
    if not amount_ok(pence) or not amount_ok(budget):
        raise ValueError("integer pence required")
    return budget - pence


@dataclass(frozen=True)
class State:
    phase: str = "waiting"
    last: int = 0
    deadline: int = 300
    price: int | None = None


def step(s, action, now, value=None):
    """Internal events only. 'allow' and 'quote' require prior local checks."""
    if s.phase not in ("waiting", "open"):
        return s
    if type(now) is not int or now < s.last:
        return State("unknown", 0, 0)
    if now >= s.deadline:
        return State("expired", 0, 0)
    if action == "stop" or (action == "restart" and s.phase == "waiting"):
        return State("closed", 0, 0)
    if s.phase == "waiting" and action == "allow":
        return State("open", now, now + 60)
    if s.phase == "open" and action == "quote" and amount_ok(value):
        return State("recorded", 0, 0, value)
    return replace(s, last=now)


def request(path, selected_key, *, mode, consent, now, factory=Buyer):
    """Trusted UI entry point. Return the sole pending session and outbound proposal."""
    if mode != "unverified" or consent is not True:
        return None
    if type(selected_key) is not str or not KEY.fullmatch(selected_key):
        return None
    if type(now) is not int or now < 0:
        return None
    b = factory()
    terms = b.proposal(selected_key)
    # Only this local action can create storage. Reserve a fresh file exclusively.
    path = Path(path)
    path.touch(exist_ok=False, mode=0o600)
    conn = sqlite3.connect(path)
    try:
        with conn:
            conn.execute("CREATE TABLE slot (id INTEGER PRIMARY KEY CHECK(id=1),"
                         " phase TEXT, last INTEGER, deadline INTEGER, price INTEGER, terms TEXT)")
            conn.execute("INSERT INTO slot VALUES(1,'waiting',?,?,NULL,?)",
                         (now, now + 300, json.dumps(terms)))
    finally:
        conn.close()
    return b, tuple(terms)


def decode_quote(packet, terms):
    # Already decoded local lab envelope. Only an exact amount and signature are admitted.
    if type(packet) is not list or len(packet) != 2:
        return None
    value, signature = packet
    if not amount_ok(value) or type(signature) is not str or not SIG.fullmatch(signature):
        return None
    try:
        key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(terms[4]))
        key.verify(bytes.fromhex(signature), encode("price", terms, str(value)))
    except (ValueError, InvalidSignature):
        return None
    return value


class Inbox:
    """The trusted clock is sampled inside the serialised decision. Results stay local."""
    def __init__(self, path, clock, interrupt=lambda point: None):
        self.path = Path(path).resolve()
        self.clock = clock
        self.interrupt = interrupt

    def connect(self):
        # No implicit recreation on missing state.
        return sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=5)

    def status(self):
        """Last committed state only. This read cannot open, deliver or refresh a slot."""
        db = None
        try:
            db = self.connect()
            row = db.execute("SELECT phase,last,deadline,price FROM slot WHERE id=1").fetchone()
            return State(*row) if row else State("unknown", 0, 0)
        except sqlite3.Error:
            return State("unknown", 0, 0)
        finally:
            if db:
                db.close()

    def _apply(self, decide):
        db = None
        try:
            db = self.connect()
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT phase,last,deadline,price,terms FROM slot WHERE id=1").fetchone()
            if not row:
                return "unknown", None
            s = State(*row[:4])
            now = self.clock()
            current = step(s, "check", now)
            receipt = None
            if current.phase in ("waiting", "open"):
                new, receipt = decide(current, now, json.loads(row[4]))
            else:
                new = current
            if new != s:
                keep = row[4] if new.phase in ("open", "waiting") else None
                db.execute("UPDATE slot SET phase=?,last=?,deadline=?,price=?,terms=? WHERE id=1",
                           (new.phase, new.last, new.deadline, new.price, keep))
            self.interrupt("before commit")
            db.commit()
            self.interrupt("after commit")
            return new.phase, receipt
        except sqlite3.Error:
            return "unknown", None
        finally:
            if db:
                db.close()

    def allow(self, buyer, ready, consent):
        def decide(s, now, terms):
            if s.phase != "waiting":
                return s, None
            proof = None
            if type(ready) is str and SIG.fullmatch(ready) and consent is True:
                proof = buyer.choose(terms, terms[4], ready, True)
            return step(s, "allow" if proof else "stop", now), proof
        return self._apply(decide)

    def receive(self, packet):
        """The only price input. The returned state is a local observation, never a reply."""
        def decide(s, now, terms):
            value = decode_quote(packet, terms) if s.phase == "open" else None
            return step(s, "quote", now, value), None
        return self._apply(decide)[0]

    def stop(self):
        return self._apply(lambda s, now, t: (step(s, "stop", now), None))[0]

    def recover(self):
        return self._apply(lambda s, now, t: (step(s, "restart", now), None))[0]
