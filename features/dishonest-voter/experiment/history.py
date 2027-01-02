"""Phase 22. Offline, fixed-format certificate validator. No protected replies."""
import hashlib
import json
import re
from copy import deepcopy

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


class Refused(ValueError):
    pass


def require(ok):
    if not ok:
        raise Refused("unverified")


def wire(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(x):
    return hashlib.sha256(wire(x)).hexdigest()


def signed(key, role, body):
    return key.sign(wire(["CCS-lab/22", role, body])).hex()


def check(public, role, body, signature):
    require(type(signature) is str and re.fullmatch('[0-9a-f]{128}', signature))
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public)).verify(
            bytes.fromhex(signature), wire(["CCS-lab/22", role, body]))
    except InvalidSignature as error:
        raise Refused("unverified") from error


# Each grant has a pinned scoped caller, destination, record version and allowance.
GRANTS = {"g1": ("p", "d1", "v5", "a"), "g2": ("q", "d2", "v6", "b"),
          "g4": ("p", "d4", "v5", "a")}


def genesis(pins):
    require(type(pins) is dict and set(pins) == set("ABCDEFpq"))
    require(all(type(k) is str and re.fullmatch('[0-9a-f]{64}', k)
                for k in pins.values()) and len(set(pins.values())) == len(pins))
    return {"root": digest(["agency-lab", "status/22", pins, GRANTS]),
            "head": "genesis", "height": 0, "roster": "ABCD", "waiting": False,
            "grants": {k: "open" for k in GRANTS}, "left": {"a": 1, "b": 1},
            "seen": {}}


def propose(pins, state, request):
    """Derive the only message an honest voter may sign for this input."""
    require(not state["waiting"] and type(request) is list)
    after = deepcopy(state)
    if request in (["replace", "E"], ["replace", "F"]):
        # Two independently eligible candidates are assumed in the fixture.
        require(state["roster"] == "ABCD")
        after.update(roster="ABC" + request[1], waiting=True)
        outcome = "terminal"
        command = request
    else:
        require(len(request) == 2 and type(request[0]) is list and len(request[0]) == 5)
        command, proof = request
        require(all(type(x) is str for x in command))
        op, grant, dest, version, attempt = command
        require(op in ("stop", "use") and grant in GRANTS)
        caller, channel, revision, budget = GRANTS[grant]
        require((dest, version) == (channel, revision))
        require(re.fullmatch('[a-z0-9]{1,20}', attempt) and attempt not in state["seen"])
        check(pins[caller], "intent", [state["root"], command], proof)
        outcome = "denied"
        if state["grants"][grant] == "open":
            if op == "stop":
                outcome = after["grants"][grant] = "stopped"
            elif state["left"][budget]:
                outcome = after["grants"][grant] = "used"
                after["left"][budget] -= 1
        after["seen"][attempt] = [command, outcome]
    after["height"] += 1
    body = [state["root"], state["roster"], after["height"], state["head"],
            command, outcome, digest(after)]
    after["head"] = digest(body)  # Independent of which valid signer subset arrived.
    return body, after


def ready(state):
    require(state["waiting"])
    return [state["root"], state["roster"], state["height"], state["head"], digest(state)]


def quorum(pins, roster, role, body, votes):
    require(type(votes) is list and 3 <= len(votes) <= 4)
    found = set()
    for vote in votes:
        require(type(vote) is list and len(vote) == 2)
        voter, signature = vote
        require(type(voter) is str and voter in set(roster) and voter not in found)
        check(pins[voter], role, body, signature)
        found.add(voter)
    if role == "ready":
        require(roster[-1] in found)


def verify(pins, chain):
    """No off-chain roster or supplied result. Reconstruct every position from genesis."""
    state = genesis(pins)
    require(type(chain) is list)
    for entry in chain:
        require(type(entry) is list and len(entry) == 2)
        request, votes = entry
        if state["waiting"]:
            require(request == ["ready"])
            quorum(pins, state["roster"], "ready", ready(state), votes)
            state["waiting"] = False
        else:
            body, after = propose(pins, state, request)
            quorum(pins, state["roster"], "vote", body, votes)
            state = after
    return state


def stop_status(pins, chain, expected, previous=None):
    """The caller retains the prior verified result for this exact stop intent only."""
    if previous is not None:
        result = stop_status(pins, previous, expected)
        if result != "unconfirmed":
            return result
    try:
        state = verify(pins, chain)
        op, grant, dest, version, attempt = expected
        require(op == "stop" and (dest, version) == GRANTS[grant][1:3])
        if state["grants"][grant] == "used":
            return "use already approved"
        if state["seen"].get(attempt) == [expected, "stopped"]:
            return "stopped"
    except (Refused, KeyError, TypeError, ValueError):
        pass
    return "unconfirmed"
