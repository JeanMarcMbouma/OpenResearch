// Synthetic, synchronous CASE-STATUS/1 authority. Only the request is wire input.
import { DatabaseSync } from 'node:sqlite';
import { pathToFileURL } from 'node:url';
import { performance } from 'node:perf_hooks';

const maximumAgeMs = 1000;
const statuses = new Set(['RECEIVED', 'IN_REVIEW', 'DECIDED']);

function identifier(value) {
  return typeof value === 'string' && value.length > 0 &&
    value.isWellFormed() && !value.includes('\0');
}

// BEGIN IMMEDIATE serializes writers. COMMIT publishes the effect. A late
// commit or lost reply withholds the result without compensating or retrying.
function decide(path, binding, clock, operation, checkpoint = () => {}) {
  let db;
  try {
    const { session, channel } = binding;
    if (![path, session, channel].every(identifier)) return null;
    db = new DatabaseSync(pathToFileURL(path).href + '?mode=rw', { timeout: 5000 });
    db.exec('PRAGMA synchronous = FULL; BEGIN IMMEDIATE');
    const deadline = performance.now() + maximumAgeMs;
    const now = clock();
    if (!Number.isSafeInteger(now)) return null;
    const result = operation(db, { session, channel, now });
    if (result === null) return null;
    checkpoint('before commit');
    if (performance.now() >= deadline) return null;
    db.exec('COMMIT');
    checkpoint('after commit');
    return performance.now() < deadline ? result : null;
  } catch {
    return null;
  } finally {
    // Closing also rolls back any uncommitted transaction on refusal.
    db?.close();
  }
}

// Both transitions require the same live session, destination and generation.
// Stop deliberately does not depend on a usable case, policy or allowance.
const boundGrant = `
  FROM grants AS g
  JOIN sessions AS s ON s.id = g.session AND s.channel = g.channel
    AND s.agency = g.agency AND s.resident = g.resident AND s.epoch = g.epoch
  JOIN principals AS p ON p.agency = s.agency AND p.resident = s.resident
    AND p.epoch = s.epoch
  WHERE s.id = :session AND s.channel = :channel
    AND s.active = 1 AND p.frozen = 0 AND g.state = 'active'
    AND typeof(p.epoch) = 'integer'
    AND typeof(p.agency) = 'text' AND length(p.agency) > 0
    AND typeof(p.resident) = 'text' AND length(p.resident) > 0
    AND typeof(g.id) = 'text' AND length(g.id) > 0
    AND typeof(s.until) = 'integer' AND :now < s.until
    AND typeof(g.until) = 'integer' AND :now < g.until`;

const eligible = `
  SELECT a.grantKey, a.accountKey, c.status
  FROM cases AS c JOIN policy AS v ON v.id = 1
  JOIN (SELECT g.rowid AS grantKey, p.rowid AS accountKey,
               g.agency, g.resident, g.ref, g.revision
        ${boundGrant}
          AND g.ref = :ref AND g.purpose = 'self'
          AND g.operation = 'CASE-STATUS/1' AND g.projection = 'status'
          AND g.policy_rev = 7 AND typeof(g.revision) = 'integer'
          AND typeof(g.starts) = 'integer' AND g.starts <= :now
          AND p.remaining IN (1, 2)) AS a
    ON c.agency = a.agency AND c.resident = a.resident
    AND c.ref = a.ref AND c.revision = a.revision
  WHERE v.enabled = 1 AND v.revision = 7 AND v.profile = 'CASE-STATUS/1'
    AND c.status IN ('RECEIVED', 'IN_REVIEW', 'DECIDED')
  LIMIT 2`;

function transition(db, key, state) {
  return db.prepare("UPDATE grants SET state = ? WHERE rowid = ? AND state = 'active'")
    .run(state, key).changes === 1;
}

export function release(path, binding, request, clock, checkpoint = () => {}) {
  try {
    // Latin-1 preserves the high bit of every input byte for strict matching.
    if (Buffer.isBuffer(request) && request.length === 29) {
      const match = /^CCS\/0\.1 CASE-STATUS\/1 (C-[0-9]{4})\n$/.exec(request.toString('latin1'));
      if (match) {
        const status = decide(path, binding, clock, (db, context) => {
          const rows = db.prepare(eligible).all({ ...context, ref: match[1] });
          if (rows.length !== 1 || !statuses.has(rows[0].status)) return null;
          const { grantKey, accountKey, status } = rows[0];
          if (!transition(db, grantKey, 'used')) return null;
          const debit = db.prepare(`
            UPDATE principals SET remaining = remaining - 1
            WHERE rowid = ? AND remaining IN (1, 2)`);
          if (debit.run(accountKey).changes !== 1) return null;
          const audit = db.prepare(`
            INSERT INTO audit(operation, policy_rev, outcome)
            VALUES ('CASE-STATUS/1', 7, 'used')`);
          return audit.run().changes === 1 ? status : null;
        }, checkpoint);
        if (status !== null) return Buffer.from(`STATUS ${status}\n`);
      }
    }
  } catch {
    // All unconfirmed outcomes share one negative frame.
  }
  return Buffer.from('UNAVAILABLE\n');
}

export function stop(path, binding, grant, clock) {
  if (!identifier(grant)) return false;
  try {
    return decide(path, binding, clock, (db, context) => {
      const rows = db.prepare(`SELECT g.rowid AS grantKey ${boundGrant}
        AND g.id = :grant LIMIT 2`).all({ ...context, grant });
      return rows.length === 1 && transition(db, rows[0].grantKey, 'stopped') ? true : null;
    }) === true;
  } catch {
    return false;
  }
}
