"""Phase 21. Only temporary, synthetic credentials and records."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from itertools import product
import os
from threading import Barrier
import time

from lab import Lab, ALL, reconstruct
from transition import KEEP, pack
from decisions import replay, UNAVAILABLE as NO

YES = 'STATUS IN_REVIEW\n'
SOUTH = 'STATUS RECEIVED\n'
FRESH = dict(binding='b3',channel='d3')


def check_effect(log,op):
    s = replay(log)
    assert s['grants']['g1']==('used' if op=='use' else 'stopped')
    assert s['budget']['p1']==int(op=='stop')
    assert [e[1:] for e in s['events'] if e[2]=='g1']==[[op,'g1']]


def healthy(l,op='stop',target='D'):
    group = KEEP+target
    assert l.act('C',**FRESH)==NO
    assert l.act('C',group=group,**FRESH)==NO
    assert l.act(target,group=group)==NO
    check_effect(l.ask(target,'inspect',group=group),op)
    assert l.act(target,group=group,**FRESH)==SOUTH
    assert l.act('A',group=group,**FRESH)==NO


def cases():
    for op,mode in product(('use','stop'),('missing','online','restored')):
        with Lab() as l:
            l.links('AC','B','DE')
            disk = l.root/'C'/'old'
            before = disk.read_bytes()
            assert l.act('C',op)==(YES if op=='use' else True)
            if mode!='online':
                l.kill('C')
            l.links(ALL)
            log = l.transfer()
            check_effect(log,op)
            if mode!='online':
                if mode=='restored':
                    disk.write_bytes(before)
                l.start('C')
            healthy(l,op)
            assert l.act('C','stop') is False
            assert l.act('C',group='ABD')==NO
    print('PASS 6 replacements | absent, online and stale return x used and stopped grants')


def partial():
    with Lab() as l:
        first = l.ask('A','seal')
        assert l.act('A')==NO and l.act('D',group='ABD')==NO
        # A alone cannot close ABC. B and C can still decide.
        assert l.act('C','stop') is True
        proof = l.ask('D','attest')
        assert l.ask('A','approve',proof=proof,reports={'A':first}) is None
        change = l.approve(dict(A=first,B=l.ask('B','seal')))
        check_effect(change['log'],'stop')
        assert l.act('C',**FRESH)==NO
        assert l.act('D',group='ABD',**FRESH)==NO
        stage = l.stage(change)
        assert l.act('D',group='ABD',**FRESH)==NO
        assert l.ask('D','activate',**stage)
        assert l.act('D',group='ABD',**FRESH)==NO
        l.activate(stage)
        healthy(l)
    print('PASS partial seal and activation | late old choice retained, learner and lone successor withheld')


def failures():
    # Drop the acknowledgement and restart its issuer at every persistence boundary.
    for cut in range(10):
        with Lab() as l:
            assert l.act('B','stop')
            steps = [0]

            def step(n,action,**args):
                result = l.ask(n,action,**args)
                assert result
                if steps[0]==cut:
                    l.restart(n)
                    if action in ('seal','approve'):
                        assert l.act(n,**FRESH)==NO
                    if action=='install':
                        assert l.act(n,group='ABD',**FRESH)==NO
                    assert l.ask(n,action,**args)==result
                steps[0]+=1
                return result
            reports = {n:step(n,'seal') for n in KEEP}
            proof = l.ask('D','attest')
            approvals = {n:step(n,'approve',reports=reports,proof=proof) for n in KEEP}
            change = dict(candidate='D',approvals=approvals,log=reconstruct(reports))
            ready = {n:step(n,'install',**change) for n in 'ABD'}
            for n in 'ABD':
                step(n,'activate',ready=ready,**change)
            assert steps[0]==10
            healthy(l)
            # Old transition receipts cannot overwrite later decisions.
            assert l.ask('D','install',**change)==ready['D']
            assert l.ask('D','activate',**change,ready=ready)
            assert l.act('D',group='ABD',**FRESH)==NO
    print('PASS 10 acknowledgement replays after process restart | seals, approvals, installs, activation')


def unlearned():
    for stage,origin in product(('one_vote','chosen'),('A','C')):
        with Lab() as l:
            l.links('AC','B','DE')
            try:
                l.act(origin,fault=stage)
            except ConnectionError:
                l.kill(origin,72 if stage=='one_vote' else 73)
            else:
                raise AssertionError('interruption missed')
            if origin=='A':
                l.start('A')
            l.links(ALL)
            log = l.transfer()
            if stage=='one_vote' and origin=='C':
                assert log==[] and l.act('D',group='ABD')==YES
            else:
                check_effect(log,'use')
                assert l.act('D',group='ABD')==NO
            if origin=='C':
                l.start('C')
            assert l.act('C',**FRESH)==NO
    print('PASS 4 hidden acceptance histories | chosen or surviving pending use retained, no replay reply')


def paused():
    for point in ('hold_prepare','hold_reply'):
        with Lab() as l, ThreadPoolExecutor(max_workers=1) as pool:
            result = pool.submit(l.act,'C',fault=point)
            end = time.monotonic()+4
            while not l.ask('C','held'):
                assert time.monotonic()<end
                time.sleep(.005)
            log = l.transfer()
            if point=='hold_prepare':
                assert not log and l.act('D','stop',group='ABD')
            else:
                check_effect(log,'use')
            assert l.ask('C','resume')
            assert result.result()==(NO if point=='hold_prepare' else YES)
            assert l.act('D',group='ABD')==NO
    print('PASS delayed old proposal and committed reply | only the earlier chosen reply may arrive')


def competing():
    with ThreadPoolExecutor(max_workers=4) as pool:
        for _ in range(6):
            with Lab() as l:
                assert l.act('A','stop')
                reports = l.seals()
                proofs = {n:l.ask(n,'attest') for n in 'DE'}
                barrier = Barrier(4)

                def cast(pair):
                    signer,target = pair
                    barrier.wait(timeout=4)
                    return l.ask(signer,'approve',reports=reports,proof=proofs[target])
                pairs = list(product('AB','DE'))
                votes = dict(zip(pairs,pool.map(cast,pairs)))
                assert all(sum(bool(votes[n,t]) for t in 'DE')==1 for n in 'AB')
                winners = [t for t in 'DE' if votes['A',t] and votes['B',t]]
                assert len(winners)<=1
                if winners:
                    t = winners[0]
                    l.activate(l.stage(l.approve(reports,t)))
                    healthy(l,target=t)
                else:
                    for t in 'DE':
                        assert l.act(t,group='AB'+t,**FRESH)==NO
    for left,right in product('DE',repeat=2):
        with Lab() as l:
            assert l.act('A','stop')
            reports = l.seals()
            for n,t in zip('AB',(left,right)):
                assert l.ask(n,'approve',reports=reports,proof=l.ask(t,'attest'))
                l.restart(n)
                other = 'D' if t=='E' else 'E'
                assert l.ask(n,'approve',reports=reports,proof=l.ask(other,'attest')) is None
            if left==right:
                l.activate(l.stage(l.approve(reports,left)))
                healthy(l,target=left)
            else:
                assert l.act('C',**FRESH)==NO
                for n in 'DE':
                    assert l.act(n,group='AB'+n,**FRESH)==NO
    print('PASS 6 concurrent races and all 4 approval patterns | one successor at most, split stays closed')


def evidence():
    with Lab() as l:
        assert l.act('C','stop')
        reports = l.seals()
        proof = l.ask('D','attest')
        assert l.ask('C','seal') is None
        assert l.ask('D','approve',reports=reports,proof=proof) is None
        assert l.ask('C','attest') is None
        altered = deepcopy(reports)
        altered['B']['body']['votes']=[]
        assert l.ask('A','approve',reports=altered,proof=proof) is None
        change = l.approve(reports)
        for defect in ('missing','repeated','modified','target','history','epoch'):
            bad = deepcopy(change)
            if defect=='missing':
                del bad['approvals']['B']
            if defect=='repeated':
                bad['approvals']['B']=bad['approvals']['A']
            if defect=='modified':
                bad['log'][0]['cmd']['op']='use'
            if defect=='target':
                bad['candidate']='E'
            if defect=='history':
                bad['log']=[]
            if defect=='epoch':
                bad['approvals']['B']['body']['epoch']=3
            assert l.ask(bad['candidate'],'install',**bad) is None
        assert l.ask('C','install',**change) is None
        packet = l.stage(change)
        for missing in 'ABD':
            bad = deepcopy(packet)
            del bad['ready'][missing]
            assert l.ask('D','activate',**bad) is None
        assert l.act('D',group='ABD',**FRESH)==NO
        l.activate(packet)
        # Neither a continuing voter plus retired C nor D plus C is a new quorum.
        for member in 'ABD':
            l.links(member+'C',''.join(n for n in ALL if n not in (member,'C')))
            assert l.act(member,group='ABD',**FRESH)==NO and l.act('C',**FRESH)==NO
        l.links(ALL)
        healthy(l)
        for value in (pack(packet), (l.root/'D'/'next').read_bytes()):
            markers = [b'IN_REVIEW',b'DECIDED',b'RECEIVED',b'C-0001',b'CCS/0.1 ']
            markers += [(l.root/n/'key').read_bytes() for n in ALL]
            assert not any(m in value for m in markers)
    with Lab() as other:
        assert other.ask('D','install',**change) is None
        assert other.ask('A','approve',reports=reports,proof=proof) is None
    print('PASS missing, duplicate, modified and foreign evidence refused | 3 mixed pairs | marker scan')


def continuity():
    with Lab() as l:
        assert l.act('A')==YES
        assert l.act('C','stop',binding='b4',channel='d4',grant='g4')
        assert l.act('B','freeze')
        assert l.act('C','recover')
        for op in ('owner','revision','destination','policy'):
            assert l.act('B',op)
        log = l.transfer()
        state = replay(log)
        check_effect(log,'use')
        assert state['generation']==5 and not state['frozen'] and state['policy']==8
        assert state['owner']=='p2' and state['revision']==6 and state['destination']=='d9'
        assert state['grants']['g4']=='stopped' and len(state['events'])==2
        for n in 'ABD':
            assert l.ask(n,'inspect',group='ABD')==log
            assert l.act(n,group='ABD',**FRESH)==NO
    for gone in 'ABD':
        with Lab() as l:
            assert l.act('C','stop')
            l.transfer()
            l.kill(gone)
            survivor = next(n for n in 'ABD' if n!=gone)
            assert l.act(survivor,group='ABD')==NO
            assert l.act(survivor,group='ABD',**FRESH)==SOUTH
            assert l.act('C',**FRESH)==NO
    print('PASS full 8-entry history | the surviving pair can proceed after any one new voter fails')


def disputed():
    for which in KEEP:
        with Lab() as l:
            reports = {n:l.ask(n,'seal',disputed=n==which) for n in KEEP}
            for n in KEEP:
                assert l.ask(n,'approve',proof=l.ask('D','attest'),reports=reports) is None
            l.restart(which)
            assert l.ask(which,'seal')['body']['blocked']==1
            assert l.act('C')==NO and l.act('D',group='ABD')==NO
    with Lab() as l:
        # Pre-existing contradictory decisions after C forgot its vote. Both A and B
        # learned a conflicting result. Replacement must not choose one as the truth.
        old = (l.root/'C'/'old').read_bytes()
        l.links('AC','B','DE')
        assert l.act('A','stop')
        l.kill('C')
        (l.root/'C'/'old').write_bytes(old)
        l.start('C')
        l.links('BC','A','DE')
        assert l.act('B')==YES
        reports = l.seals()
        for n in KEEP:
            assert l.ask(n,'approve',proof=l.ask('D','attest'),reports=reports) is None
        assert l.act('D',group='ABD')==NO
    print('PASS either survivor can flag a dispute | visible conflict suspends replacement')


def limit():
    # Neither survivor learned either old choice. Show why the highest ballot
    # alone can hide a stop, then require the strengthened check to refuse.
    with Lab() as l:
        original = (l.root/'C'/'old').read_bytes()
        l.links('AC','B','DE')
        assert l.act('C','stop')
        l.kill('C')
        (l.root/'C'/'old').write_bytes(original)
        l.start('C')
        l.links('C','AB','DE')
        assert l.act('C')==NO  # a prepare, no majority
        l.links('BC','A','DE')
        assert l.act('C')==YES
        assert not l.ask('A','inspect',group='ABC') and not l.ask('B','inspect',group='ABC')
        reports = l.seals()
        recovered = replay(reconstruct(reports))
        assert recovered['grants']['g1']=='used'
        assert all(event[1]!='stop' for event in recovered['events'])
        for n in KEEP:
            assert l.ask(n,'approve',proof=l.ask('D','attest'),reports=reports) is None
        assert l.act('D',group='ABD',**FRESH)==NO
    print('CONTROL highest ballot alone lost a stop | conflicting acceptance histories now block cutover')
    for restore in (('old',),('next',),('old','next')):
        with Lab() as l:
            previous = {db:(l.root/'A'/db).read_bytes() for db in restore}
            l.transfer()
            l.kill('A')
            for db in restore:
                (l.root/'A'/db).write_bytes(previous[db])
            l.start('A')
            l.links('AC','BD','E')
            assert l.act('D',group='ABD')==YES
            assert l.act('C')==(YES if len(restore)==2 else NO)
    print('PASS rollback of either journal alone | second retirement record blocked old majority')
    print('LIMIT rollback of both journals on one continuing voter | both groups can release')


if __name__=='__main__':
    if not __debug__ or os.name!='posix':
        raise SystemExit('Run on POSIX with assertions enabled')
    cases()
    partial()
    failures()
    unlearned()
    paused()
    competing()
    evidence()
    continuity()
    disputed()
    limit()
    print('RESEARCH ONLY | fixed incumbent pair, no production or arbitrary-compromise assurance')
