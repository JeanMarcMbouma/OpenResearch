"""Phase 19 local fault lab. Run with Python 3.12, Node 24 and assertions enabled."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Event
import json
import os
import sqlite3
import subprocess
import sys
import time

from continuity import (Worker, FRAME, NO, provision, checked, read_db, tag,
                        authority, P18)

YES = b'STATUS IN_REVIEW\n'
SOUTH = b'STATUS RECEIVED\n'
B = ('s4','d4')
C = ('s3','d3')
ENGINES = ('python','node')


@contextmanager
def lab():
    with TemporaryDirectory() as d:
        root = Path(d)
        provision(root)
        yield root


def head(root):
    # Opening read/write lets SQLite complete crash recovery after a killed process.
    with closing(read_db(root / 'control/head.db','rw')) as db:
        return db.execute('SELECT epoch,paused,seq,digest,floor FROM head').fetchone()


def committed(root):
    _, _, seq, digest, _ = head(root)
    return checked(root / 'archive' / digest, digest, seq)


def check(root, first='active', fourth='active', left=2, uses=0):
    data = committed(root)
    assert [r[-1] for r in data['grants']] == [first,'active','active',fourth]
    assert [r[-1] for r in data['principals']] == [left,2,2]
    assert data['audit'] == [[i+1,'CASE-STATUS/1',7,'used'] for i in range(uses)]


def backup(root):
    return {p.name:p.read_bytes() for p in (root/'site').iterdir()}


def restore(root, files):
    # Quiescent site simulation. Never overwrite an open SQLite database.
    for name, data in files.items():
        (root/'site'/name).write_bytes(data)


def reopen(root, engine='python', tick=120):
    epoch = head(root)[0]
    old = Worker(root,epoch,engine)
    assert old.pause(tick=tick)
    waiting = Worker(root,epoch+1,engine)
    assert waiting.use(tick=tick) == NO and not old.recover(tick=tick)
    assert waiting.recover(tick=tick)
    assert not waiting.recover(tick=tick)
    assert old.use(tick=tick) == NO and not old.stop(tick=tick)
    return Worker(root,epoch+2,engine)


def paired_controls():
    # Baseline is the actual Phase 18 authority without the Phase 19 wrapper.
    with TemporaryDirectory() as d:
        path = Path(d)/'plain.db'
        authority.fixture(path)
        data = path.read_bytes()
        b = authority.Binding('s1','d1')
        for operation in ('use','stop'):
            path.write_bytes(data)
            if operation=='use':
                assert authority.release(path,b,FRAME,lambda:120)==YES
            else:
                assert authority.stop(path,b,'g1',lambda:120)
            assert authority.release(path,b,FRAME,lambda:120)==NO
            path.write_bytes(data)
            assert authority.release(path,b,FRAME,lambda:120)==YES
    print('CONTROL unguarded Python | both used and stopped grants return after restore')
    for a,b in product(ENGINES,repeat=2):
        for operation in ('use','stop'):
            with lab() as root:
                old = backup(root)
                w = Worker(root,1,a)
                if operation=='use':
                    assert w.use()==YES
                else:
                    assert w.stop()
                evidence = committed(root)
                assert Worker(root,1,b).use()==NO
                restore(root,old)
                restored = Worker(root,1,b)
                assert restored.use()==NO and restored.use(binding=C)==NO
                assert not restored.stop() and committed(root)==evidence
                live = reopen(root,b)
                assert live.use()==NO and not live.stop() and committed(root)==evidence
                if operation=='use':
                    check(root,'used',left=1,uses=1)
                else:
                    check(root,'stopped')
                assert live.use(binding=C)==SOUTH
    print('PASS 8 restore paths | two engines in both roles, restart, stale copy, repair, fresh access')


def histories():
    # All ordered three-step sequences with all four snapshot positions and both starting budgets.
    count = 0
    for actions, index, units in product(product(('use1','stop1','use4','stop4'), repeat=3),
                                         range(4), (1,2)):
        with lab() as root:
            w = Worker(root,1)
            if units==1:
                set_units(w,1)
            remaining = units
            states = {'g1':'active','g4':'active'}
            for i,action in enumerate(actions):
                if index==i:
                    old = backup(root)
                g = 'g'+action[-1]
                bind = ('s1','d1') if g=='g1' else B
                ok = states[g]=='active'
                if action.startswith('use'):
                    ok = ok and remaining>0
                    assert w.use(binding=bind)==(YES if ok else NO)
                    if ok:
                        remaining-=1
                        states[g]='used'
                else:
                    assert w.stop(g,bind) is ok
                    if ok:
                        states[g]='stopped'
            if index==3:
                old = backup(root)
            evidence = committed(root)
            restore(root,old)
            live = reopen(root)
            assert committed(root)==evidence
            check(root,states['g1'],states['g4'],remaining,units-remaining)
            for g,bind in [('g1',('s1','d1')),('g4',B)]:
                if states[g]!='active' or not remaining:
                    assert live.use(binding=bind)==NO
            assert committed(root)==evidence and live.use(binding=C)==SOUTH
            count+=1
    assert count==512
    print('PASS 512 recovery histories | 64 action strings x 4 snapshot positions x 2 budgets')


def set_units(w, units):
    def change(data):
        data['principals'][0][-1] = units
        return True
    assert w._order('admin', change=change)


def kill_worker(root, engine, action, stage):
    def crash(here):
        if stage==here:
            os._exit(83)
    getattr(Worker(root,1,engine),action)(checkpoint=crash)
    raise AssertionError('fault point not reached')


def interruptions():
    for engine,action,stage in product(ENGINES,('use','stop'),
                                       ('locked','archived','staged','before commit','after commit')):
        with lab() as root:
            job = subprocess.run([sys.executable,'-B',__file__,'crash',str(root),engine,action,stage],
                                 timeout=10,capture_output=True)
            assert job.returncode==83 and not job.stdout and not job.stderr, job
            live = reopen(root,'node' if engine=='python' else 'python')
            if stage!='after commit':
                check(root)
                assert live.use()==YES
            else:
                if action=='use':
                    check(root,'used',left=1,uses=1)
                else:
                    check(root,'stopped')
                assert live.use()==NO
            assert live.use(binding=C)==SOUTH
    print('PASS 20 abrupt process exits | 5 checkpoints x use/stop x 2 engines, opposite-engine recovery')
    for op,stage in product(('use','stop'),('before commit','after commit')):
        with lab() as root:
            def lose(here):
                if here==stage:
                    raise OSError('simulated reply loss')
            w = Worker(root,1)
            assert getattr(w,op)(checkpoint=lose)==(NO if op=='use' else False)
            live = reopen(root)
            assert live.use()==(YES if stage=='before commit' else NO)
    print('PASS 4 missing confirmations | outcomes differ across commit, no automatic replay')


def unavailable():
    for fault in ('head','local','archive','mismatch','corrupt','key','wrong key','case','no site'):
        with lab() as root:
            w = Worker(root,1)
            old = backup(root)
            assert w.use()==YES
            pointer = head(root)
            target = root/'archive'/pointer[3]
            if fault=='head':
                (root/'control/head.db').unlink()
                assert w.use(binding=C)==NO and not w.pause() and not w.stop()
                assert not (root/'control/head.db').exists()
                continue
            if fault in ('archive','mismatch','corrupt'):
                saved = target.read_bytes()
                if fault=='archive':
                    target.unlink()
                elif fault=='mismatch':
                    target.write_bytes(old['state'])
                else:
                    target.write_bytes(b'')
                assert w.use(binding=C)==NO and head(root)==pointer
                assert w.pause() and not Worker(root,2).recover()
                assert head(root)[1]==1
                target.write_bytes(saved)
                assert Worker(root,2).recover()
                live = Worker(root,3)
            elif fault=='local':
                (root/'site/state').unlink()
                assert w.use(binding=C)==NO and head(root)==pointer
                live = reopen(root)
            elif fault=='no site':
                for p in (root/'site').iterdir():
                    p.unlink()
                assert w.use(binding=C)==NO
                live = reopen(root)
                assert live.use(binding=C)==NO
                restore(root,{'cases.db':old['cases.db']})
            else:
                file = root/('site/cases.db' if fault=='case' else 'control/key')
                saved = file.read_bytes()
                if fault=='wrong key':
                    file.write_bytes(os.urandom(32))
                else:
                    file.unlink()
                assert w.use(binding=C)==NO and head(root)==pointer
                file.write_bytes(saved)
                live = w
            check(root,'used',left=1,uses=1)
            assert live.use()==NO and live.use(binding=C)==SOUTH
    print('PASS 9 continuity and data outages | no fallback, missing authority never recreated')


def lifecycle():
    for change in ('policy','session','freeze','unfreeze','delete','reassigned','republished'):
        with lab() as root:
            w = Worker(root,1)
            old = backup(root)

            def rotate(data, expected, frozen):
                p = data['principals'][0]
                if p[2]!=expected:
                    return False
                p[2] += 1
                p[3] = frozen
                for s in data['sessions']:
                    if s[1:3]==['N','R1']:
                        s[-1] = 0
                for g in data['grants']:
                    if g[2:4]==['N','R1'] and g[-1]=='active':
                        g[-1]='stopped'
                return True

            def alter(data):
                if change=='policy':
                    data['policy'][0][1] += 1
                elif change=='session':
                    data['sessions'][0][-1] = 0
                elif change in ('freeze','unfreeze'):
                    return rotate(data,3,1)
                elif change=='delete':
                    data['catalog'].pop(0)
                else:
                    record = ['N','C-0001','R2',6,'DECIDED']
                    data['catalog'][0][-1] = tag((root/'control/key').read_bytes(),record)
                return True

            assert w._order('admin',change=alter)
            if change=='unfreeze':
                assert w._order('admin',change=lambda d:rotate(d,4,0))
                assert not w._order('admin',change=lambda d:rotate(d,4,0))
            if change=='republished':
                # Return ownership to the first resident at revision 7. Its revision-5 grant stays stale.
                def republish(data):
                    row = ['N','C-0001','R1',7,'IN_REVIEW']
                    data['catalog'][0][-1] = tag((root/'control/key').read_bytes(),row)
                    return True
                assert w._order('admin',change=republish)
            latest = committed(root)
            restore(root,old)
            live = reopen(root,'node')
            assert live.use()==NO and committed(root)==latest
            if change=='republished':
                with closing(read_db(root/'site/cases.db','rw')) as db:
                    db.execute("UPDATE cases SET revision=7 WHERE agency='N' AND ref='C-0001'")
                assert live.use()==NO
            if change!='policy':
                assert live.use(binding=C)==SOUTH
            else:
                assert live.use(binding=C)==NO
    with lab() as root:
        w = Worker(root,1)
        for tick in (None,True,'120',120.5,-1,2**53):
            assert w.use(tick=tick)==NO
        assert w.use(tick=150)==NO
        assert w.use(tick=120)==NO and not w.pause(tick=120)
        assert reopen(root,tick=150).use(tick=149)==NO
        check(root)
    print('PASS 7 policy, session, freeze, deletion and ownership histories | invalid and regressed time denied')


def privacy():
    for engine in ENGINES:
        with lab() as root:
            w = Worker(root,1,engine)
            old = backup(root)
            for clause in ("status='DECIDED'", "resident='R2'", "revision=4"):
                with closing(read_db(root/'site/cases.db','rw')) as db:
                    db.execute("UPDATE cases SET "+clause+" WHERE agency='N' AND ref='C-0001'")
                assert w.use()==NO
                check(root)
                restore(root,old)
            assert w.use(binding=('s1','d4'))==NO and w.use(FRAME+b'X')==NO
            assert w.use()==YES and w.stop('g4',B)
            check(root,'used','stopped',1,1)
            forbidden = [b'NOTE-CANARY-19', b'RECEIVED', b'DECIDED', b'IN_REVIEW', FRAME]
            for path in [root/'site/state',root/'control/head.db',*(root/'archive').iterdir()]:
                raw = path.read_bytes()
                assert not any(s in raw for s in forbidden)
    print('PASS both engines | wrong status at same revision, owner or revision refused | sentinel scan')


def concurrent():
    with ThreadPoolExecutor(max_workers=2) as pool:
        for mode in ('use','budget','stop','pause'):
            for i in range(10):
                with lab() as root:
                    w = Worker(root,1,ENGINES[i%2])
                    other = Worker(root,1,ENGINES[1-i%2])
                    if mode=='budget':
                        set_units(w,1)
                    gate = Barrier(2)

                    def start(op):
                        gate.wait(timeout=5)
                        return op()

                    task = dict(use=other.use,budget=lambda:other.use(binding=B),
                                stop=other.stop,pause=other.pause)[mode]
                    a,b = pool.map(start,(w.use,task))
                    if mode=='pause':
                        assert b is True and head(root)[:2]==(2,1)
                        assert Worker(root,2).recover() and w.use()==NO
                        assert a in (YES,NO)
                        if a==YES:
                            check(root,'used',left=1,uses=1)
                        else:
                            check(root)
                        assert Worker(root,3).use()==(NO if a==YES else YES)
                    elif mode=='stop':
                        assert type(b) is bool and (a,b) in ((NO,True),(YES,False))
                        check(root,'stopped' if b else 'used',left=2 if b else 1,uses=int(not b))
                    else:
                        assert (a,b) in ((YES,NO),(NO,YES))
                        last = mode=='budget' and b==YES
                        check(root,'active' if last else 'used','used' if last else 'active',
                              0 if mode=='budget' else 1,1)
        # Commit first, hold the return, then pause and restore before the reply leaves.
        with lab() as root:
            ready, resume = Event(), Event()
            def hold(stage):
                if stage=='after commit':
                    ready.set()
                    assert resume.wait(4)
            w = Worker(root,1)
            answer = pool.submit(w.use,checkpoint=hold)
            assert ready.wait(4)
            live = reopen(root,'node')
            assert live.use()==NO
            resume.set()
            assert answer.result()==YES
            check(root,'used',left=1,uses=1)
    print('PASS 40 cross-engine paired starts | use, last unit, stop, pause | delayed committed reply')


def failover():
    for stage in ('before commit','after commit'):
        for op in ('pause','recover'):
            with lab() as root:
                w = Worker(root,1)
                assert w.stop()
                if op=='recover':
                    assert w.pause()
                    w = Worker(root,2)
                def lost(here):
                    if here==stage:
                        raise OSError('simulated lost acknowledgement')
                assert not getattr(w,op)(checkpoint=lost)
                current = head(root)[0]
                assert current==w.epoch+int(stage=='after commit')
                if current==1:
                    assert Worker(root,1).pause()
                    current=2
                if current==2:
                    assert Worker(root,2).recover()
                assert not Worker(root,2).recover()
                assert Worker(root,3).use()==NO
                check(root,'stopped')
    for stage in ('before commit','after commit'):
        with lab() as root:
            w = Worker(root,1)
            def stall(here):
                if here==stage:
                    time.sleep(1.1)
            assert w.use(checkpoint=stall)==NO
            live = reopen(root)
            assert live.use()==(YES if stage=='before commit' else NO)
    print('PASS 4 lost control acknowledgements | 2 stalled decision boundaries')


def trust_limit():
    for op in ('use','stop'):
        with lab() as root:
            w = Worker(root,1)
            old = backup(root)
            control = root/'control/head.db'
            stale = control.read_bytes()
            assert getattr(w,op)()==(YES if op=='use' else True)
            assert w.use()==NO
            # Deliberate violation of the surviving-authority assumption.
            restore(root,old)
            assert w.use()==NO
            control.write_bytes(stale)
            assert Worker(root,1,'node').use()==YES
    print('LIMIT rolling back the trusted head as well revives both spent and stopped authority')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    if sys.argv[1:2]==['crash']:
        kill_worker(Path(sys.argv[2]), *sys.argv[3:])
    if sys.argv[1:]:
        raise SystemExit('Run verify.py without arguments')
    paired_controls()
    histories()
    interruptions()
    unavailable()
    lifecycle()
    privacy()
    concurrent()
    failover()
    trust_limit()
    print('RESEARCH ONLY | one simulated control writer, no distributed failover or production approval')
