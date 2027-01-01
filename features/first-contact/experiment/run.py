"""Synthetic first contacts. Only this runner knows the intended people."""
import itertools
import json
import pathlib
import subprocess

from buyer import Buyer


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def call(op, **options):
    print(json.dumps(dict(op=op, **options)), file=node.stdin, flush=True)
    return json.loads(node.stdout.readline())


def card(buyer):
    return [buyer.public, buyer.ref, buyer.route]


def prepare():
    buyer = Buyer()
    seller = call("new")
    return buyer, seller, buyer.proposal(seller)


def approve(buyer, terms):
    return call("ready", terms=terms, observed=card(buyer), confirm=True)


def activate():
    buyer, seller, terms = prepare()
    receipt = buyer.choose(terms, seller, approve(buyer, terms), True)
    require(call("open", receipt=receipt), "activation")
    return buyer, receipt


def send():
    packet = call("send", pence=1250, confirm=True)
    require(packet is not None, "missing quote")
    return packet


def matrix():
    # Each axis is the LOCAL real-world observation. Nothing on the wire names a person.
    outcomes = []
    for left, right in itertools.product(["match", "different", "absent"], repeat=2):
        b, s, t = prepare()
        seen_seller = {"match": s, "different": other_seller, "absent": None}[left]
        seen_buyer = {"match": card(b), "different": card(Buyer()), "absent": None}[right]
        ready = call("ready", terms=t, observed=seen_buyer, confirm=True)
        receipt = b.choose(t, seen_seller, ready, True)
        confirmed = call("open", receipt=receipt)
        packet = call("send", pence=1250, confirm=True)
        opened = b.state == "open"
        delivered = b.receive(packet) == "recorded"
        expected = left == right == "match"
        require((opened, confirmed, delivered) == (expected,) * 3, (left, right))
        outcomes.append(delivered)
        print(f"{left:10} {right:10}", "recorded" if delivered else "withheld")
    require(sum(outcomes) == 1, "observation matrix")


def checks():
    results = []

    def check(label, ok):
        require(ok, label)
        results.append(label)
        print("PASS", label)

    b, s, t = prepare()
    check("preview is inert", b.state == "waiting" and b.price is None)
    check("seller declines", call("ready", terms=t, observed=card(b), confirm=False) is None)
    check("missing seller approval", b.choose(t, s, None, True) is None)
    b, s, t = prepare()
    ready = approve(b, t)
    check("buyer declines", b.choose(t, s, ready, False) is None)
    check("decline stays final", b.choose(t, s, ready, True) is None)
    check("no send before opening", call("send", pence=1250, confirm=True) is None)
    b, s, t = prepare()
    ready = approve(b, t)
    b.advance(300)
    check("pending introduction expires", b.choose(t, s, ready, True) is None)
    b, s, t = prepare()
    b.advance(299)
    receipt = b.choose(t, s, approve(b, t), True)
    b.advance(59)
    check("clock starts at opening", b.state == "open" and call("open", receipt=receipt))
    packet = send()
    b.advance(1)
    check("exact deadline refuses", b.receive(packet) == "unavailable" and b.state == "expired")

    for index, label, new in [
        (0, "version", "unknown"), (1, "buyer role", "seller"),
        (2, "buyer key", Buyer().public), (3, "seller role", "buyer"),
        (4, "seller key", other_seller), (5, "enquiry", Buyer().ref),
        (6, "inbox", Buyer().route), (7, "item", "green-mug"),
        (8, "action", "pay-GBP"), (9, "uses", "2"), (10, "duration", "600")
    ]:
        b, s, t = prepare()
        ready = approve(b, t)
        changed = list(t)
        changed[index] = new
        check("buyer rejects changed " + label, b.choose(changed, s, ready, True) is None)
        b, s, t = prepare()
        t[index] = new
        check("seller rejects changed " + label, approve(b, t) is None)

    b, s, t = prepare()
    old = approve(b, t)
    fresh = Buyer()
    check("approval for another enquiry", fresh.choose(fresh.proposal(s), s, old, True) is None)
    old_buyer, receipt = activate()
    b, s, t = prepare()
    check("fresh material", b.public != old_buyer.public and b.ref != old_buyer.ref
          and b.route != old_buyer.route and s != old_buyer.terms[4])
    approve(b, t)
    check("opening for another exchange", not call("open", receipt=receipt))
    b, s, t = prepare()
    ready = approve(b, t)
    call("advance", seconds=300)
    check("seller times out", not call("open", receipt=b.choose(t, s, ready, True)))
    b, _ = activate()
    check("separate price decision", call("send", pence=1250, confirm=False) is None)
    call("leave")
    check("leaving before send", call("send", pence=1250, confirm=True) is None)
    b, _ = activate()
    packet = send()
    check("amount must match", b.receive([1995, packet[1]]) == "unavailable")
    check("close before delivery", b.stop() == "closed" and b.receive(packet) == "unavailable")
    b, _ = activate()
    check("previous quote cannot transfer", b.receive(packet) == "unavailable")
    packet = send()
    check("delivery before close", b.receive(packet) == "recorded" and b.stop() == "used")
    b.advance(119)
    check("identical retry", b.receive(packet) == "already recorded" and b.price == 1250)
    b.advance(1)
    check("retry evidence expires", b.record is None and b.receive(packet) == "unavailable"
          and b.price == 1250)
    check("new inbox has no authority", Buyer().receive(packet) == "unavailable")
    print(len(results), "additional checks matched expectations")


def counterexamples():
    # The intended devices are specified in advance by the test, outside the apps.
    for wrong in ("seller", "buyer", "both"):
        intended_buyer, intended_seller, _ = prepare()
        b = Buyer() if wrong in ("buyer", "both") else intended_buyer
        s = call("new") if wrong in ("seller", "both") else intended_seller
        t = b.proposal(s)
        ready = approve(b, t)
        receipt = b.choose(t, s, ready, True)
        require(call("open", receipt=receipt), "mistaken introduction")
        require(b.receive(send()) == "recorded", wrong)
        require((intended_buyer.price is None) == (wrong in ("buyer", "both")), wrong)
        require((s != intended_seller) == (wrong in ("seller", "both")), wrong)
        print("LIMIT recorded despite mistaken selection of", wrong)


if __name__ == "__main__":
    program = pathlib.Path(__file__).with_name("seller.mjs")
    with subprocess.Popen(["node", str(program)], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, encoding="utf-8") as node:
        other_seller = call("new")
        print("Buyer sees Seller sees Result")
        matrix()
        checks()
        counterexamples()
        node.stdin.close()
        require(node.wait(timeout=5) == 0, "seller exited abnormally")
