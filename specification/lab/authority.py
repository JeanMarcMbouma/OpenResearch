"""Synthetic resource-side enforcement. No network, login, real grants or public server."""
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
import time

DENY = b"UNAVAILABLE\n"
REQUEST = re.compile(rb"CCS/0\.1 CASE-STATUS/1 (C-[0-9]{4})\n")
STATUSES = ("RECEIVED", "IN_REVIEW", "DECIDED")


@dataclass(frozen=True)
class Binding:
    # Test harness inputs. In a service these MUST originate at trusted boundaries.
    session: str
    channel: str


def open_store(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+"?mode=rw", uri=True,
                           timeout=2, isolation_level=None)


def fixture(path):
    """Fictional, pre-provisioned grants. Never initialise storage inside a handler."""
    Path(path).touch(mode=0o600, exist_ok=False)
    db = open_store(path)
    try:
        db.executescript("""
        CREATE TABLE policy(id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER,
                            enabled INTEGER, profile TEXT);
        INSERT INTO policy VALUES(1,7,1,'CASE-STATUS/1');
        CREATE TABLE principals(agency TEXT, resident TEXT, epoch INTEGER, frozen INTEGER,
                                remaining INTEGER CHECK(remaining>=0), PRIMARY KEY(agency,resident));
        INSERT INTO principals VALUES('N','R1',3,0,2),('N','R2',3,0,2),('S','R1',3,0,2);
        CREATE TABLE sessions(id TEXT PRIMARY KEY, agency TEXT, resident TEXT, epoch INTEGER,
                              channel TEXT, until INTEGER, active INTEGER);
        INSERT INTO sessions VALUES('s1','N','R1',3,'d1',160,1),('s2','N','R2',3,'d2',160,1),
          ('s3','S','R1',3,'d3',160,1),('s4','N','R1',3,'d4',160,1);
        CREATE TABLE cases(agency TEXT, ref TEXT, resident TEXT, revision INTEGER,
                           status TEXT, private_note TEXT, PRIMARY KEY(agency,ref));
        INSERT INTO cases VALUES('N','C-0001','R1',5,'IN_REVIEW','PRIVATE-N1'),
          ('N','C-0002','R2',5,'DECIDED','PRIVATE-N2'),
          ('S','C-0001','R1',5,'RECEIVED','PRIVATE-S1'),
          ('N','C-0003','R1',5,'RECEIVED','PRIVATE-N3');
        CREATE TABLE grants(id TEXT PRIMARY KEY, session TEXT, agency TEXT, resident TEXT,
                            epoch INTEGER, channel TEXT, ref TEXT, revision INTEGER,
                            policy_rev INTEGER, purpose TEXT, operation TEXT, projection TEXT,
                            starts INTEGER, until INTEGER, state TEXT, UNIQUE(session,ref));
        INSERT INTO grants VALUES
          ('g1','s1','N','R1',3,'d1','C-0001',5,7,'self','CASE-STATUS/1','status',100,150,'active'),
          ('g2','s2','N','R2',3,'d2','C-0002',5,7,'self','CASE-STATUS/1','status',100,150,'active'),
          ('g3','s3','S','R1',3,'d3','C-0001',5,7,'self','CASE-STATUS/1','status',100,150,'active'),
          ('g4','s4','N','R1',3,'d4','C-0001',5,7,'self','CASE-STATUS/1','status',100,150,'active');
        CREATE TABLE audit(event INTEGER PRIMARY KEY, operation TEXT, policy_rev INTEGER,
                           outcome TEXT);
        """)
    finally:
        db.close()


# Phase 18 experiment limits. These values have no production approval.
MAX_DECISION_SECONDS = 1.0
MAX_TICK = (1 << 53) - 1


def identifier(value):
    return type(value) is str and bool(value) and "\0" not in value


def release(path, binding, request, clock, checkpoint=lambda stage: None):
    """Return only after commitment. Caller controls request bytes alone."""
    if (type(request) is not bytes or len(request)>64 or type(binding) is not Binding
            or not identifier(binding.session) or not identifier(binding.channel)):
        return DENY
    match = REQUEST.fullmatch(request)
    if not match:
        return DENY
    ref = match[1].decode("ascii")
    db = None
    try:
        db = open_store(path)
        db.execute("BEGIN IMMEDIATE")
        deadline = time.monotonic() + MAX_DECISION_SECONDS
        now = clock()
        if type(now) is not int or abs(now) > MAX_TICK:
            return DENY
        # Project only the approved status, plus internal keys for atomic accounting.
        rows = db.execute("""
          SELECT c.status, g.id, p.agency, p.resident, v.revision
          FROM sessions s
          JOIN principals p ON (p.agency,p.resident,p.epoch)=(s.agency,s.resident,s.epoch)
          JOIN grants g ON (g.session,g.agency,g.resident,g.epoch,g.channel)
                         =(s.id,s.agency,s.resident,s.epoch,s.channel)
          JOIN cases c ON (c.agency,c.resident,c.ref,c.revision)
                         =(g.agency,g.resident,g.ref,g.revision)
          JOIN policy v ON v.id=1 AND v.revision=7 AND v.revision=g.policy_rev AND v.profile=g.operation
          WHERE s.id=? AND s.channel=? AND c.ref=? AND s.active=1 AND p.frozen=0
            AND typeof(p.remaining)='integer' AND p.remaining BETWEEN 1 AND 2 AND v.enabled=1
            AND typeof(p.epoch)='integer' AND typeof(g.revision)='integer'
            AND typeof(p.agency)='text' AND length(p.agency)>0
            AND typeof(p.resident)='text' AND length(p.resident)>0
            AND typeof(g.id)='text' AND length(g.id)>0
            AND g.operation='CASE-STATUS/1' AND g.projection='status' AND g.purpose='self'
            AND g.state='active' AND typeof(s.until)='integer' AND typeof(g.starts)='integer'
            AND typeof(g.until)='integer' AND g.starts<=? AND ?<g.until AND ?<s.until
          LIMIT 2
        """,(binding.session,binding.channel,ref,now,now,now)).fetchall()
        if len(rows)!=1 or rows[0][0] not in STATUSES:
            return DENY
        status,grant,agency,resident,revision=rows[0]
        if db.execute("UPDATE grants SET state='used' WHERE id=? AND state='active'",
                      (grant,)).rowcount!=1:
            return DENY
        if db.execute("UPDATE principals SET remaining=remaining-1 "
                      "WHERE agency=? AND resident=? AND remaining>0",(agency,resident)).rowcount!=1:
            return DENY
        if db.execute("INSERT INTO audit(operation,policy_rev,outcome) VALUES('CASE-STATUS/1',?,'used')",
                      (revision,)).rowcount!=1:
            return DENY
        checkpoint("before commit")
        if time.monotonic() >= deadline:
            return DENY
        db.commit()
        checkpoint("after commit")
        if time.monotonic() >= deadline:
            return DENY
        return b"STATUS "+status.encode("ascii")+b"\n"
    except (sqlite3.Error, OSError, OverflowError, ValueError, TypeError, RuntimeError):
        return DENY
    finally:
        if db is not None:
            db.close()  # Rolls back incomplete work.


def stop(path, binding, grant, clock):
    """Separate trusted control path. The data-plane request has no stop/issue verb."""
    if (type(binding) is not Binding or not identifier(binding.session)
            or not identifier(binding.channel) or not identifier(grant)):
        return False
    db = None
    try:
        db = open_store(path)
        db.execute("BEGIN IMMEDIATE")
        deadline = time.monotonic() + MAX_DECISION_SECONDS
        now = clock()
        if type(now) is not int or abs(now) > MAX_TICK:
            return False
        updated=db.execute("""UPDATE grants SET state='stopped' WHERE id=? AND session=?
                             AND channel=? AND state='active' AND until>?
                             AND typeof(until)='integer'
                             AND EXISTS (
                               SELECT 1 FROM sessions s JOIN principals p
                               ON (s.agency,s.resident,s.epoch)=(p.agency,p.resident,p.epoch)
                               WHERE (s.id,s.channel,s.agency,s.resident,s.epoch)=
                                (grants.session,grants.channel,grants.agency,grants.resident,grants.epoch)
                               AND s.active=1 AND s.until>? AND p.frozen=0
                               AND typeof(s.until)='integer' AND typeof(p.epoch)='integer'
                               AND typeof(p.agency)='text' AND length(p.agency)>0
                               AND typeof(p.resident)='text' AND length(p.resident)>0)""",
                           (grant,binding.session,binding.channel,now,now)).rowcount
        if updated != 1 or time.monotonic() >= deadline:
            return False
        db.commit()
        return time.monotonic() < deadline
    except (sqlite3.Error, OSError, OverflowError, ValueError, TypeError, RuntimeError):
        return False  # Closure unconfirmed. Do not infer the grant is still active.
    finally:
        if db is not None:
            db.close()
