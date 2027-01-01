"""Run local model, isolation, crash, race and compatibility checks. No network."""
from concurrent.futures import ThreadPoolExecutor
from itertools import count, product
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import Barrier

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from inbox import Buyer, Inbox, ROOT, comparison, encode, request
from model import check, explore
from compare import show

serial = count()


def filename():
    return folder / f"slot{next(serial)}.db"


def sign(key, *fields):
    return key.sign(encode(*fields)).hex()


def packet(key, terms, amount):
    return [amount, sign(key, "price", terms, str(amount))]


def prepare():
    path = filename()
    key = Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes_raw().hex()
    buyer, terms = request(path, public, mode="unverified", consent=True, now=0)
    return path, buyer, key, terms, sign(key, "ready", terms)


def active():
    path, buyer, key, terms, ready = prepare()
    phase, receipt = Inbox(path, lambda: 2).allow(buyer, ready, True)
    check(phase == "open" and receipt, "opening")
    return path, packet(key, terms, 1250), packet(key, terms, 1)


def interrupt_test():
    for action, point in product(("open", "quote", "stop"), ("before commit", "after commit")):
        path, buyer, key, terms, ready = prepare()
        if action != "open":
            check(Inbox(path, lambda: 1).allow(buyer, ready, True)[0] == "open", action)
        price = packet(key, terms, 1250)
        pid = os.fork()
        if not pid:
            def interrupt(position):
                if point == position:
                    os._exit(77)
            child = Inbox(path, lambda: 2, interrupt)
            if action == "open":
                child.allow(buyer, ready, True)
            elif action == "quote":
                child.receive(price)
            else:
                child.stop()
            os._exit(78)
        check(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == 77, "crash hook")
        recovered = Inbox(path, lambda: 3)
        expected = {"open": ("closed", "open"), "quote": ("open", "recorded"),
                    "stop": ("open", "closed")}[action][point == "after commit"]
        check(recovered.recover() == expected, (action, point))
        initial = recovered.status()
        check(recovered.status() == initial, "local read altered outcome")
        check((initial.price == 1250) == (expected == "recorded"), "partial commit")
        # A lost response is never an instruction to resend. Close unused slots explicitly.
        if expected == "open":
            recovered.stop()
        check(recovered.receive(price) == ("recorded" if expected == "recorded" else "closed"),
              "late replay")
        print("Process exit", point, "|", action, "| recovered", expected)


def races():
    for case in ("two prices", "stop vs price"):
        for _ in range(20):
            path, first, second = active()
            gate = Barrier(2)
            def submit(p):
                box = Inbox(path, lambda: 3)
                gate.wait(timeout=5)
                return box.stop() if p is None else box.receive(p)
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(submit, [first, second if case == "two prices" else None]))
            box = Inbox(path, lambda: 4)
            s = box.status()
            check(results == [s.phase, s.phase], "inconsistent terminal states")
            if case == "two prices":
                check(s.phase == "recorded" and s.price in (1, 1250), case)
            else:
                check((s.phase, s.price) in (("recorded", 1250), ("closed", None)), case)
            box.receive(second)
            check(box.status() == s, "terminal overwrite")
        print("20 concurrent trials |", case, "| consistent final state")


def controls():
    p, buyer, key, terms, ready = prepare()
    box = Inbox(p, lambda: 1)
    good = packet(key, terms, 1250)
    check(box.receive(good) == "waiting", "price before consent")
    check(box.allow(buyer, ready, False) == ("closed", None), "refused")
    check(box.receive(good) == "closed", "refusal undone")
    for wrong in (None, sign(key, "ready", terms[::-1])):
        p, buyer, key, terms, _ = prepare()
        check(Inbox(p, lambda: 1).allow(buyer, wrong, True) == ("closed", None), "readiness")
    p, buyer, key, terms, ready = prepare()
    box = Inbox(p, lambda: 1)
    check(box.allow(buyer, ready, True)[0] == "open", "allow")
    good = packet(key, terms, 1250)
    invalid = [None, "allow", {"action": "pay"}, [1250], good + ["link"],
               [1250, "https://invalid.example"], [1250, good[1].upper()],
               [1251, good[1]], packet(Ed25519PrivateKey.generate(), terms, 1250)]
    for v in (True, 1.0, "1250", 0, -1, 1000000, None):
        invalid.append(packet(key, terms, v))
    for i in range(len(terms)):
        changed = list(terms)
        changed[i] = "changed"
        invalid.append(packet(key, changed, 1250))
    for item in invalid:
        check(box.receive(item) == "open" and box.status().price is None, "invalid packet")
    print("Rejected price inputs", len(invalid), "| includes all 11 changed agreement fields")
    # The same dishonest signer can endorse two prices. No honesty assumption is used.
    check(box.receive(packet(key, terms, 1)) == "recorded", "low false price")
    for _ in range(100):
        box.receive(good)
    check(box.status().price == 1, "price replaced")
    print("LIMIT A signed one-penny claim consumed the slot | 100 replacements had no effect")
    for now, expected in [(61, "recorded"), (62, "expired"), (1, "unknown"), (None, "unknown")]:
        path, price, _ = active()
        b = Inbox(path, lambda: now)
        check(b.receive(price) == expected, "clock")
        check(Inbox(path, lambda: 3).receive(price) == expected, "terminal clock result")
    path, price, _ = active()
    path.unlink()
    check(Inbox(path, lambda: 3).receive(price) == "unknown" and not path.exists(), "missing state")
    path, price, _ = active()
    check(Inbox(path, lambda: 3).receive(good) == "open", "old packet")
    check(Inbox(path, lambda: 4).stop() == "closed", "explicit closure")
    check(Inbox(path, lambda: 5).receive(price) == "closed", "closure lost")
    print("Consent, readiness, expiry, clock loss, missing state, replay and closure checked")
    path, a, b = active()
    snapshot = filename()
    shutil.copyfile(path, snapshot)
    box = Inbox(path, lambda: 4)
    check(box.receive(a) == "recorded" and box.status().price == 1250, "first decision")
    # A private test copy of a stale database violates the explicit storage assumption.
    old = Inbox(snapshot, lambda: 5)
    check(old.receive(b) == "recorded" and old.status().price == 1, "rollback limit")
    print("LIMIT A stale copy of the open database admitted a different price")


def isolation():
    # Same randomness in paired tests only. Each production attempt must use a new Buyer.
    seed = Buyer()
    key = Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes_raw().hex()
    def replay():
        b = Buyer()
        b.key, b.public, b.ref, b.route = seed.key, seed.public, seed.ref, seed.route
        return b

    outputs = set()
    differences = set()
    profiles = [(1000, "private-location-alpha"), (1500, "private-location-beta")]
    reports = [[], [{"seller": "verified", "pay": True}] * 100,
               [{"display": "confirmed", "sources": 9999}], [{"withdraw": True}]]
    for (budget, location), messages in product(profiles, reports):
        path = filename()
        box = Inbox(path, lambda: 5)
        # This captures the two application messages, excluding local test control calls.
        buyer, terms = request(path, public, mode="unverified", consent=True, now=0, factory=replay)
        outbox = [terms]
        for message in messages:
            check(box.receive(message) == "waiting", "report caused opening")
        ready = sign(key, "ready", terms)
        phase, receipt = box.allow(buyer, ready, True)
        check(phase == "open", "blocked by report")
        outbox.append(receipt)
        for message in messages:
            check(box.receive(message) == "open", "report consumed slot")
        check(box.receive(packet(key, terms, 1250)) == "recorded", "receipt")
        for message in messages:
            box.receive(message)
        differences.add(comparison(box.status().price, budget))
        outgoing = json.dumps(outbox)
        check(location not in outgoing and location.encode() not in path.read_bytes(), "private marker")
        outputs.add(outgoing)
    check(len(outputs) == 1 and differences == {250, -250}, "private comparison")
    print("Eight paired runs | identical proposals and opening receipts | differences +250 / -250 pence")
    for mode, consent in [("offline", True), ("verified person required", True),
                          ("independent sources required", True), ("unverified", False)]:
        path = filename()
        check(request(path, public, mode=mode, consent=consent, now=0) is None
              and not path.exists(), "silent fallback")
    check(comparison(1250, 1500) == 250, "offline calculation")
    check("£2.50 below" in show(1250, 1500) and "£2.50 above" in show(1250, 1000)
          and "equals" in show(1250, 1250), "comparison wording")
    print("Offline, identity required, independence required and decline | no proposal or slot")


def compatibility():
    seller = ROOT / "first-contact" / "experiment" / "seller.mjs"
    with subprocess.Popen(["node", str(seller)], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, encoding="utf-8") as node:
        def call(op, **options):
            print(json.dumps(dict(op=op, **options)), file=node.stdin, flush=True)
            return json.loads(node.stdout.readline())
        path = filename()
        buyer, terms = request(path, call("new"), mode="unverified", consent=True, now=0)
        ready = call("ready", terms=terms, observed=[terms[i] for i in (2, 5, 6)], confirm=True)
        box = Inbox(path, lambda: 2)
        phase, receipt = box.allow(buyer, ready, True)
        check(phase == "open" and call("open", receipt=receipt), "compatibility")
        quote = call("send", pence=1250, confirm=True)
        check(box.receive(quote) == "recorded" and box.status().price == 1250, "node price")
        node.stdin.close()
        check(node.wait(timeout=5) == 0, "seller exit")
    print("Existing Node.js seller | signed 1250 pence recorded once")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        explore()
        interrupt_test()
        controls()
        isolation()
        compatibility()
        races()
