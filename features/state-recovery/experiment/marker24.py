"""Ordered, authenticated recovery marker for the extended four-seat fixture."""
from copy import deepcopy
import re

from history import check, digest, genesis, require


def hex32(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value)


def start(pins):
    # R is an explicitly provisioned, nonvoting recovery identity. It is
    # never accepted from the transport or added to the voting roster.
    voters = {name: key for name, key in pins.items() if name != "R"}
    state = genesis(voters)
    require(hex32(pins["R"]) and pins["R"] not in voters.values())
    state.update(root=digest(["CCS/24", state["root"], pins["R"]]), markers=[])
    return state


def validate(pins, state, request):
    require(type(request) is list and len(request) == 2)
    command, signature = request
    require(type(command) is list and len(command) == 5)
    op, profile, reader, challenge, recipient = command
    require([op, profile, reader] == ["recover", "case-status-lab", "R"])
    require(hex32(challenge) and hex32(recipient))
    check(pins["R"], "24/request", [state["root"], command], signature)
    return command


def mark(pins, state, request):
    require(not state["waiting"])
    command = validate(pins, state, request)
    require(command[3] not in state["markers"])
    after = deepcopy(state)
    after["height"] += 1
    after["markers"].append(command[3])
    body = [state["root"], state["roster"], after["height"], state["head"],
            command, "observed", digest(after)]
    after["head"] = digest(body)
    return body, after
