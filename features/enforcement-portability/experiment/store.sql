-- Shared synthetic storage contract. Provisioned outside both services.
-- Times are integer ticks. Policy revision 7 is the only supported revision.
CREATE TABLE policy(id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER, enabled INTEGER, profile TEXT);
CREATE TABLE principals(agency TEXT, resident TEXT, epoch INTEGER, frozen INTEGER,
    remaining INTEGER CHECK(remaining>=0), PRIMARY KEY(agency,resident));
CREATE TABLE sessions(id TEXT PRIMARY KEY, agency TEXT, resident TEXT, epoch INTEGER,
    channel TEXT, until INTEGER, active INTEGER);
CREATE TABLE cases(agency TEXT, ref TEXT, resident TEXT, revision INTEGER,
    status TEXT, private_note TEXT, PRIMARY KEY(agency,ref));
CREATE TABLE grants(id TEXT PRIMARY KEY, session TEXT, agency TEXT, resident TEXT,
    epoch INTEGER, channel TEXT, ref TEXT, revision INTEGER, policy_rev INTEGER,
    purpose TEXT, operation TEXT, projection TEXT, starts INTEGER, until INTEGER,
    state TEXT, UNIQUE(session,ref));
CREATE TABLE audit(event INTEGER PRIMARY KEY, operation TEXT, policy_rev INTEGER, outcome TEXT);
-- Audit success entries use outcome 'used'. Grants move from 'active' to 'used' or 'stopped'.
INSERT INTO policy VALUES(1,7,1,'CASE-STATUS/1');
INSERT INTO principals VALUES ('N','R1',3,0,2), ('S','R1',3,0,2), ('N','R2',3,0,2);
INSERT INTO sessions VALUES
    ('s1','N','R1',3,'d1',160,1), ('s2','N','R2',3,'d2',160,1),
    ('s3','S','R1',3,'d3',160,1), ('s4','N','R1',3,'d4',160,1);
INSERT INTO cases VALUES
    ('N','C-0001','R1',5,'IN_REVIEW','PRIVATE-N1'), ('N','C-0002','R2',5,'DECIDED','PRIVATE-N2'),
    ('S','C-0001','R1',5,'RECEIVED','PRIVATE-S1'), ('N','C-0003','R1',5,'RECEIVED','PRIVATE-N3');
INSERT INTO grants VALUES
    ('g1','s1','N','R1',3,'d1','C-0001',5,7,'self','CASE-STATUS/1','status',100,150,'active'),
    ('g2','s2','N','R2',3,'d2','C-0002',5,7,'self','CASE-STATUS/1','status',100,150,'active'),
    ('g3','s3','S','R1',3,'d3','C-0001',5,7,'self','CASE-STATUS/1','status',100,150,'active'),
    ('g4','s4','N','R1',3,'d4','C-0001',5,7,'self','CASE-STATUS/1','status',100,150,'active');
