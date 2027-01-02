"""Compact state, recovery privacy, governance and cross-language tests."""
from copy import deepcopy
from itertools import combinations, product
import json
from pathlib import Path
import subprocess

from compact import (Observer, Refused, Supplier, replay, sign, step, verify, wire)
from fixture import Lab


def refused(fn, *args):
    try:
        fn(*args)
    except Refused:
        return
    raise AssertionError("expected refusal")


def rows(member, table):
    assert table in ("log", "audit")
    return member.db.execute("SELECT count(*) FROM " + table).fetchone()[0]


def compare_future(lab, full, compact, depth):
    assert full == compact
    if depth == 0:
        return 0
    checked = 0
    for g, op in product(("g1", "g2", "g4"), ("stop", "use")):
        seq = full[8][int(g == "g2")][0] + 1
        event = lab.intent(g, op, seq)
        a, before = step(lab.pins, full, event)
        b, after = step(lab.pins, compact, event)
        assert before == after and a == b
        checked += 1 + compare_future(lab, a, b, depth - 1)
    return checked


def compact_recovery():
    count = 0
    for condition in ("active", "spent", "stopped", "freeze", "restrict", "rotate"):
        with Lab() as lab:
            if condition == "spent":
                lab.apply(lab.intent("g1", "use"))
            if condition == "stopped":
                lab.apply(lab.intent("g2", "stop"))
            if condition in ("freeze", "restrict", "rotate"):
                lab.apply(lab.change(condition))
            observer, cert = lab.checkpoint()
            full = replay(lab.pins, lab.events)
            response = lab.supplier.send(cert)
            restored = observer.receive(response)
            refused(observer.receive, response)
            refused(lab.supplier.send, cert)
            assert restored == full
            ack = lab.store(cert)
            refused(lab.prune, cert, ack[:2])
            refused(lab.prune, cert, [ack[0]]*3)
            assert all(rows(m, "log") == len(lab.events) for m in lab.members.values())
            # A subsequent event arrives before the earlier prefix is pruned.
            following = lab.intent("g4", "use")
            decision = lab.apply(following)
            if condition in ("spent", "freeze", "restrict"):
                assert decision == "denied"
            lab.prune(cert, ack[:3])
            lab.restart()
            for m in lab.members.values():
                assert rows(m, "log") == 1 and rows(m, "audit") == len(lab.events)
                assert m.state == replay(lab.pins, lab.events)
            count += compare_future(lab, full, restored, 3)
    print(f"PASS six checkpoint states | {count} future transition comparisons through depth three")
    print("PASS three storage receipts before pruning | later entry and separate audit survive restart")


def damaged_replica():
    with Lab() as lab:
        _, cert = lab.checkpoint()
        lab.prune(cert, lab.store(cert))
        lab.apply(lab.intent("g1", "stop"))
        damaged = lab.members["D"]
        with damaged.db:
            damaged.db.execute("DELETE FROM log")
        refused(damaged.rebuild)
        # An entire missing voter is excluded. The other three retain their history.
        obs, request = lab.request()
        for seat in "ABC":
            lab.members[seat].apply(["request", *request])
        votes = [lab.members[seat].attest(request) for seat in "ABC"]
        current = [lab.state, request, votes]
        assert obs.receive(lab.supplier.send(current))[6][0] == "stopped"
        print("PASS missing suffix detected against retained position | three intact replicas retain stop")


def governance():
    with Lab() as lab:
        for names in ("X", "XX", "AX", "pY"):
            refused(lab.apply, lab.change("freeze", names))
        for op in ("unfreeze", "grant", "replace", "unsupported-policy", "pay", "export-all"):
            refused(lab.apply, lab.change(op))
        stale = lab.change("freeze")
        first = lab.intent("g1", "stop")
        lab.apply(first)
        refused(lab.apply, stale)
        obs, cert = lab.checkpoint()
        checkpoint = lab.state
        lab.prune(cert, lab.store(cert))
        lab.restart()
        refused(lab.apply, first)
        refused(lab.apply, lab.intent("g1", "use", 1))
        refused(lab.apply, lab.intent("g1", "use", 3))
        refused(lab.apply, ["request", *cert[1]])
        old_reader = Observer(lab.pins, "R", lab.keys["R"])
        other = Supplier(lab.pins)
        pending = old_reader.begin(1, 2, other.begin())
        lab.apply(lab.change("rotate"))
        refused(lab.apply, ["request", *pending])
        refused(other.send, cert)
        refused(lab.members["A"].attest, cert[1])
        refused(lab.apply, lab.change("rotate"))
        # This release was already ordered with this supplier before rotation.
        in_flight = lab.supplier.send(cert)
        assert obs.receive(in_flight) == checkpoint
        successor, fresh = lab.checkpoint()
        assert successor.receive(lab.supplier.send(fresh))[5][:3] == ["S", 2, 1]
        lab.apply(lab.change("freeze"))
        assert lab.apply(lab.intent("g2", "use")) == "denied"
        assert lab.apply(lab.intent("g2", "stop")) == "stopped"
        print("PASS two-custodian change control, frozen use, replay, sequence gaps and old reader refused")
        print("LIMIT a release authorised before reader rotation can still arrive afterwards")


def size_test():
    with Lab() as lab:
        stop = lab.intent("g1", "stop")
        lab.apply(stop)
        for n in range(1, 1001):
            assert lab.apply(lab.intent("g1", "use")) == "denied"
            if n in (10, 100, 1000):
                obs, cert = lab.checkpoint()
                raw = wire(lab.events)
                compact = wire(cert)
                assert stop[1][-1].encode() not in compact
                packet = lab.supplier.send(cert)
                assert len(packet) <= 4096 and obs.receive(packet) == replay(lab.pins, lab.events)
                lab.prune(cert, lab.store(cert))
                lab.restart()
                assert all(rows(m, "log") == 0 for m in lab.members.values())
                assert all(rows(m, "audit") == len(lab.events) for m in lab.members.values())
                print(f"SIZE {n} denied attempts | {len(lab.events)} events | signed input {len(raw)} B | "
                      f"checkpoint {len(compact)} B | encrypted {len(packet)} B")
        refused(lab.apply, stop)
        assert lab.state[6][0] == "stopped" and lab.state[7][0] == 1
        print("PASS no per-attempt list in recovery package | test oracle and audit still grow")


def language_test():
    tests = []
    expected = []

    def case(pins, request, cert, good=False):
        tests.append(deepcopy([pins, request, cert]))
        expected.append(good)

    with Lab() as lab:
        lab.apply(lab.intent("g1", "use"))
        lab.apply(lab.intent("g2", "stop"))
        _, all_votes = lab.checkpoint("ABCD")
        pins, request = lab.pins, all_votes[1]
        case(pins, request, all_votes, True)
        for votes in combinations(all_votes[2], 3):
            case(pins, request, [all_votes[0], request, list(votes)], True)
        cert = deepcopy(all_votes)
        cert[2].pop()
        case(pins, request, [*cert[:2], cert[2][:2]])
        case(pins, request, [*cert[:2], [cert[2][0]]*3])
        case(dict(pins, D=pins["C"]), request, cert)
        case(dict(pins, A=pins["D"], D=pins["A"]), request, cert)
        case(pins, request, cert + [0])
        case(pins, request, None)
        case(pins, request, [cert[0], request, [["X", cert[2][0][1]], *cert[2][1:]]])
        # Signed but structurally invalid states must also be rejected.
        for path, value in [((3,), 9), ((1,), True), ((1,), 3.0), ((1,), 2147483648),
                            ((1,), 1), ((4,), False), ((5, 2), 1.0), ((6, 2), "unknown"),
                            ((7, 0), 1), ((8, 0, 2), "none"), ((8, 1, 0), -1)]:
            bad = deepcopy(cert)
            field = bad[0]
            for part in path[:-1]:
                field = field[part]
            field[path[-1]] = value
            bad[2] = [[n, sign(lab.keys[n], "checkpoint", bad[:2])] for n in "ABC"]
            case(pins, request, bad)
        for i in range(9):
            bad = deepcopy(cert)
            del bad[0][i]
            case(pins, request, bad)
        for i in range(7):
            bad = deepcopy(request)
            bad[0][i] = "changed"
            case(pins, bad, cert)
            case(pins, request, [cert[0], bad, cert[2]])
        for index in range(3):
            bad = deepcopy(cert)
            bad[2][index][1] = "f"*128
            case(pins, request, bad)
        # Every semantic field changed individually with the original certificate.
        for path, value in [((6, 1), "open"), ((6, 0), "open"), ((7, 1), 0),
                            ((3,), 2), ((4,), 1), ((2,), "0"*64), ((8, 0, 0), 2)]:
            bad = deepcopy(cert)
            field = bad[0]
            for part in path[:-1]:
                field = field[part]
            field[path[-1]] = value
            case(pins, request, bad)
        lab.apply(lab.change("rotate"))
        _, rotated = lab.checkpoint()
        case(pins, rotated[1], rotated, True)
        case(pins, rotated[1], cert)
        # A verifier cannot reconstruct a discarded stop from a dishonest quorum.
        wrong = deepcopy(rotated)
        wrong[0][6][1] = "open"
        wrong[2] = [[n, sign(lab.keys[n], "checkpoint", wrong[:2])] for n in "ABC"]
        case(pins, rotated[1], wrong, True)
    python = []
    for item in tests:
        try:
            verify(*item)
            python.append(True)
        except Refused:
            python.append(False)
    node = json.loads(subprocess.check_output(
        ["node", str(Path(__file__).with_name("check.mjs"))], input=wire(tests), timeout=20))
    assert python == node == expected, [i for i, t in enumerate(zip(python, node, expected)) if len(set(t)) > 1]
    print(f"PASS Python and Node agree on {len(tests)} certificate cases | "
          f"{len(tests)-sum(expected)} refused, {sum(expected)-1} valid controls, one unsafe control")
    print("LIMIT three keys signing a false but well-formed checkpoint fooled both verifiers")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    compact_recovery()
    damaged_replica()
    governance()
    language_test()
    size_test()
