"""Single ordered lab driver. Private keys and all fault controls are test-only."""
from tempfile import TemporaryDirectory
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from compact import (Member, Observer, Supplier, anchor, group, need, secrets, sign, verify)


class Lab:
    def __init__(self):
        self.temp = TemporaryDirectory()
        self.keys = {k: Ed25519PrivateKey.generate() for k in "ABCDpqRSXYZ"}
        self.pins = {k: key.public_key().public_bytes_raw().hex() for k, key in self.keys.items()}
        self.members = {}
        self.restart()
        self.events = []  # Independent comparison trace, inaccessible to the import API.
        self.supplier = Supplier(self.pins)

    def restart(self):
        for member in self.members.values():
            member.db.close()
        for name in "ABCD":
            path = Path(self.temp.name) / (name + ".db")
            self.members[name] = Member(path, self.pins, name, self.keys[name])

    def __enter__(self):
        return self

    def __exit__(self, *args):
        for member in self.members.values():
            member.db.close()
        self.temp.cleanup()

    @property
    def state(self):
        return self.members["A"].state

    def intent(self, grant, op, seq=None, association=None):
        p = "q" if grant == "g2" else "p"
        if seq is None:
            seq = self.state[8]["pq".index(p)][0] + 1
        cmd = [anchor(self.pins), p, seq, op, grant, "d" + grant[1], "v5",
               association or secrets.token_hex(32)]
        return ["intent", cmd, sign(self.keys[p], "intent", cmd)]

    def change(self, action, names="XY"):
        cmd = [self.state[0], self.state[2], self.state[1], action]
        return ["govern", cmd, [[n, sign(self.keys[n], "govern", cmd)] for n in names]]

    def apply(self, event):
        results = [m.apply(event) for m in self.members.values()]
        need(len(set(results)) == 1)
        self.events.append(event)
        return results[0]

    def request(self):
        who, generation, seq, _ = self.state[5]
        observer = Observer(self.pins, who, self.keys[who])
        return observer, observer.begin(generation, seq+1, self.supplier.begin())

    def checkpoint(self, names="ABC"):
        observer, request = self.request()
        self.apply(["request", *request])
        votes = [self.members[i].attest(request) for i in names]
        certificate = [self.state, request, votes]
        verify(self.pins, request, certificate)
        return observer, certificate

    def store(self, cert):
        return [m.install(cert) for m in self.members.values()]

    def prune(self, cert, acknowledgements):
        for m in self.members.values():
            m.prune(cert, acknowledgements)
