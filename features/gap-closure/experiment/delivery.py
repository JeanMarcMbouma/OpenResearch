"""Synthetic resource-side, at-most-once release tests. No network or real identities."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import multiprocessing
import os
from pathlib import Path
import re
import secrets
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

NO = b"UNAVAILABLE\n"
FRAME = b"CCS/0.1 CASE-STATUS/1 C-0001\n"
OK = {b"STATUS RECEIVED\n", b"STATUS IN_REVIEW\n", b"STATUS DECIDED\n"}
# Lab roles. The application receives only a closure that accepts a reference.
ISSUER, RESOURCE = (Ed25519PrivateKey.generate() for _ in range(2))
BINDING = ("agency-a", "resident", "case-service", "session-1", "channel-1", "high", 2)
START, END = 100, 150


def wire(*values):
    return json.dumps(values, separators=(",", ":"), ensure_ascii=True).encode()


def issue(binding):
    return ISSUER.sign(wire("binding", binding, START, END))


def connect(root):
    db = sqlite3.connect(root / "resource.db", timeout=5, isolation_level=None)
    db.execute("ATTACH DATABASE ? AS guard", (str(root / "guard.db"),))
    return db


def seed(root):
    with closing(connect(root)) as db:
        db.executescript("""
            CREATE TABLE cases(tenant,ref,owner,revision,status,private_note,PRIMARY KEY(tenant,ref));
            INSERT INTO cases VALUES ('agency-a','C-0001','resident',5,'IN_REVIEW','never return'),
                                     ('agency-b','C-0001','elsewhere',8,'DECIDED','other tenant');
            CREATE TABLE grants(id PRIMARY KEY, tenant,principal,service,session,destination,
                assurance,generation,ref,revision,policy,state);
            CREATE TABLE account(tenant,principal,generation,frozen,policy,remaining,stamp,
                PRIMARY KEY(tenant,principal));
            INSERT INTO account VALUES ('agency-a','resident',2,0,7,2,'start');
            CREATE TABLE guard.floor(stamp);
            INSERT INTO guard.floor VALUES ('start');
            CREATE TABLE guard.events(id PRIMARY KEY,operation,policy,outcome,event UNIQUE);
        """)
        for i in (1, 2, 3):
            binding = BINDING[:3] + (f"session-{i}", f"channel-{i}") + BINDING[5:]
            db.execute("INSERT INTO grants VALUES(?,?,?,?,?,?,?,?,'C-0001',5,7,'open')",
                       (f"opaque-{i}", *binding))


def release(root, frame, binding, proof, clock, *, crash=False):
    """Original local control. Never used as fallback for the joined test."""
    return protected(root, frame, binding, proof, clock, lambda *args: True, crash=crash)


def protected(root, frame, binding, proof, clock, consume, *, crash=False):
    """The platform supplies everything except the frame. The return is internal."""
    if type(frame) is not bytes or len(frame) != 29:
        return NO
    match = re.fullmatch(rb"CCS/0\.1 CASE-STATUS/1 (C-[0-9]{4})\n", frame)
    if not match:
        return NO
    try:
        ISSUER.public_key().verify(proof, wire("binding", binding, START, END))
        with closing(connect(root)) as db:
            # All refusals here close the connection without committing staged changes.
            db.execute("BEGIN IMMEDIATE")
            now = clock()
            if type(now) is not int or not START <= now < END:
                return NO
            rows = db.execute("""
                SELECT g.id,c.status FROM grants g
                JOIN cases c ON c.tenant=g.tenant AND c.ref=g.ref AND c.owner=g.principal
                JOIN account a ON a.tenant=g.tenant AND a.principal=g.principal
                WHERE (g.tenant,g.principal,g.service,g.session,g.destination,g.assurance,
                       g.generation,g.ref)=(?,?,?,?,?,?,?,?)
                  AND g.revision=c.revision AND g.generation=a.generation AND a.frozen=0
                  AND g.policy=a.policy AND a.policy=7 AND g.state='open' AND a.remaining>0
                  AND (SELECT COUNT(*) FROM guard.floor)=1
                  AND a.stamp=(SELECT stamp FROM guard.floor)
                LIMIT 2""", (*binding, match[1].decode())).fetchall()
            if len(rows) != 1 or rows[0][1] not in ("RECEIVED", "IN_REVIEW", "DECIDED"):
                return NO
            grant, status = rows[0]
            event = secrets.token_hex(16)
            db.execute("UPDATE grants SET state='used' WHERE id=?", (grant,))
            db.execute("UPDATE account SET remaining=remaining-1,stamp=? WHERE tenant=? AND principal=?",
                       (event, *binding[:2]))
            db.execute("UPDATE guard.floor SET stamp=?", (event,))
            db.execute("INSERT INTO guard.events VALUES(?,'status',7,'approved',?)", (grant, event))
            if consume(grant, binding, frame, event) is not True:
                return NO
            # The fixture allows zero clock ticks between the two samples.
            end = clock()
            if type(end) is not int or end != now:
                return NO
            db.execute("COMMIT")
            if crash:
                os._exit(74)  # Lab child only. No reply has left the authority.
            return b"STATUS " + status.encode() + b"\n"
    except (sqlite3.Error, InvalidSignature, TypeError, ValueError):
        return NO


def exchange(root, binding, proof, nonce, frame):
    """Synthetic authority side of an already authenticated internal exchange."""
    result = release(root, frame, binding, proof, lambda: START)
    signature = RESOURCE.sign(wire("reply", binding, nonce, frame.hex(), result.hex()))
    return result, signature


def accept(binding, nonce, frame, result, signature):
    if result not in OK:
        return NO
    try:
        RESOURCE.public_key().verify(signature, wire("reply", binding, nonce, frame.hex(), result.hex()))
    except InvalidSignature:
        return NO
    return result


def bind(root, binding=BINDING):
    """Simulated platform-supplied channel. Caller chooses only the case reference."""
    proof = issue(binding)

    def status(reference):
        if type(reference) is not str or not re.fullmatch("C-[0-9]{4}", reference):
            return NO
        frame = b"CCS/0.1 CASE-STATUS/1 " + reference.encode() + b"\n"
        nonce = secrets.token_hex(16)
        result, signature = exchange(root, binding, proof, nonce, frame)
        return accept(binding, nonce, frame, result, signature)

    return status


def state(root):
    with closing(connect(root)) as db:
        return db.execute("""SELECT remaining,(SELECT COUNT(*) FROM grants WHERE state='used'),
                         (SELECT COUNT(*) FROM guard.events) FROM account""").fetchone()


def inspect_attempt(root, grant):
    """Privileged test observation only. No automatic retry or data return."""
    with closing(connect(root)) as db:
        row = db.execute("SELECT outcome FROM guard.events WHERE id=?", (grant,)).fetchone()
    return "approved, delivery unknown" if row else "unknown"


def interrupted(root):
    release(root, FRAME, BINDING, issue(BINDING), lambda: START, crash=True)


def tests(root):
    seed(root)
    normal = bind(root)
    proof = issue(BINDING)
    for bad in (FRAME + b" ", FRAME[:-1], FRAME + FRAME, FRAME.replace(b"0.1", b"0.2"),
                FRAME.replace(b"CASE-STATUS", b"CASE-EXPORT"), b"PAY", b"LIST", None):
        assert release(root, bad, BINDING, proof, lambda: START) == NO
    assert normal("C-0002") == normal("C-0001\n") == NO
    for i, wrong in enumerate(("agency-b", "other", "client", "session-2", "third-party", "low", 3)):
        changed = BINDING[:i] + (wrong,) + BINDING[i + 1:]
        assert release(root, FRAME, changed, proof, lambda: START) == NO
        assert bind(root, changed)("C-0001") == NO
    for tick in (None, START - 1, END, True):
        assert release(root, FRAME, BINDING, proof, lambda: tick) == NO
    assert release(root, FRAME, BINDING, proof, iter([START, START+1]).__next__) == NO
    result = b"STATUS RECEIVED\n"
    sig = RESOURCE.sign(wire("reply", BINDING, "n", FRAME.hex(), result.hex()))
    assert accept(BINDING, "wrong", FRAME, result, sig) == NO
    wrong_session = BINDING[:3] + ("session-2",) + BINDING[4:]
    assert accept(wrong_session, "n", FRAME, result, sig) == NO
    assert accept(BINDING, "n", FRAME, b"STATUS DECIDED\n", sig) == NO
    assert accept(BINDING, "n", FRAME.replace(b"0001", b"0002"), result, sig) == NO
    assert accept(BINDING, "n", FRAME, result, issue(BINDING)) == NO
    assert state(root) == (2, 0, 0)
    print("PASS malformed requests, unsupported operations, misbound contexts, stale replies and clock uncertainty")

    for column, invalid, original in (("cases.revision", 6, 5), ("cases.owner", "other", "resident"),
                                      ("cases.status", "SECRET", "IN_REVIEW"), ("account.policy", 8, 7),
                                      ("account.frozen", 1, 0), ("account.generation", 3, 2),
                                      ("grants.state", "stopped", "open")):
        table, field = column.split(".")
        with closing(connect(root)) as db:
            statement = f"UPDATE {table} SET {field}=? WHERE tenant='agency-a'"
            db.execute(statement, (invalid,))
            assert normal("C-0001") == NO and state(root) == (2, 0, 0)
            db.execute(statement, (original,))  # Reset the isolated scenario fixture.
    with closing(connect(root)) as db:
        db.execute("CREATE TRIGGER guard.fail BEFORE INSERT ON events BEGIN SELECT RAISE(ABORT,'test'); END")
        assert normal("C-0001") == NO and state(root) == (2, 0, 0)
        db.execute("DROP TRIGGER guard.fail")
    print("PASS changed revision, ownership, status, policy, freeze, generation, stop and failed audit with no consumption")

    child = multiprocessing.get_context("fork").Process(target=interrupted, args=(root,))
    child.start()
    child.join(10)
    assert child.exitcode == 74 and state(root) == (1, 1, 1)
    assert inspect_attempt(root, "opaque-1") == "approved, delivery unknown"
    assert inspect_attempt(root, "missing") == "unknown"
    assert bind(root)("C-0001") == NO
    print("PASS child exited after commit before reply | reopened service refused replay, delivery unknown")

    second = BINDING[:3] + ("session-2", "channel-2") + BINDING[5:]
    third = BINDING[:3] + ("session-3", "channel-3") + BINDING[5:]
    barrier = Barrier(2)

    def race():
        status = bind(root, second)
        barrier.wait(timeout=5)
        return status("C-0001")

    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(pool.map(lambda _: race(), range(2)))
    assert sorted(replies) == sorted([b"STATUS IN_REVIEW\n", NO])
    assert bind(root, third)("C-0001") == NO and state(root) == (0, 2, 2)
    with closing(connect(root)) as db:
        for grant, operation, policy, outcome, event in db.execute("SELECT * FROM guard.events"):
            assert grant in ("opaque-1", "opaque-2") and (operation, policy, outcome) == ("status", 7, "approved")
            assert re.fullmatch("[a-f0-9]{32}", event)
    print("PASS two independent connections | one status returned, one refusal, third session blocked by shared budget")


def rollback(root):
    seed(root)
    paths = [root / "resource.db", root / "guard.db"]
    before = [p.read_bytes() for p in paths]
    assert bind(root)("C-0001") in OK
    after = [p.read_bytes() for p in paths]
    # All connections are closed. Simulate controlled restoration of fixture files only.
    for stale in (0, 1):
        for index, path in enumerate(paths):
            path.write_bytes((before if index == stale else after)[index])
        assert bind(root)("C-0001") == NO
    print("PASS rollback of either file alone | resource and witness disagree, no status")
    for path, data in zip(paths, before):
        path.write_bytes(data)
    assert bind(root)("C-0001") in OK
    print("LIMIT rollback of both files repeats the release | same-host evidence cannot establish continuity")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with TemporaryDirectory() as directory:
        tests(Path(directory))
    with TemporaryDirectory() as directory:
        rollback(Path(directory))
