// Run with just this file, service.mjs and store.sql, outside the repository.
import { release, stop } from './service.mjs'
import { DatabaseSync } from 'node:sqlite'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const dir = mkdtempSync(join(tmpdir(), 'ccs18-'))
const path = join(dir, 'fixture.db')
const db = new DatabaseSync(path)
try {
  db.exec(readFileSync(new URL('store.sql', import.meta.url), 'utf8'))
  const bound = { session: 's1', channel: 'd1' }
  const other = { session: 's4', channel: 'd4' }
  const frame = Buffer.from('CCS/0.1 CASE-STATUS/1 C-0001\n')
  const refused = Buffer.from('UNAVAILABLE\n')
  const now = () => 120
  assert.deepEqual(release(path, { ...bound, channel: 'd4' }, frame, now), refused)
  assert.deepEqual(release(path, bound, frame, now), Buffer.from('STATUS IN_REVIEW\n'))
  assert.deepEqual(release(path, bound, frame, now), refused)
  assert.equal(stop(path, other, 'g4', now), true)
  assert.deepEqual(release(path, other, frame, now), refused)
  assert.equal(db.prepare("SELECT remaining FROM principals WHERE agency='N' AND resident='R1'").get().remaining, 1)
  assert.equal(db.prepare("SELECT count(*) AS n FROM audit WHERE outcome='used'").get().n, 1)
  console.log('PASS standalone Node | binding, release, replay, stop and accounting')
} finally {
  db.close()
  rmSync(dir, { recursive: true, force: true })
}
