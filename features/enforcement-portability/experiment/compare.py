"""Phase 18. Local synthetic traces. Neither implementation supplies expected values."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import json
import select
import sqlite3
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2] / 'specification' / 'lab'
SQL = (HERE / 'store.sql').read_text()
V = json.loads((LAB / 'vectors.json').read_text())
FRAME = b'CCS/0.1 CASE-STATUS/1 C-0001\n'
NO = b'UNAVAILABLE\n'
YES = b'STATUS IN_REVIEW\n'
ONE, FOUR = ('s1', 'd1'), ('s4', 'd4')
assert V['exampleRequest'].encode() == FRAME and V['unavailable'].encode() == NO
assert [len(V[k]) for k in ('positive','negative','badRequests')] == [4,6,20]


def python(path, binding=ONE, frame=FRAME, tick=120, grant=None, fault=None):
    import authority as ref
    context = None if binding is None else ref.Binding(*binding)
    if grant is not None:
        return ref.stop(path, context, grant, lambda: tick)
    injected = False

    def checkpoint(stage):
        nonlocal injected
        if stage == fault:
            injected = True
            raise OSError('simulated interruption')
        if fault == 'stall' and stage == 'before commit':
            injected = True
            time.sleep(1.1)

    result = ref.release(path, context, frame, lambda: tick, checkpoint)
    assert injected == bool(fault)
    return result


@contextmanager
def node():
    # Each worker is a separate long-running Node process. No policy in this bridge.
    proc = subprocess.Popen(['node', str(HERE / 'bridge.mjs')], text=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def call(path, binding=ONE, frame=FRAME, tick=120, grant=None, fault=None):
        context = None if binding is None else dict(zip(('session','channel'), binding))
        # The harness supplies integer ticks. Fractional tick inputs remain fractional.
        assert type(tick) is not float or not tick.is_integer()
        payload = dict(path=str(path), binding=context, tick=tick, fault=fault)
        if grant is not None:
            payload['grant'] = grant
        elif type(frame) is bytes:
            payload['hex'] = frame.hex()
        else:
            payload['frame'] = frame
        proc.stdin.write(json.dumps(payload) + '\n')
        proc.stdin.flush()
        if not select.select([proc.stdout], [], [], 12)[0]:
            raise TimeoutError('Node bridge')
        result = json.loads(proc.stdout.readline())
        return result if grant is not None else bytes.fromhex(result)

    try:
        yield call
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            raise
        errors = proc.stderr.read()
        assert proc.returncode == 0 and not errors and not proc.stdout.read(), errors


@contextmanager
def store(edit='', schema=SQL):
    with TemporaryDirectory() as folder:
        path = Path(folder) / 'test.db'
        with closing(sqlite3.connect(path)) as db:
            db.executescript(schema + '\n' + edit)
        yield path


def state(path):
    # Observe all logical rows in this synthetic fixture, including unrelated subjects.
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)) as db:
        tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        return {t: [list(row) for row in db.execute(f'SELECT * FROM "{t}" ORDER BY rowid')]
                for t, in tables}


def effect(before, key=None, stopped=False):
    if key is None:
        return before
    row, account = {'g1':(0,0), 'g2':(1,2), 'g3':(2,1), 'g4':(3,0)}[key]
    assert before['grants'][row][0] == key and before['grants'][row][-1] == 'active'
    before['grants'][row][-1] = 'stopped' if stopped else 'used'
    if not stopped:
        before['principals'][account][-1] -= 1
        audit = before['audit']
        audit.append([len(audit)+1, 'CASE-STATUS/1', 7, 'used'])
    return before


def expect(run, path, reply=NO, key=None, **args):
    expected = effect(state(path), key, reply is True)
    got = run(path, **args)
    assert type(got) is type(reply) and got == reply, (args, got, reply)
    assert state(path) == expected, ('unexpected state change', args)


def frames(run):
    for _, session, dest, ref, status in V['positive']:
        with store() as path:
            args = dict(binding=(session,dest), frame=FRAME.replace(b'C-0001',ref.encode()))
            expect(run, path, b'STATUS '+status.encode()+b'\n', 'g'+session[1:], **args)
            expect(run, path, **args)
    with store() as path:
        for _, session, dest, ref in V['negative']:
            expect(run, path, binding=(session,dest), frame=FRAME.replace(b'C-0001',ref.encode()))
        for b in (None, ('s4','d1'), ('s1',None), (7,'d1'), ('s1','d1\0extra')):
            expect(run, path, binding=b)
        invalid = [s.encode() for s in V['badRequests']] + [None, FRAME.decode(), b'\xff', b'x'*65, b'x'*64]
        for msg in invalid:
            expect(run, path, frame=msg)
        for i, byte in enumerate(FRAME):
            for bit in range(8):
                msg = FRAME[:i] + bytes([byte ^ (1 << bit)]) + FRAME[i+1:]
                expect(run, path, frame=msg)
        expect(run, path, YES, 'g1')
        expect(run, path, b'STATUS RECEIVED\n', 'g3', binding=('s3','d3'))
    print('  PASS 4 grants + replay | 6 refusals | 5 bindings | 25 invalid inputs | 232 one-bit changes | agency isolation')


def policy(run):
    edits = {
        'policy': ['revision=8','enabled=0',"profile='CASE-STATUS/2'"],
        'sessions': ['active=0','epoch=2','until=120',"channel='d9'","resident='R2'","agency='S'"],
        'principals': ['frozen=1','epoch=4','remaining=0','remaining=NULL','remaining=1.5'],
        'grants': ['epoch=4',"purpose='report'","projection='all'","operation='EXPORT'",
                   'policy_rev=6','revision=4',"state='stopped'","state='used'",'state=NULL',
                   'starts=121','until=120',"channel='d2'","agency='S'","resident='R2'"],
        'cases': ['revision=6',"status='PRIVATE-N1'",'status=NULL',"resident='R2'",
                  "status='DECIDED'||char(0)||'PRIVATE'", "status='RECEIVED'||char(10)",
                  "status=CAST('DECIDED' AS BLOB)"]
    }
    failures = [f'UPDATE {table} SET {clause} WHERE rowid=1;'
                for table, mutations in edits.items() for clause in mutations]
    failures += ['DROP TABLE '+table+';' for table in [*edits, 'audit']]
    failures += ["CREATE TRIGGER audit_off BEFORE INSERT ON audit BEGIN SELECT RAISE(ABORT,'offline'); END;"]
    for sql in failures:
        with store(sql) as path:
            try:
                expect(run, path)
            except AssertionError as err:
                raise AssertionError(sql) from err
    with store("UPDATE cases SET private_note='CANARY-18';") as path:
        for t in (99,150,151,None,True,'120',120.5):
            expect(run, path, tick=t)
        expect(run, path, YES, 'g1', tick=100)
        path.unlink()
        assert run(path) == NO and run(path, grant='g1') is False and not path.exists()
    with store() as path:
        expect(run, path, YES, 'g1', tick=149)
    print(f'  PASS {len(failures)} state/storage refusals | time boundaries | private note variation | missing store')


def lifecycle(run):
    with store() as path:
        for args in [dict(tick=150),dict(binding=FOUR),dict(binding=None),dict(binding=('s1','d4'))]:
            expect(run, path, False, grant='g1', **args)
        expect(run, path, True, 'g1', grant='g1')
        expect(run, path, False, grant='g1')
        expect(run, path)
        expect(run, path, YES, 'g4', binding=FOUR)
        expect(run, path, False, grant='g4', binding=FOUR)
    for edit in ['sessions SET until=120','sessions SET active=0','principals SET epoch=4',
                 'principals SET frozen=1', 'grants SET epoch=2']:
        with store('UPDATE '+edit+' WHERE rowid=1') as path:
            expect(run, path, False, grant='g1')
    with store() as path:
        expect(run, path, fault='before commit')
        expect(run, path, NO, 'g1', fault='after commit')
        expect(run, path)
        expect(run, path, False, grant='g1')
    print('  PASS stop scope, expiry, replay and prior use | identical unavailable replies across commit boundary')


def races(left, right, label):
    with ThreadPoolExecutor(max_workers=2) as pool:
        for mode in ('repeat', 'budget', 'stop'):
            edit = 'UPDATE principals SET remaining=1 WHERE rowid=1;' if mode=='budget' else ''
            for trial in range(10):
                with store(edit) as path:
                    before = state(path)
                    gate = Barrier(2)
                    workers = (left,right) if trial%2 == 0 else (right,left)

                    def compete(i):
                        gate.wait(timeout=5)
                        if i and mode == 'stop':
                            return workers[i](path, grant='g1')
                        return workers[i](path, binding=FOUR if i and mode=='budget' else ONE)

                    a,b = pool.map(compete, (0,1))
                    if mode == 'stop':
                        assert type(b) is bool and (a,b) in ((NO,True),(YES,False))
                        expected = effect(before,'g1',b)
                    else:
                        assert (a,b) in ((YES,NO),(NO,YES))
                        expected = effect(before,'g4' if mode=='budget' and b==YES else 'g1')
                    assert state(path) == expected, (mode,trial)
                    expect(left, path)
                    expect(right, path)
    print('PASS',label,'| 30 paired starts, both role orders | repeat, final unit, stop')


def boundaries(run, is_node):
    # These expectations reproduce LIMITS of the frozen builds, not approval criteria.
    # The desired result in every probe is refusal with unchanged state.
    probes = [
        ('above fixture allowance', 'UPDATE principals SET remaining=3 WHERE rowid=1;'),
        ('empty grant identifier', "UPDATE grants SET id='' WHERE rowid=1;"),
        ('ambiguous matching grants', """INSERT INTO grants
         SELECT 'g5',session,agency,resident,epoch,channel,ref,revision,policy_rev,
                purpose,operation,projection,starts,until,state FROM grants WHERE id='g1';"""),
        ('delayed decision', '')
    ]
    for name, sql in probes:
        schema = SQL.replace(', UNIQUE(session,ref)', '') if name.startswith('ambiguous') else SQL
        with store(sql, schema) as path:
            args = {'fault':'stall'} if name == 'delayed decision' else {}
            before = state(path)
            got = run(path, **args)
            if is_node:
                assert got == NO and state(path) == before, name
            else:
                assert got == YES, name
                after = state(path)
                # An ambiguous schema has no guaranteed choice of grant.
                chosen = [r for r in after['grants'] if r[-1] == 'used']
                assert len(chosen)==1
                changed = next(i for i,r in enumerate(after['grants']) if r[-1]=='used')
                assert changed == 0 or (changed == 4 and name.startswith('ambiguous'))
                before['grants'][changed][-1] = 'used'
                before['principals'][0][-1] -= 1
                before['audit'].append([1,'CASE-STATUS/1',7,'used'])
                assert before == after
            print('  OBSERVE',name,'|',got.decode().strip())
    with store() as path:
        snapshot = path.read_bytes()
        expect(run, path, YES, 'g1')
        expect(run, path)
        path.write_bytes(snapshot)
        expect(run, path, YES, 'g1')
    print('  LIMIT restored snapshot permits repeat use')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    if sys.argv[1:] not in ([], ['--node-only']):
        raise SystemExit('Usage: compare.py [--node-only]')
    with node() as first, node() as second:
        print('Node service')
        frames(first)
        policy(first)
        lifecycle(first)
        races(first, second, 'Node / Node')
        boundaries(first, True)
        if not sys.argv[1:]:
            sys.path.insert(0, str(LAB))
            print('Frozen Python service')
            frames(python)
            policy(python)
            lifecycle(python)
            races(python, python, 'Python / Python')
            races(first, python, 'Node / Python')
            boundaries(python, False)
    print('RESEARCH ONLY | unresolved limits block equivalence and deployment')
