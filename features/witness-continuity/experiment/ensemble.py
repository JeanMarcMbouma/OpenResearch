"""Separate TLS peers and a guarded synthetic record path. One-host lab controls only."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from pathlib import Path
import secrets
import select
import socket
import subprocess
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key

from witness import NAMES, OBSERVE, VOTE, SEATS, c, fixed, need, provision, scope, stamp, threshold, transport, verify_votes, wire
from driver import Driver, scan
import roles
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "distributed-lab" / "experiment"))
from run import cluster
from voting import verify


class Ensemble:
    def __init__(self, root, pins):
        self.root, self.pins = root, pins
        self.workers, self.routes, self.witnesses, self.certs = {}, {}, {}, {}
        self.client = root / "relay"
        self.client.mkdir()
        self.certs["T"] = transport.create(self.client, "T")
        with ExitStack() as stack:
            for name, role in zip(NAMES, SEATS):
                folder = root / name
                folder.mkdir()
                key = Key.generate()
                roles.save(folder / "witness.key", key.private_bytes_raw())
                self.witnesses[name] = key.public_key().public_bytes_raw().hex()
                self.certs[role] = transport.create(folder, role)
                sock = stack.enter_context(socket.socket())
                sock.bind(("127.0.0.1", 0))
                self.routes[name] = sock.getsockname()[1]
        self.domain = scope(pins, self.witnesses)
        for name in NAMES:
            folder = root / name
            provision(folder, pins, self.witnesses)
            roles.save(folder / "setup.json",
                       wire([name, pins, self.witnesses, self.certs, self.routes[name]]))

    def start(self, name):
        need(name not in self.workers)
        p = subprocess.Popen([sys.executable, "-B", Path(__file__).with_name("witness.py"),
                              self.root / name], stdout=subprocess.PIPE, text=True)
        self.workers[name] = p
        need(select.select([p.stdout], [], [], 10)[0])
        need(p.stdout.readline().strip() == "ready " + str(self.routes[name]))

    def stop(self, name):
        p = self.workers.pop(name)
        p.kill()
        code = p.wait(timeout=5)
        p.stdout.close()
        need(code == -9)

    def ask(self, request, names=NAMES):
        scan(wire(request))

        def one(name):
            try:
                role = SEATS[NAMES.index(name)]
                reply = transport.call(self.client, self.certs, role, "127.0.0.1",
                                       self.routes[name], request)
                if type(reply) is list and reply and reply[0] == name:
                    return reply
            except OSError:
                pass
            return None

        with ThreadPoolExecutor(4) as pool:
            return [r for r in pool.map(one, names) if r is not None]

    def advance(self, packet, after, names=NAMES):
        return select_votes(self.witnesses, stamp(self.domain, after),
                            self.ask(["advance", packet], names))

    def observe(self, expected):
        challenge = secrets.token_hex(32)
        reports = self.ask(["observe", challenge])
        return confirm(self.witnesses, challenge, expected, reports)


def select_votes(witnesses, expected, replies):
    accepted = {}
    for reply in replies:
        try:
            name, signature = fixed(reply, 2)
            need(type(name) is str and name in witnesses)
            c.check(witnesses[name], VOTE, expected, signature)
            accepted[name] = reply
        except ValueError:
            continue
    votes = list(accepted.values())
    verify_votes(witnesses, expected, votes)
    return votes


def confirm(witnesses, challenge, expected, reports):
    c.hex32(challenge)
    seen = set()
    for report in reports:
        name, head, signature = fixed(report, 3)
        need(name in witnesses and name not in seen)
        c.check(witnesses[name], OBSERVE, [challenge, head], signature)
        need(wire(head) == wire(expected))
        seen.add(name)
    need(len(seen) >= threshold(witnesses))
    return len(seen)


@contextmanager
def network():
    with cluster() as net:
        group = Ensemble(net.root, Driver(net.t).pins)
        try:
            for name in NAMES:
                group.start(name)
            yield net, group
        finally:
            for name in list(group.workers):
                group.stop(name)


class Guarded(Driver):
    """A Phase 26 agreement becomes a candidate until the second quorum signs."""

    def __init__(self, folder, group):
        super().__init__(folder)
        need(self.pins == group.pins)
        self.group = group
        self.certificate = []

    def decide(self, event, v=0):
        before, parent_votes = self.state, self.certificate
        entry = super().decide(event, v)
        # Do not reuse this driver after an unresolved transition.
        self.certificate = []
        packet = [before, parent_votes, entry, self.receipt[1]]
        self.certificate = self.group.advance(packet, self.state)
        return entry

    def eligible(self, before, pending, entry):
        super().eligible(before, pending, entry)
        state = verify(self.pins, before + [entry])
        verify_votes(self.group.witnesses, stamp(self.group.domain, state), self.certificate)
        return True
