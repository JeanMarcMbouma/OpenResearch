"""Reproducible draft checks. All data is synthetic. No external services."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, closing
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier

from authority import Binding, DENY, fixture, open_store, release, stop
from client import case_status

HERE=Path(__file__).resolve().parent
V=json.loads((HERE/"vectors.json").read_text(encoding="utf-8"))
REQUEST=V["exampleRequest"].encode()
ONE=Binding("s1","d1")
FOUR=Binding("s4","d4")
SUCCESS=b"STATUS IN_REVIEW\n"


@contextmanager
def store():
    with TemporaryDirectory() as root:
        path=Path(root)/"synthetic.db"
        fixture(path)
        yield path


def read(path, binding=ONE, frame=REQUEST, now=120, **kwargs):
    return release(path,binding,frame,lambda:now,**kwargs)


def change(path, sql):
    with closing(open_store(path)) as db:
        db.execute(sql)


def snapshot(path):
    with closing(open_store(path)) as db:
        return tuple(db.iterdump())


def accounting(path):
    with closing(open_store(path)) as db:
        events=db.execute("SELECT operation,policy_rev,outcome FROM audit").fetchall()
        assert all(row==("CASE-STATUS/1",7,"used") for row in events)
        used=db.execute("SELECT COUNT(*) FROM grants WHERE state='used'").fetchone()[0]
        assert len(events)==used
        remaining=db.execute("SELECT remaining FROM principals WHERE agency='N' AND resident='R1'").fetchone()[0]
        return used,remaining


def blocked(path, *args, **kwargs):
    before=snapshot(path)
    assert read(path,*args,**kwargs)==DENY
    assert snapshot(path)==before


def wire(ref):
    return ("CCS/0.1 CASE-STATUS/1 "+ref+"\n").encode("ascii")


def adapters():
    assert V["profile"]=="CCS/0.1 CASE-STATUS/1"
    assert REQUEST==wire("C-0001") and len(REQUEST)==29
    assert [len(V[key]) for key in ("positive","negative","badReferences","badRequests","badReplies")]==[4,6,18,20,11]
    assert DENY==V["unavailable"].encode()
    samples=[]
    expected=[]
    def add(ref,reply,want,sent=True):
        samples.append([ref,None if reply is None else reply.hex()])
        expected.append([[wire(ref).hex()] if sent else [],want])
    for _,session,dest,ref,status in V["positive"]:
        with store() as path:
            b=Binding(session,dest)
            payload=read(path,b,wire(ref))
            assert payload==("STATUS "+status+"\n").encode("ascii")
            assert accounting(path)[0]==1
            blocked(path,b,wire(ref))
            add(ref,payload,status)
    for _,session,dest,ref in V["negative"]:
        with store() as path:
            blocked(path,Binding(session,dest),wire(ref))
            add(ref,DENY,None)
    for ref in V["badReferences"]:
        add(ref,SUCCESS,None,False)
    for bad in V["badReplies"]:
        add("C-0001",None if bad is None else bad.encode(),None)
    add("C-0001",b"STATUS RECEIV\xc5D\n",None)
    python=[]
    for ref,reply in samples:
        calls=[]
        def exchange(frame):
            calls.append(frame.hex())
            if reply is None:
                raise TimeoutError
            return bytes.fromhex(reply)
        python.append([calls,case_status(ref,exchange)])
    def matches(rows):
        # Python equality alone would accept some numeric substitutions.
        return json.dumps(rows,allow_nan=False)==json.dumps(expected,allow_nan=False)

    def run(command):
        job=subprocess.run(command,input=json.dumps(samples),text=True,capture_output=True,
                           check=True,timeout=15)
        assert not job.stderr and matches(json.loads(job.stdout)), "Adapter contract mismatch"

    assert matches(python)
    run(["node",str(HERE/"node-test.mjs")])
    if len(sys.argv)>1:
        if sys.argv[1]!="--adapter" or len(sys.argv)<3:
            raise SystemExit("Usage: verify.py [--adapter PROGRAM [ARGS...]]")
        run(sys.argv[2:])
        print("PASS additional local adapter against all",len(samples),"vectors")

    omitted=expected[:-1]
    refuse_all=[[[],None] for _ in samples]
    repeated=[[calls+calls,result] for calls,result in expected]
    fabricated=[[calls,"DECIDED"] for calls,result in expected]
    assert not any(matches(rows) for rows in (omitted,refuse_all,repeated,fabricated))
    print("PASS incomplete, refuse-all, retrying and fabricated result sets rejected")
    print("PASS",len(samples),"vectors per client | Python and Node.js | exact requests, call counts and typed results")


def bypass():
    bad=[x.encode("utf-8") for x in V["badRequests"]]+[None,REQUEST.decode(),b"\xff",b"x"*65]
    with store() as path:
        for frame in bad:
            blocked(path,frame=frame)
        blocked(path,binding=None)
        assert read(path)==SUCCESS and accounting(path)==(1,1)
    print("PASS",len(bad),"invalid direct frames plus missing context | no client checks required")


def policies():
    fixtures={
      "policy": ["revision=8","enabled=0","profile='CASE-STATUS/2'"],
      "sessions":["active=0","epoch=2","until=120","channel='d9'","resident='R2'","agency='S'"],
      "principals":["frozen=1","epoch=4","remaining=0","remaining=NULL"],
      "grants":["epoch=4","purpose='report'","projection='all'","operation='EXPORT'",
                "policy_rev=6","revision=4","state='stopped'","state='used'","state=NULL",
                "starts=121","until=120","channel='d2'","agency='S'","resident='R2'"],
      "cases":["revision=6","status='PRIVATE-N1'","status=NULL","resident='R2'"]
    }
    n=0
    for table,changes in fixtures.items():
        for clause in changes:
            with store() as path:
                # Change only one trusted component at a time.
                change(path,"UPDATE "+table+" SET "+clause+" WHERE rowid=1")
                blocked(path)
                n+=1
    for table in ("principals","cases","policy","grants","sessions","audit"):
        with store() as path:
            change(path,"DROP TABLE "+table)
            blocked(path)
            n+=1
    with store() as path:
        for t in [99,150,151,None,"120",120.0,True]:
            blocked(path,now=t)
        before=snapshot(path)
        assert release(path,ONE,REQUEST,None)==DENY
        assert not stop(path,ONE,"g1",None)
        assert snapshot(path)==before
        assert read(path,now=100)==SUCCESS
    with store() as path:
        assert read(path,now=149)==SUCCESS
        path.unlink()
        assert read(path)==DENY and not path.exists()
        assert not stop(path,ONE,"g1",lambda:120) and not path.exists()
    print("PASS",n,"trusted-state and missing-table refusals | time boundaries and missing store")


def races():
    for combination in ("repeat","budget","stop"):
        for _ in range(10):
            with store() as path:
                if combination=="budget":
                    change(path,"UPDATE principals SET remaining=1 WHERE agency='N' AND resident='R1'")
                barrier=Barrier(2)
                def action(second):
                    barrier.wait(timeout=5)
                    if second and combination=="stop":
                        return stop(path,ONE,"g1",lambda:120)
                    return read(path,FOUR if second and combination=="budget" else ONE)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    a,b=pool.map(action,[False,True])
                if combination=="stop":
                    assert (a,b) in [(DENY,True),(SUCCESS,False)]
                    assert accounting(path)==((0,2) if b else (1,1))
                    blocked(path)
                else:
                    assert sorted([a,b])==sorted([DENY,SUCCESS])
                    assert accounting(path)==(1,0 if combination=="budget" else 1)
    print("PASS 30 races with separate SQLite connections | repeat, shared limit and stop")


def interruption():
    for stage in ("before commit","after commit"):
        with store() as path:
            def fail(here):
                if here==stage:
                    raise OSError("simulated response loss")
            assert read(path,checkpoint=fail)==DENY
            assert accounting(path)==((0,2) if stage=="before commit" else (1,1))
            if stage=="after commit":
                blocked(path)
    with store() as path:
        assert stop(path,ONE,"g1",lambda:150) is False
        assert stop(path,None,"g1",lambda:120) is False
        assert stop(path,FOUR,"g1",lambda:120) is False
        assert stop(path,ONE,"g1",lambda:120) is True
        blocked(path)
    with store() as path:
        def late_stop(stage):
            if stage=="after commit":
                assert not stop(path,ONE,"g1",lambda:120)
        assert read(path,checkpoint=late_stop)==SUCCESS
    with store() as path:
        change(path,"UPDATE sessions SET active=0 WHERE id='s1'")
        assert not stop(path,ONE,"g1",lambda:120)
    with store() as path:
        change(path,"UPDATE sessions SET until=120 WHERE id='s1'")
        assert not stop(path,ONE,"g1",lambda:120)
    print("PASS interruption before and after commit | early and late stop | no automatic retry")


def limits():
    with store() as path:
        original=path.read_bytes()
        assert read(path)==SUCCESS
        blocked(path)
        # Negative control. A restored authority loses the evidence of prior use.
        path.write_bytes(original)
        assert read(path)==SUCCESS
    # A syntactically valid lie reaches the client if a trusted channel is replaced.
    assert case_status("C-0001",lambda _:b"STATUS DECIDED\n")=="DECIDED"
    print("LIMIT restored state can repeat a release | clients cannot authenticate a substituted transport")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    adapters()
    bypass()
    policies()
    races()
    interruption()
    limits()
