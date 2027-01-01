"""Exercise the optional display check with the existing two-process quote lab."""
import importlib.util
from pathlib import Path
import secrets
import subprocess
import sys

from evidence import Encounter, Scope

path = Path(__file__).resolve().parents[2] / "remote-evidence" / "experiment" / "run.py"
spec = importlib.util.spec_from_file_location("remote_lab", path)
lab = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = lab
spec.loader.exec_module(lab)


def quote(case):
    buyer = lab.Buyer()
    key = lab.seller("new")
    offer = lab.Reference(key)
    request = lab.Reference(lab.request(buyer.public, buyer.ref, buyer.route))
    terms = buyer.proposal(key)
    card = [terms[2], terms[5], terms[6]]
    lab.check(request.supports(lab.request(*card), 0), case)
    ready = lab.seller("ready", terms=terms, observed=card, confirm=True)
    lab.check(ready is not None, case)
    scope = Scope(buyer.ref, tuple(terms), "stall-left", secrets.token_hex(16))
    e = Encounter(scope, {"a": {"camera A"}, "b": {"camera B"}}, bound_justified=True)
    e.observe(1, scope, "a", "seen")
    e.observe(2, scope, "b", "seen")
    if case == "common source discovered":
        e.paths["b"] = {"camera A"}
    if case == "contradiction":
        e.observe(3, scope, "b", "absent")
    if case == "lost readiness":
        ready = None
    buyer.advance(4)
    lab.seller("advance", seconds=4)
    decision = e.choose(4, scope, offer_matches=offer.supports(terms[4], 4),
                        consent=case != "declined")
    receipt = buyer.choose(terms, key, ready, decision)
    if not receipt:
        lab.check(buyer.state == "stopped" and buyer.price is None, case)
        return "withheld"
    lab.check(lab.seller("open", receipt=receipt), case)
    lab.check(request.supports(lab.request(*card), 5), case)
    buyer.advance(1)
    lab.seller("advance", seconds=1)
    packet = lab.seller("send", pence=1250, confirm=True)
    lab.check(packet is not None, case)
    if case == "closure first":
        lab.check(buyer.stop() == "closed" and buyer.receive(packet) == "unavailable", case)
        return "closed"
    lab.check(buyer.receive(packet) == "recorded" and buyer.price == 1250, case)
    lab.check(buyer.receive(packet) == "already recorded", case)
    if case == "delivery first":
        lab.check(buyer.stop() == "used", case)
        return "already delivered"
    return "one price"


if __name__ == "__main__":
    with subprocess.Popen(["node", str(lab.LAB / "seller.mjs")], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, encoding="utf-8") as lab.node:
        for scenario, expected in [
            ("separate views", "one price"), ("common source discovered", "withheld"),
            ("contradiction", "withheld"), ("declined", "withheld"),
            ("lost readiness", "withheld"), ("closure first", "closed"),
            ("delivery first", "already delivered")
        ]:
            result = quote(scenario)
            lab.check(result == expected, scenario)
            print("EXCHANGE", scenario, "|", result)
        lab.node.stdin.close()
        lab.check(lab.node.wait(timeout=5) == 0, "seller exit")
