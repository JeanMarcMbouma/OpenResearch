"""Seven separate stores in one process. Compare failing pairs and triples."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from rolling import AUTHORITY, Key, candidate, public
from witness import LARGE, Witness, c, need, provision, scope, stamp, verify_votes


def scenario(root, lost):
    first = "JKLMN"
    second = "JKLUV"
    keys = {k: Key.generate() for k in AUTHORITY + LARGE}
    pins = public({k: keys[k] for k in AUTHORITY})
    roster = public({k: keys[k] for k in LARGE})
    domain = scope(pins, roster)
    for name in LARGE:
        (root / name).mkdir()
        provision(root / name, pins, roster)
    old = {k: (root / k / "head.db").read_bytes() for k in lost}

    def submit(active, parent, previous, grant, op):
        after, entry, learned = candidate(keys, pins, parent, grant, op)
        votes = []
        for name in active:
            w = Witness(root / name, name, keys[name], pins, roster)
            try:
                vote = w.handle(["advance", [parent, previous, entry, learned]])
                votes.append(vote)
            except c.Refused:
                pass
            finally:
                w.db.close()
        return after, votes

    start = c.genesis(pins)
    stopped, cert = submit(first, start, [], "g1", "stop")
    verify_votes(roster, stamp(domain, stopped), cert)
    for name, data in old.items():
        (root / name / "head.db").write_bytes(data)
    conflict, other = submit(second, start, [], "g1", "use")
    need(len(other) == 2 + len(lost))
    if len(lost) == 3:
        verify_votes(roster, stamp(domain, conflict), other)
        return

    try:
        verify_votes(roster, stamp(domain, conflict), other)
    except c.Refused:
        pass
    else:
        raise AssertionError("four signatures sufficed")
    # A strict local-parent match would admit only the three remaining supporters.
    # The signed parent proves which state won. Advance only to its child.
    eligible = 0
    for name in LARGE:
        w = Witness(root / name, name, keys[name], pins, roster)
        try:
            eligible += w.current() == stamp(domain, stopped)
        finally:
            w.db.close()
    need(eligible == 3)
    after, votes = submit(LARGE, stopped, cert, "g2", "use")
    verify_votes(roster, stamp(domain, after), votes)
    need(len(votes) == 7 and after[6][:2] == ["stopped", "used"])
    _, stale = submit(LARGE, start, [], "g1", "use")
    need(stale == [])


def outage(root):
    keys = {k: Key.generate() for k in AUTHORITY + LARGE}
    pins = public({k: keys[k] for k in AUTHORITY})
    roster = public({k: keys[k] for k in LARGE})
    domain = scope(pins, roster)
    with ExitStack() as stack:
        peers = {}
        for name in LARGE:
            (root / name).mkdir()
            provision(root / name, pins, roster)
            peers[name] = Witness(root / name, name, keys[name], pins, roster)
            stack.callback(peers[name].db.close)
        state, proof = c.genesis(pins), []
        for active, grant, op in (("JKLMN", "g1", "stop"), ("JKLUV", "g2", "use")):
            after, entry, learned = candidate(keys, pins, state, grant, op)
            votes = [peers[n].handle(["advance", [state, proof, entry, learned]]) for n in active]
            verify_votes(roster, stamp(domain, after), votes)
            state, proof = after, votes
        need(state[6][:2] == ["stopped", "used"])


if __name__ == "__main__":
    with TemporaryDirectory() as name:
        outage(Path(name))
    for lost in ("JK", "JKL"):
        with TemporaryDirectory() as name:
            scenario(Path(name), lost)
    print("PASS 5/7 with two absent per step | stop preserved and unrelated use certified")
    print("PASS 5/7 with two overlapping histories lost | only 4 signed conflicting use")
    print("PASS only 3 matched the parent locally | all 7 signed its certified successor, stale use refused")
    print("CONTROL three overlapping histories lost | conflicting stop and use both certified")
