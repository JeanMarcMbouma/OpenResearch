// Test harness only. stdin and stdout carry synthetic test vectors, never identities.
import {caseStatus} from './client.mjs';
import {readFileSync} from 'node:fs';

const rows = JSON.parse(readFileSync(0, 'utf8'));
const results = [];
for (const [reference, reply] of rows) {
  const calls = [];
  const result = await caseStatus(reference, async bytes => {
    calls.push(bytes.toString('hex'));
    if (reply === null) throw new Error('simulated unavailable service');
    return Buffer.from(reply, 'hex');
  });
  results.push([calls, result]);
}
process.stdout.write(JSON.stringify(results));
