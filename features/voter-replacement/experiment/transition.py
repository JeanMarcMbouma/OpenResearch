"""A deliberately narrow stop-and-transfer experiment. Only A,B may retire C."""
from contextlib import closing, contextmanager
from hashlib import sha256
from pathlib import Path
import json
import sqlite3
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

P20 = Path(__file__).resolve().parents[2] / 'partition-safety' / 'experiment'
sys.path.insert(0,str(P20))
from voter import Replica, pack, provision, exchange
from decisions import replay

OLD = 'ABC'
KEEP = 'AB'
CANDIDATES = 'DE'  # Two independently admitted test candidates, only one can win.


def require(condition):
    if not condition:
        raise ValueError('ineligible transition')


def digest(obj):
    return sha256(pack(obj)).hexdigest()


def init(root, name, cluster):
    root.mkdir(mode=0o700)
    key = Ed25519PrivateKey.generate()
    (root/'key').write_bytes(key.private_bytes_raw())
    for side in ('old','next'):
        path = root/side
        provision(path,cluster,OLD.index(name) if name in OLD else 2)
        with closing(sqlite3.connect(path)) as db:
            db.execute('CREATE TABLE handoff(sealed,blocked,choice,installed,active,base)')
            db.execute('INSERT INTO handoff VALUES(0,0,NULL,NULL,0,0)')
            db.commit()
    return key.public_key().public_bytes_raw().hex()


class Service:
    def __init__(self, root, name, cluster, keys, ports):
        self.name,self.root,self.keys,self.ports = name,root,keys,ports
        require(set(keys)==set(OLD+CANDIDATES) and len(set(keys.values()))==len(keys))
        self.key = Ed25519PrivateKey.from_private_bytes((root/'key').read_bytes())
        require(self.key.public_key().public_bytes_raw().hex()==keys[name])
        self.parent = digest([cluster,1,{n:keys[n] for n in OLD},'case-model-1'])
        self.member = OLD.index(name) if name in OLD else 2
        self.cluster = cluster
        self.links = set(keys)
        # Administrative access to the local journals. Never an application route.
        self.old = Replica(self.member,cluster,root/'old',[])
        self.new = Replica(self.member,cluster,root/'next',[])
        self.services = {}

    def sign(self,kind,body):
        obj = dict(parent=self.parent,kind=kind,issuer=self.name,body=body)
        return dict(obj,signature=self.key.sign(pack(obj)).hex())

    def check(self,signed,kind,who):
        obj = dict(parent=self.parent,kind=kind,issuer=who,body=signed['body'])
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(self.keys[who])).verify(
            bytes.fromhex(signed['signature']),pack(obj))
        return signed['body']

    def attest(self):
        require(self.name in CANDIDATES)
        return self.sign('join',[self.name,self.keys[self.name],2])

    def seal(self,disputed=False):
        require(self.name in KEEP and type(disputed) is bool)
        with self.old.transaction() as db:
            # Same write lock used by prepare/accept. Never clear a seal on restart.
            db.execute('UPDATE handoff SET sealed=1, blocked=max(blocked,?)',(int(disputed),))
            blocked = db.execute('SELECT blocked FROM handoff').fetchone()[0]
            # Record retirement in the successor journal as well. If interrupted
            # between writes, either marker is enough to keep old voting disabled.
            with self.new.transaction() as nxt:
                nxt.execute('UPDATE handoff SET sealed=1,blocked=max(blocked,?)',(blocked,))
                blocked = nxt.execute('SELECT blocked FROM handoff').fetchone()[0]
            db.execute('UPDATE handoff SET blocked=?',(blocked,))
            votes = [[slot,n,json.loads(raw)] for slot,n,raw in db.execute(
                'SELECT slot,accepted,value FROM votes WHERE accepted>0 ORDER BY slot')]
            # Promote Phase 20's retained acceptance evidence to a mandatory input.
            # Include earlier acceptances even if a later proposal superseded them.
            evidence = [[slot,n,json.loads(raw)] for slot,n,raw in db.execute(
                'SELECT slot,ballot,value FROM evidence ORDER BY slot,ballot')]
            learned = [json.loads(r[0]) for r in db.execute('SELECT value FROM learned ORDER BY slot')]
        return self.sign('sealed',dict(votes=votes,evidence=evidence,learned=learned,blocked=blocked))

    def recover(self,reports):
        require(set(reports)==set(KEEP))
        entries,learned = {},[]
        for name in KEEP:
            report = self.check(reports[name],'sealed',name)
            require(report['blocked']==0)
            learned.append(report['learned'])
            latest = {}
            for slot,n,v in report['evidence']:
                require(type(slot) is int and slot>0 and type(n) is int and n>0)
                alternatives = entries.setdefault(slot,{})
                require(alternatives.setdefault(n,v)==v)
                latest[slot]=[slot,n,v]
            require(list(latest.values())==report['votes'])
        log = []
        # Preserve every potentially chosen position. Never truncate a gap.
        for slot in range(1,len(entries)+1):
            options = entries[slot]
            v = options[max(options)]
            # Stronger than ordinary crash-only Paxos. A plausible disagreement
            # costs availability even if it might have come from benign contention.
            require(all(other==v for other in options.values()))
            require(v['previous']==digest(log))
            log.append(v)
        require(all(prefix==log[:len(prefix)] for prefix in learned))
        return log

    def manifest(self,candidate,log):
        require(candidate in CANDIDATES)
        return dict(parent=self.parent,epoch=2,model='case-model-1',retired='C',
                    members={n:self.keys[n] for n in KEEP+candidate},through=len(log),
                    history=digest(log),state=digest(replay(log)))

    def approve(self,proof,reports):
        require(self.name in KEEP)
        candidate = proof['issuer']
        require(candidate in CANDIDATES)
        require(self.check(proof,'join',candidate)==[candidate,self.keys[candidate],2])
        log = self.recover(reports)
        change = self.manifest(candidate,log)
        with self.old.transaction() as db:
            sealed,blocked,choice = db.execute('SELECT sealed,blocked,choice FROM handoff').fetchone()
            require(sealed==1 and not blocked and choice in (None,digest(change)))
            with self.new.transaction() as nxt:
                mark,flag,previous = nxt.execute('SELECT sealed,blocked,choice FROM handoff').fetchone()
                require(mark==1 and not flag and previous in (None,digest(change)))
                nxt.execute('UPDATE handoff SET choice=?',(digest(change),))
            db.execute('UPDATE handoff SET choice=?',(digest(change),))
        return self.sign('approve',change)

    def verify_change(self,candidate,log,approvals):
        change = self.manifest(candidate,log)
        require(set(approvals)==set(KEEP))
        for n in KEEP:
            require(pack(self.check(approvals[n],'approve',n))==pack(change))
        require(self.name in KEEP+candidate)
        if self.name in KEEP:
            with self.old.transaction() as db:
                require(db.execute('SELECT sealed,blocked,choice FROM handoff').fetchone()
                        ==(1,0,digest(change)))
        return change

    def install(self,candidate,log,approvals):
        change = self.verify_change(candidate,log,approvals)
        with self.new.transaction() as db:
            token = digest(change)
            installed = db.execute('SELECT installed FROM handoff').fetchone()[0]
            if installed is None:
                db.executemany('INSERT INTO learned VALUES(?,?)',
                               [(i,pack(v).decode()) for i,v in enumerate(log,1)])
                db.execute('UPDATE handoff SET installed=?,base=?',(token,len(log)))
            else:
                require(installed==token)
            rows = db.execute('SELECT value FROM learned ORDER BY slot LIMIT ?',(len(log),)).fetchall()
            stored = [json.loads(r[0]) for r in rows]
            require(stored==log and digest(replay(stored))==change['state'])
        return self.sign('ready',token)

    def activate(self,candidate,log,approvals,ready):
        change = self.verify_change(candidate,log,approvals)
        token = digest(change)
        require(set(ready)==set(KEEP+candidate))
        for n in KEEP+candidate:
            require(self.check(ready[n],'ready',n)==token)
        with self.new.transaction() as db:
            row = db.execute('SELECT installed,base FROM handoff').fetchone()
            require(row==(token,len(log)))
            stored = [json.loads(r[0]) for r in db.execute(
                'SELECT value FROM learned ORDER BY slot LIMIT ?',(len(log),))]
            require(stored==log)
            db.execute('UPDATE handoff SET active=1')
        return True

    def replica(self,group):
        require(group in ('ABC','ABD','ABE') and self.name in group)
        if group not in self.services:
            self.services[group] = Guarded(self,group)
        return self.services[group]


class Guarded(Replica):
    """Phase 20 proposal logic, now with a persistent fence and signed member messages."""
    def __init__(self,owner,group):
        self.owner,self.group = owner,group
        self.side = 'old' if group==OLD else 'next'
        super().__init__(owner.member,owner.cluster,owner.root/self.side,[])

    @contextmanager
    def transaction(self):
        with super().transaction() as db:
            sealed,installed,active,base = db.execute(
                'SELECT sealed,installed,active,base FROM handoff').fetchone()
            if self.side=='old':
                require(not sealed)
                with self.owner.new.transaction() as nxt:
                    require(nxt.execute('SELECT sealed,active,choice FROM handoff').fetchone()
                            ==(0,0,None))
            else:
                require(active==1)
                prefix = [json.loads(r[0]) for r in db.execute(
                    'SELECT value FROM learned ORDER BY slot LIMIT ?',(base,))]
                require(len(prefix)==base and
                        installed==digest(self.owner.manifest(self.group[2],prefix)))
            yield db

    def context(self):
        if self.side=='old':
            return self.owner.parent
        with self.transaction() as db:
            return db.execute('SELECT installed FROM handoff').fetchone()[0]

    def receive(self,request):
        sender = request['issuer']
        require(sender in self.group and sender in self.owner.links)
        message = self.owner.check(request,'ballot-'+self.group,sender)
        require(message['configuration']==self.context())
        require(self.group[message['from']]==sender)
        if self.side=='next':
            with self.transaction() as db:
                require(message['slot']>db.execute('SELECT base FROM handoff').fetchone()[0])
        reply = self.vote(message)
        return self.owner.sign('vote-'+self.group,[digest(request),reply])

    def collect(self,phase,n,slot,value=None,local_only=False):
        msg = dict(phase=phase,ballot=n,slot=slot,value=value,cluster=self.cluster,
                   configuration=self.context(),
                   **{'from':self.me})
        req = self.owner.sign('ballot-'+self.group,msg)
        results, high = {},n
        for who in self.group:
            if who!=self.owner.name and (local_only or who not in self.owner.links):
                continue
            try:
                if who==self.owner.name:
                    signed = self.receive(req)
                else:
                    signed = exchange(self.owner.ports[who],dict(group=self.group,vote=req))
                if not signed:
                    continue
                key,r = self.owner.check(signed,'vote-'+self.group,who)
                require(key==digest(req) and r['member']==self.group.index(who))
                high = max(high,r['promise'])
                if r['ok'] and (phase=='prepare' or (r['accepted']==n and r['value']==value)):
                    results[who] = r
            except (OSError,sqlite3.Error,ValueError):
                continue
        return list(results.values()),high
