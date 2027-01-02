"""Private synthetic network lab. No deployment or production approval mode."""
import argparse
import json
from pathlib import Path
import os
import time

import roles
from voting import SEATS, digest, need, verify, wire
from driver import Driver, delivery


def restore(folder):
    # Explicit lab fixture only, called with record connections closed.
    for file in ("resource.db", "guard.db"):
        backup = (folder / (file + ".initial")).read_bytes()
        (folder / file).write_bytes(backup)
    need(delivery.state(folder) == (2, 0, 0))


def summary(driver):
    state = driver.state
    print("position", state[1], "head", state[2])
    for index, entry in enumerate(driver.chain, 1):
        print("slot", index, "view", entry[0][0], "committers", "".join(v[0] for v in entry[1]))


def trial(folder, absent):
    start = time.monotonic()
    driver = Driver(folder)
    expected = set(SEATS) - set(absent)
    replies = driver.recover()
    need(set(replies) == expected and not driver.chain)
    need(all(floor == 0 for _, floor, _ in replies.values()))
    v = 1 if absent == "A" else 0
    need(driver.read(v) == b"STATUS IN_REVIEW\n")
    need(delivery.state(folder) == (1, 1, 1))
    approval = driver.chain[0]
    roles.save(folder / "first-receipt.json", wire(driver.receipt))
    restore(folder)
    driver = Driver(folder)
    receipt = json.loads((folder / "first-receipt.json").read_bytes())
    need(driver.check_floor(receipt) == len(expected) and driver.chain == [approval])
    # Present a previously signed use against a different resource event.
    event = Driver(folder).intent("g1", "use")
    try:
        driver.eligible([], event, approval)
    except ValueError:
        pass
    else:
        raise RuntimeError("stale receipt accepted")
    need(driver.read(v) == delivery.NO and delivery.state(folder) == (2, 0, 0))
    need(driver.state[8][0][0] == 2 and driver.state[8][0][2] == "denied")
    # Rotate while an old request awaits ordering. Separately hold an approved packet.
    old, signed = driver.begin()
    delayed = driver.packet(signed, v)
    _, pending = driver.begin()
    driver.decide(driver.change("rotate"), v)
    request = [v, driver.votes("report", v) if v else [], ["request", *pending], None]
    need(driver.rpc(SEATS[v], "propose", request) is None)
    need(old.receive(delayed)[5][0] == "R")
    new, signed = driver.begin()
    need(new.receive(driver.packet(signed, v))[5][0] == "S")
    driver.decide(driver.intent("g2", "use"), v)
    need(driver.state[6] == ["used", "used", "open"])
    end = driver.inspect()
    need(set(end) == expected and all(verify(driver.pins, r[0]) == driver.state for r in end.values()))
    return driver, time.monotonic() - start


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("init", "manifest", "bind", "serve", "inspect", "check", "sync", "local", "trial"):
        p = commands.add_parser(action)
        if action != "manifest":
            p.add_argument("folder", type=Path)
        if action in ("init", "bind"):
            p.add_argument("name", choices=list(SEATS+"T"))
        if action in ("manifest", "bind"):
            p.add_argument("exchange", type=Path)
        if action == "bind":
            p.add_argument("expected")
        if action in ("check", "sync"):
            p.add_argument("receipt", type=Path)
        if action == "trial":
            p.add_argument("--offline", choices=list(SEATS), default="")
    args = parser.parse_args()
    if args.command == "init":
        roles.init(args.folder, args.name)
    elif args.command == "manifest":
        print(digest(roles.assemble(args.exchange)))
    elif args.command == "bind":
        roles.bind(args.folder, args.name, args.exchange, args.expected)
    elif args.command == "serve":
        roles.serve(args.folder, lambda port: print("listening", port, flush=True))
    elif args.command == "inspect":
        d = Driver(args.folder)
        results = d.inspect()
        for who, (chain, floor, _) in results.items():
            state = verify(d.pins, chain)
            print(who, "learned", state[1], "head", state[2], "view floor", floor)
        print("unconfirmed", d.faults)
        need(len(results) >= 3)
    elif args.command == "local":
        name, pins, _, _ = roles.load(args.folder)
        voter = roles.Voter(args.folder, name, roles.key(args.folder, name), pins)
        try:
            _, row, state = voter.load()
            print(name, "learned", state[1], "head", state[2], "view floor", row["floor"])
        finally:
            voter.db.close()
    elif args.command in ("check", "sync"):
        d = Driver(args.folder)
        receipt = json.loads(args.receipt.read_bytes())
        print("verified prefix on", d.check_floor(receipt), "voters")
        if args.command == "sync":
            d.relay()
            peers = d.inspect()
            need(len(peers) == 4 and all(verify(d.pins, r[0]) == d.state for r in peers.values()))
            print("four matching learned heads", d.state[1], d.state[2])
    elif args.command == "trial":
        # Never repeat or restart a partly run scenario automatically.
        roles.save(args.folder / "trial.started", b"synthetic")
        driver, seconds = trial(args.folder, args.offline)
        summary(driver)
        print("synthetic trial completed in %.3f s | independent custody unverified" % seconds)


if __name__ == "__main__":
    main()
