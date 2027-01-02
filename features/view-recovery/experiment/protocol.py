"""Phase 23 synthetic verifier. One position at a time, one optional replacement."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "dishonest-voter" / "experiment"))
import history as policy
from history import Refused, check, digest, require, signed, wire

READY = ["ready"]


def initial(pins):
    # Phase 24 opts in only through locally provisioned pins. Incoming
    # operations cannot enable the extension on a Phase 23 worker.
    if "R" in pins:
        path = str(Path(__file__).resolve().parents[2] / "state-recovery" / "experiment")
        if path not in sys.path:
            sys.path.insert(0, path)
        from marker24 import start
        return start(pins)
    state = policy.genesis(pins)
    # Reuse the scoped policy, never the Phase 22 trust root or voting roles.
    state["root"] = digest(["CCS/23", state["root"]])
    return state


def number(n):
    require(type(n) is int and 0 <= n < 2**63)
    return n


def vector(value, size):
    require(type(value) is list and len(value) == size)
    return value


def context(state):
    return [state["root"], state["roster"], state["height"] + 1, state["head"]]


def leader(state, view):
    return state["roster"][number(view) % 4]


def ballot(pins, state, view, request):
    if ("R" in pins and type(request) is list and request
            and type(request[0]) is list and request[0][:1] == ["recover"]):
        from marker24 import mark
        body, after = mark(pins, state, request)
    else:
        body, after = policy.propose(pins, state, request)
    return [number(view), body], after


def prepared(pins, state, proof):
    view, request, signatures = vector(proof, 3)
    body, after = ballot(pins, state, view, request)
    policy.quorum(pins, state["roster"], "23/prepare", body, signatures)
    return body, after


def reports_for(pins, state, target, reports, minimum=3):
    """Return the mandatory request or None. Fail closed on any bad report."""
    require(type(reports) is list)
    if number(target) == 0:
        require(reports == [])
        return None
    require(minimum <= len(reports) <= 4)
    seen, values = set(), {}
    for report in reports:
        seat, proof, signature = vector(report, 3)
        require(type(seat) is str and seat in set(state["roster"]) and seat not in seen)
        check(pins[seat], "23/report", [context(state), target, proof], signature)
        seen.add(seat)
        if proof is not None:
            prepared(pins, state, proof)
            prior, request, _ = proof
            require(prior < target)
            require(prior not in values or values[prior] == request)
            values[prior] = request
    return values[max(values)] if values else None


def proposal(pins, state, view, reports, request):
    mandatory = reports_for(pins, state, view, reports)
    require(mandatory is None or request == mandatory)
    body, _ = ballot(pins, state, view, request)
    return [body, digest(reports)]


def verify(pins, chain):
    """Final evidence is a preparation plus a commit quorum for the same value and view."""
    require(type(chain) is list)
    state = initial(pins)
    for entry in chain:
        proof, votes = vector(entry, 2)
        if state["waiting"]:
            require(proof == READY)
            policy.quorum(pins, state["roster"], "23/ready", policy.ready(state), votes)
            require(state["roster"][-1] in {i for i, _ in votes})
            state["waiting"] = False
        else:
            body, after = prepared(pins, state, proof)
            policy.quorum(pins, state["roster"], "23/commit", body, votes)
            state = after
    return state


def status(pins, expected, *chains):
    """Compare supplied evidence for this exact pending STOP, including saved receipts."""
    op, grant, dest, version, attempt = expected
    require(op == "stop" and (dest, version) == policy.GRANTS[grant][1:3])
    outcomes = set()
    for chain in chains:
        try:
            state = verify(pins, chain)
        except Refused:
            continue
        if state["grants"][grant] == "used":
            outcomes.add("use approved")
        if state["seen"].get(attempt) == [expected, "stopped"]:
            outcomes.add("stopped")
    if len(outcomes) > 1:
        return "incident"
    return next(iter(outcomes), "unconfirmed")
