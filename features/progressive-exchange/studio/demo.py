"""Try three outcomes locally. Uses only bundled samples and disposable records."""
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

from artwork import export_png
from exchange import Refused, Store, create
from tiles import LEFT, RIGHT


def scenario(work, output, name, release_count):
    a, b = (Store(work / (name + suffix)) for suffix in ("A.db", "B.db"))
    create(a.path, LEFT, risk_last=release_count > 4)
    create(b.path, RIGHT, lead=False)
    for turn in range(release_count):
        src, dest = (a, b) if turn % 2 == 0 else (b, a)
        path = work / f"{name}-{turn}.mug"
        src.release(src.plan(turn // 2), path, consent=True)
        dest.keep(dest.inspect(path), consent=True)
        path.unlink()
    if release_count == 4:
        try:
            a.plan(2)
        except Refused as exc:
            print(exc)
        else:
            raise AssertionError("Expected the final release to be blocked")
    for studio in (a, b):
        studio.stop(studio.snapshot()["rev"])
    for who, studio in (("A", a), ("B", b)):
        state = Store(studio.path).snapshot()
        print(f"{name:16} {who} released {len(state['sent'])} and kept {len(state['kept'])}")
        export_png(output / f"{name}-{who}.png", state["kept"])


if __name__ == "__main__":
    output = Path(mkdtemp(prefix="pattern-demo-", dir=Path.cwd()))
    with TemporaryDirectory() as tmp:
        for name, count in (("protected", 4), ("walk-away", 5), ("complete", 6)):
            scenario(Path(tmp), output, name, count)
    print("Six independent pattern strips saved in", output)
