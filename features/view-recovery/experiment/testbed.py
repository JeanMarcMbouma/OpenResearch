"""Deterministic local scheduler. Only the configured faulty seat bypasses a worker."""
import json
from pathlib import Path
import subprocess
import sys

from protocol import (context, initial, leader, policy,
                      proposal, reports_for, require, signed, verify, wire)
from lab import Lab


class Cluster(Lab):
    def intent(self, op="stop", grant="g1", attempt="s1"):
        caller, channel, revision, _ = policy.GRANTS[grant]
        cmd = [op, grant, channel, revision, attempt]
        return [cmd, signed(self.keys[caller], "intent", [initial(self.pins)["root"], cmd])]

    def ask(self, seat, chain, event):
        require(seat != self.liar)
        if seat not in self.workers:
            worker = subprocess.Popen(
                [sys.executable, "-B", str(Path(__file__).with_name("replica.py")),
                 str(self.directory / seat)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            self.workers[seat] = worker
            worker.stdin.write(wire([seat, self.keys[seat].private_bytes_raw().hex(),
                                     self.pins]) + b"\n")
        worker = self.workers[seat]
        worker.stdin.write(wire([chain, event]) + b"\n")
        worker.stdin.flush()
        return json.loads(worker.stdout.readline())

    def faulty(self, role, body):
        return [self.liar, signed(self.keys[self.liar], "23/" + role, body)]

    def omission(self, chain, target):
        scope = context(verify(self.pins, chain))
        return [self.liar, None, self.faulty("report", [scope, target, None])[1]]

    def tick(self, seats, chain, target):
        return self.collect(seats, chain, ["timeout", target, None])

    def offer(self, chain, view, reports, request):
        state = verify(self.pins, chain)
        chair = leader(state, view)
        if chair == self.liar:
            body = proposal(self.pins, state, view, reports, request)
            vote = self.faulty("propose", body)
        else:
            vote = self.ask(chair, chain, ["propose", view, [reports, request]])
        require(vote is not None)
        return ["prepare", view, [reports, request, vote[1]]]

    def prepare(self, seats, chain, view, reports, request):
        event = self.offer(chain, view, reports, request)
        return [view, request, self.collect(seats, chain, event)]

    def finish(self, seats, chain, proof):
        commits = self.collect(seats, chain, ["commit", proof[0], proof])
        updated = chain + [[proof, commits]]
        verify(self.pins, updated)
        return updated

    def decide(self, seats, chain, request, view=0, reports=None):
        reports = [] if reports is None else reports
        required = reports_for(self.pins, verify(self.pins, chain), view, reports)
        proof = self.prepare(seats, chain, view, reports, required or request)
        return self.finish(seats, chain, proof)

    def activate(self, seats, chain):
        votes = self.collect(seats, chain, ["ready", 0, None])
        live = chain + [[["ready"], votes]]
        verify(self.pins, live)
        return live
