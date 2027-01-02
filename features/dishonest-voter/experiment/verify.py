"""Adversarial schedules on synthetic decisions. No network or protected records."""
from copy import deepcopy
from itertools import combinations

from history import (Refused, check, genesis, propose, signed, stop_status, verify, wire)
from lab import Lab

E, F, READY = ["replace", "E"], ["replace", "F"], ["ready"]


def refused(fn, *args):
    try:
        fn(*args)
    except Refused:
        return
    raise AssertionError("expected refusal")


def check_votes(pins, request, votes):
    body, _ = propose(pins, genesis(pins), request)
    for member, signature in votes:
        check(pins[member], "vote", body, signature)
    return set(v[0] for v in votes)


def fork_control():
    with Lab("A") as lab:
        stop, use = lab.intent(), lab.intent("use", "g1", "u1")
        left = lab.collect("AB", [], stop)
        right = lab.collect("AC", [], use)
        # Deliberately weak counterfactual counts two valid votes among ABC.
        assert check_votes(lab.pins, stop, left) == set("AB")
        assert check_votes(lab.pins, use, right) == set("AC")
        for request, votes in [(stop, left), (use, right)]:
            refused(verify, lab.pins, [[request, votes]])
        print("CONTROL two signatures would certify both STOP and USE | both refused at three")


def hidden_stop():
    with Lab() as lab:
        stop, use = lab.intent(), lab.intent("use", "g1", "u1")
        hidden = lab.decide("ABD", [], stop)
        # D sends an incompatible vote while withholding the completed stop.
        competing = lab.collect("CDAB", [], use)
        assert check_votes(lab.pins, use, competing) == set("CD")
        assert check_votes(lab.pins, stop, hidden[0][1]) == set("ABD")
        assert stop_status(lab.pins, [[stop, hidden[0][1][2:]]], stop[0]) == "unconfirmed"
        for i in "ABCD":
            lab.restart(i)
        for cmd in [E, F, use]:
            assert len(lab.collect("ABCD", [], cmd)) < 3
        assert lab.collect("AB", [], stop) == hidden[0][1][:2]
        assert stop_status(lab.pins, hidden, stop[0]) == "stopped"
        assert stop_status(lab.pins, [], stop[0], hidden) == "stopped"
        assert stop_status(lab.pins, hidden, lab.intent(attempt="other")[0]) == "unconfirmed"
        assert stop_status(lab.pins, hidden, lab.intent("stop", "g2", "s1")[0]) == "unconfirmed"
        print("PASS hidden STOP and signed contradiction | stale reply, wrong grant and wrong ID withheld")
        # C supported a losing value, but may extend the unique certified one.
        cut = lab.decide("ABC", hidden, E)
        assert lab.collect("ABCDE", cut, use) == []
        assert lab.collect("ABCDE", cut, F) == []
        assert lab.ask("D", cut, READY) is None
        refused(lab.decide, "ABC", cut, READY)  # entrant absent
        refused(lab.decide, "AE", cut, READY)
        live = lab.decide("ABE", cut, READY)
        assert lab.ask("D", live, use) is None
        assert lab.ask("F", live, use) is None
        assert lab.ask("E", [], use) is None
        assert lab.ask("A", hidden, use) is None
        refused(verify, lab.pins, live[1:])  # omit the stop
        refused(verify, lab.pins, [hidden[0], live[2]])  # omit the transition
        denied = lab.decide("BCE", live, use)
        assert verify(lab.pins, denied)["seen"]["u1"][1] == "denied"
        good = lab.decide("ACE", denied, lab.intent("use", "g2", "u2"))
        state = verify(lab.pins, good)
        assert state["grants"]["g2"] == "used" and state["grants"]["g1"] == "stopped"
        assert stop_status(lab.pins, good, stop[0]) == "stopped"
        for i in list(lab.workers):
            lab.restart(i)
        material = wire(good) + b"".join(p.read_bytes() for p in lab.directory.iterdir())
        for marker in [b"C-0001", b"IN_REVIEW", b"RECEIVED", b"DECIDED", b"CASE-STATUS/1"]:
            assert marker not in material
        print("PASS terminal replacement | entrant required, retired seat excluded, grant g2 still usable")
        print("PASS selected raw status and case markers absent from chain and worker files")


def honest_progress():
    for silent in "ABCD":
        with Lab(silent) as lab:
            honest = "ABCD".replace(silent, "")
            use = lab.intent("use", "g1", "u")
            spent = lab.decide(honest, [], use)
            stop = lab.intent()
            denied = lab.decide(honest, spent, stop)
            assert stop_status(lab.pins, denied, stop[0]) == "use already approved"
            assert lab.collect(honest, denied, use) == []
            assert lab.collect(honest, denied, lab.intent("stop", "g2", "u")) == []
            cut = lab.decide(honest, denied, E)
            next_group = "ABCE".replace(silent, "")
            live = lab.decide(next_group, cut, READY)
            extra = lab.decide(next_group, live, lab.intent("use", "g4", "v"))
            assert verify(lab.pins, extra)["seen"]["v"][1] == "denied"
            assert silent not in lab.workers
    print("PASS each of four incumbents silent in turn | prior use, retry and shared allowance preserved")


def disagreement():
    with Lab() as lab:
        stop, use = lab.intent(), lab.intent("use", "g1", "u")
        lab.collect("AB", [], stop)
        lab.collect("C", [], use)
        for voter in "ABC":
            lab.restart(voter)
        for request in (stop, use, E, F, lab.intent("use", "g2", "x")):
            assert len(lab.collect("ABC", [], request)) < 3
        print("STALL split honest locks plus silence | stop, use, replacement and unrelated grant blocked")
    with Lab("A") as lab:
        first = lab.decide("ABC", [], E)
        second = lab.collect("ADBC", [], F)
        assert check_votes(lab.pins, F, second) == set("AD")
        refused(verify, lab.pins, [[F, second]])
        active = lab.decide("BCE", first, READY)
        stop, use = lab.intent(), lab.intent("use", "g1", "u")
        lab.decide("ABE", active, stop)
        assert len(lab.collect("ACBE", active, use)) == 2
        print("PASS continuing liar backs both candidates and both actions | only one of each certified")


def chain_validation():
    with Lab() as lab:
        stop = lab.intent()
        signed_stop = lab.collect("ABCD", [], stop)
        heads = []
        for subset in combinations(signed_stop, 3):
            prefix = [[stop, list(subset)]]
            heads.append(verify(lab.pins, prefix)["head"])
        assert len(set(heads)) == 1
        first = [[stop, signed_stop[:3]]]
        full = lab.decide("ABC", first, E)
        alt = [[stop, signed_stop[1:]], full[-1]]
        assert verify(lab.pins, alt) == verify(lab.pins, full)
        assert lab.ask("A", alt[:1], E) == full[-1][1][0]
        refused(genesis, dict(lab.pins, E=lab.pins["A"]))
        refused(verify, lab.pins, [[stop, [signed_stop[0]] * 3]])
        refused(verify, dict(lab.pins, E=lab.pins["F"], F=lab.pins["E"]), first)
        for ix, bad in enumerate(("use", "g2", "d9", "v6", "forged")):
            modified = deepcopy(first)
            modified[0][0][0][ix] = bad
            refused(verify, lab.pins, modified)
            assert lab.ask("B", [], modified[0][0]) is None
        fake = [stop[0], signed(lab.keys["D"], "intent", [genesis(lab.pins)["root"], stop[0]])]
        assert lab.collect("ABC", [], fake) == []
        refused(verify, lab.pins, [first[0], [F, full[-1][1]]])
        refused(verify, lab.pins, full + [[READY, full[-1][1]]])
        refused(verify, lab.pins, [full[-1]])
        refused(verify, lab.pins, list(reversed(full)))
        refused(verify, lab.pins, full + [first[0]])
        refused(verify, lab.pins, [[stop, [None, False, {}]]])
        print("PASS four signer subsets share one head | duplicates, wrong scope, role and edits refused")


def single_rollback():
    # Across one change, let a single continuing seat forget its entire disk.
    for victim in "ABC":
        with Lab(None) as lab:
            stop = lab.decide("ABC", [], lab.intent())
            cut = lab.decide("ABC", stop, E)
            live = lab.decide("ABE", cut, READY)
            used = lab.decide("ABC", live, lab.intent("use", "g2", "u2"))
            lab.restart(victim, lose_disk=True)
            for prefix, cmd, seats in [
                ([], lab.intent("use", "g1", "u1"), "ABCD"),
                (stop, F, "ABCD"),
                (live, lab.intent("stop", "g2", "s2"), "ABCE")
            ]:
                minority = lab.collect(seats, prefix, cmd)
                assert len(minority) == 2 and victim in [vote[0] for vote in minority]
                refused(verify, lab.pins, prefix + [[cmd, minority]])
            next_chain = lab.decide("ABC", used, lab.intent("use", "g1", "later"))
            assert verify(lab.pins, next_chain)["seen"]["later"][1] == "denied"
    print("PASS one disk lost in turn on A, B and C | no competing stop, use or successor certified")


def lost_lock():
    with Lab("D") as lab:
        stop = lab.decide("ABD", [], lab.intent())
        lab.restart("A", lose_disk=True)
        use = lab.decide("ACD", [], lab.intent("use", "g1", "u"))
        assert verify(lab.pins, stop)["grants"]["g1"] == "stopped"
        assert verify(lab.pins, use)["grants"]["g1"] == "used"
        print("LIMIT liar D plus loss of A's lock under its old key | both STOP and USE certified")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Use assertions")
    fork_control()
    hidden_stop()
    honest_progress()
    disagreement()
    chain_validation()
    single_rollback()
    lost_lock()
    print("RESEARCH ONLY | permission history, one transition, no protected delivery or liveness guarantee")
