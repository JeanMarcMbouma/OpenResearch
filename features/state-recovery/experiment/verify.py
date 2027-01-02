"""Phase 24 synthetic tests. Local keys, worker pipes and temporary SQLite only."""
from copy import deepcopy
from itertools import permutations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey

from recovery import (BOX, MAX_BYTES, Observer, Refused, decode, digest, initial,
                      transfer_context, verify, wire)
from protocol import check, prepared, status
from testbed import Cluster


def refused(fn, *args):
    try:
        fn(*args)
    except Refused:
        return
    raise AssertionError("expected refusal")


class Lab(Cluster):
    def __init__(self, liar="D"):
        super().__init__(liar)
        self.reader = Ed25519PrivateKey.generate()
        self.storage = X25519PrivateKey.generate()
        self.pins["R"] = self.reader.public_key().public_bytes_raw().hex()
        self.path = self.directory / "observer.sqlite"
        self.observer = self.open()

    def open(self):
        return Observer(self.path, self.pins, self.reader, self.storage)

    def reset(self, wipe=False):
        self.observer.close()
        if wipe:
            self.path.unlink()
        self.observer = self.open()
        assert self.observer.progress() == {"state": "pending"}
        return self.observer

    def __exit__(self, *args):
        self.observer.close()
        super().__exit__(*args)

    def learn(self, seats, chain):
        expected = verify(self.pins, chain)["head"]
        for seat in seats:
            assert self.ask(seat, chain, ["learn", 0, None]) == expected

    def export(self, seat, request):
        return bytes.fromhex(self.ask(seat, [], ["export", request]))

    def wrap(self, chain, request):
        # Even an outsider can encrypt to a public key. Only signed contents count.
        key = X25519PublicKey.from_public_bytes(bytes.fromhex(request[0][-1]))
        return BOX.encrypt(wire(chain), key, transfer_context(initial(self.pins)["root"], request))

    def restored(self):
        return verify(self.pins, self.observer._archive())


def hidden_stop():
    with Lab("A") as lab:
        stop = lab.intent()
        proof = lab.prepare("BCD", [], 0, [], stop)
        body, _ = prepared(lab.pins, initial(lab.pins), proof)
        commits = lab.collect("BC", [], ["commit", 0, proof])
        hidden = [[proof, commits + [lab.faulty("commit", body)]]]
        assert status(lab.pins, stop[0], hidden) == "stopped"
        obs = lab.reset(wipe=True)
        request = obs.begin()
        # A withholds the assembled certificate. Nobody has called learn on BCD.
        reports = lab.collect("BCD", [], ["poll", request])
        assert {r[0] for r in reports} == set("BCD")
        for seat, head, sig in reports:
            check(lab.pins[seat], "24/learned", head, sig)
            assert head == [obs.root, digest(request), 0, "genesis"]
        assert lab.collect("BCD", [], ["export", request]) == []
        print("CONTROL three fresh honest learned-head reports omit an already certified stop")
        # BCD use Phase 23's change of view without A. The marker loses this position.
        changes = lab.tick("BCD", [], 1)
        first = lab.decide("BCD", [], request, 1, changes)
        assert verify(lab.pins, first) == verify(lab.pins, hidden)
        lab.learn("BCD", first)
        assert not lab.collect("BCD", [], ["export", request])
        changes = lab.tick("BCD", first, 1)
        chain = lab.decide("BCD", first, request, 1, changes)
        lab.learn("BCD", chain)
        lab.restart("B")
        for stale in ([], hidden, first, [chain[-1]]):
            refused(obs.install, lab.wrap(stale, request))
        # Peer B can supply a complete result even while A is silent.
        packet = lab.export("B", request)
        assert obs.install(packet) == {"state": "verified through", "position": 2}
        assert lab.restored()["grants"]["g1"] == "stopped"
        refused(obs.install, packet)
        assert lab.collect("BCD", chain, ["prepare", 0, []]) == []
        changes = lab.tick("BCD", chain, 1)
        denied = lab.decide("BCD", chain, lab.intent("use", "g1", "u1"), 1, changes)
        assert verify(lab.pins, denied)["seen"]["u1"][1] == "denied"
        changes = lab.tick("BCD", denied, 1)
        allowed = lab.decide("BCD", denied, lab.intent("use", "g2", "u2"), 1, changes)
        assert verify(lab.pins, allowed)["seen"]["u2"][1] == "used"
        print("PASS A withholds | BCD recover stop first, marker second, unrelated use still works")


def delay():
    with Lab() as lab:
        obs = lab.observer
        request = obs.begin()
        marked = lab.decide("ABC", [], request)
        lab.learn("ABC", marked)
        in_flight = lab.export("A", request)
        stop = lab.intent()
        stopped = lab.decide("ABC", marked, stop)
        lab.learn("ABC", stopped)
        assert obs.install(in_flight) == {"state": "verified through", "position": 1}
        assert lab.restored()["grants"]["g1"] == "open"
        assert status(lab.pins, stop[0], stopped, obs._archive()) == "stopped"
        assert "open" not in wire(obs.progress()).decode()
        # Treating this snapshot as a local permission would be wrong.
        denied = lab.decide("ABC", stopped, lab.intent("use", "g1", "u1"))
        assert verify(lab.pins, denied)["seen"]["u1"][1] == "denied"
        next_request = obs.begin()
        latest = lab.decide("ABC", denied, next_request)
        lab.learn("ABC", latest)
        refused(obs.install, in_flight)
        assert obs.install(lab.export("C", next_request))["position"] == 4
        assert lab.restored()["grants"]["g1"] == "stopped"
        print("LIMIT stop commits in transit | position 1 still says open, live use denied, position 4 stopped")


def validate_transfer():
    with Lab() as lab:
        obs = lab.observer
        request = obs.begin()
        use = lab.intent("use", "g1", "useprivate887")
        spent = lab.decide("ABC", [], use)
        stopped = lab.decide("ABC", spent, lab.intent("stop", "g2", "stopprivate982"))
        marked = lab.decide("ABC", stopped, request)
        lab.learn("ABC", marked)
        packet = lab.export("A", request)
        info = transfer_context(obs.root, request)
        refused(decode, packet, X25519PrivateKey.generate(), info)
        refused(decode, packet, obs.private, b"other institution")
        refused(obs.install, packet[:-1])
        refused(obs.install, bytes(MAX_BYTES + 1))
        refused(obs.install, bytes([packet[0] ^ 1]) + packet[1:])
        for index, change in [(1, "other"), (2, "caller"), (3, "1"*64), (4, "2"*64)]:
            tampered = deepcopy(request)
            tampered[0][index] = change
            assert lab.ask("A", [], ["export", tampered]) is None
            assert lab.ask("B", [], ["poll", tampered]) is None
        refused(Observer, lab.path, {}, lab.reader, lab.storage)
        refused(Observer, lab.path, lab.pins, Ed25519PrivateKey.generate(), lab.storage)
        refused(verify, dict(lab.pins, A=lab.pins["E"], E=lab.pins["A"]), marked)
        bad = [marked[:-1], marked[1:], marked[::2], list(reversed(marked)), marked * 2]
        for kind in ("duplicate", "partial", "wrong", "extra"):
            entry = deepcopy(marked)
            if kind == "duplicate":
                entry[-1][1] = [entry[-1][1][0]] * 3
            elif kind == "partial":
                entry[-1][1].pop()
            elif kind == "wrong":
                entry[0][0][1][0][0] = "stop"
            else:
                entry[0].append("unexpected")
            bad.append(entry)
        for chain in bad:
            refused(obs.install, lab.wrap(chain, request))
            assert obs.progress() == {"state": "pending"} and obs._archive() == []
        assert obs.install(packet)["position"] == 3
        assert lab.restored() == verify(lab.pins, marked)
        assert lab.restored()["left"]["a"] == 0
        denied = lab.decide("ABC", marked, lab.intent("use", "g4", "u4"))
        assert verify(lab.pins, denied)["seen"]["u4"][1] == "denied"
        refused(lab.decide, "ABC", denied, request)
        assert set(obs.progress()) == {"state", "position"}
        markers = [b"C-0001", b"RECEIVED", b"IN_REVIEW", b"DECIDED", b"CASE-STATUS/1",
                   b"useprivate887", b"stopprivate982", b"case-status-lab"]
        for payload in (packet, lab.path.read_bytes(), wire(obs.progress())):
            assert all(marker not in payload for marker in markers)
        assert b"useprivate887" in wire(obs._archive())
        print("PASS nine invalid encrypted histories rejected | scope, identity, tampering and replay checked")
        print("PASS spent allowance retained | eight markers absent from transfer, archive bytes and progress")


def interruption():
    with Lab() as lab:
        obs = lab.observer
        first = obs.begin()
        chain = lab.decide("ABC", [], first)
        lab.learn("ABC", chain)
        obs.install(lab.export("A", first))
        old = lab.restored()
        request = obs.begin()
        stopped = lab.decide("ABC", chain, lab.intent())
        marked = lab.decide("ABC", stopped, request)
        lab.learn("ABC", marked)
        delayed = lab.export("B", request)
        try:
            obs.install(delayed, interrupt=True)
        except InterruptedError:
            pass
        else:
            raise AssertionError("expected interruption")
        obs = lab.reset()
        assert lab.restored() == old and obs.position is None
        refused(obs.install, delayed)
        fresh = obs.begin()
        refused(obs.install, delayed)
        refused(obs.install, lab.wrap(marked, fresh))
        current = lab.decide("ABC", marked, fresh)
        lab.learn("ABC", current)
        obs.install(lab.export("C", fresh))
        assert lab.restored()["grants"]["g1"] == "stopped"
        lab.reset()
        assert lab.restored() == verify(lab.pins, current)
        obs = lab.reset(wipe=True)
        assert obs._archive() == []
        last = obs.begin()
        final = lab.decide("ABC", current, last)
        lab.learn("ABC", final)
        obs.install(lab.export("A", last))
        assert lab.restored() == verify(lab.pins, final)
        print("PASS staged write rolled back | restart, prior archive, fresh challenge and total file loss")


def seat_loss():
    with Lab(None) as lab:
        stop = lab.decide("ABD", [], lab.intent())
        lab.restart("D", lose_disk=True)
        # Never ask D to sign under that identity again.
        request = lab.observer.begin()
        cut = lab.decide("ABC", stop, ["replace", "E"])
        active = lab.activate("ABE", cut)
        final = lab.decide("BCE", active, request)
        lab.learn("BCE", final)
        for chain in [cut, cut + final[-1:], [stop[0]] + final[2:]]:
            refused(lab.observer.install, lab.wrap(chain, request))
        forged = deepcopy(final)
        forged[-1][1][2][0] = "D"
        refused(lab.observer.install, lab.wrap(forged, request))
        lab.observer.install(lab.export("E", request))
        recovered = lab.restored()
        assert recovered["roster"] == "ABCE" and recovered["grants"]["g1"] == "stopped"
        assert "D" not in lab.workers and "R" not in lab.workers
        print("PASS wiped D stays offline | E admitted, readiness and membership verified")
    with Lab("A") as lab:
        lab.tick("D", [], 1)
        lab.restart("D", lose_disk=True)
        obs = lab.observer
        request = obs.begin()
        reports = lab.tick("BC", [], 1)
        refused(lab.decide, "BC", [], request, 1, reports)
        assert obs.progress() == {"state": "pending"}
        print("STALL D lost and A withholding | two voters cannot recover authority")


def source_order():
    # Rotate the dishonest identity and try every contact order, including
    # stale evidence first. Try a separate pass containing only incomplete sources.
    completed = stale_first = 0
    for missing in "ABCD":
        with Lab(missing) as lab:
            honest = "ABCD".replace(missing, "")

            def order(chain, request):
                if missing == "A":
                    return lab.decide(honest, chain, request, 1, lab.tick(honest, chain, 1))
                return lab.decide(honest, chain, request)

            stopped = order([], lab.intent())
            for sequence in permutations("ABCD"):
                obs = lab.reset(wipe=True)
                request = obs.begin()
                chain = order(stopped, request)
                lab.learn(honest, chain)
                stale = lab.wrap(stopped, request)

                def timeout(_):
                    raise TimeoutError()

                def contact(seat):
                    if seat == missing:
                        return lambda _: stale
                    return lambda req: lab.export(seat, req)

                assert obs.retrieve([timeout, lambda _: stale, lambda _: None]) == {"state": "pending"}
                assert obs._archive() == []
                result = obs.retrieve(contact(seat) for seat in sequence)
                assert result["position"] == len(chain)
                assert lab.restored() == verify(lab.pins, chain)
                assert lab.restored()["grants"]["g1"] == "stopped"
                stale_first += sequence[0] == missing
                completed += 1
                stopped = chain
    assert (completed, stale_first) == (96, 24)
    print("PASS 96 source orders across four faulty seats | stale source first in 24, no valid source stays pending")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    for case in (hidden_stop, delay, validate_transfer, interruption, seat_loss, source_order):
        case()
