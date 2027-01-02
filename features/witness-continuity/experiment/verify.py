"""One-host fault schedules. All resets are confined to new, disposable test roots."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import os
import secrets
from threading import Barrier

from ensemble import (Driver, Guarded, NAMES, SEATS, c, confirm, need, network, select_votes,
                      stamp, verify_votes, wire)
from driver import delivery
import lab
from witness import decode, encode, scope

OK = b"STATUS IN_REVIEW\n"
NO = delivery.NO


def refused(fn, *args):
    try:
        fn(*args)
    except c.Refused:
        return
    raise AssertionError("unexpected acceptance")


def save(net):
    return {name: (net.root / name / ("journal.db" if name in SEATS else "head.db")).read_bytes()
            for name in SEATS + NAMES}


def reset(net, group, saved, names):
    for name in names:
        voter = name in SEATS
        pool = net if voter else group
        pool.stop(name)
        (net.root / name / ("journal.db" if voter else "head.db")).write_bytes(saved[name])
        pool.start(name)
    lab.restore(net.t)


def no_local_release(net):
    need(delivery.state(net.t) == (2, 0, 0))


def rotation():
    with network() as (net, g):
        d = Guarded(net.t, g)
        for i, (voter, witness) in enumerate(zip(SEATS, NAMES)):
            net.stop(voter)
            g.stop(witness)
            v = 1 if voter == "A" else 0
            if i == 0:
                need(d.read(v) == OK)
            else:
                d.decide(d.intent("g4", "use"), v)
                need(d.state[8][0][2] == "denied")
            need(g.observe(stamp(g.domain, d.state)) == 3)
            net.start(voter)
            g.start(witness)
        d.decide(d.intent("g2", "use"))
        need(d.state[6] == ["used", "used", "open"])
        need(g.observe(stamp(g.domain, d.state)) == 4)
    print("PASS four successive paired outages | certified parent recovered laggards, shared budget held, g2 worked")


def overlap():
    for lost in ("", "J", "JK"):
        with network() as (net, g):
            versions = save(net)
            net.stop("D")
            g.stop("M")
            first = Guarded(net.t, g)
            need(first.read() == OK)
            net.stop("C")
            g.stop("L")
            reset(net, g, versions, "AB" + lost)
            net.start("D")
            g.start("M")
            second = Guarded(net.t, g)
            need(len(second.recover()) == 3 and not second.chain)
            reply = second.read()
            # The voters actually approved a different operation in the same slot.
            need(second.state[6][0] == "used" and first.state[2] != second.state[2])
            need(len(second.receipt[1]) == 3)
            refused(verify_votes, g.witnesses, stamp(g.domain, second.state), first.certificate)
            if lost == "JK":
                need(reply == OK)
            else:
                need(reply == NO)
                no_local_release(net)
    print("PASS ABC to ABD | both overlapping voters rolled back, 0 or 1 overlapping witness lost, no repeat")
    print("CONTROL JKL to JKM | restoring both overlapping witnesses as well repeated disclosure")


def total_voter_restore():
    with network() as (net, g):
        versions = save(net)
        d = Guarded(net.t, g)
        need(d.read() == OK)
        reset(net, g, versions, SEATS)
        fresh = Guarded(net.t, g)
        need(fresh.read() == NO and fresh.state[6][0] == "used")
        no_local_release(net)
        need(g.observe(stamp(g.domain, d.state)) == 4)
        # Negative control. A resource that ignores the witness requirement can still disclose.
        reset(net, g, versions, SEATS)
        need(Driver(net.t).read() == OK)
    print("PASS complete voter rollback and two restored record files | both quorums required, no repeat")
    print("CONTROL a resource bypassing witnesses disclosed the status again")


def controls():
    for action in ("stop", "freeze"):
        with network() as (net, g):
            versions = save(net)
            d = Guarded(net.t, g)
            d.decide(d.intent("g1", "stop") if action == "stop" else d.change("freeze"))
            saved_head = stamp(g.domain, d.state)
            need(g.observe(saved_head) == 4)
            reset(net, g, versions, SEATS)
            # Voters create a longer internally valid fork, omitting the restriction.
            other = Driver(net.t)
            other.decide(other.intent("g2", "use"))
            before = other.state
            entry = other.decide(other.intent("g1", "use"))
            need(other.state[6][0] == "used" and other.state[1] == 2)
            for predecessor in ([], d.certificate):
                packet = [before, predecessor, entry, other.receipt[1]]
                need(g.ask(["advance", packet]) == [])
            need(g.observe(saved_head) == 4)
            no_local_release(net)
    print("PASS longer voter forks omitting a witnessed stop or freeze refused with absent or wrong parent proof")


def interruption():
    with network() as (net, g):
        d = Guarded(net.t, g)

        def lost():
            raise OSError("synthetic loss before record commit")

        need(d.read(hook=lost) == NO)
        no_local_release(net)
        for name in NAMES:
            g.stop(name)
            g.start(name)
        need(g.observe(stamp(g.domain, d.state)) == 4)
        recovery = Guarded(net.t, g)
        recovery.recover()
        # Reproduce a lost certificate from the exact retained proposal, never a new read.
        entry = recovery.chain[0]
        packet = [c.genesis(d.pins), [], entry, d.receipt[1]]
        recovery.certificate = g.advance(packet, recovery.state)
        need(recovery.read() == NO and recovery.state[8][0][2] == "denied")
        no_local_release(net)
    print("PASS interruption before record commit | restart, exact receipt repair and no repeat")
    print("LIMIT the grant can be consumed without a delivered reply")


def tests_of_evidence():
    with network() as (net, g):
        d = Guarded(net.t, g)
        need(d.read() == OK)
        head = stamp(g.domain, d.state)
        votes = d.certificate
        need(decode(encode(head)) == head)
        refused(verify_votes, g.witnesses, head, [votes[0]]*3)
        refused(verify_votes, g.witnesses, head, d.receipt[1])
        refused(verify_votes, g.witnesses, ["1"*64, *head[1:]], votes)
        refused(scope, d.pins, dict(g.witnesses, J=d.pins["A"]))
        need(len(select_votes(g.witnesses, head, [*votes[:3], ["M", "0"*128]])) == 3)
        challenge = secrets.token_hex(32)
        reports = g.ask(["observe", challenge])
        need(confirm(g.witnesses, challenge, head, reports) == 4)
        refused(confirm, g.witnesses, secrets.token_hex(32), head, reports)
        refused(confirm, g.witnesses, challenge, head, [reports[0]]*3)
        refused(verify_votes, g.witnesses, head, [[r[0], r[2]] for r in reports])
        packet = [c.genesis(d.pins), [], d.chain[0], d.receipt[1]]
        for which in range(4):
            damaged = deepcopy(packet)
            if which == 0:
                damaged[0][7][0] = 0
            elif which == 1:
                damaged[2][0][2] = []
            elif which == 2:
                damaged[2][1] = []
            else:
                damaged[3] = []
            need(g.ask(["advance", damaged]) == [])
        need(g.observe(head) == 4)
    print("PASS repeated identity, wrong role/root/key, replayed challenge and four malformed transition proofs refused")


def contention():
    with network() as (net, g):
        versions = save(net)
        candidates = []
        for i in range(2):
            if i:
                reset(net, g, versions, SEATS)
            d = Driver(net.t)
            entry = d.decide(d.intent("g1", "use" if i == 0 else "stop"))
            candidates.append(([c.genesis(d.pins), [], entry, d.receipt[1]], d.state))
        # Two signatures on each fork. Neither side can clear the other's lock.
        for (packet, _), seats in zip(candidates, ("JK", "LM")):
            need(len(g.ask(["advance", packet], seats)) == 2)
        barrier = Barrier(2)

        def compete(candidate):
            packet, state = candidate
            barrier.wait(timeout=5)
            return g.ask(["advance", packet])

        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(compete, candidates))
        for (_, state), votes in zip(candidates, replies):
            need(len(votes) == 2)
            refused(verify_votes, g.witnesses, stamp(g.domain, state), votes)
        no_local_release(net)
    print("STALL two incompatible pairs remained locked | no authority to release or reset by timeout")


if __name__ == "__main__":
    os.umask(0o077)
    rotation()
    overlap()
    total_voter_restore()
    controls()
    interruption()
    tests_of_evidence()
    contention()
