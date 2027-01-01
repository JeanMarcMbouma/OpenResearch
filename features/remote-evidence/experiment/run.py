"""Phase 11. The observer has local inputs that the chat cannot set."""
import hashlib
import itertools
import json
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory

LAB = Path(__file__).resolve().parents[2] / "first-contact" / "experiment"
sys.path.insert(0, str(LAB))
from buyer import Buyer, encode  # noqa: E402


def check(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def seller(op, **fields):
    print(json.dumps(dict(op=op, **fields)), file=node.stdin, flush=True)
    return json.loads(node.stdout.readline())


def request(key, enquiry, inbox):
    # A temporary public commitment. The random route and enquiry stay off the board.
    return hashlib.sha256(encode("request-11", key, enquiry, inbox)).hexdigest()


@dataclass(frozen=True)
class Reference:
    value: str
    source: str = "selected"
    until: int = 90
    conflict: bool = False

    def supports(self, candidate, now):
        return (self.source == "selected" and not self.conflict and
                now < self.until and self.value == candidate)


def variant(ref, case):
    return {"selected": ref, "chat": replace(ref, source="chat"),
            "mirrors": replace(ref, source="same upstream twice"),
            "different": replace(ref, value=secrets.token_hex(32)),
            "absent": None, "expired": replace(ref, until=0),
            "conflict": replace(ref, conflict=True)}[case]


class Display:
    """Local stand-in for a preselected view. The writer receives just the marker."""
    def __init__(self, directory, terms):
        self.view = Path(directory) / "chosen"
        self.marker = secrets.token_hex(16)
        self.terms = tuple(terms)

    def publish(self, mode):
        # Simulate different publishers. Their process labels are not observations.
        if mode == "missing":
            return
        path = self.view if mode != "elsewhere" else self.view.with_name("other")
        value = secrets.token_hex(16) if mode == "old" else self.marker
        payload = value.encode("ascii")
        if mode == "delegate":
            # A relay has no key. It forwards the public value to the publisher.
            payload = subprocess.check_output(
                [sys.executable, "-B", "-c",
                 "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"],
                input=payload)
        subprocess.run([sys.executable, "-B", "-c",
                        "from pathlib import Path; import sys; "
                        "Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read())",
                        str(path)], input=payload, check=True)

    def seen(self, terms, now):
        return (0 <= now < 30 and tuple(terms) == self.terms and
                self.view.is_file() and self.view.read_bytes() == self.marker.encode("ascii"))


def attempt(offer="selected", enquiry="selected", *, display=None, fault=""):
    buyer = Buyer()
    key = seller("new")
    intended_buyer, intended_key = buyer, key
    saved_offer = variant(Reference(key), offer)
    saved_request = variant(Reference(request(buyer.public, buyer.ref, buyer.route)), enquiry)
    if fault in ("wrong seller", "both wrong"):
        key = seller("new")
        saved_offer = Reference(key)  # bad selection upstream of the observer
    if fault in ("wrong buyer", "both wrong"):
        buyer = Buyer()
        saved_request = Reference(request(buyer.public, buyer.ref, buyer.route))
    terms = buyer.proposal(key)
    if fault == "reroute":
        terms[6] = Buyer().route
    if fault == "replace enquiry":
        terms[5] = Buyer().ref
    card = [terms[2], terms[5], terms[6]]

    def sees_request(now):
        return saved_request is not None and saved_request.supports(request(*card), now)

    def sees_offer(now):
        return saved_offer is not None and saved_offer.supports(terms[4], now)

    ready = seller("ready", terms=terms, observed=card if sees_request(0) else None,
                   confirm=True)
    if not ready:
        return "no readiness"
    if fault == "offer withdrawn":
        saved_offer = replace(saved_offer, conflict=True)
    opening_time = {"offer cutoff": 90, "request cutoff": 89,
                    "just in time": 88, "display cutoff": 30}.get(fault, 1)
    buyer.advance(opening_time)
    seller("advance", seconds=opening_time)
    observe = sees_offer(opening_time)
    if display is not None and observe:
        with TemporaryDirectory() as directory:
            board = Display(directory, terms)
            board.publish(display)
            candidate = Buyer().proposal(key) if fault == "other attempt" else terms
            observe = board.seen(candidate, opening_time)
    receipt = buyer.choose(terms, key if observe else None, ready, True)
    if not receipt:
        return "no opening"
    if fault == "receipt lost":
        check(buyer.state == "open", fault)
        buyer.advance(60)
        check(buyer.state == "expired" and buyer.price is None, fault)
        return "opening unknown to seller"
    check(seller("open", receipt=receipt), "opening receipt")
    if fault == "request withdrawn":
        saved_request = replace(saved_request, conflict=True)
    seller("advance", seconds=1)
    buyer.advance(1)
    if not sees_request(opening_time + 1):
        seller("leave")
        check(buyer.state == "open" and buyer.price is None, "open but unsent")
        return "no send"
    packet = seller("send", pence=1250, confirm=True)
    check(packet is not None, "price missing")
    if fault == "close first":
        check(buyer.stop() == "closed" and buyer.receive(packet) == "unavailable", fault)
        return "closed"
    if fault == "late":
        buyer.advance(59)
        check(buyer.receive(packet) == "unavailable" and buyer.state == "expired", fault)
        return "expired"
    check(buyer.receive(packet) == "recorded" and buyer.price == 1250, "price")
    check((intended_buyer.price is None) == (fault in ("wrong buyer", "both wrong")),
          "compare actual inbox with prior intent")
    check((key != intended_key) == (fault in ("wrong seller", "both wrong")),
          "compare signing key with prior intent")
    if fault == "ack lost":
        buyer.advance(120)
        check(buyer.record is None and buyer.price == 1250, fault)
        return "delivery unknown to seller"
    if fault == "delivery first":
        check(buyer.stop() == "used", fault)
        return "already delivered"
    return "recorded"


def exercise():
    cases = ("selected", "chat", "mirrors", "different", "absent", "expired", "conflict")
    print("Buyer checks offer | Seller checks request | Outcome")
    counts = Counter()
    for offer, enquiry in itertools.product(cases, repeat=2):
        expected = ("no readiness" if enquiry != "selected" else
                    "no opening" if offer != "selected" else "recorded")
        actual = attempt(offer, enquiry)
        check(actual == expected, (offer, enquiry, actual))
        counts[actual] += 1
        print(offer, enquiry, actual, sep=" | ")
    check(counts == {"no readiness": 42, "no opening": 6, "recorded": 1}, counts)
    print("Matrix totals:", dict(counts))

    print("\nExtra checks")
    for fault, expected in [
        ("reroute", "no readiness"), ("replace enquiry", "no readiness"),
        ("offer withdrawn", "no opening"), ("offer cutoff", "no opening"),
        ("request withdrawn", "no send"), ("request cutoff", "no send"),
        ("just in time", "recorded"), ("receipt lost", "opening unknown to seller"),
        ("close first", "closed"), ("delivery first", "already delivered"),
        ("late", "expired"), ("ack lost", "delivery unknown to seller")
    ]:
        actual = attempt(fault=fault)
        check(actual == expected, (fault, actual))
        print(fault, actual, sep=" | ")

    print("\nOptional display required")
    for mode, fault, expected in [
        ("current", "", "recorded"), ("missing", "", "no opening"),
        ("old", "", "no opening"), ("elsewhere", "", "no opening"),
        ("current", "other attempt", "no opening"),
        ("current", "display cutoff", "no opening")
    ]:
        actual = attempt(display=mode, fault=fault)
        check(actual == expected, (mode, fault))
        print(fault or mode, actual, sep=" | ")

    print("\nLimits (expected acceptances)")
    for fault in ("wrong seller", "wrong buyer", "both wrong"):
        actual = attempt(fault=fault)
        check(actual == "recorded", fault)
        print(fault, actual, sep=" | ")
    # The marker passes through an extra process with no signing key.
    # No identity input distinguishes this publisher from the signer.
    actual = attempt(display="delegate")
    check(actual == "recorded", "separate publisher")
    print("different operator publishes the marker", actual, sep=" | ")


if __name__ == "__main__":
    with subprocess.Popen(["node", str(LAB / "seller.mjs")], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, encoding="utf-8") as node:
        exercise()
        node.stdin.close()
        check(node.wait(timeout=5) == 0, "seller exited abnormally")
