"""Paper strip pilot. Self-contained bench with two sample workspaces and a local comparison."""
from pathlib import Path
import itertools
import tempfile
from exchange import create, Store, Refused, encode, packet
from layouts import baseline, verify, describe

# One unit can be one centimetre of ribbon. Each 100-unit strip is a separate new blank.
A = [([66,48,44,40,29,23,18,16,16], "012211002"),
     ([45,44,42,38,29,29,28,27,18], "012122001"),
     ([62,58,42,30,28,27,25,15,13], "012221010")]
B = [([56,52,46,39,33,29,15,15,15], "012210021"),
     ([50,48,46,31,29,27,25,23,21], "012120201"),
     ([61,59,52,27,24,21,20,19,17], "012212001")]


def jobs(batch):
    return [dict(lengths=items,best=baseline(items)) for items,_ in batch]


def offers(batch):
    return [plan.ljust(64,"0") for _,plan in batch]


def locally(items):
    """Small control for the nine-piece fixtures. Try three strips without any peer input."""
    for slots in itertools.product(range(3),repeat=len(items)):
        loads = [0,0,0]
        for length,slot in zip(items,slots):
            loads[slot] += length
        if max(loads)<=100:
            return "".join(map(str,slots)).ljust(64,"0")
    raise AssertionError("No local three-strip layout found")


def bench(root):
    a,b = Store(root/"a.db"), Store(root/"b.db")
    create(a.path,offers(B),lead=True,risk_last=True,jobs=jobs(A))
    create(b.path,offers(A),lead=False,jobs=jobs(B))
    for turn in range(6):
        src,dst = (a,b) if turn%2==0 else (b,a)
        path = root/f"{turn}.cut"
        src.release(src.plan(turn//2),path,consent=True)
        original = path.read_bytes()
        label,seq,plan = packet(path,"CUT1")
        approved = dst.inspect(path)
        before = dst.snapshot()
        for bad in (encode(label,seq,plan),encode(label,seq,"000000001".ljust(64,"0")),
                    encode(label,seq,"012300111".ljust(64,"0")),encode(label,seq,plan[:-1]+"1")):
            path.write_bytes(bad)
            try:
                dst.keep(approved,consent=True)
            except Refused:
                assert dst.snapshot()==before
            else:
                raise AssertionError("Substitution accepted")
        path.write_bytes(original)
        dst.keep(approved,consent=True)
        path.unlink()
        saved = Store(dst.path).snapshot()
        i = turn//2
        print(f"{'B' if dst is b else 'A'}{i+1}",describe(saved["jobs"][i],saved["kept"][i]))
    print("6 receipts rechecked locally | 24 altered inputs refused")
    total = local = delivered = 0
    for side in (a,b):
        s = side.snapshot()
        for job,plan in zip(s["jobs"],s["kept"]):
            total += job["best"]
            delivered += len(verify(job,plan))
            local += len(verify(job,locally(job["lengths"])))
            # A known three-strip layout makes a second copy worthless.
            try:
                verify(dict(job,best=3),plan)
            except ValueError as exc:
                assert "No improvement" in str(exc)
            else:
                raise AssertionError("Redundant layout accepted")
    assert (total,delivered,local)==(24,18,18)
    print(f"First fit decreasing {total} | delivered {delivered} | local enumeration {local}")
    print("All six redundant layouts refused with the improved baseline. Use the local solution.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        bench(Path(tmp))
