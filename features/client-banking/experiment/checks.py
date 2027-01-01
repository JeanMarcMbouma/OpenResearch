"""Offline checks for the synthetic bank. Run with ordinary Python, without -O."""
from contextlib import contextmanager
from dataclasses import fields, replace
from itertools import permutations, product
import json
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

from model import Bank, Hold, Denied, Review, install
from inbox import dismiss, GUIDANCE


@contextmanager
def fixture():
    with TemporaryDirectory() as root:
        path = Path(root)/"synthetic.db"
        install(path)
        clock = [0]
        b = Bank(path, lambda: clock[0])
        yield b,clock


def counts(b):
    with b.transaction() as db:
        return tuple(db.execute("SELECT COUNT(*) FROM "+table).fetchone()[0]
                     for table in ("debit","intent","notices"))


def dump(b):
    with b.transaction() as db:
        return tuple(db.iterdump())


def denied(b, fn):
    before = dump(b)
    try:
        fn()
    except Denied as exc:
        assert str(exc)=="Stop. Check privately with the bank."
        assert dump(b)==before
        return
    raise AssertionError("Expected refusal")


def approve(b,s,r):
    return b.decide(s,r,confirm=True,fresh=True)


def permissions():
    with fixture() as (b,time):
        a,other,read = b.session("A","pay"),b.session("B","pay"),b.session("A","read")
        before = dump(b)
        assert b.status(read,"JAN")==("Lime Repairs",4200,"GBP","no confirmed debit here - do not resubmit")
        assert dump(b)==before
        for scope in ("export","share","recover","admin","pay+read",""):
            denied(b,lambda:b.session("A",scope))
        denied(b,lambda:b.session("unknown","pay"))
        denied(b,lambda:b.review(read,"JAN"))
        denied(b,lambda:b.status(a,"JAN"))
        denied(b,lambda:b.status(read,"made up"))
        r = b.review(a,"JAN")
        assert r==b.review(a,"JAN")
        denied(b,lambda:approve(b,other,r))
        denied(b,lambda:b.cancel(other,r))
        denied(b,lambda:approve(b,read,r))
        denied(b,lambda:b.cancel(read,r))
        for one,two in product([True,False,1,None], repeat=2):
            if one is not True or two is not True:
                denied(b,lambda:b.decide(a,r,confirm=one,fresh=two))
        for f in fields(Review):
            x = getattr(r,f.name)
            v = x+1 if isinstance(x,int) else x+"!"
            denied(b,lambda:approve(b,a,replace(r,**{f.name:v})))
        denied(b,lambda:approve(b,a,replace(r,pence=4200.0)))
        time[0] = r.expires
        denied(b,lambda:approve(b,a,r))
        r2 = b.review(a,"JAN")
        assert r2.intent!=r.intent
        b.cancel(a,r2)
        denied(b,lambda:approve(b,a,r2))
        r3 = b.review(a,"JAN")
        with b.transaction(True) as db:
            db.execute("UPDATE bill SET destination='LAB-55',revision=2 WHERE owner='A'")
        denied(b,lambda:approve(b,a,r3))
        r4 = b.review(a,"JAN")
        assert r4.destination=="LAB-55"
        assert approve(b,a,r4)=="debit recorded"
        denied(b,lambda:approve(b,a,r4))
        denied(b,lambda:b.review(a,"JAN"))
        denied(b,lambda:b.cancel(a,r4))
        with b.transaction(True) as db:
            db.execute("UPDATE bill SET payee='Renamed',pence=100,revision=3 WHERE owner='A'")
        assert b.status(read,"JAN")==("Lime Repairs",4200,"GBP","debit recorded")
        assert "no confirmed" in b.status(b.session("B","read"),"JAN")[-1]
        time[0] = read.until
        denied(b,lambda:b.status(read,"JAN"))
    print("PASS read/pay separation, account isolation, consent and freshness,",
          len(fields(Review)), "review fields, expiry, cancellation, changed destination and historical receipt")


def orders():
    outcomes = [0,0]
    for order in permutations(("approve","duplicate","cancel","freeze","recover","check")):
        if order.index("recover") < order.index("freeze"):
            continue
        with fixture() as (b,_):
            s,read = b.session("A","pay"),b.session("A","read")
            r = b.review(s,"JAN")
            live,valid,posted = True,True,False
            for event in order:
                if event=="freeze":
                    b.freeze("A",1)
                    live,valid = False,False
                elif event=="recover":
                    b.recover("A",2)
                elif event=="check":
                    if live:
                        before=dump(b)
                        assert (b.status(read,"JAN")[-1]=="debit recorded")==posted
                        assert dump(b)==before
                    else:
                        denied(b,lambda:b.status(read,"JAN"))
                else:
                    fn = (lambda:b.cancel(s,r)) if event=="cancel" else (lambda:approve(b,s,r))
                    if valid:
                        fn()
                        valid,posted=False,event!="cancel"
                    else:
                        denied(b,fn)
                assert counts(b)[0]==int(posted)
            assert counts(b)==(int(posted),1,1)
            fresh=b.session("A","pay")
            denied(b,lambda:approve(b,fresh,r))
            assert (b.status(b.session("A","read"),"JAN")[-1]=="debit recorded")==posted
            outcomes[int(posted)]+=1
    assert sum(outcomes)==360
    print("PASS",sum(outcomes),"event orders |",outcomes[0],"without a debit |",outcomes[1],"with exactly one")


def crash(path,s,r,stage):
    def stop(event):
        if event==stage:
            os._exit(23)
    approve(Bank(path,lambda:0,stop),s,r)


def interrupted():
    ctx=mp.get_context("spawn")
    for when,expected in (("before commit",0),("after commit",1)):
        with fixture() as (b,_):
            s=b.session("A","pay")
            r=b.review(s,"JAN")
            p=ctx.Process(target=crash,args=(b.path,s,r,when))
            p.start()
            p.join(15)
            assert p.exitcode==23
            # Both clients lost the response. The only follow-up is a fresh bank read.
            restart=Bank(b.path,lambda:20)
            before=dump(restart)
            status=restart.status(restart.session("A","read"),"JAN",r.intent)[-1]
            assert (status=="debit recorded")==expected and counts(b)[0]==expected
            assert dump(restart)==before
            missing=Bank(b.path.parent/"missing",lambda:20)
            try:
                missing.status(s,"JAN")
            except sqlite3.OperationalError:
                assert not missing.path.exists()
            else:
                raise AssertionError("Missing bank cannot be treated as success")
    print("PASS two forced process exits | identical missing replies | bank debits 0 and 1 | read-only reconciliation")


def worker(path,s,r,op,gate,q):
    b=Bank(path,lambda:3)
    gate.wait(timeout=15)
    try:
        if op=="freeze":
            b.freeze("A",1)
        elif op=="cancel":
            b.cancel(s,r)
        else:
            approve(b,s,r)
        q.put(op)
    except Denied:
        q.put("denied")


def races():
    ctx=mp.get_context("spawn")
    for opponent,_ in product(("approve","cancel","freeze"),range(4)):
        with fixture() as (b,_):
            s=b.session("A","pay")
            r=b.review(s,"JAN")
            gate,q=ctx.Barrier(2),ctx.Queue()
            workers=[ctx.Process(target=worker,args=(b.path,s,r,op,gate,q))
                     for op in ("approve",opponent)]
            for p in workers:
                p.start()
            for p in workers:
                p.join(20)
                assert p.exitcode==0
            results=[q.get(timeout=3) for _ in workers]
            q.close()
            assert counts(b)[0]==results.count("approve")<=1
            if opponent=="freeze":
                assert "freeze" in results
                denied(b,lambda:b.session("A","read"))
                b.recover("A",2)
                denied(b,lambda:approve(b,s,r))
            else:
                assert results.count("denied")==1
    print("PASS 12 two-process races | concurrent confirmation, cancellation or freeze")


def recovery():
    with fixture() as (b,_):
        s=b.session("A","pay")
        r=b.review(s,"JAN")
        b.freeze("A",1)
        b.recover("A",2)
        denied(b,lambda:b.freeze("A",1))
        b.freeze("A",3)
        denied(b,lambda:b.recover("A",2))
        denied(b,lambda:b.session("A","read"))
        b.recover("A",4)
        fresh=b.session("A","pay")
        denied(b,lambda:approve(b,fresh,r))
        r2=b.review(fresh,"JAN")
        approve(b,fresh,r2)
        reader=b.session("A","read")
        assert b.status(reader,"JAN",r.intent)[-1]=="closed without debit"
        assert b.status(reader,"JAN",r2.intent)[-1]=="debit recorded"
        denied(b,lambda:b.status(reader,"JAN",999))
        denied(b,lambda:b.status(b.session("B","read"),"JAN",r2.intent))
        assert counts(b)==(1,2,2)
    print("PASS two incident cycles | obsolete freeze and recovery refused | attempt history separated")


def controls():
    for other_ref,amount in (("COPY",4200),("SECOND-REPAIR",4200),("REVISED",4201)):
        with fixture() as (b,_):
            s=b.session("A","pay")
            with b.transaction(True) as db:
                db.execute("INSERT INTO bill SELECT owner,?,payee,destination,?,"
                           "currency,frequency,revision FROM bill WHERE owner='A'",(other_ref,amount))
            first,other = b.review(s,"JAN"),b.review(s,other_ref)
            approve(b,s,first)
            before=dump(b)
            try:
                approve(b,s,other)
            except Hold:
                assert amount==4200 and dump(b)==before and counts(b)[0]==1
            else:
                assert amount==4201 and counts(b)[0]==2
    print("PASS same amount and destination held even with a second bill ID")
    print("LIMIT a genuine second identical bill is held | a changed amount under another ID can post")


def privacy():
    from contextlib import redirect_stdout, redirect_stderr
    from io import StringIO
    active=[False]
    seen=[]
    def audit(event,args):
        if active[0]:
            seen.append(event)
    sys.addaudithook(audit)
    class Unreadable:
        def __getattribute__(self,k):
            raise AssertionError("Request inspected")
        def __str__(self):
            raise AssertionError("Request converted")
        def __repr__(self):
            raise AssertionError("Request logged")
    states=("no account","no debit","recorded","disputed")
    replies=set()
    leak={}
    count=0
    for state in states:
        with fixture() as (b,_):
            if state in states[2:]:
                s=b.session("A","pay")
                approve(b,s,b.review(s,"JAN"))
            with b.transaction(True) as db:
                db.execute("CREATE TABLE private_note(marker TEXT)")
                db.execute("INSERT INTO private_note VALUES(?)",("PRIVATE-"+state,))
                if state=="no account":
                    db.execute("DELETE FROM bill WHERE owner='A'")
                    db.execute("DELETE FROM customer WHERE owner='A'")
                if state=="disputed":
                    db.execute("CREATE TABLE dispute AS SELECT intent FROM debit")
            before=dump(b)
            # Intentionally bad observer, kept in this test only.
            leak.setdefault(counts(b)[0]>0,[]).append(state)
            output=StringIO()
            for kind,attempt in product(("pay","code","statement","fraud alert"),range(10)):
                msg={"kind":kind,"secret":f"SYNTHETIC-{state}-{attempt}","payload":Unreadable()}
                with redirect_stdout(output),redirect_stderr(output):
                    active[0]=True
                    try:
                        local=dismiss(msg)
                        assert dismiss(Unreadable())==GUIDANCE
                    finally:
                        active[0]=False
                assert local==GUIDANCE and "SYNTHETIC" not in local and "PRIVATE-" not in local
                replies.add(local)
                count+=1
            assert dump(b)==before and not output.getvalue()
    assert not seen and len(replies)==1 and sorted(map(len,leak.values()))==[2,2]
    print("PASS",count,"requests | 1 constant local response | no stdout, stderr, bank writes or Python audit events in handler")
    print("LIMIT a simulated yes/no reply separates four private states into two groups")


if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    privacy()
    permissions()
    orders()
    interrupted()
    races()
    recovery()
    controls()
