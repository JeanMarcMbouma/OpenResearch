"""Synthetic single-writer continuity model. No network, real records or issuance."""
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
import hmac
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
P18 = HERE.parents[1] / 'enforcement-portability' / 'experiment'
sys.path.insert(0, str(HERE.parents[2] / 'specification' / 'lab'))
import authority

SEED = (P18 / 'store.sql').read_text()
DDL = SEED.split('INSERT INTO policy', 1)[0]
TABLES = ('policy', 'principals', 'sessions', 'grants', 'audit')
NO = b'UNAVAILABLE\n'
FRAME = b'CCS/0.1 CASE-STATUS/1 C-0001\n'
MATCH = re.compile(rb'CCS/0\.1 CASE-STATUS/1 (C-[0-9]{4})\n')


def encode(data):
    return json.dumps(data, separators=(',', ':'), sort_keys=True, allow_nan=False).encode()


def tag(secret, record):
    # Bind the exact synthetic projection, including agency, owner and revision.
    return hmac.digest(secret, encode(record), 'sha256').hex()


def install(path, data):
    # Single-host POSIX model. Interrupted writes must not replace an intact copy.
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def read_db(path, mode='ro'):
    return sqlite3.connect(path.resolve().as_uri() + '?mode=' + mode,
                           uri=True, timeout=3, isolation_level=None)


def snapshot(db):
    return {table: [list(r) for r in db.execute(f'SELECT * FROM {table} ORDER BY rowid')]
            for table in TABLES}


def provision(root):
    """One-time test provisioning only. Never called during startup or recovery."""
    for name in ('site', 'archive', 'control'):
        (root / name).mkdir(mode=0o700)
    key = os.urandom(32)
    install(root / 'control/key', key)
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript(SEED)
        data = snapshot(db)
        records = db.execute('SELECT agency,ref,resident,revision,status FROM cases').fetchall()
    data['catalog'] = [[*r[:2], tag(key, r)] for r in records]
    with closing(sqlite3.connect(root / 'site/cases.db')) as db:
        db.execute('CREATE TABLE cases(agency,ref,resident,revision,status,private_note,'
                   'PRIMARY KEY(agency,ref))')
        db.executemany("INSERT INTO cases VALUES(?,?,?,?,?,'NOTE-CANARY-19')", records)
        db.commit()
    data['sequence'] = 0
    body = encode(data)
    digest = sha256(body).hexdigest()
    install(root / 'site/state', body)
    install(root / 'archive' / digest, body)
    with closing(sqlite3.connect(root / 'control/head.db')) as db:
        db.execute('CREATE TABLE head(id INTEGER PRIMARY KEY CHECK(id=1),'
                   'epoch INTEGER, paused INTEGER, seq INTEGER, digest TEXT, floor INTEGER)')
        db.execute('INSERT INTO head VALUES (1,1,0,0,?,100)', (digest,))
        db.commit()


def checked(path, digest, seq):
    body = path.read_bytes()
    if sha256(body).hexdigest() != digest:
        raise ValueError('wrong generation')
    state = json.loads(body)
    if state['sequence'] != seq:
        raise ValueError('sequence mismatch')
    return state


def projection(root, data, binding, match):
    sessions = [s for s in data['sessions'] if (s[0], s[4]) == binding]
    if len(sessions) != 1:
        return None
    agency, resident = sessions[0][1:3]
    ref = match[1].decode('ascii')
    seals = [v for a, r, v in data['catalog'] if (a, r) == (agency, ref)]
    if len(seals) != 1:
        return None
    with closing(read_db(root / 'site/cases.db')) as db:
        rows = db.execute('SELECT agency,ref,resident,revision,status FROM cases '
                          'WHERE agency=? AND ref=? LIMIT 2', (agency, ref)).fetchall()
    if len(rows) != 1 or rows[0][2] != resident:
        return None
    key = (root / 'control/key').read_bytes()
    if len(key) != 32 or not hmac.compare_digest(seals[0], tag(key, rows[0])):
        return None
    return rows[0]


def propose(engine, data, record, binding, frame, grant, tick):
    """Phase 18 runs privately on a disposable candidate. No output to a resident here."""
    with TemporaryDirectory(dir='/dev/shm') as folder:
        dbfile = Path(folder) / 'candidate.db'
        with closing(sqlite3.connect(dbfile)) as db:
            db.executescript(DDL)
            for table in TABLES:
                rows = data[table]
                if rows:
                    marks = ','.join('?' for _ in rows[0])
                    db.executemany(f'INSERT INTO {table} VALUES({marks})', rows)
            if record is not None:
                db.execute('INSERT INTO cases VALUES(?,?,?,?,?,NULL)', record)
            db.commit()
        if engine == 'python':
            context = authority.Binding(*binding)
            if grant is None:
                answer = authority.release(dbfile, context, frame, lambda: tick)
            else:
                answer = authority.stop(dbfile, context, grant, lambda: tick)
        elif engine == 'node':
            args = dict(path=str(dbfile), binding=dict(session=binding[0], channel=binding[1]),
                        tick=tick, hex=frame.hex())
            if grant is not None:
                args['grant'] = grant
            proc = subprocess.run(['node', str(P18 / 'bridge.mjs')], input=encode(args)+b'\n',
                                  capture_output=True, timeout=3, check=True)
            if proc.stderr:
                raise ValueError('unexpected diagnostic')
            reply = json.loads(proc.stdout)
            answer = bytes.fromhex(reply) if grant is None else reply
        else:
            raise ValueError('unrecognised engine')
        if grant is None and answer not in [b'STATUS '+s.encode()+b'\n' for s in authority.STATUSES]:
            return NO
        if grant is not None and answer is not True:
            return False
        with closing(read_db(dbfile)) as db:
            data.update(snapshot(db))
        return answer


@dataclass(frozen=True)
class Worker:
    # Only frame is untrusted request input. Everything else is private test plumbing.
    root: Path
    epoch: int
    engine: str = 'python'

    def use(self, frame=FRAME, binding=('s1','d1'), *, tick=120, checkpoint=lambda stage: None):
        if type(frame) is not bytes or len(frame) != 29 or not MATCH.fullmatch(frame):
            return NO
        return self._order('use', binding=binding, frame=frame, tick=tick, checkpoint=checkpoint)

    def stop(self, grant='g1', binding=('s1','d1'), *, tick=120, checkpoint=lambda stage: None):
        if type(grant) is not str or not grant:
            return False
        return self._order('stop', binding=binding, grant=grant, tick=tick, checkpoint=checkpoint)

    def pause(self, **test):
        return self._order('pause', **test)

    def recover(self, **test):
        return self._order('recover', **test)

    def _order(self, action, *, binding=None, frame=FRAME, grant=None, tick=120,
               checkpoint=lambda stage: None, change=None):
        # In this experiment a single independent SQLite writer orders every effect.
        # No access to a local candidate or test control may be offered to callers.
        denied = NO if action == 'use' else False
        root = self.root
        if type(self.epoch) is not int:
            return denied
        try:
            with closing(read_db(root / 'control/head.db', 'rw')) as db:
                db.execute('PRAGMA synchronous=FULL')
                db.execute('BEGIN IMMEDIATE')
                deadline = time.monotonic() + 1
                tick = tick() if callable(tick) else tick
                if type(tick) is not int or not 0 <= tick < 2**53:
                    return denied
                epoch, paused, seq, digest, floor = db.execute(
                    'SELECT epoch,paused,seq,digest,floor FROM head WHERE id=1').fetchone()
                if (not all(type(n) is int and n >= 0 for n in (epoch,paused,seq,floor))
                        or epoch != self.epoch or paused != int(action == 'recover') or tick < floor
                        or not re.fullmatch('[0-9a-f]{64}', digest)):
                    return denied
                checkpoint('locked')
                local = root / 'site/state'
                if action == 'pause':
                    # Persist the fence even when the old site's files are missing.
                    epoch, paused, result = epoch+1, 1, True
                elif action == 'recover':
                    # Only the exact committed recovery copy qualifies. Never pick the largest file.
                    data = checked(root / 'archive' / digest, digest, seq)
                    install(local, encode(data))
                    checked(local, digest, seq)
                    epoch, paused, result = epoch+1, 0, True
                else:
                    data = checked(local, digest, seq)
                    checked(root / 'archive' / digest, digest, seq)
                    if action == 'admin' and change is not None:
                        result = change(data)  # Trusted fixture-only state transition.
                    elif action in ('use','stop') and type(binding) is tuple and len(binding)==2:
                        record = None
                        if action == 'use':
                            record = projection(root, data, binding, MATCH.fullmatch(frame))
                        if record is None and action == 'use':
                            result = denied
                        else:
                            result = propose(self.engine, data, record, binding, frame, grant, tick)
                    else:
                        return denied
                    if result != denied:
                        seq += 1
                        data['sequence'] = seq
                        body = encode(data)
                        digest = sha256(body).hexdigest()
                        install(root / 'archive' / digest, body)
                        checkpoint('archived')
                        install(local, body)
                        checkpoint('staged')
                if db.execute('UPDATE head SET epoch=?,paused=?,seq=?,digest=?,floor=? '
                              'WHERE id=1 AND epoch=?',
                              (epoch,paused,seq,digest,tick,self.epoch)).rowcount != 1:
                    return denied
                checkpoint('before commit')
                if time.monotonic() >= deadline:
                    return denied
                db.commit()  # The sole authoritative decision point.
                checkpoint('after commit')
                return result if time.monotonic() < deadline else denied
        except (sqlite3.Error, OSError, TypeError, ValueError, LookupError, OverflowError,
                subprocess.SubprocessError):
            return denied
