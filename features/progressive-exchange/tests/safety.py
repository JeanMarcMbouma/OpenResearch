"""Offline black-box checks. Run with python3 -B tests/safety.py from the feature directory."""
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio"))
import exchange

# Independent synthetic patterns. No access to the private database schema.
def patterns(start):
    return ["".join(str((i * i + i // n + n) % 4) for i in range(64))
            for n in range(start, start + 3)]


A, B, C = patterns(2), patterns(5), patterns(8)
REFUSALS = (exchange.Refused, OSError, sqlite3.Error)


def check(condition, reason):
    if not condition:
        raise AssertionError(reason)


def refused(action):
    try:
        action()
    except REFUSALS:
        return
    raise AssertionError("Unexpected acceptance")


def unchanged(store, action):
    before = store.snapshot()
    refused(action)
    check(store.snapshot() == before, "A refused action changed the ledger")


def new(path, stock, **limits):
    exchange.create(path, list(stock), **limits)
    return exchange.Store(path)


def send(sender, index, path):
    sender.release(sender.plan(index), path, consent=True)
    check(path.is_file(), "No exported packet")
    return path


def receive(receiver, path):
    receiver.keep(receiver.inspect(path), consent=True)


def blocked(store, index, path):
    unchanged(store, lambda: send(store, index, path))
    check(not path.exists(), "A blocked release wrote a packet")


def stop(store):
    store.stop(store.snapshot()["rev"])
    check(store.snapshot()["active"] is None, "Stop left an active exchange")


def consent_and_conflicts(p):
    a = new(p / "a.db", A)
    b = new(p / "b.db", B, lead=False)
    blocked(b, 0, p / "premature")
    offer = a.plan(0)
    unchanged(a, lambda: a.release(offer, p / "declined", consent=False))
    check(not (p / "declined").exists(), "Declined payload escaped")
    first = send(a, 0, p / "first")
    blocked(a, 1, p / "second")
    incoming = b.inspect(first)
    unchanged(b, lambda: b.keep(incoming, consent=False))
    b.keep(incoming, consent=True)
    unchanged(b, lambda: b.keep(incoming, consent=True))
    unchanged(b, lambda: receive(b, first))

    # Two people answer the same opening. The second answer cannot become a later turn.
    c = new(p / "c.db", C, lead=False)
    receive(c, first)
    reply = send(b, 0, p / "reply")
    alternate = send(c, 0, p / "alternate")
    stale = a.inspect(alternate)
    old_rev = a.snapshot()["rev"]
    receive(a, reply)
    unchanged(a, lambda: a.stop(old_rev))
    unchanged(a, lambda: a.save_again(old_rev, p / "stale-retry", consent=True))
    check(not (p / "stale-retry").exists(), "Stale retry escaped")
    unchanged(a, lambda: a.keep(stale, consent=True))
    blocked(a, 0, p / "repeat")
    send(a, 1, p / "third")
    for packet in (reply, alternate, first):
        unchanged(a, lambda: receive(a, packet))
    check(a.snapshot()["kept"] == [B[0]], "A competing answer earned credit")


def wrong_turn_and_format(p):
    a = new(p / "a.db", A)
    b = new(p / "b.db", B, lead=False)
    first = send(a, 0, p / "first")
    receive(b, first)
    reply = send(b, 0, p / "reply")
    raw = reply.read_bytes()
    _, label, turn, tile = raw.split()
    check(turn == b"1", "Expected a reply")
    # A valid label and a fresh, valid tile, but no authority to skip a turn.
    future = b"MUG1 " + label + b" 3 " + tile + b"\n"
    bad = p / "invalid"
    for data in (future, raw[:-1], raw + raw, raw + bytes(2048),
                 raw.replace(tile, b"3" * 64), raw.replace(tile, A[1].encode())):
        bad.write_bytes(data)
        unchanged(a, lambda: receive(a, bad))
    receive(a, reply)
    check(a.snapshot()["kept"] == [B[0]], "Valid return lost after malformed input")


def replaced_input(p):
    a = new(p / "a.db", A)
    b = new(p / "b.db", B, lead=False)
    c = new(p / "c.db", C)
    path = send(a, 0, p / "offer")
    approved = b.inspect(path)
    send(c, 0, p / "other").replace(path)
    # Accepting the frozen original or refusing the changed file is safe.
    before = b.snapshot()
    try:
        b.keep(approved, consent=True)
    except REFUSALS:
        check(b.snapshot() == before, "Failed keep mutated state")
    else:
        check(b.snapshot()["kept"] == [A[0]], "Substitution after inspection")
    dest = p / "occupied"
    dest.write_bytes(b"existing data")
    d = new(p / "d.db", B)
    refused(lambda: send(d, 0, dest))
    check(dest.read_bytes() == b"existing data", "Export overwrote a file")


def stop_and_reentry(p):
    a = new(p / "a.db", A)
    b = new(p / "b.db", B, lead=False)
    first = send(a, 0, p / "first")
    receive(b, first)
    reply = send(b, 0, p / "reply")
    stale = a.inspect(reply)
    stop(a)
    a = exchange.Store(p / "a.db")
    unchanged(a, lambda: a.keep(stale, consent=True))
    unchanged(a, lambda: receive(a, reply))
    unchanged(a, lambda: a.save_again(a.snapshot()["rev"], p / "retry", consent=True))
    check(not (p / "retry").exists(), "Stopped export escaped")
    blocked(a, 1, p / "new-alias")
    # Unrelated incoming work cannot repay an abandoned first release.
    c = new(p / "c.db", C)
    receive(a, send(c, 0, p / "different"))
    proposal = a.plan(1)
    stop(a)
    unchanged(a, lambda: a.release(proposal, p / "stale", consent=True))
    check(not (p / "stale").exists(), "Stale outgoing proposal escaped")
    blocked(exchange.Store(p / "a.db"), 1, p / "another-alias")
    stop(b)
    unchanged(b, lambda: receive(b, first))
    impostor = new(p / "impostor.db", A)
    same = send(impostor, 0, p / "renamed")
    unchanged(b, lambda: receive(b, same))


def limits(p):
    for cap, risk, allowed in [(2, True, False), (3, False, False), (3, True, True)]:
        d = p / f"{cap}-{risk}"
        d.mkdir()
        a = new(d / "a.db", A, cap=cap, risk_last=risk)
        b = new(d / "b.db", B, lead=False)
        for i in range(2):
            receive(b, send(a, i, d / f"a{i}"))
            receive(a, send(b, i, d / f"b{i}"))
        a = exchange.Store(d / "a.db")
        if not allowed:
            blocked(a, 2, d / "last")
            continue
        receive(b, send(a, 2, d / "last"))
        check(a.snapshot()["kept"] == B[:2], "Unsent final return credited")
        check(b.snapshot()["kept"] == A, "Missing third piece")
        receive(a, send(b, 2, d / "final"))
        check(a.snapshot()["kept"] == B, "Returns differ from supplied pieces")


def crash(db, dest, cut):
    def hook(label):
        if label == cut:
            os._exit(71)
    s = exchange.Store(db, hook=hook)
    send(s, 0, dest)


def compete(db, index, dest, gate):
    s = exchange.Store(db)
    proposal = s.plan(index)
    gate.wait(timeout=15)
    try:
        s.release(proposal, dest, consent=True)
    except REFUSALS:
        raise SystemExit(72)


def run_children(target, jobs):
    """Use fresh Python interpreters, including for the abrupt exits."""
    ctx = mp.get_context("spawn")
    children = [ctx.Process(target=target, args=args) for args in jobs]
    try:
        for child in children:
            child.start()
        for child in children:
            child.join(timeout=25)
            check(child.exitcode is not None, "Child process stalled")
        return [child.exitcode for child in children]
    finally:
        for child in children:
            if child.is_alive():
                child.kill()
                child.join()


def interruptions(p):
    for cut in ("before commit", "after commit", "after export"):
        d = p / cut
        d.mkdir()
        db, dest = d / "a.db", d / "out"
        before = new(db, A).snapshot()
        check(run_children(crash, [(db, dest, cut)]) == [71], "Crash hook missed")
        a = exchange.Store(db)
        state = a.snapshot()
        check(dest.exists() == (cut == "after export"), "Export at wrong boundary")
        if cut == "before commit":
            check(state == before, "Interrupted transaction persisted")
            send(a, 0, dest)
            continue
        check(state["sent"] == [A[0]], "Committed debit lost")
        blocked(a, 1, d / "next")
        rev = state["rev"]
        unchanged(a, lambda: a.save_again(rev, d / "no", consent=False))
        check(not (d / "no").exists(), "Unapproved retry exported")
        retry = d / "retry"
        a.save_again(rev, retry, consent=True)
        check(a.snapshot()["sent"] == [A[0]], "Retry charged twice")
        if dest.exists():
            check(dest.read_bytes() == retry.read_bytes(), "Retry changed the packet")
        b = new(d / "b.db", B, lead=False)
        receive(b, retry)
        check(b.snapshot()["kept"] == [A[0]], "Retry sent a different piece")
        unchanged(b, lambda: receive(b, retry))


def commit_and_stop(p):
    db, dest = p / "a.db", p / "out"
    a = new(db, A)

    def stop_between_commit_and_export(label):
        if label == "after commit":
            check(not dest.exists(), "Premature export")
            stop(a)

    send(exchange.Store(db, hook=stop_between_commit_and_export), 0, dest)
    state = a.snapshot()
    check(state["sent"] == [A[0]] and state["active"] is None, "Stop undid a debit")
    blocked(a, 1, p / "new")
    unchanged(a, lambda: a.save_again(state["rev"], p / "copy", consent=True))
    check(not (p / "copy").exists(), "Retry after stop")
    b = new(p / "b.db", B, lead=False)
    receive(b, dest)
    check(b.snapshot()["kept"] == [A[0]], "Committed packet changed on stop")


def export_collision(p):
    db, dest = p / "a.db", p / "out"
    a = new(db, A)

    def occupy_destination(label):
        if label == "after commit":
            dest.write_bytes(b"another writer")

    refused(lambda: send(exchange.Store(db, hook=occupy_destination), 0, dest))
    check(dest.read_bytes() == b"another writer", "Export damaged a competing file")
    state = a.snapshot()
    check(state["sent"] == [A[0]], "Failed export refunded a committed debit")
    blocked(a, 1, p / "next")
    retry = p / "retry"
    a.save_again(state["rev"], retry, consent=True)
    b = new(p / "b.db", B, lead=False)
    receive(b, retry)
    check(b.snapshot()["kept"] == [A[0]], "Recovery changed the committed piece")


def contention(p):
    for trial in range(5):
        db = p / f"{trial}.db"
        new(db, A)
        gate = mp.get_context("spawn").Barrier(2)
        outputs = [p / f"{trial}-{i}" for i in range(2)]
        codes = run_children(compete, [(db, i, outputs[i], gate) for i in range(2)])
        check(sorted(codes) == [0, 72], "Expected one successful reservation")
        winner = codes.index(0)
        check(outputs[winner].is_file() and not outputs[1-winner].exists(), "Export race")
        check(exchange.Store(db).snapshot()["sent"] == [A[winner]], "Wrong debit")
        b = new(p / f"peer-{trial}.db", B, lead=False)
        receive(b, outputs[winner])
        check(b.snapshot()["kept"] == [A[winner]], "Race winner payload mismatch")


def missing_storage(p):
    db = p / "a.db"
    a = new(db, A)
    send(a, 0, p / "first")
    before = a.snapshot()
    refused(lambda: exchange.create(db, A))
    check(a.snapshot() == before, "Setup replaced an existing budget")
    db.rename(p / "set-aside.db")
    refused(lambda: exchange.Store(db).snapshot())
    refused(lambda: send(a, 1, p / "another"))
    check(not db.exists() and not (p / "another").exists(), "Missing store replaced")


if __name__ == "__main__":
    groups = (consent_and_conflicts, wrong_turn_and_format, replaced_input, stop_and_reentry,
              limits, interruptions, commit_and_stop, export_collision, contention, missing_storage)
    for group in groups:
        with TemporaryDirectory() as tmp:
            group(Path(tmp))
        print("PASS", group.__name__)
    print(len(groups), "safety groups passed | 3 process exits | 5 two-process release races")
