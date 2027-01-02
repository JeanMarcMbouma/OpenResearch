"""Fault schedules on three isolated, crash-restart processes. No external endpoints."""
from concurrent.futures import ThreadPoolExecutor
from itertools import permutations
from threading import Barrier
import os
import sqlite3
import time

from cluster import Cluster, MEMBERS
from decisions import UNAVAILABLE as NO, command, apply
from voter import Replica, pack

YES = 'STATUS IN_REVIEW\n'
B = dict(binding='b4',channel='d4')
C = dict(binding='b3',channel='d3')
SOUTH = 'STATUS RECEIVED\n'


def exactly(s, outcome, grant='g1'):
    assert s['grants'][grant]==outcome
    assert s['budget']['p1']==(0 if outcome=='used' else 1)
    effects = [e[1:] for e in s['events'] if e[2] in ('g1','g4')]
    assert effects==[['use' if outcome=='used' else 'stop',grant]], effects
    assert len({e[0] for e in s['events']})==len(s['events'])


def isolate():
    for i in MEMBERS:
        j,k = [x for x in MEMBERS if x!=i]
        for decision in ('use','stop'):
            with Cluster() as c:
                assert c.ask(i,'barrier')
                c.partition([i],[j,k])
                assert c.ask(i)==NO and c.ask(i,'stop') is False
                assert c.ask(j,decision)==(YES if decision=='use' else True)
                assert c.ask(i)==NO and c.ask(i,'stop') is False
                assert not c.state(i)['events']
                c.heal()
                assert c.ask(i)==NO and c.ask(k,'stop') is False
                assert c.ask(i,**C)==SOUTH
                exactly(c.convergence(),'used' if decision=='use' else 'stopped')
    print('PASS 6 two-plus-one partitions | every isolated origin withheld and could not confirm stop')


def outages():
    for i,j,k in permutations(MEMBERS):
        with Cluster() as c:
            c.partition([i],[j],[k])
            for x in MEMBERS:
                assert c.ask(x)==NO and not c.ask(x,'stop') and not c.state(x)['events']
            c.partition([i,j],[k])
            assert c.ask(i)==YES and c.ask(j)==NO and c.ask(k,**C)==NO
            # Restore the third site first, leaving the original proposer out.
            c.partition([i],[j,k])
            assert c.ask(k)==NO and c.ask(k,**C)==SOUTH
            exactly(c.convergence(),'used')
    print('PASS 6 full splits and rotating majority orders | no local fallback, prior use retained')
    for i in MEMBERS:
        j,k = [x for x in MEMBERS if x!=i]
        with Cluster() as c:
            assert c.ask(i,'barrier') is True
            c.kill(i)
            assert c.ask(j,'stop') is True
            assert c.ask(k)==NO and c.ask(k,**C)==SOUTH
            c.start(i)
            assert c.ask(i)==NO
            exactly(c.convergence(),'stopped')
    print('PASS each of 3 processes offline in turn | surviving pair progressed, stale restart caught up')


def crashes():
    for i,j,k in permutations(MEMBERS):
        for point in ('after_prepare','one_vote','chosen','learned'):
            with Cluster() as c:
                c.partition([i,j],[k])
                c.crash(i,point)
                assert c.votes(k)==[]
                c.partition([i],[j,k])
                # Restart the only survivor who could hold a prior acceptance.
                c.kill(j)
                c.start(j)
                expected = 'used' if point in ('chosen','learned') else 'stopped'
                assert c.ask(k,'stop') is (expected=='stopped')
                assert c.ask(k)==NO
                c.start(i)
                c.heal()
                assert c.ask(i)==NO
                exactly(c.convergence(),expected)
    print('PASS 24 abrupt exits | 4 boundaries x 6 voter orders, survivor restarted before takeover')
    with Cluster() as c:
        c.partition([0,1],[2])
        c.crash(0,'one_vote')
        c.start(0)
        c.partition([0,2],[1])
        # The single acceptance can be adopted. Unknown never means unused.
        assert not c.ask(2,'stop')
        assert c.ask(2)==NO
        exactly(c.convergence(),'used')
    print('PASS a lone acceptance can also be adopted | no redelivery during catch-up')


def lost_accept():
    for op in ('use','stop'):
        with Cluster() as c:
            c.partition([0,1],[2])
            assert c.ask(1,'silent_accept',peers=[0])
            assert c.ask(0,op)==(NO if op=='use' else False)
            a,b = c.votes(0),c.votes(1)
            assert len(a)==len(b)==1 and a==b and a[0][2]>0
            assert not c.state(0)['events'] and not c.state(1)['events']
            c.partition([0],[1,2])
            assert c.ask(2)==NO
            assert c.ask(1,'silent_accept',peers=[])
            exactly(c.convergence(),'used' if op=='use' else 'stopped')
    print('PASS 2 one-way acknowledgement losses | chosen without a successful caller reply')


def compete():
    no_confirmation = 0
    with ThreadPoolExecutor(max_workers=2) as pool:
        for old in MEMBERS:
            left,right = [x for x in MEMBERS if x!=old]
            for mode in ('repeat','budget','stop'):
                for trial in range(4):
                    with Cluster() as c:
                        assert c.ask(old,'barrier') is True
                        c.partition([old],[left,right])
                        gate = Barrier(2)
                        pair = (left,right) if trial%2==0 else (right,left)

                        def compete_for_slot(index):
                            gate.wait(timeout=5)
                            if index and mode=='stop':
                                return c.ask(pair[index],'stop')
                            return c.ask(pair[index], **(B if index and mode=='budget' else {}))

                        a,b = pool.map(compete_for_slot,(0,1))
                        assert c.ask(old)==NO
                        # No release is permitted to outrun a durable majority.
                        # Acceptance may have occurred without a response.
                        assert a in (YES,NO)
                        if mode=='stop':
                            assert type(b) is bool and not (a==YES and b)
                        else:
                            assert b in (YES,NO) and not (a==YES and b==YES)
                        if a==NO and (b is False or b==NO):
                            no_confirmation += 1
                        chosen = [v['cmd'] for v in c.witnessed() if v['cmd']['op']!='barrier']
                        if a==YES or b==YES or b is True:
                            assert chosen, 'reply without a chosen command'
                            winner = chosen[0]
                            assert winner['op']==('stop' if b is True else 'use')
                            assert winner['grant']==('g4' if b==YES and mode=='budget' else 'g1')
                        state = c.convergence()
                        assert len(state['events'])==1, (mode,a,b,state)
                        _,effect,grant = state['events'][0]
                        assert grant in (('g1','g4') if mode=='budget' else ('g1',))
                        assert effect=='use' or (mode=='stop' and effect=='stop')
                        if a==YES:
                            assert (effect,grant)==('use','g1')
                        if b is True:
                            assert (effect,grant)==('stop','g1')
                        if b==YES:
                            assert (effect,grant)==('use','g4' if mode=='budget' else 'g1')
                        exactly(state,'used' if effect=='use' else 'stopped',grant)
                        assert c.ask(old)==NO and c.ask(pair[0],**C)==SOUTH
    if os.environ.get('LAB_COUNTS')=='1':
        print('OBSERVED trials with no positive reply:',no_confirmation,'of 36')
    print('PASS 36 competing takeover trials | same use, last shared unit, use against stop')


def suspended():
    for fault in ('hold_prepare','hold_reply'):
        with Cluster() as c, ThreadPoolExecutor(max_workers=1) as pool:
            running = pool.submit(c.ask,0,'use',fault=fault)
            end = time.monotonic()+4
            while not c.ask(0,'inspect')['held']:
                assert time.monotonic()<end
                time.sleep(.005)
            c.partition([0],[1,2])
            assert c.ask(1,'stop') is (fault=='hold_prepare')
            c.heal()
            assert c.ask(0,'resume')
            assert running.result()==(NO if fault=='hold_prepare' else YES)
            assert c.ask(2)==NO
            exactly(c.convergence(),'stopped' if fault=='hold_prepare' else 'used')
    print('PASS paused proposer before acceptance and after choice | stale votes refused, old reply may arrive')


def restrictions():
    for action in ('freeze','policy','owner','destination','revision'):
        with Cluster() as c:
            assert c.ask(0,'barrier')
            c.partition([0],[1,2])
            assert c.ask(1,action) is True
            assert c.ask(2)==NO and c.ask(0)==NO
            if action=='freeze':
                assert c.ask(2,'recover')
                assert not c.ask(1,'recover') and c.ask(1)==NO
            c.heal()
            assert c.ask(0)==NO
            assert c.ask(0,**C)==(NO if action=='policy' else SOUTH)
            s = c.convergence()
            assert s['budget']['p1']==1 and not any(e[2]=='g1' for e in s['events'])
    print('PASS freeze and generation change, policy, owner, channel and revision across partitions')
    for action in ('use','stop'):
        with Cluster() as c:
            assert c.ask(0,action,fault='lost_reply')==(NO if action=='use' else False)
            c.kill(0)
            assert c.ask(1)==NO
            c.start(0)
            exactly(c.convergence(),'used' if action=='use' else 'stopped')
    print('PASS 2 missing confirmations | no duplicate effect or automatic delivery')


def privacy():
    with Cluster() as c:
        for changes in [dict(channel='d4'),dict(binding='b3'),dict(frame='C-0001'),
                        dict(frame='CCS/0.1 CASE-STATUS/1 C-0002\n')]:
            assert c.ask(0,**changes)==NO
        assert all(not c.votes(i) for i in MEMBERS)
        assert c.ask(0)==YES and c.ask(2,**C)==SOUTH
        exactly(c.convergence(),'used')
        for i in MEMBERS:
            traffic = c.ask(i,'wire')
            assert traffic
            captures = [pack(traffic),c.disk(i).read_bytes()]
            for capture in captures:
                assert not any(marker in capture for marker in
                    [b'IN_REVIEW', b'RECEIVED', b'DECIDED', b'C-0001', b'CCS/0.1 ',
                     b'UNAVAILABLE', c.control.encode(), *(s.encode() for s in c.links[i].values())])
    print('PASS wrong bindings refused before voting | 3 stored files and decoded vote payloads scanned')


def voting_rules():
    # Test the acceptor alone against repeated and stale messages on a disposable disk.
    from voter import provision
    from pathlib import Path
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as d:
        path = Path(d)/'v.db'
        provision(path,'fixed',0)
        node = Replica(0,'fixed',path,[])
        def vote(n,phase,value=None):
            return node.vote(dict(cluster='fixed',slot=1,ballot=n,phase=phase,
                                  value=value, **{'from':n%3}))
        assert vote(4,'prepare')['ok'] and vote(4,'accept','A')['ok']
        assert vote(4,'accept','A')['ok'] and not vote(4,'accept','B')['ok']
        assert vote(6,'prepare')['value']=='A'
        assert not vote(4,'accept','A')['ok'] and not vote(5,'prepare')['ok']
        path.unlink()
        try:
            vote(9,'prepare')
        except sqlite3.OperationalError:
            assert not path.exists()
        else:
            raise AssertionError('empty voter returned')
    print('PASS durable promises, duplicate accepts, conflicting same ballot, stale messages, missing disk')


def quarantine():
    # Operational control for a KNOWN suspect voter. No claim of automatic detection.
    for lost in MEMBERS:
        a,b = [i for i in MEMBERS if i!=lost]
        with Cluster() as c:
            c.partition([a,lost],[b])
            assert c.ask(a,'stop')
            c.kill(lost)
            c.disk(lost).unlink()
            # Leave the suspect identity offline. Neither remaining voter can act alone.
            assert c.ask(b)==NO and c.ask(a,**C)==NO
            c.heal()
            assert c.ask(b)==NO and c.ask(b,**C)==SOUTH
            exactly(c.state(b),'stopped')
            assert not c.disk(lost).exists()
    print('PASS 3 known disk losses kept offline | remaining pair required for progress')


def limits():
    with Cluster() as c:
        c.partition([0],[1,2])
        assert c.ask(1,'stop')
        stale = c.state(0)
        # Negative control only. A local policy evaluation would still grant the read.
        assert apply(stale,command(dict(op='use')))
        assert c.ask(0)==NO
    print('CONTROL local-only decision would release after majority stop')
    for op in ('stop','use'):
        with Cluster() as c:
            c.partition([0,1],[2])
            old = c.disk(1).read_bytes()
            assert c.ask(0,op)==(True if op=='stop' else YES)
            # Deliberate violation: the one overlapping voter forgets a durable acceptance.
            c.kill(1)
            c.disk(1).write_bytes(old)
            c.start(1)
            c.partition([0],[1,2])
            assert c.ask(2)==YES
    print('LIMIT rollback of the overlapping voting disk can revive a stopped or already used grant')


if __name__=='__main__':
    if not __debug__ or os.name!='posix':
        raise SystemExit('Use POSIX with Python assertions enabled')
    voting_rules()
    isolate()
    outages()
    crashes()
    suspended()
    lost_accept()
    restrictions()
    privacy()
    compete()
    quarantine()
    limits()
    print('RESEARCH ONLY | bounded local schedules, no production approval')
