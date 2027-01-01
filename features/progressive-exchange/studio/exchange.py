"""Offline Pattern Studio. One local inventory and one nonrenewing risk allowance."""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import json
import os
import re
import secrets
import sqlite3
from layouts import check_job, verify


class Refused(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Refused(message)


def valid(tile):
    return (type(tile) is str and re.fullmatch("[0-3]{64}", tile) is not None
            and len(set(tile)) >= 2)


def new_label():
    return secrets.token_hex(16)


def encode(label, turn, tile, tag="MUG1"):
    return f"{tag} {label} {turn} {tile}\n".encode("ascii")


def decode(data, tag="MUG1"):
    match = re.fullmatch(tag.encode("ascii") + rb" ([0-9a-f]{32}) ([0-5]) ([0-3]{64})\n", data)
    require(match, "Expected one unchanged Pattern Studio file.")
    label, turn, tile = (part.decode("ascii") for part in match.groups())
    require(valid(tile), "A flat colour is not a pattern.")
    return label, int(turn), tile


def packet(path, tag="MUG1"):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "Select a regular pattern file.")
    with path.open("rb") as file:
        return decode(file.read(128),tag)


def write_once(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    with os.fdopen(fd, "wb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def connect(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw", uri=True, timeout=5)
    db.execute("PRAGMA synchronous=FULL")
    return db


def create(path, tiles, cap=3, lead=True, risk_last=False, *, jobs=None):
    require(len(tiles) == 3 and all(valid(t) for t in tiles) and len(set(tiles)) == 3,
            "Choose three different patterns, each with at least two colours.")
    require(type(cap) is int and 0 <= cap <= 3 and type(lead) is type(risk_last) is bool,
            "Choose your limits before starting.")
    if jobs is not None:
        require(type(jobs) is list and len(jobs)==3, "Three separate paper jobs required.")
        for job in jobs:
            check_job(job)
        require(len({tuple(sorted(j["lengths"])) for j in jobs})==3, "Supply different jobs.")
    record = dict(rev=0, jobs=jobs, tag="CUT1" if jobs else "MUG1", inventory=list(tiles), cap=cap, lead=lead, risk_last=risk_last,
                  sent=[], kept=[], active=None, closed=[], abandoned=0)
    p = Path(path)
    p.touch(mode=0o600, exist_ok=False)
    db = connect(p)
    try:
        with db:
            db.execute("CREATE TABLE studio(id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL)")
            db.execute("INSERT INTO studio VALUES(1,?)", (json.dumps(record),))
    finally:
        db.close()


@dataclass(frozen=True)
class Proposal:
    rev: int
    label: str
    turn: int
    tile: str
    index: int = -1
    source: str = ""


def outgoing(state, index, label):
    stock = state["inventory"]
    require(type(index) is int and 0 <= index < 3, "Choose one tile.")
    tile = stock[index]
    if state["jobs"]:
        require(index==len(state["sent"]), "Release plans in job order.")
    require(tile not in state["sent"], "That tile has already been charged.")
    require(len(state["sent"]) < state["cap"], "Your total limit has been reached.")
    a = state["active"]
    if a:
        require(label == a["label"], "The exchange has changed.")
        require(a["sent"] - a["kept"] == int(a["first"]) - 1, "Wait for a useful return.")
    else:
        require(label not in state["closed"], "This exchange has ended.")
        a = dict(label=label, first=True, sent=0, kept=0)
    require(len(state["kept"]) < 3 or a["kept"] > a["sent"],
            "All three bands are filled. No new advance is possible.")
    require(state["abandoned"] + int(a["sent"] == a["kept"]) <= int(state["lead"]),
            "Receive first. No unmatched release is available.")
    if len(state["sent"]) == 2 and a["kept"] < 3:
        require(state["risk_last"], "Final tile protected. You can stop and keep your work.")
    return Proposal(state["rev"], label, a["sent"] + a["kept"], tile, index)


def incoming(state, path):
    require(len(state["kept"]) < 3, "All three bands are filled. Save your PNG.")
    label, turn, tile = packet(path, state["tag"])
    a = state["active"]
    if not a:
        require(label not in state["closed"] and turn == 0, "Expected a new first tile.")
    else:
        require(a["label"] == label and turn == a["sent"] + a["kept"],
                "Wrong exchange or turn. No tile kept.")
        require(a["sent"] - a["kept"] == int(a["first"]), "It is your turn to decide.")
    require(tile not in state["inventory"] and tile not in state["kept"],
            "You already have this exact pattern.")
    if state["jobs"]:
        try:
            verify(state["jobs"][len(state["kept"])], tile)
        except ValueError as exc:
            raise Refused(str(exc)) from exc
    return Proposal(state["rev"], label, turn, tile, source=str(Path(path).absolute()))


class Store:
    def __init__(self, path, hook=lambda label: None):
        self.path = Path(path).absolute()
        self.hook = hook

    @contextmanager
    def _transaction(self, update=False, releasing=False):
        db = connect(self.path)
        try:
            db.execute("BEGIN IMMEDIATE" if update else "BEGIN")
            row = db.execute("SELECT data FROM studio WHERE id=1").fetchone()
            require(row, "No local record. Stop and check your history.")
            state = json.loads(row[0])
            yield state
            if update:
                state["rev"] += 1
                db.execute("UPDATE studio SET data=? WHERE id=1", (json.dumps(state),))
            if releasing:
                self.hook("before commit")
            db.commit()
            if releasing:
                self.hook("after commit")
        finally:
            db.close()

    def snapshot(self):
        with self._transaction() as state:
            return state

    def plan(self, index):
        s = self.snapshot()
        return outgoing(s, index, s["active"]["label"] if s["active"] else new_label())

    def release(self, proposal, path, *, consent=False):
        require(consent is True and type(proposal) is Proposal, "Review and approve this release.")
        require(not Path(path).exists(), "Choose a new filename. No overwrite is allowed.")
        p = proposal
        require(re.fullmatch("[a-f0-9]{32}", p.label), "Invalid encounter.")
        with self._transaction(True, True) as state:
            require(outgoing(state, p.index, p.label) == p, "Review again. Your record changed.")
            if not state["active"]:
                state["active"] = dict(label=p.label, first=True, sent=0, kept=0)
            a = state["active"]
            a["sent"] += 1
            a["last"] = [p.turn, p.tile]
            state["sent"].append(p.tile)
        # Commit is the decision point. Never roll back on output failure.
        write_once(path, encode(p.label, p.turn, p.tile, state["tag"]))
        self.hook("after export")

    def save_again(self, expected_rev, path, *, consent=False):
        require(consent is True, "Confirm copying this exact prior release.")
        with self._transaction() as s:
            a = s["active"]
            require(s["rev"] == expected_rev and a and "last" in a,
                    "No current release to save again.")
            data = encode(a["label"], *a["last"], tag=s["tag"])
        write_once(path, data)

    def inspect(self, path):
        return incoming(self.snapshot(), path)

    def keep(self, proposal, *, consent=False):
        require(consent is True and type(proposal) is Proposal, "Decide whether the tile is useful.")
        p = proposal
        with self._transaction(True) as s:
            require(incoming(s, p.source) == p, "The file or the exchange changed. Review again.")
            if not s["active"]:
                s["active"] = dict(label=p.label, first=False, sent=0, kept=0)
            s["active"]["kept"] += 1
            s["kept"].append(p.tile)

    def stop(self, expected_rev):
        with self._transaction(True) as s:
            a = s["active"]
            require(a and s["rev"] == expected_rev, "Review the latest exchange before stopping.")
            s["closed"].append(a["label"])
            s["abandoned"] += max(a["sent"] - a["kept"], 0)
            s["active"] = None
