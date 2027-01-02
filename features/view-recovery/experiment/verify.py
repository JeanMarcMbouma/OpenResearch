"""Synthetic schedules for the Phase 23 protocol. Run with assertions enabled."""
from copy import deepcopy

from protocol import (Refused, ballot, context, digest, initial, policy,
                      prepared, reports_for, status, verify, wire)
from testbed import Cluster
from lab import Lab


def refused(fn, *args):
    try:
        fn(*args)
    except Refused:
        return
    raise AssertionError("expected refusal")


def split():
    with Cluster("A") as lab:
        stop, use = lab.intent(), lab.intent("use", "g1", "u1")
        first = lab.prepare("BC", [], 0, [], stop)
        second = lab.prepare("D", [], 0, [], use)
        for proof in [first, second]:
            assert not lab.collect("BCD", [], ["commit", 0, proof])
        assert len(first[2]) == 2 and len(second[2]) == 1
        assert lab.collect("BC", [], lab.offer([], 0, [], use)) == []
        assert status(lab.pins, stop[0], [[first, []]]) == "unconfirmed"
        # A disappears. Honest workers do not use A's key again.
        lab.restart("B")
        notices = lab.tick("BC", [], 1)
        assert lab.ask("D", [], ["catchup", 1, notices[:1]]) is None
        reports = notices + [lab.ask("D", [], ["catchup", 1, notices])]
        assert all(r[1] is None for r in reports)
        decided = lab.decide("BCD", [], stop, 1, reports)
        assert status(lab.pins, stop[0], decided) == "stopped"
        for s in "BCD":
            assert lab.ask(s, decided, ["learn", 0, None])
            assert lab.ask(s, [], ["learn", 0, None]) is None
            assert lab.ask(s, [], ["timeout", 2, None]) is None
        # At the next position, A is again absent. The three advance without A.
        more = lab.tick("BCD", decided, 1)
        after = lab.decide("BCD", decided, lab.intent("use", "g2", "u2"), 1, more)
        assert verify(lab.pins, after)["grants"]["g2"] == "used"
        for s in "BCD":
            assert lab.ask(s, after, ["learn", 0, None])
            assert lab.ask(s, decided, ["learn", 0, None]) is None
        print("PASS split 2:1 prepares | A disappears, BCD confirm stop and approve unrelated use")


def hidden_commit():
    with Cluster("A") as lab:
        stop, use = lab.intent(), lab.intent("use", "g1", "u1")
        proof = lab.prepare("BCD", [], 0, [], stop)
        body, _ = prepared(lab.pins, initial(lab.pins), proof)
        votes = lab.collect("BC", [], ["commit", 0, proof])
        pending = [[proof, votes]]
        assert status(lab.pins, stop[0], pending) == "unconfirmed"
        hidden = [[proof, votes + [lab.faulty("commit", body)]]]
        assert status(lab.pins, stop[0], hidden) == "stopped"
        # A hides the completed certificate. Only B in this report set admits preparation.
        lab.restart("B")
        reports = [lab.omission([], 1)] + lab.tick("BD", [], 1)
        assert [r[1] is not None for r in reports] == [False, True, False]
        assert lab.ask("B", [], ["propose", 1, [reports, use]]) is None
        assert lab.ask("B", [], ["propose", 1, [reports, ["replace", "E"]]]) is None
        lab.tick("C", [], 1)
        for seat in "BCD":
            lab.restart(seat)
            assert lab.ask(seat, [], ["commit", 0, proof]) is None
        assert lab.tick("BD", [], 1) == reports[1:]
        # Skip two attempted coordinators before recertifying with D.
        lab.tick("BCD", [], 2)
        later = lab.tick("BCD", [], 3)
        restored = lab.decide("BCD", [], use, 3, later)
        assert restored[0][0][1] == stop
        assert verify(lab.pins, restored) == verify(lab.pins, hidden)
        assert status(lab.pins, stop[0], restored, pending, [], hidden) == "stopped"
        assert status(lab.pins, lab.intent(attempt="s2")[0], restored) == "unconfirmed"
        reports2 = lab.tick("BCD", restored, 1)
        denied = lab.decide("BCD", restored, use, 1, reports2)
        assert verify(lab.pins, denied)["seen"]["u1"][1] == "denied"
        assert verify(lab.pins, hidden + denied[1:]) == verify(lab.pins, denied)
        assert not lab.collect("BCD", restored, ["propose", 1, [reports2, stop]])
        # Recovery reports do not contain prefixes or plaintext records.
        for seat in list(lab.workers):
            lab.restart(seat)
        material = wire([reports, later, reports2]) + b"".join(
            p.read_bytes() for p in lab.directory.iterdir())
        for marker in (b"C-0001", b"CASE-STATUS/1", b"IN_REVIEW", b"RECEIVED", b"DECIDED"):
            assert marker not in material
        assert wire(stop) not in wire(reports2)
        print("PASS hidden ABC commit | one honest witness suffices, original stop survives to view 3")
        print("PASS restarts, delayed certificate, unchanged parent and five privacy marker checks")


def delayed_prepare():
    with Cluster("D") as lab:
        stop = lab.intent()
        old = lab.prepare("ABC", [], 0, [], stop)
        # Three signatures exist, but nobody accepted the complete preparation for commit.
        notices = lab.tick("ABC", [], 1)
        assert all(r[1] is None for r in notices)
        for i in "ABC":
            lab.restart(i)
        assert lab.collect("ABC", [], ["commit", 0, old]) == []
        other = lab.decide("ABC", [], lab.intent("use", "g2", "u"), 1, notices)
        assert status(lab.pins, stop[0], other) == "unconfirmed"
        retry = lab.decide("ABC", other, stop)
        assert status(lab.pins, stop[0], retry) == "stopped"
        refused(lab.decide, "ABC", retry, lab.intent("use", "g1", "s1"))
        print("PASS old prepare cannot finalise after reports | same stop retried at next position")


def highest():
    with Cluster("D") as lab:
        stop, use = lab.intent(), lab.intent("use", "g1", "u")
        p0 = lab.prepare("ABC", [], 0, [], stop)
        assert lab.ask("A", [], ["commit", 0, p0])
        # B and C know no preparation. D omits the old proof.
        reports = lab.tick("BC", [], 1) + [lab.omission([], 1)]
        lab.tick("A", [], 1)
        p1 = lab.prepare("ABC", [], 1, reports, use)
        assert lab.ask("C", [], ["commit", 1, p1])
        later = lab.tick("ABC", [], 2)
        assert [r[1][0] if r[1] else None for r in later] == [0, None, 1]
        assert lab.ask("C", [], ["propose", 2, [later, stop]]) is None
        chosen = lab.decide("ABC", [], stop, 2, later)
        assert status(lab.pins, stop[0], chosen) == "use approved"
        blocked = lab.decide("ABC", chosen, stop)
        assert verify(lab.pins, blocked)["seen"]["s1"][1] == "denied"
        assert status(lab.pins, stop[0], blocked) == "use approved"
        print("PASS two prepared values from different views | highest wins, prior use distinguished")


def invalid():
    with Cluster("B") as lab:
        stop, use = lab.intent(), lab.intent("use", "g1", "u")
        refused(lab.decide, "ACD", [], Lab.intent(lab))  # legacy caller signature
        proof = lab.prepare("ACD", [], 0, [], stop)
        assert lab.ask("A", [], ["commit", 0, proof])
        reports = lab.tick("ACD", [], 1)
        assert lab.ask("A", [], ["propose", 1, [reports, stop]]) is None
        # B signs an invalid choice. Workers must check the evidence themselves.
        def forged(rs, request=stop, role="propose"):
            body, _ = ballot(lab.pins, initial(lab.pins), 1, request)
            sig = lab.faulty(role, [body, digest(rs)])[1]
            return ["prepare", 1, [rs, request, sig]]
        wrong = [forged(reports, use), forged(reports, role="commit"), forged(reports[:2]),
                 forged([reports[0]] * 3), forged(reports[:2] + [lab.omission([], 2)])]
        for bad in (None, [0, None, proof[2]], [0, use, proof[2]], [0, stop, proof[2][:2]]):
            changed = deepcopy(reports)
            changed[0][1] = bad
            wrong.append(forged(changed))
        # A valid outer report cannot legitimise a malformed inner proof.
        fake = [0, use, proof[2]]
        report = ["B", fake, lab.faulty("report", [context(initial(lab.pins)), 1, fake])[1]]
        wrong.append(forged(reports[1:] + [report]))
        for event in wrong:
            assert not lab.collect("ACD", [], event)
        valid = lab.decide("ACD", [], use, 1, reports)
        assert status(lab.pins, stop[0], valid) == "stopped"
        refused(verify, lab.pins, [[valid[0][0], proof[2]]])
        refused(verify, lab.pins, [[proof, valid[0][1]]])
        refused(verify, lab.pins, [[valid[0][0], valid[0][1][:1] * 3]])
        refused(verify, dict(lab.pins, C=lab.pins["A"]), valid)
        refused(policy.verify, lab.pins, valid)
        print("PASS ten invalid proposals plus wrong leader, legacy, mixed view, role and identity checks")


def handover():
    with Cluster("A") as lab:
        stop = lab.intent()
        decided = lab.decide("BCD", [], stop)
        transfer = lab.prepare("BCD", decided, 0, [], ["replace", "E"])
        partial = lab.collect("BC", decided, ["commit", 0, transfer])
        refused(verify, lab.pins, decided + [[transfer, partial]])
        reports = lab.tick("BCD", decided, 1)
        refused(reports_for, lab.pins, initial(lab.pins), 1, reports)
        cut = lab.decide("BCD", decided, ["replace", "F"], 1, reports)
        assert verify(lab.pins, cut)["roster"] == "ABCE"
        assert lab.ask("D", cut, ["ready", 0, None]) is None
        refused(lab.activate, "BC", cut)
        live = lab.activate("BCE", cut)
        assert lab.ask("D", live, ["timeout", 1, None]) is None
        again = lab.tick("BCE", live, 1)
        refused(reports_for, lab.pins, verify(lab.pins, live), 1, reports)
        last = lab.decide("BCE", live, lab.intent("use", "g1", "u"), 1, again)
        assert verify(lab.pins, last)["seen"]["u"][1] == "denied"
        assert status(lab.pins, stop[0], last) == "stopped"
        print("PASS recovered replacement E over F | old roster excluded, prior stop still effective")


def partitions():
    with Cluster(None) as lab:
        request = lab.intent()
        split = lab.prepare("AB", [], 0, [], request)
        assert not lab.collect("AB", [], ["commit", 0, split])
        left = lab.tick("AB", [], 1)
        right = lab.tick("CD", [], 1)
        for group in (left, right):
            refused(reports_for, lab.pins, initial(lab.pins), 1, group)
        healed = lab.decide("ABC", [], request, 1, left + right[:1])
        assert status(lab.pins, request[0], healed) == "stopped"
        print("PASS two pairs cannot progress alone | three members complete after healing")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Use assertions")
    for scenario in (split, hidden_commit, delayed_prepare, highest, invalid, handover, partitions):
        scenario()
