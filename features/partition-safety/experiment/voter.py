"""A small, fixed-membership Paxos laboratory. Local synthetic experiments only."""
from contextlib import closing, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import socketserver
import sqlite3
import sys
from threading import Lock
import time

from decisions import UNAVAILABLE, PRIVATE, apply, command, replay

MEMBERS = (0,1,2)
LIMIT = 1 << 20


def pack(x):
    return json.dumps(x,sort_keys=True,separators=(',',':')).encode('ascii')


def exchange(port, request, timeout=2):
    with socket.create_connection(('127.0.0.1',port),timeout) as sock:
        sock.sendall(pack(request)+b'\n')
        with sock.makefile('rb') as stream:
            wire = stream.readline(LIMIT)
            if not wire.endswith(b'\n'):
                raise ConnectionError('link unavailable')
            return json.loads(wire)


def provision(path, cluster, member):
    # Only the harness can initialise a brand new membership.
    path.touch(mode=0o600, exist_ok=False)
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
          CREATE TABLE identity(cluster TEXT, member INTEGER, round INTEGER);
          CREATE TABLE votes(slot INTEGER PRIMARY KEY, promise INTEGER, accepted INTEGER, value TEXT);
          CREATE TABLE learned(slot INTEGER PRIMARY KEY, value TEXT);
          CREATE TABLE evidence(slot INTEGER, ballot INTEGER, value TEXT, PRIMARY KEY(slot,ballot));
        """)
        db.execute('INSERT INTO identity VALUES (?,?,0)',(cluster,member))
        db.commit()


class Replica:
    def __init__(self, member, cluster, path, ports):
        self.me, self.cluster, self.path, self.ports = member, cluster, path, ports
        self.links = set(MEMBERS)
        self.silent_accept = set()
        self.proposer = Lock()   # Only proposals on this process share a lock.
        self.wire = []           # Synthetic vote payloads only, inspected by privacy tests.

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.path.as_uri()+'?mode=rw', uri=True,
                                     timeout=2, isolation_level=None)) as db:
            db.execute('PRAGMA synchronous=FULL')
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT cluster,member FROM identity').fetchall()!=[(self.cluster,self.me)]:
                raise ValueError('ineligible voter')
            yield db
            db.commit()

    def ballot(self, observed):
        # Increasing round plus fixed proposer index, durable across restarts.
        with self.transaction() as db:
            highest = db.execute('SELECT COALESCE(MAX(promise),0) FROM votes').fetchone()[0]
            prior = db.execute('SELECT round FROM identity').fetchone()[0]
            number = max(prior,max(observed,highest)//3)+1
            db.execute('UPDATE identity SET round=?',(number,))
            return 3*number + self.me

    def vote(self, msg):
        # Non-Byzantine peers only. The service must never accept public vote calls.
        phase, n, slot = msg['phase'], msg['ballot'], msg['slot']
        source = msg['from']
        if (source not in MEMBERS or msg['cluster']!=self.cluster or n%3!=source or
                slot<1 or phase not in ('prepare','accept')):
            raise ValueError('out of scope')
        with self.transaction() as db:
            row = db.execute('SELECT promise,accepted,value FROM votes WHERE slot=?',
                             (slot,)).fetchone()
            promise, accepted, raw = row or (0,0,None)
            ok = n>=promise
            if ok and phase=='accept':
                proposed = pack(msg['value']).decode()
                if n==accepted and raw!=proposed:
                    ok = False
                else:
                    accepted,raw = n,proposed
                    # Test-only record. No proposer or acceptor consults this table.
                    db.execute('INSERT OR IGNORE INTO evidence VALUES(?,?,?)',(slot,n,proposed))
            if ok:
                promise = n
                db.execute('INSERT OR REPLACE INTO votes VALUES(?,?,?,?)',
                           (slot,promise,accepted,raw))
        # A vote is acknowledged only after the local transaction is durable.
        return dict(cluster=self.cluster, member=self.me, ballot=n, phase=phase,
                    slot=slot, ok=ok, promise=promise, accepted=accepted,
                    value=None if raw is None else json.loads(raw))

    def collect(self, phase, n, slot, value=None, local_only=False):
        results = {}
        highest = n
        msg = dict(phase=phase, ballot=n, slot=slot, value=value,
                   cluster=self.cluster, **{'from':self.me})
        for target in (self.me, *(m for m in MEMBERS if m!=self.me)):
            if target!=self.me and (local_only or target not in self.links):
                continue
            try:
                if target==self.me:
                    r = self.vote(msg)
                else:
                    r = exchange(self.ports[target], {'vote':msg, 'peer':self.keys[str(target)]})
                    self.wire.append([msg,r])
            except (OSError,sqlite3.Error,ValueError):
                continue
            if (r['member'],r['cluster'],r['slot'],r['ballot'],r['phase'])!=(
                    target,self.cluster,slot,n,phase):
                continue
            highest = max(highest,r['promise'])
            if r['ok'] and (phase=='prepare' or (r['accepted']==n and r['value']==value)):
                results[target] = r
        return list(results.values()), highest

    def prefix(self):
        with self.transaction() as db:
            rows = db.execute('SELECT slot,value FROM learned ORDER BY slot').fetchall()
        values = []
        for i,(slot,raw) in enumerate(rows,1):
            v = json.loads(raw)
            if slot!=i or v['previous']!=sha256(pack(values)).hexdigest():
                raise ValueError('non-contiguous history')
            values.append(v)
        return values

    def hold(self):
        self.held = True
        until = time.monotonic()+6
        while self.held and time.monotonic()<until:
            time.sleep(0.005)
        return not self.held

    def propose(self, req):
        own = command(req)
        deny = UNAVAILABLE if req['op']=='use' else False
        if own is None:
            return deny
        with self.proposer:
            values = self.prefix()
            high = 0
            # Bound catch-up and contention in the small lab. No second submission
            # of this command after an uncertain accept round.
            for _ in range(64):
                slot = len(values)+1
                previous = sha256(pack(values)).hexdigest()
                n = self.ballot(high)
                promises,high = self.collect('prepare',n,slot)
                if len(promises)<2:
                    if high>n:
                        continue  # Only a prepare was sent.
                    return deny
                prior = max(promises,key=lambda r:r['accepted'])
                value = prior['value'] if prior['accepted'] else dict(previous=previous,cmd=own)
                if value['previous']!=previous:
                    return deny
                mine = value['cmd']['attempt']==own['attempt']
                fault = req.get('fault') if mine else None
                if fault=='hold_prepare' and not self.hold():
                    return deny
                if fault=='after_prepare':
                    os._exit(71)
                accepted,_ = self.collect('accept',n,slot,value,local_only=fault=='one_vote')
                if fault=='one_vote':
                    os._exit(72)
                if len(accepted)<2:
                    return deny
                if fault=='chosen':
                    os._exit(73)
                with self.transaction() as db:
                    db.execute('INSERT INTO learned VALUES(?,?)',(slot,pack(value).decode()))
                if fault=='learned':
                    os._exit(74)
                values.append(value)
                if not mine:
                    continue  # Recover prior work silently, never replay its reply.
                ok = apply(replay(values[:-1]),own)
                if not ok or fault=='lost_reply':
                    return deny
                if fault=='hold_reply' and not self.hold():
                    return deny
                return 'STATUS '+PRIVATE[own['grant']]+'\n' if req['op']=='use' else True
            return deny


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(8)
        try:
            line = self.rfile.readline(LIMIT)
            if not line.endswith(b'\n'):
                return
            m = json.loads(line)
            if 'vote' in m:
                msg = m['vote']
                if msg['from'] not in node.links or m.get('peer')!=node.keys.get(str(msg['from'])) or not m.get('peer'):
                    return
                result = node.vote(msg)
                node.wire.append([msg,result])
                if msg['phase']=='accept' and msg['from'] in node.silent_accept:
                    return  # One-way fault. Durable accept, lost acknowledgement.
            else:
                if m.get('test')!=os.environ['LAB_CONTROL']:
                    return
                op = m['op']
                if op=='silent_accept':
                    node.silent_accept=set(m['peers'])
                    result=True
                elif op=='links':
                    node.links=set(m['peers'])
                    result=True
                elif op=='inspect':
                    values=node.prefix()
                    result=dict(values=values,state=replay(values),held=getattr(node,'held',False))
                elif op=='wire':
                    result=node.wire
                elif op=='resume':
                    node.held=False
                    result=True
                elif op=='ping':
                    result=True
                else:
                    result=node.propose(m)
            self.wfile.write(pack(result)+b'\n')
        except (OSError,sqlite3.Error,ValueError,KeyError,TypeError):
            return


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True
    daemon_threads=True


if __name__=='__main__':
    member,cluster,dbpath,ports = sys.argv[1:]
    node = Replica(int(member),cluster,Path(dbpath).resolve(),json.loads(ports))
    node.keys = json.loads(os.environ['PEER_LINKS'])
    # Inherit only our own pre-bound loopback listener. No router in the harness.
    with Server(('127.0.0.1',0),Handler,bind_and_activate=False) as server:
        server.socket.close()
        server.socket = socket.socket(fileno=int(os.environ['LISTENER']))
        server.server_activate()
        server.serve_forever(poll_interval=0.05)
