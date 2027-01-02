"""Local message scheduler. Never use the fixture keys or controls outside this lab."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from history import GRANTS, genesis, signed, verify, wire


class Lab:
    def __init__(self, liar="D"):
        self.temp = TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.keys = {i: Ed25519PrivateKey.generate() for i in "ABCDEFpq"}
        self.pins = {i: k.public_key().public_bytes_raw().hex() for i, k in self.keys.items()}
        self.workers = {}
        self.liar = liar

    def __enter__(self):
        return self

    def __exit__(self, *_):
        for seat in list(self.workers):
            self.restart(seat)
        self.temp.cleanup()

    def restart(self, seat, lose_disk=False):
        proc = self.workers.pop(seat, None)
        if proc:
            proc.kill()
            proc.wait(timeout=5)
            proc.stdin.close()
            proc.stdout.close()
        if lose_disk:
            (self.directory / seat).unlink()

    def intent(self, op="stop", grant="g1", attempt="s1"):
        caller, channel, revision, _ = GRANTS[grant]
        cmd = [op, grant, channel, revision, attempt]
        return [cmd, signed(self.keys[caller], "intent", [genesis(self.pins)["root"], cmd])]

    def ask(self, seat, chain, request):
        if seat not in self.workers:
            worker = subprocess.Popen(
                [sys.executable, "-B", str(Path(__file__).with_name("member.py")),
                 str(self.directory / seat)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            self.workers[seat] = worker
            worker.stdin.write(wire([seat, self.keys[seat].private_bytes_raw().hex(),
                                     self.pins, seat == self.liar]) + b"\n")
        worker = self.workers[seat]
        worker.stdin.write(wire([chain, request]) + b"\n")
        worker.stdin.flush()
        return json.loads(worker.stdout.readline())

    def collect(self, seats, chain, request):
        return [v for i in seats if (v := self.ask(i, chain, request)) is not None]

    def decide(self, seats, chain, request):
        updated = chain + [[request, self.collect(seats, chain, request)]]
        verify(self.pins, updated)
        return updated
