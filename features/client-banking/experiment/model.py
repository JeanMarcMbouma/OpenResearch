"""Offline research fixture. Only the trusted test harness can call bank methods.

Authentication, session provenance and bank time are assumptions, not implemented
security controls. The simulated debit is a row in one isolated local database.
"""
from contextlib import contextmanager
from dataclasses import dataclass, asdict
import json
from pathlib import Path
import sqlite3


class Denied(Exception):
    pass


class Hold(Denied):
    pass


def require(ok):
    if not ok:
        raise Denied("Stop. Check privately with the bank.")


@dataclass(frozen=True)
class Session:
    owner: str
    epoch: int
    scope: str
    until: int


@dataclass(frozen=True)
class Review:
    intent: int
    owner: str
    bill: str
    payee: str
    destination: str
    pence: int
    currency: str
    frequency: str
    revision: int
    epoch: int
    expires: int


def serial(review):
    return json.dumps(asdict(review), sort_keys=True, allow_nan=False)


def install(path):
    # All names, destinations and identifiers are synthetic, non-routable fixtures.
    path = Path(path)
    path.touch(mode=0o600, exist_ok=False)
    db = sqlite3.connect(path)
    try:
        db.executescript("""
        CREATE TABLE customer(owner TEXT PRIMARY KEY, epoch INTEGER, frozen INTEGER);
        CREATE TABLE bill(owner TEXT, ref TEXT, payee TEXT, destination TEXT,
            pence INTEGER, currency TEXT, frequency TEXT, revision INTEGER,
            PRIMARY KEY(owner,ref));
        CREATE TABLE intent(id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT,
            ref TEXT, terms TEXT, state TEXT);
        CREATE UNIQUE INDEX one_open ON intent(owner,ref) WHERE state='open';
        CREATE TABLE debit(owner TEXT, ref TEXT, intent INTEGER UNIQUE, terms TEXT,
            PRIMARY KEY(owner,ref));
        CREATE TABLE notices(owner TEXT, epoch INTEGER, PRIMARY KEY(owner,epoch));
        INSERT INTO customer VALUES('A',1,0),('B',1,0);
        INSERT INTO bill VALUES
          ('A','JAN','Lime Repairs','LAB-17',4200,'GBP','once',1),
          ('B','JAN','Cedar Works','LAB-29',9700,'GBP','once',1);
        """)
    finally:
        db.close()


class Bank:
    def __init__(self, path, clock, checkpoint=lambda event: None):
        self.path = Path(path).resolve()
        self.clock = clock  # Bank-controlled integer time in this simulation.
        self.checkpoint = checkpoint

    @contextmanager
    def transaction(self, write=False):
        mode = "rw" if write else "ro"
        db = sqlite3.connect(self.path.as_uri()+"?mode="+mode, uri=True, timeout=8)
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        finally:
            db.close()

    def session(self, owner, scope):
        # Represents a successful independent bank entry. No credential collection.
        require(scope in ("read", "pay"))
        with self.transaction() as db:
            row = db.execute("SELECT epoch,frozen FROM customer WHERE owner=?", (owner,)).fetchone()
            require(row and not row[1])
            return Session(owner, row[0], scope, self.clock()+300)

    def check(self, db, s, purpose):
        require(type(s) is Session and s.scope==purpose and self.clock()<s.until)
        require(db.execute("SELECT epoch,frozen FROM customer WHERE owner=?",
                           (s.owner,)).fetchone()==(s.epoch,0))

    @staticmethod
    def terms(db, owner, ref):
        t = db.execute("SELECT payee,destination,pence,currency,frequency,revision "
                       "FROM bill WHERE owner=? AND ref=?", (owner,ref)).fetchone()
        require(t and t[2]>0 and t[3:5]==("GBP","once"))
        return t

    def status(self, s, ref, attempt=None):
        """Read-only view for the owner, never a payment action or settlement claim."""
        with self.transaction() as db:
            self.check(db,s,"read")
            if attempt is not None:
                require(type(attempt) is int)
                row = db.execute("SELECT terms,state FROM intent WHERE owner=? AND ref=? AND id=?",
                                 (s.owner,ref,attempt)).fetchone()
                require(row)
                item = Review(**json.loads(row[0]))
                receipt=db.execute("SELECT terms FROM debit WHERE owner=? AND ref=? AND intent=?",
                                   (s.owner,ref,attempt)).fetchone()
                require((row[1]=="used" and receipt==(row[0],)) or
                        (row[1] in ("void","open") and receipt is None))
                result={"used":"debit recorded","void":"closed without debit",
                        "open":"unconfirmed - do not resubmit"}[row[1]]
                return item.payee,item.pence,item.currency,result
            posted = db.execute("SELECT terms FROM debit WHERE owner=? AND ref=?",
                                (s.owner,ref)).fetchone()
            if posted:
                # Historical facts come from the committed record, not today's directory.
                item = Review(**json.loads(posted[0]))
                return item.payee,item.pence,item.currency,"debit recorded"
            payee,_,pence,currency,_,_ = self.terms(db,s.owner,ref)
            return payee,pence,currency,"no confirmed debit here - do not resubmit"

    def review(self, s, ref):
        with self.transaction(True) as db:
            self.check(db,s,"pay")
            terms = self.terms(db,s.owner,ref)
            key = (s.owner,ref)
            require(not db.execute("SELECT 1 FROM debit WHERE owner=? AND ref=?",key).fetchone())
            row = db.execute("SELECT terms FROM intent WHERE owner=? AND ref=? AND state='open'",
                             key).fetchone()
            if row:
                prior = Review(**json.loads(row[0]))
                if self.clock()<prior.expires and prior==Review(
                        prior.intent,*key,*terms,s.epoch,prior.expires):
                    return prior
                db.execute("UPDATE intent SET state='void' WHERE id=?",(prior.intent,))
            i = db.execute("INSERT INTO intent(owner,ref,state) VALUES(?,?,'open')",key).lastrowid
            r = Review(i,*key,*terms,s.epoch,min(s.until,self.clock()+60))
            db.execute("UPDATE intent SET terms=? WHERE id=?",(serial(r),i))
            return r

    def decide(self, s, r, *, confirm=False, fresh=False):
        # confirm and fresh are trusted test events, never caller-provided evidence.
        require(type(r) is Review and confirm is True and fresh is True)
        with self.transaction(True) as db:
            self.check(db,s,"pay")
            require(s.owner==r.owner and s.epoch==r.epoch and self.clock()<r.expires)
            require(db.execute("SELECT terms,state FROM intent WHERE id=? AND owner=? AND ref=?",
                               (r.intent,s.owner,r.bill)).fetchone()==(serial(r),"open"))
            require(r==Review(r.intent,s.owner,r.bill,*self.terms(db,s.owner,r.bill),
                              s.epoch,r.expires))
            # Deliberately conservative within this one simulated exercise.
            for (past,) in db.execute("SELECT terms FROM debit WHERE owner=?",(s.owner,)):
                old = Review(**json.loads(past))
                if (old.destination,old.pence,old.currency)==(r.destination,r.pence,r.currency):
                    raise Hold("Possible duplicate. Stop and check with the bank.")
            db.execute("UPDATE intent SET state='used' WHERE id=?", (r.intent,))
            db.execute("INSERT INTO debit VALUES(?,?,?,?)",(s.owner,r.bill,r.intent,serial(r)))
            self.checkpoint("before commit")
        self.checkpoint("after commit")
        return "debit recorded"

    def cancel(self,s,r):
        with self.transaction(True) as db:
            self.check(db,s,"pay")
            result = db.execute("UPDATE intent SET state='void' WHERE id=? AND owner=? "
                                "AND terms=? AND state='open'",(r.intent,s.owner,serial(r)))
            require(result.rowcount==1)

    def freeze(self,owner,expected_epoch):
        # Only the simulated bank's separate incident process may call these controls.
        with self.transaction(True) as db:
            require(db.execute("UPDATE customer SET epoch=epoch+1,frozen=1 "
                               "WHERE owner=? AND frozen=0 AND epoch=?",
                               (owner,expected_epoch)).rowcount==1)
            db.execute("UPDATE intent SET state='void' WHERE owner=? AND state='open'",(owner,))

    def recover(self,owner,expected_epoch):
        with self.transaction(True) as db:
            require(db.execute("UPDATE customer SET epoch=epoch+1,frozen=0 "
                               "WHERE owner=? AND frozen=1 AND epoch=?",
                               (owner,expected_epoch)).rowcount==1)
            db.execute("INSERT INTO notices SELECT owner,epoch FROM customer WHERE owner=?",(owner,))
