"""Privileged synthetic record service and message relay. No voter keys needed."""
from concurrent.futures import ThreadPoolExecutor
import secrets

import transport
import roles
from voting import SEATS, c, digest, fixed, need, required, verify, view, wire
import delivery

MARKERS = (b"C-0001", b"IN_REVIEW", b"never return", b"session-1", b"channel-1")


def scan(data):
    for item in MARKERS:
        need(item not in data and item.hex().encode() not in data)


class Driver:
    def __init__(self, folder):
        self.folder = folder
        name, self.pins, self.certs, self.routes = roles.load(folder)
        need(name == "T")
        self.chain = []
        self.seats = SEATS
        self.faults = {}
        self.supplier = c.Supplier(self.pins)

    @property
    def state(self):
        return verify(self.pins, self.chain)

    def rpc(self, who, op, arg):
        frame = [op, [] if op == "inspect" else self.chain, arg]
        scan(wire(frame))
        reply = transport.call(self.folder, self.certs, who, *self.routes[who], frame)
        scan(wire(reply))
        return reply

    def collect(self, op, arg):
        def ask(who):
            try:
                answer = self.rpc(who, op, arg)
            except OSError:
                return who, None, "transport"
            return who, answer, "refusal" if answer is None else None
        with ThreadPoolExecutor(4) as pool:
            replies = list(pool.map(ask, self.seats))
        self.faults = {who: error for who, _, error in replies if error}
        return {who: reply for who, reply, error in replies if not error}

    def votes(self, op, arg):
        replies = self.collect(op, arg)
        need(len(replies) >= 3 and all(value[0] == who for who, value in replies.items()))
        return list(replies.values())

    def inspect(self):
        nonce = secrets.token_hex(32)
        results = self.collect("inspect", nonce)
        for who, result in results.items():
            chain, floor, sig = fixed(result, 3)
            c.check(self.pins[who], "26/inspect", [nonce, digest(chain), view(floor)], sig)
            verify(self.pins, chain)
        return results

    def recover(self):
        # A prefix is only a starting point. Never release solely from inspection.
        replies = self.inspect()
        need(len(replies) >= 3)
        chains = [self.chain] + [entry[0] for entry in replies.values()]
        best = max(chains, key=len)
        for chain in chains:
            need(verify(self.pins, best[:len(chain)]) == verify(self.pins, chain))
        self.chain = best
        return replies

    def intent(self, grant, op, association=None):
        actor = "q" if grant == "g2" else "p"
        state = self.state
        seq = state[8]["pq".index(actor)][0] + 1
        cmd = [state[0], actor, seq, op, grant, "d"+grant[1], "v5",
               association or secrets.token_hex(32)]
        return ["intent", cmd, c.sign(roles.key(self.folder, actor), "intent", cmd)]

    def change(self, action):
        state = self.state
        cmd = [state[0], state[2], state[1], action]
        return ["govern", cmd, [[n, c.sign(roles.key(self.folder, n), "govern", cmd)] for n in "XY"]]

    def decide(self, event, v=0, *, publish=True):
        state = self.state
        reports = self.votes("report", v) if v else []
        chosen = required(self.pins, state, v, reports) or event
        leader = SEATS[view(v) % 4]
        need(leader in set(self.seats))
        request = [v, reports, chosen, None]
        response = self.rpc(leader, "propose", request)
        need(response is not None and response[0] == leader)
        request[-1] = response[1]
        proof = [v, chosen, self.votes("prepare", request)]
        entry = [proof, self.votes("commit", proof)]
        final = self.chain + [entry]
        verify(self.pins, final)
        if publish:
            self.chain = final
            self.relay()
        return entry

    def relay(self):
        receipts = self.votes("learn", None)
        head = self.state[:3]
        c.group(self.pins, SEATS, 3, "26/learn", head, receipts)
        self.receipt = [head, receipts]

    def check_floor(self, receipt):
        # The reviewer must supply the authentic latest required lower bound.
        head, signatures = fixed(receipt, 2)
        root, pos, stamp = fixed(head, 3)
        need(root == c.anchor(self.pins))
        c.integer(pos, 1, 32)
        c.hex32(stamp)
        c.group(self.pins, SEATS, 3, "26/learn", head, signatures)
        reports = self.recover()
        matches = 0
        for chain, _, _ in reports.values():
            if len(chain) >= pos:
                need(verify(self.pins, chain[:pos])[:3] == head)
                matches += 1
        need(matches >= 3)
        return matches

    def eligible(self, before, pending, entry):
        # A previous view may force completion of a different operation.
        after = verify(self.pins, before + [entry])
        need(wire(entry[0][1]) == wire(pending))
        need(pending[0] == "intent" and pending[1][3:7] == ["use", "g1", "d1", "v5"])
        expected, result = c.step(self.pins, verify(self.pins, before), pending)
        need(result == "used" and after == expected)
        return True

    def read(self, v=0, hook=None):
        def consume(grant, context, frame, nonce):
            need(grant == "opaque-1" and context == delivery.BINDING and frame == delivery.FRAME)
            binding = digest(["record/26", grant, context, frame.hex(), nonce])
            before = self.chain
            event = self.intent("g1", "use", binding)
            try:
                entry = self.decide(event, v)
                valid = self.eligible(before, event, entry)
                if hook:
                    hook()
                return valid
            except (OSError, ValueError, TypeError, IndexError, KeyError):
                return False
        return delivery.protected(self.folder, delivery.FRAME, delivery.BINDING,
                                  delivery.issue(delivery.BINDING), lambda: delivery.START, consume)

    def begin(self):
        who, generation, seq, _ = self.state[5]
        observer = c.Observer(self.pins, who, roles.key(self.folder, who))
        request = observer.begin(generation, seq+1, self.supplier.begin())
        return observer, request

    def packet(self, request, v=0):
        event = ["request", *request]
        entry = self.decide(event, v)
        need(wire(event) == wire(entry[0][1]))
        votes = self.votes("checkpoint", request)
        return self.supplier.send([self.state, request, votes])
