"""One private budget across anonymous encounters. No network or shared database."""
from contextlib import contextmanager
from pathlib import Path
import re
import sqlite3

TILE = re.compile(r"[0-3]{64}")
LABEL = re.compile(r"[0-9a-f]{32}")


def valid(tile):
    return type(tile) is str and TILE.fullmatch(tile) is not None


def create(path, inventory, *, gross, advance):
    """Explicit local setup, never called by an incoming message or by recovery."""
    if (type(gross) is not int or not 0 <= gross <= len(inventory)
            or type(advance) is not int or advance not in (0, 1)
            or not all(valid(tile) for tile in inventory) or len(set(inventory)) != len(inventory)):
        raise ValueError("Invalid local inventory or limits")
    p = Path(path)
    p.touch(exist_ok=False, mode=0o600)
    db = sqlite3.connect(p)
    try:
        with db:
            db.executescript("""
                CREATE TABLE limits (gross INTEGER, advance INTEGER);
                CREATE TABLE exchange (label TEXT PRIMARY KEY, first INTEGER,
                    sent INTEGER DEFAULT 0, kept INTEGER DEFAULT 0, stopped INTEGER DEFAULT 0);
                CREATE TABLE own (tile TEXT PRIMARY KEY, released INTEGER DEFAULT 0);
                CREATE TABLE received (tile TEXT PRIMARY KEY);
            """)
            db.execute("INSERT INTO limits VALUES (?,?)", (gross, advance))
            db.executemany("INSERT INTO own(tile) VALUES (?)", [(t,) for t in inventory])
    finally:
        db.close()


class Local:
    def __init__(self, path, hook=lambda position: None):
        self.path = Path(path).resolve()
        self.hook = hook

    @contextmanager
    def tx(self):
        # Missing or stale state must never be replaced automatically.
        db = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=5)
        try:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            yield db
            self.hook("before commit")
            db.commit()
            self.hook("after commit")
        finally:
            db.close()

    def start(self, label, *, first):
        # A deliberate local choice of role, never a peer instruction.
        if type(label) is not str or not LABEL.fullmatch(label) or type(first) is not bool:
            return False
        with self.tx() as db:
            return db.execute("INSERT OR IGNORE INTO exchange(label,first) VALUES(?,?)",
                              (label, first)).rowcount == 1

    def stop(self, label):
        with self.tx() as db:
            db.execute("UPDATE exchange SET stopped=1 WHERE label=?", (label,))

    @staticmethod
    def limits(db):
        gross, advance = db.execute("SELECT gross,advance FROM limits").fetchone()
        used, leading = db.execute("""
            SELECT COALESCE(SUM(sent),0),COALESCE(SUM(MAX(sent-kept,0)),0) FROM exchange
        """).fetchone()
        return gross, advance, used, leading

    def totals(self):
        with self.tx() as db:
            _, _, used, leading = self.limits(db)
            kept = db.execute("SELECT COUNT(*) FROM received").fetchone()[0]
            return used, leading, kept

    def release(self, label, turn, tile, *, consent):
        """Charge before returning any payload. A failed or uncertain handoff costs the slot."""
        if consent is not True or type(turn) is not int or not valid(tile):
            return None
        with self.tx() as db:
            row = db.execute("SELECT first,sent,kept FROM exchange WHERE label=? AND stopped=0",
                             (label,)).fetchone()
            if not row:
                return None
            first, sent, kept = row
            if turn != sent + kept or (turn % 2 == 0) != bool(first):
                return None
            gross, advance, used, leading = self.limits(db)
            if used >= gross or leading + int(sent == kept) > advance:
                return None
            changed = db.execute("UPDATE own SET released=1 WHERE tile=? AND released=0", (tile,))
            if changed.rowcount != 1:
                return None
            db.execute("UPDATE exchange SET sent=sent+1 WHERE label=?", (label,))
        return (label, turn, tile)

    def keep(self, label, packet, *, useful):
        """The local recipient inspects the exact tile and explicitly chooses to keep it."""
        if useful is not True or type(packet) is not tuple or len(packet) != 3:
            return False
        source, turn, tile = packet
        if type(source) is not str or source != label or type(turn) is not int or not valid(tile):
            return False
        with self.tx() as db:
            row = db.execute("SELECT first,sent,kept FROM exchange WHERE label=? AND stopped=0",
                             (label,)).fetchone()
            if not row:
                return False
            first, sent, kept = row
            if turn != sent + kept or (turn % 2 == 0) == bool(first):
                return False
            if db.execute("SELECT 1 FROM own WHERE tile=?", (tile,)).fetchone():
                return False
            if db.execute("INSERT OR IGNORE INTO received(tile) VALUES(?)", (tile,)).rowcount != 1:
                return False
            db.execute("UPDATE exchange SET kept=kept+1 WHERE label=?", (label,))
        return True
