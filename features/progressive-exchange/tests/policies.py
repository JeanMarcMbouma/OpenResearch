"""Check all policy pairs in both starting orders with real files and fresh connections."""
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"studio"))
from exchange import Store, Refused, create
from tiles import LEFT, RIGHT


def run(root, a, b, first):
    dbs = [Store(root / x) for x in ("a","b")]
    for db, tiles, policy in zip(dbs,(LEFT,RIGHT),(a,b)):
        create(db.path,tiles,*policy)
    counts = [0,0]
    for turn in range(6):
        who = (first+turn)%2
        other = 1-who
        cap,lead,last = (a,b)[who]
        i = counts[who]
        allowed = i<cap and (lead or i<counts[other]) and (i<2 or last or counts[other]==3)
        src, dst = dbs[who], dbs[other]
        f = root/str(turn)
        try:
            src.release(src.plan(i),f,consent=True)
        except Refused:
            assert not allowed and not f.exists()
            break
        assert allowed
        counts[who]+=1
        assert abs(counts[0]-counts[1])<=1
        dst.keep(dst.inspect(f),consent=True)
        for j,db in enumerate(dbs):
            state = Store(db.path).snapshot()
            assert len(state["sent"])==counts[j] and len(state["kept"])==counts[1-j]
    return sum(counts)


if __name__=="__main__":
    # Include CLI settings that are redundant or unavailable in the desktop UI.
    policies = list(product(range(4),(False,True),(False,True)))
    histogram = [0]*7
    for a,b,first in product(policies,policies,(0,1)):
        with TemporaryDirectory() as tmp:
            histogram[run(Path(tmp),a,b,first)]+=1
    print("PASS",sum(histogram),"policy pairs including order | counts by 0..6 deliveries",histogram)
