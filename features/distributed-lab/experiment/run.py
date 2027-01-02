"""Local fault controls for disposable loopback workers only."""
from contextlib import contextmanager, ExitStack
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import os
from pathlib import Path
import shutil
import select
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory

import lab
import roles
import transport
from driver import Driver, scan, delivery
from voting import SEATS, digest, need, verify, wire

HERE = Path(__file__).resolve().parent


def cli(*args, **kwargs):
    return subprocess.run([sys.executable, "-B", HERE / "lab.py", *args],
                          capture_output=True, text=True, timeout=40, **kwargs)


class Cluster:
    def __init__(self, root, use_cli=False):
        self.use_cli = use_cli
        self.root = root
        self.t = root / "T"
        self.workers = {}

    def provision(self):
        exchange = self.root / "exchange"
        exchange.mkdir()
        routes = {}
        with ExitStack() as stack:
            for who in SEATS:
                sock = stack.enter_context(socket.socket())
                sock.bind(("127.0.0.1", 0))
                routes[who] = sock.getsockname()
        roles.save(exchange / "routes.json", wire(routes))
        for who in SEATS+"T":
            folder = self.root / who
            if self.use_cli:
                cli("init", folder, who, check=True)
            else:
                roles.init(folder, who)
            shutil.copy(folder / (who + ".json"), exchange)
        expected = digest(roles.assemble(exchange))
        for who in SEATS+"T":
            if self.use_cli:
                need(cli("manifest", exchange, check=True).stdout.strip() == expected)
                need(cli("bind", self.root / who, who, exchange, "incorrect").returncode != 0)
                cli("bind", self.root / who, who, exchange, expected, check=True)
            else:
                roles.bind(self.root / who, who, exchange, expected)
        for who in SEATS:
            self.start(who)

    def start(self, who):
        need(who not in self.workers)
        p = subprocess.Popen([sys.executable, "-B", HERE / "lab.py", "serve", self.root / who],
                             stdout=subprocess.PIPE, text=True)
        self.workers[who] = p
        need(select.select([p.stdout], [], [], 10)[0] and p.stdout.readline().startswith("listening "))

    def stop(self, who):
        p = self.workers.pop(who)
        p.kill()
        code = p.wait(timeout=5)
        p.stdout.close()
        need(code == -9)

    def close(self):
        for who in list(self.workers):
            self.stop(who)


@contextmanager
def cluster(use_cli=False):
    with TemporaryDirectory() as name:
        labnet = Cluster(Path(name), use_cli)
        try:
            labnet.provision()
            yield labnet
        finally:
            labnet.close()


def missing():
    for who in SEATS:
        with cluster() as net:
            net.stop(who)
            d, _ = lab.trial(net.t, who)
            net.start(who)
            need(d.inspect()[who][0] == [])
            need("four matching" in cli("sync", net.t, net.t / "first-receipt.json", check=True).stdout)
            need(d.state[2] in cli("local", net.root / who, check=True).stdout)
            need(all(row[0] == d.chain for row in d.inspect().values()))
            for node in SEATS:
                scan((net.root / node / "journal.db").read_bytes())
    print("PASS 4/4 voter outages | one release, dual local restore, stale and fresh repeats refused")
    print("PASS 4/4 pending R refusals, S imports, unrelated g2 uses and returning voter catch-ups")
    print("LIMIT previously approved R packet arrived after rotation in 4/4 trials")
    print("CHECK five literal markers and hex forms absent in scanned frames and 16 journals")


def identity():
    with cluster(use_cli=True) as net:
        d = Driver(net.t)
        rogue = net.root / "unknown"
        rogue.mkdir()
        certs = {**d.certs, "T": transport.create(rogue, "T")}
        for who in SEATS:
            for route in SEATS:
                folder, pins = (rogue, certs) if who == route else (net.t, d.certs)
                try:
                    transport.call(folder, pins, who, *d.routes[route], ["inspect", [], "0"*64])
                except OSError:
                    continue
                raise AssertionError("unexpected transport success")
        need(len(d.inspect()) == 4)
        need(all(d.rpc(who, "lookup", None) is None for who in SEATS))
        need(len(d.inspect()) == 4)
        result = cli("trial", net.t, check=True)
        need("slot 6" in result.stdout and cli("trial", net.t).returncode != 0)
        need("unconfirmed {}" in cli("inspect", net.t, check=True).stdout)
    print("PASS 12 wrong routes and 4 untrusted drivers failed | 4 authenticated peers and CLI trial succeeded")


def isolation():
    with cluster() as net:
        d = Driver(net.t)
        net.stop("C")
        net.stop("D")
        need(d.read() == delivery.NO and delivery.state(net.t) == (2, 0, 0))
        need(d.faults == {"C": "transport", "D": "transport"})
        # A second relay with the old pair unavailable also has only two votes.
        net.stop("A")
        net.stop("B")
        net.start("C")
        net.start("D")
        other = Driver(net.t)
        need(other.read(2) == delivery.NO and other.faults == {"A": "transport", "B": "transport"})
        net.start("A")
        net.start("B")
        # View 3 explicitly abandons incomplete prepares and permits unrelated work.
        need(len(other.recover()) == 4 and not other.chain)
        other.decide(other.intent("g2", "use"), 3)
        need(other.state[6] == ["open", "used", "open"])
    print("PASS successive disjoint two-voter groups stalled | unrelated work completed after healing")


def hidden():
    for command in ("stop", "use"):
        with cluster() as net:
            d = Driver(net.t)
            net.stop("D")
            event = d.intent("g1", command)
            hidden = d.decide(event, publish=False)
            net.stop("B")
            net.stop("A")
            net.start("B")
            net.start("D")
            fresh = Driver(net.t)
            need(len(fresh.recover()) == 3 and fresh.chain == [])
            need(fresh.read(1) == delivery.NO)
            need(fresh.chain[0][0][1] == event and fresh.state == verify(d.pins, [hidden]))
            need(delivery.state(net.t) == (2, 0, 0))
            need(fresh.state[6][0] == ("used" if command == "use" else "stopped"))
            # A direct request to reuse the old slot after learn must also fail.
            need(d.rpc("B", "commit", hidden[0]) is None)
            fresh.decide(fresh.intent("g2", "use"), 1)
            need(fresh.state[6][1] == "used")
    print("PASS hidden stop and hidden use carried after B restart and A loss | neither released to new call")


def crash():
    with cluster() as net:
        code = """import os, sys
from pathlib import Path
from driver import Driver
Driver(Path(sys.argv[1])).read(hook=lambda: os._exit(73))"""
        p = subprocess.run([sys.executable, "-B", "-c", code, net.t], cwd=HERE, timeout=20)
        need(p.returncode == 73 and delivery.state(net.t) == (2, 0, 0))
        fresh = Driver(net.t)
        fresh.recover()
        need(fresh.state[6][0] == "used")
        need(fresh.read() == delivery.NO and fresh.state[8][0][2] == "denied")
        net.stop("A")
        (net.root / "A" / "journal.db").unlink()
        need(cli("serve", net.root / "A").returncode != 0)
        need(not (net.root / "A" / "journal.db").exists())
        need(len(fresh.inspect()) == 3)
    print("PASS T exited after group use before local commit | replay refused, missing voter journal blocked startup")
    print("LIMIT permission spent with delivery unknown")


def rollback_control():
    # Deliberate violation of custody assumptions. Restore only disposable test files.
    with cluster() as net:
        d = Driver(net.t)
        files = [net.root / name / "journal.db" for name in SEATS]
        blank = [f.read_bytes() for f in files]
        need(d.read() == b"STATUS IN_REVIEW\n")
        for who in SEATS:
            net.stop(who)
        for f, initial in zip(files, blank):
            f.write_bytes(initial)
        for who in SEATS:
            net.start(who)
        lab.restore(net.t)
        fresh = Driver(net.t)
        need(len(fresh.recover()) == 4 and not fresh.chain)
        need(fresh.read() == b"STATUS IN_REVIEW\n")
        need(d.state[2] != fresh.state[2])
    print("CONTROL restoring every voter and both local files under unchanged keys repeated disclosure")


def overlap():
    # ABC approved. C goes offline. D has never learned the use.
    for lost in ("A", "AB"):
        with cluster() as net:
            net.stop("D")
            d = Driver(net.t)
            files = [net.root / name / "journal.db" for name in lost]
            snapshots = [f.read_bytes() for f in files]
            need(d.read() == b"STATUS IN_REVIEW\n")
            receipt = net.root / "reviewer.json"
            roles.save(receipt, wire(d.receipt))
            need(cli("check", net.t, receipt).returncode == 0)
            net.stop("C")
            for name, path, data in zip(lost, files, snapshots):
                net.stop(name)
                path.write_bytes(data)
                net.start(name)
            net.start("D")
            lab.restore(net.t)
            # A separately retained floor should halt in both schedules.
            need(cli("check", net.t, receipt).returncode != 0)
            need(delivery.state(net.t) == (2, 0, 0))
            # Deliberate comparison without the floor, using the same old keys.
            fresh = Driver(net.t)
            need(len(fresh.recover()) == 3)
            if lost == "A":
                need(fresh.state == d.state)
                fresh.relay()
                need(cli("check", net.t, receipt).returncode == 0)
                need(fresh.read() == delivery.NO and fresh.state[8][0][2] == "denied")
            else:
                need(not fresh.chain)
                need(fresh.read() == b"STATUS IN_REVIEW\n" and d.state[2] != fresh.state[2])
                need(cli("check", net.t, receipt).returncode != 0)
    print("PASS ABC to ABD with A rolled back | B supplied prefix, quorum restored, repeat denied")
    print("CONTROL ABC to ABD with A and B rolled back | bypassing retained floor repeated disclosure")
    print("PASS retained receipt check halted both stale groups and detected the conflicting prefix")


def race():
    with cluster() as net:
        # Disposable duplicate of T, never a voter. Independent resource DB locks.
        copy = net.root / "shadow"
        shutil.copytree(net.t, copy)
        first, second = Driver(net.t), Driver(copy)
        barrier = Barrier(2)

        def try_read(driver):
            barrier.wait(timeout=5)
            return driver.read()

        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(try_read, (first, second)))
        need(replies.count(b"STATUS IN_REVIEW\n") == 1 and replies.count(delivery.NO) == 1)
        loser = (first, second)[replies.index(delivery.NO)]
        loser.recover()
        need(loser.state[6][0] == "used" and loser.read() == delivery.NO)
    print("PASS two concurrent resource copies with separate locks | one status, one refusal, no repeat")


def timeout():
    import signal
    with cluster() as net:
        d = Driver(net.t)
        peer = net.workers["D"]
        peer.send_signal(signal.SIGSTOP)
        try:
            # Keep the process alive, bound and unable to answer the TLS handshake.
            need(d.read() == b"STATUS IN_REVIEW\n")
            need(d.faults == {"D": "transport"})
        finally:
            peer.send_signal(signal.SIGCONT)
        d.relay()
        need(d.check_floor(d.receipt) == 4)
    print("PASS stalled live socket | three peers completed, resumed peer caught up")


if __name__ == "__main__":
    os.umask(0o077)
    identity()
    missing()
    isolation()
    race()
    hidden()
    crash()
    overlap()
    rollback_control()
    timeout()
    print("RESEARCH ONLY | one host and one administrator | no deployment approval")
