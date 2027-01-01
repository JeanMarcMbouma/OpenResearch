"""Command-line access to the same local ledger as the desktop app."""
import argparse
from pathlib import Path
import sqlite3
import sys

from tiles import LEFT, RIGHT
from exchange import Store, create, Refused
from artwork import export_png


def home():
    return Path.home() / ".openresearch-pattern-studio" / "studio.db"


def preview(tile):
    for at in range(0, 64, 8):
        print(" ".join(tile[at:at+8]))


def status(s):
    a = s["active"]
    print(f"Released {len(s['sent'])}/{s['cap']} | Kept {len(s['kept'])} | "
          f"Unmatched {s['abandoned'] + (max(0, a['sent']-a['kept']) if a else 0)}")
    print("Active" if a else "No active exchange")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, default=home(), help="Explicit isolated test database")
    sub = parser.add_subparsers(dest="cmd", required=True)
    init = sub.add_parser("init", help="Review a sample set and initialise once")
    init.add_argument("set", choices=["tide", "citrus"])
    init.add_argument("--cap", type=int, choices=range(4), default=2)
    init.add_argument("--lead", action="store_true", help="Allow one unmatched release")
    init.add_argument("--risk-last", action="store_true", help="Permit losing the full collection")
    sub.add_parser("status")
    sub.add_parser("stop")
    send = sub.add_parser("send")
    send.add_argument("index", type=int, choices=(1, 2, 3))
    for item in [send, sub.add_parser("keep"), sub.add_parser("copy"), sub.add_parser("export")]:
        item.add_argument("file", type=Path)
    args = parser.parse_args()
    path = args.store
    if args.cmd == "init":
        stock = LEFT if args.set == "tide" else RIGHT
        for i, tile in enumerate(stock):
            print(f"Pattern {i+1}")
            preview(tile)
        print(f"Total limit {args.cap}. Lead by one {args.lead}. Risk final tile {args.risk_last}.")
        print("Only initialise once. If you lost a previous record, stop here.")
        if input("Type BEGIN to lock these limits for this studio > ") == "BEGIN":
            if path == home():
                path.parent.mkdir(mode=0o700, exist_ok=False)
            create(path, stock, args.cap, args.lead, args.risk_last)
        return
    store = Store(path)
    state = store.snapshot()
    status(state)
    if args.cmd == "send":
        p = store.plan(args.index-1)
        if p.rev != state["rev"]:
            raise Refused("The studio changed. Review again.")
        preview(p.tile)
        print("They may keep this and give you nothing. An interrupted export still costs a slot.")
        if len(state["sent"]) == 2:
            print("This may complete their set. They can stop before your final return.")
        if input("Type RELEASE to charge and save this tile > ") == "RELEASE":
            store.release(p, args.file, consent=True)
            print("File saved. Delivery unknown.")
    if args.cmd == "keep":
        p = store.inspect(args.file)
        preview(p.tile)
        if input("Useful by itself? Type KEEP to save locally. Nothing is sent > ") == "KEEP":
            store.keep(p, consent=True)
            print("Kept locally.")
    if args.cmd == "stop":
        if input("Type STOP to end this exchange without a refund > ") == "STOP":
            store.stop(state["rev"])
    if args.cmd == "copy":
        if input("Type COPY for the same last file, for the same recipient only > ") == "COPY":
            store.save_again(state["rev"], args.file, consent=True)
    if args.cmd == "export":
        export_png(args.file, state["kept"])
        print("Local PNG saved.")


if __name__ == "__main__":
    try:
        main()
    except (Refused, sqlite3.Error, OSError, EOFError, KeyboardInterrupt) as exc:
        print("Stopped. Check the current record before retrying.", exc, file=sys.stderr)
        sys.exit(1)
