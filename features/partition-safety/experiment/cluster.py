"""Local fixture controller. No votes, ballot assignment, relay or shared decision store."""
from contextlib import closing
import json
from hashlib import sha256
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from voter import MEMBERS, exchange, pack, provision

HERE = Path(__file__).resolve().parent


def listener(port=0):
    sock = socket.socket()
    sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    sock.bind(('127.0.0.1',port))
    sock.listen()
    return sock


class Cluster:
    def __init__(self):
        self.folder = TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.cluster = secrets.token_hex(12)
        self.control = secrets.token_hex(24)
        self.links = [{} for _ in MEMBERS]
        for a,b in ((0,1),(1,2),(0,2)):
            self.links[a][str(b)] = self.links[b][str(a)] = secrets.token_hex(24)
        self.workers = {}

    def __enter__(self):
        sockets = [listener() for _ in MEMBERS]
        self.ports = [s.getsockname()[1] for s in sockets]
        try:
            for i in MEMBERS:
                self.disk(i).parent.mkdir()
                provision(self.disk(i),self.cluster,i)
                self.start(i,sockets[i])
        except BaseException:
            self.__exit__()
            raise
        finally:
            for s in sockets:
                s.close()
        return self

    def disk(self,i):
        return self.root / str(i) / 'state.sqlite'

    def start(self,i,sock=None):
        with sock or listener(self.ports[i]) as fd:
            env = dict(os.environ,LAB_CONTROL=self.control,LISTENER=str(fd.fileno()),
                       PEER_LINKS=json.dumps(self.links[i]))
            self.workers[i] = subprocess.Popen(
                [sys.executable,'-B',str(HERE/'voter.py'),str(i),self.cluster,
                 str(self.disk(i)),json.dumps(self.ports)],pass_fds=(fd.fileno(),),
                cwd=self.disk(i).parent,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            assert self.ask(i,'ping') is True

    def kill(self,i,code=None):
        proc = self.workers.pop(i)
        if code is None and proc.poll() is None:
            proc.kill()
        out,err = proc.communicate(timeout=5)
        if code is not None:
            assert proc.returncode==code,(proc.returncode,code)
        assert not out and not err, (out,err)

    def __exit__(self,*_):
        try:
            for i in list(self.workers):
                self.kill(i)
        finally:
            self.folder.cleanup()

    def ask(self,i,op='use',**args):
        return exchange(self.ports[i],dict(test=self.control,op=op,**args),timeout=12)

    def partition(self,*groups):
        assert sorted(i for group in groups for i in group)==list(MEMBERS)
        for group in groups:
            for i in group:
                if i in self.workers:
                    assert self.ask(i,'links',peers=[x for x in group if x!=i])

    def heal(self):
        self.partition(MEMBERS)

    def crash(self,i,point,op='use'):
        try:
            self.ask(i,op,fault=point)
        except ConnectionError:
            self.kill(i,dict(after_prepare=71,one_vote=72,chosen=73,learned=74)[point])
        else:
            raise AssertionError('worker survived requested exit')

    def state(self,i):
        return self.ask(i,'inspect')['state']

    def witnessed(self):
        """External read-only check of all durable accepts after activity stops."""
        ballots = {}
        for member in MEMBERS:
            with closing(sqlite3.connect(self.disk(member).as_uri()+'?mode=ro',uri=True)) as db:
                for row in db.execute('SELECT slot,ballot,value FROM evidence'):
                    ballots.setdefault(row,set()).add(member)
        chosen = {}
        for (slot,_,raw),peers in ballots.items():
            if len(peers)>=2:
                assert chosen.setdefault(slot,raw)==raw, 'conflicting majority decisions'
        log = []
        for slot in range(1,len(chosen)+1):
            value = json.loads(chosen[slot])
            assert value['previous']==sha256(pack(log)).hexdigest()
            log.append(value)
        return log

    def convergence(self):
        # Barriers are quorum commands. The fixture never tells a replica what to learn.
        self.heal()
        for i in MEMBERS:
            assert self.ask(i,'barrier') is True
        reports = [self.ask(i,'inspect') for i in MEMBERS]
        longest = max((r['values'] for r in reports),key=len)
        assert longest==self.witnessed()
        for r in reports:
            assert longest[:len(r['values'])]==r['values']
            assert r['state']==reports[0]['state']
        return reports[0]['state']

    def votes(self,i):
        with closing(sqlite3.connect(self.disk(i).as_uri()+'?mode=ro',uri=True)) as db:
            return db.execute('SELECT * FROM votes ORDER BY slot').fetchall()
