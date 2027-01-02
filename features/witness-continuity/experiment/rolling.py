"""Compact-only transition study. Four honest local witnesses, simulated voter signatures."""
from contextlib import ExitStack
import json
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey as Key

from witness import (NAMES, SEATS, Witness, c, decode, digest, need, provision, scope,
                     stamp, verify_votes, voting, wire)

AUTHORITY = SEATS + "pqRSXYZ"


def public(keys):
    return {k: key.public_key().public_bytes_raw().hex() for k, key in keys.items()}


def candidate(keys, pins, state, grant, op, lie=False):
    caller = "q" if grant == "g2" else "p"
    seq = state[8]["pq".index(caller)][0] + 1
    command = [state[0], caller, seq, op, grant, "d"+grant[1], "v5", secrets.token_hex(32)]
    event = ["intent", command, c.sign(keys[caller], "intent", command)]
    body, after = voting.ballot(pins, state, 0, event)
    if lie:
        # All four voter keys endorse a fabricated use after stop.
        need(body[3] == "denied" and after[6][0] == "stopped")
        after[6][0], after[7][0], after[8][0][2] = "used", 0, "used"
        after[2] = digest([state[2], after[1], "intent", command, "used", after[3:]])
        body[3:] = ["used", digest(after)]

    def signed(role, value):
        return [[i, c.sign(keys[i], "26/" + role, value)] for i in SEATS]

    proof = [0, event, signed("prepare", body)]
    return after, [proof, signed("commit", body)], signed("learn", after[:3])


def peers(root, stack, keys, pins, roster):
    instances = []
    for name in NAMES:
        w = Witness(root / name, name, keys[name], pins, roster)
        stack.callback(w.db.close)
        instances.append(w)
    return instances


def exercise(root):
    keys = {k: Key.generate() for k in AUTHORITY + NAMES}
    pins = public({k: keys[k] for k in AUTHORITY})
    roster = public({k: keys[k] for k in NAMES})
    domain = scope(pins, roster)
    for name in NAMES:
        (root / name).mkdir()
        provision(root / name, pins, roster)
    with ExitStack() as stack:
        group = peers(root, stack, keys, pins, roster)
        checkpoint = wire([c.genesis(pins), []])
        sizes = []
        for position in range(1, 257):
            state, prior = json.loads(checkpoint)
            if position == 2:
                _, wrong, learned = candidate(keys, pins, state, "g1", "use", lie=True)
                for peer in group:
                    try:
                        peer.handle(["advance", [state, prior, wrong, learned]])
                    except c.Refused:
                        need(peer.current() == stamp(domain, state))
                    else:
                        raise AssertionError("fabricated transition accepted")
            after, entry, learned = candidate(keys, pins, state, "g1", "stop" if position == 1 else "use")
            message = ["advance", [state, prior, entry, learned]]
            votes = [peer.handle(message) for peer in group]
            verify_votes(roster, stamp(domain, after), votes)
            checkpoint = wire([after, votes])
            if position in (1, 16, 256):
                sizes.append((position, len(checkpoint)))
            need(after[6][0] == "stopped" and after[7] == [1, 1])
            del state, prior, after, message, entry, learned, votes
        for peer in group:
            rows = peer.db.execute("SELECT body FROM current").fetchall()
            need(len(rows) == 1 and len(rows[0][0]) == 72 and decode(rows[0][0]) == peer.current())
        # Restricted state copies are a separate availability requirement.
        for name in "XYZ":
            (root / name).write_bytes(checkpoint)
        (root / "X").unlink()
        (root / "Y").unlink()
    return keys, sizes


def restart(root, keys):
    pins = public({k: keys[k] for k in AUTHORITY})
    roster = public({k: keys[k] for k in NAMES})
    domain = scope(pins, roster)
    state, prior = json.loads((root / "Z").read_bytes())
    verify_votes(roster, stamp(domain, state), prior)
    need(state[1] == 256 and state[6][0] == "stopped")
    with ExitStack() as stack:
        group = peers(root, stack, keys, pins, roster)
        need(all(w.current() == stamp(domain, state) for w in group))
        for grant, expected in (("g1", "denied"), ("g2", "used")):
            after, entry, learned = candidate(keys, pins, state, grant, "use")
            votes = [w.handle(["advance", [state, prior, entry, learned]]) for w in group]
            verify_votes(roster, stamp(domain, after), votes)
            need(after[8][int(grant == "g2")][2] == expected)
            state, prior = after, votes
    (root / "Z").unlink()
    need(not any((root / name).exists() for name in "XYZ"))


if __name__ == "__main__":
    with TemporaryDirectory() as name:
        root = Path(name)
        keys, sizes = exercise(root)
        restart(root, keys)
    print("PASS four witnesses refused a fabricated use endorsed by all four voter keys after stop")
    print("PASS 256 transitions | one 72-byte logical head per witness, no event list")
    for position, size in sizes:
        print("SIZE position", position, "| current state and four witness signatures", size, "B")
    print("PASS restart from one surviving state copy | stopped use refused, unrelated use succeeded")
    print("LIMIT synthetic voter signatures only | witnesses alone cannot restore lost state contents")
