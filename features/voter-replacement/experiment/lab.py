"""Test orchestration. The runner routes signed transition evidence, never a vote."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import secrets
import subprocess
import sys

from transition import init, KEEP, OLD, CANDIDATES, exchange
from cluster import listener

HERE = Path(__file__).resolve().parent
ALL = OLD+CANDIDATES


class Lab:
    def __init__(self):
        self.folder = TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.cluster = secrets.token_hex(16)
        self.controls = {name:secrets.token_hex(32) for name in ALL}
        self.keys = {n:init(self.root/n,n,self.cluster) for n in ALL}
        self.workers = {}

    def __enter__(self):
        sockets = {n:listener() for n in ALL}
        self.ports = {n:s.getsockname()[1] for n,s in sockets.items()}
        try:
            for n in ALL:
                self.start(n,sockets[n])
        except BaseException:
            self.__exit__()
            raise
        finally:
            for s in sockets.values():
                s.close()
        return self

    def start(self,n,sock=None):
        with sock or listener(self.ports[n]) as fd:
            config = dict(cluster=self.cluster, name=n, keys=self.keys, ports=self.ports)
            env = dict(os.environ,CONTROL=self.controls[n],FIXTURE=json.dumps(config),
                       LISTENER=str(fd.fileno()))
            self.workers[n] = subprocess.Popen(
                [sys.executable,'-B',str(HERE/'member.py')],cwd=self.root/n,
                env=env,pass_fds=(fd.fileno(),),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            assert self.ask(n,'ping') is True

    def kill(self,n,code=None):
        worker = self.workers.pop(n)
        if code is None and worker.poll() is None:
            worker.kill()
        out,err = worker.communicate(timeout=6)
        assert not out and not err,(out,err)
        if code is not None:
            assert worker.returncode==code

    def restart(self,n):
        self.kill(n)
        self.start(n)

    def __exit__(self,*_):
        try:
            for n in list(self.workers):
                self.kill(n)
        finally:
            self.folder.cleanup()

    def ask(self,n,op,**params):
        return exchange(self.ports[n],dict(control=self.controls[n],op=op,params=params),timeout=12)

    def act(self,n,op='use',group='ABC',**kwargs):
        return self.ask(n,'business',group=group,request=dict(op=op,**kwargs))

    def links(self,*parts):
        assert sorted(''.join(parts))==list(ALL)
        for part in parts:
            for n in part:
                if n in self.workers:
                    assert self.ask(n,'links',peers=part)

    def seals(self):
        return {n:self.ask(n,'seal') for n in KEEP}

    def approve(self,reports,target='D'):
        proof = self.ask(target,'attest')
        approvals = {n:self.ask(n,'approve',proof=proof,reports=reports) for n in KEEP}
        assert all(approvals.values())
        # The relay can reconstruct the public transfer but cannot approve it.
        log = reconstruct(reports)
        return dict(candidate=target,log=log,approvals=approvals)

    def stage(self,change):
        ready = {n:self.ask(n,'install',**change) for n in KEEP+change['candidate']}
        assert all(ready.values())
        return dict(change,ready=ready)

    def activate(self,package):
        for n in KEEP+package['candidate']:
            assert self.ask(n,'activate',**package) is True

    def transfer(self):
        change = self.approve(self.seals())
        self.activate(self.stage(change))
        return change['log']


def reconstruct(reports):
    # The harness transcribes the selected records. Both endorsers independently
    # compute the required prefix before signing, and every installer verifies it.
    rows = {}
    for report in reports.values():
        for slot,ballot,value in report['body']['votes']:
            if slot not in rows or ballot>rows[slot][0]:
                rows[slot] = (ballot,value)
    return [rows[k][1] for k in sorted(rows)]
