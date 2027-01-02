"""Virtual time experiment. One silent member, three independent local timers.
Messages dropped before healing, bounded nonzero delays after it. No real-time SLA.
"""
from collections import defaultdict
from heapq import heappop, heappush
from itertools import count
from protocol import initial, leader, status, verify
from testbed import Cluster


def simulate(missing, heal, skew, relay=True):
    with Cluster(missing) as lab:
        honest = "ABCD".replace(missing, "")
        state = initial(lab.pins)
        wanted = lab.intent()
        queue, seq = [], count()
        counters = defaultdict(int)
        current = {s: -1 for s in honest}
        inbox = defaultdict(dict)
        done = {}
        now = 0

        def enqueue(t, to, kind, v, payload):
            heappush(queue, (t, next(seq), to, kind, v, payload))

        def multicast(sender, kind, v, payload):
            for to in honest:
                if now < heal and sender != to:
                    counters["lost"] += 1
                    continue
                delay = 1 + (ord(sender) + ord(to) + v) % 3
                enqueue(now + delay, to, kind, v, payload)

        def learn(s, v, chain):
            head = lab.ask(s, chain, ["learn", 0, None])
            assert head and head == verify(lab.pins, chain)["head"]
            done[s] = (head, v)

        def enter(s, v, evidence=None):
            if v:
                if evidence:
                    report = lab.ask(s, [], ["catchup", v, evidence])
                else:
                    report = lab.ask(s, [], ["timeout", v, None])
                assert report
                multicast(s, "report", v, report)
            current[s] = v
            enqueue(now + 4 * 2**v + skew * honest.index(s), s, "timer", v + 1, None)
            if v == 0 and leader(state, v) == s:
                multicast(s, "proposal", v, lab.offer([], v, [], wanted))

        for s in honest:
            enter(s, 0)
        while queue and len(done) < 3:
            now, _, s, kind, v, data = heappop(queue)
            if now > 300:
                break
            if s in done:
                continue
            if kind == "final":
                # A local timeout stops old signing, never verification of a
                # complete decision. Relay to a peer that already advanced.
                assert status(lab.pins, wanted[0], data) == "stopped"
                learn(s, v, data)
                counters["learned"] += 1
                continue
            if kind == "timer":
                if v == current[s] + 1:
                    enter(s, v)
                continue
            if v < current[s]:
                continue
            received = inbox[s, v, kind]
            if kind == "report":
                received[data[0]] = data
                reports = list(received.values())
                if v > current[s] and len(reports) >= 2:
                    enter(s, v, reports)
                    counters["catchup"] += 1
                if current[s] == v and s == leader(state, v) and len(reports) == 3:
                    multicast(s, "proposal", v, lab.offer([], v, reports, wanted))
                continue
            if v != current[s]:
                continue
            if kind == "proposal":
                vote = lab.ask(s, [], data)
                assert vote
                multicast(s, "prepare", v, vote)
                continue
            received[data[0]] = data
            if len(received) != 3:
                continue
            proof = [v, wanted, list(inbox[s, v, "prepare"].values())]
            if kind == "prepare":
                vote = lab.ask(s, [], ["commit", v, proof])
                assert vote
                multicast(s, "commit", v, vote)
            elif kind == "commit":
                chain = [[proof, list(received.values())]]
                assert status(lab.pins, wanted[0], chain) == "stopped"
                learn(s, v, chain)
                if relay:
                    multicast(s, "final", v, chain)

        assert missing not in lab.workers
        if relay and done:
            for s, (head, _) in done.items():
                lab.restart(s)
                recovered = lab.ask(s, [], ["lookup", 0, None])
                assert status(lab.pins, wanted[0], recovered) == "stopped"
                assert verify(lab.pins, recovered)["head"] == head
        return done, counters


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    stuck, _ = simulate("D", 0, 3, relay=False)
    assert set(stuck) == set("BC")
    print("CONTROL no final relay | B and C finish, A advances too soon and remains unresolved")
    total = catchups = learned = 0
    wins = defaultdict(int)
    for missing in "ABCD":
        for heal in (0, 10, 27, 55):
            for skew in (0, 3):
                done, counts = simulate(missing, heal, skew)
                assert len(done) == 3 and len({h for h, _ in done.values()}) == 1, (missing, heal, skew, done)
                wins[max(v for _, v in done.values())] += 1
                total += 1
                catchups += counts["catchup"]
                learned += counts["learned"]
    assert catchups and learned
    print(f"PASS {total} schedules | each honest worker retained the same stop after restart")
    print(f"RESULT final view counts {dict(sorted(wins.items()))} | {catchups} early catch-ups | {learned} learned by relay")
    done, counts = simulate("A", 1000, 3)
    assert not done and counts["lost"]
    print("STALL no cross-worker delivery through tick 300 | no confirmed stop")
    print("BOUND simulated timers and finite delay schedules only | no real-time guarantee")
