"""Run with python3 -B run.py on a POSIX machine. No network or external accounts."""
from concurrent.futures import ThreadPoolExecutor
from itertools import count, product
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import tempfile
from threading import Barrier

from ledger import Local, create
from model import check, explore
from tiles import LEFT, RIGHT

serial = count()


def device(tiles=LEFT, gross=3, advance=1):
    path = root / f"local-{next(serial)}.db"
    create(path, tiles, gross=gross, advance=advance)
    return Local(path)


def fresh():
    return secrets.token_hex(16)


def issue(d, ref, turn, tile):
    return d.release(ref, turn, tile, consent=True)


def prefixes():
    # Actual handoffs of 64 palette values. The recipient keeps a copy in its own file.
    cases = 0
    for first, stop_after in product((0, 1), range(7)):
        ref = fresh()
        stock = (LEFT, RIGHT)
        d = [device(stock[i], advance=int(i == first)) for i in (0, 1)]
        for i in (0, 1):
            check(d[i].start(ref, first=i == first), "start")
        for turn in range(stop_after):
            sender = (first + turn) % 2
            receiver = 1 - sender
            unit = stock[sender][turn // 2]
            packet = issue(d[sender], ref, turn, unit)
            check(packet == (ref, turn, unit), "payload")
            check(d[receiver].keep(ref, packet, useful=True), "keep")
            check(not d[receiver].keep(ref, packet, useful=True), "duplicate")
            check(not issue(d[sender], ref, turn, unit), "repeated release")
        for i in (0, 1):
            d[i].stop(ref)
            sent = (stop_after + int(first == i)) // 2
            kept = stop_after - sent
            check(d[i].totals() == (sent, max(0, sent-kept), kept), "one-sided stop")
            with sqlite3.connect(d[i].path) as conn:
                actual = {r[0] for r in conn.execute("SELECT tile FROM received")}
                check(actual == set(stock[1-i][:kept]), "content")
            conn.close()
            check(not issue(d[i], ref, stop_after, stock[i][-1]), "release after stop")
        cases += 1
    print("Stop after 0 through 6 handoffs in either direction |", cases, "prefixes checked")
    print("Complete paths | 3 distinct tiles retained by each side | either side may start")


def eligibility():
    ref = fresh()
    a, b = device(advance=0), device(RIGHT, advance=0)
    a.start(ref, first=True)
    b.start(ref, first=False)
    check(not issue(a, ref, 0, LEFT[0]) and not issue(b, ref, 0, RIGHT[0]), "both require receipt")
    print("Zero first-release allowance on both sides | no exchange")
    a = device()
    a.start(ref, first=True)
    check(not a.release(ref, 0, LEFT[0], consent=False), "consent")
    check(not issue(a, ref, 0, RIGHT[0]), "not in inventory")
    check(issue(a, ref, 0, LEFT[0]), "first")
    for packet in [None, ("receipt",), (ref, 1, RIGHT[0], "extra"), (ref, 1, "0"*63),
                   (ref, 1, "4"*64), (fresh(), 1, RIGHT[0]), (ref, 3, RIGHT[0]),
                   (ref, True, RIGHT[0]), (ref, 1, LEFT[0]), (ref, 1, "promise")]:
        check(not a.keep(ref, packet, useful=True), "unexpected credit")
    check(not a.keep(ref, (ref, 1, RIGHT[0]), useful=False), "declined tile")
    check(not issue(a, ref, 2, LEFT[1]), "unauthorised advance")
    check(a.keep(ref, (ref, 1, RIGHT[0]), useful=True), "useful tile")
    check(not issue(a, ref, 2, LEFT[0]), "repeat inventory")
    check(issue(a, ref, 2, LEFT[1]), "second")
    check(not a.keep(ref, (ref, 3, RIGHT[0]), useful=True), "relabelled duplicate")
    a.stop(ref)
    check(not a.keep(ref, (ref, 3, RIGHT[1]), useful=True), "late")
    check(not a.start(ref, first=True), "resurrection")
    check(a.totals() == (2, 1, 1), "stop refund")
    print("Consent, inventory, invalid and duplicate returns, turn order and final stop checked")


def reentry():
    a = device()
    ref = fresh()
    a.start(ref, first=True)
    check(issue(a, ref, 0, LEFT[0]), "missing release")
    a.stop(ref)
    for _ in range(100):
        a = Local(a.path)
        r = fresh()
        a.start(r, first=True)
        check(not issue(a, r, 0, LEFT[1]), "alias reset")
    check(a.totals() == (1, 1, 0), "unreturned advance")
    # A surplus in a different exchange cannot reimburse an abandoned encounter.
    r = fresh()
    a.start(r, first=False)
    check(a.keep(r, (r, 0, RIGHT[0]), useful=True), "other trade")
    check(not issue(a, r, 2, LEFT[1]), "wrong turn")
    new = fresh()
    a.start(new, first=True)
    check(not issue(a, new, 0, LEFT[1]), "cross-credit")
    check(issue(a, r, 1, LEFT[1]), "prepaid response refused")
    print("100 fresh aliases plus restarts | no second advance | prepaid reply still possible")
    # A separate allowance for each conversation would expose another tile.
    separate = device()
    separate.start(new, first=True)
    check(issue(separate, new, 0, LEFT[1]), "separate allowance")
    print("LIMIT Independent fresh ledgers allowed two unreturned first releases")


def worthless():
    a = device(gross=2)
    ref = fresh()
    a.start(ref, first=True)
    for i in (0, 1):
        check(issue(a, ref, 2*i, LEFT[i]), "release")
        # Simulate a human mistaking two distinct but useless tiles for useful ones.
        check(a.keep(ref, (ref, 2*i+1, str(i)*64), useful=True), "poor judgement")
    check(not issue(a, ref, 4, LEFT[2]) and a.totals() == (2, 0, 2), "gross cap")
    print("LIMIT Two mistaken approvals | unmatched count 0 | two tiles given up for no value")
    print("Gross cap 2 blocked the third release despite two approvals")


def asymmetry():
    # Each person can choose a different private total. Either can be the first mover.
    cases = 0
    for g0, g1, first in product(range(4), range(4), (0, 1)):
        ref = fresh()
        stock = (LEFT, RIGHT)
        budgets = (g0, g1)
        d = [device(stock[i], budgets[i], int(i == first)) for i in (0, 1)]
        for i in (0, 1):
            d[i].start(ref, first=i == first)
        sent = [0, 0]
        for turn in range(6):
            i = (first + turn) % 2
            packet = issue(d[i], ref, turn, stock[i][turn // 2])
            if packet is None:
                check(sent[i] == budgets[i], "unexpected refusal")
                break
            sent[i] += 1
            check(d[1-i].keep(ref, packet, useful=True), "receive")
        check(all(sent[i] <= budgets[i] for i in (0, 1)), "asymmetric limits")
        check(sent[first] - sent[1-first] in (0, 1), "balance")
        cases += 1
    print("Individual caps 0 to 3 in either order |", cases, "bilateral runs within limits")


def interruptions():
    for point in ("before commit", "after commit", "after handoff"):
        a = device()
        ref = fresh()
        a.start(ref, first=True)
        receive, send = os.pipe()
        pid = os.fork()
        if not pid:
            os.close(receive)
            def crash(at):
                if point == at:
                    os._exit(71)
            packet = issue(Local(a.path, crash), ref, 0, LEFT[0])
            os.write(send, packet[2].encode("ascii"))
            crash("after handoff")
            os._exit(72)
        os.close(send)
        handoff = os.read(receive, 64)
        os.close(receive)
        check(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == 71, "crash point")
        check(handoff == (LEFT[0].encode("ascii") if point == "after handoff" else b""), "pipe")
        a = Local(a.path)
        charged = int(point != "before commit")
        check(a.totals() == (charged, charged, 0), "debit")
        if charged:
            check(not issue(a, ref, 0, LEFT[0]), "uncertain retry")
        print("Exit", point, "| charged", charged, "| delivered to pipe", int(bool(handoff)))


def stale():
    a = device()
    ref = fresh()
    a.start(ref, first=True)
    copy = root / "old.db"
    shutil.copyfile(a.path, copy)
    check(issue(a, ref, 0, LEFT[0]) and issue(Local(copy), ref, 0, LEFT[1]), "snapshot")
    print("LIMIT Restoring a stale ledger permitted a second unreturned tile")
    a.path.unlink()
    try:
        issue(a, ref, 0, LEFT[2])
    except sqlite3.OperationalError:
        check(not a.path.exists(), "recreated ledger")
    else:
        raise RuntimeError("missing ledger accepted")
    print("Missing ledger | suspended, no automatic replacement")


def races():
    for _ in range(20):
        a = device()
        refs = [fresh(), fresh()]
        for r in refs:
            a.start(r, first=True)
        gate = Barrier(2)
        def attempt(i):
            gate.wait(timeout=5)
            return issue(Local(a.path), refs[i], 0, LEFT[i])
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(attempt, (0, 1)))
        check(sum(p is not None for p in outcomes) == 1 and a.totals() == (1, 1, 0), "race")
    print("20 simultaneous first-release races | exactly one advance per trial")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        explore()
        prefixes()
        eligibility()
        reentry()
        worthless()
        asymmetry()
        interruptions()
        stale()
        races()
