// Independent, offline verifier for the fixed Phase 25 checkpoint profile.
// The harness supplies trusted pins and a locally outstanding recovery request.
import { createHash, createPublicKey, verify } from 'node:crypto';
import { readFileSync } from 'node:fs';

const names = ['A', 'B', 'C', 'D', 'R', 'S', 'X', 'Y', 'Z', 'p', 'q'];
const voters = new Set(['A', 'B', 'C', 'D']);
const readers = new Set(['R', 'S']);
const tuple = (x, n) => Array.isArray(x) && x.length === n;
const number = (x, min = 0) => Number.isSafeInteger(x) && x >= min && x <= 2147483647;
const hex32 = x => typeof x === 'string' && /^[0-9a-f]{64}$/.test(x);
// Only pins is a map. Its entries are sorted explicitly below. All other
// signed values are validated arrays, ASCII strings and bounded integers.
const encode = x => JSON.stringify(x);
const digest = x => createHash('sha256').update(encode(x)).digest('hex');

function signed(key, role, payload, signature) {
  if (typeof signature !== 'string' || !/^[0-9a-f]{128}$/.test(signature)) return false;
  const publicKey = createPublicKey({
    key: Buffer.from('302a300506032b6570032100' + key, 'hex'),
    format: 'der', type: 'spki',
  });
  return verify(null, Buffer.from(encode(['CCS25', role, payload])),
                publicKey, Buffer.from(signature, 'hex'));
}

function validLast(row) {
  if (!tuple(row, 3) || !number(row[0])) return false;
  const [n, hash, outcome] = row;
  if (n === 0) return hash === '-' && outcome === 'none';
  return hex32(hash) && ['used', 'stopped', 'denied'].includes(outcome);
}

function validState(state, command) {
  if (!tuple(state, 9)) return false;
  const [root, position, head, policy, frozen, readerState, grants, budgets, last] = state;
  if (root !== command[0] || !number(position, 1) || !hex32(head) ||
      ![1, 2].includes(policy) || ![0, 1].includes(frozen)) return false;
  if (!tuple(readerState, 4) || readerState[0] !== command[1] ||
      readerState[1] !== command[2] || readerState[2] !== command[3] ||
      readerState[3] !== digest(command)) return false;
  if (!tuple(grants, 3) ||
      !grants.every(g => ['open', 'used', 'stopped'].includes(g))) return false;
  const used = i => Number(grants[i] === 'used');
  if (!tuple(budgets, 2) || !budgets.every(n => number(n)) ||
      budgets[0] !== 1 - used(0) - used(2) || budgets[1] !== 1 - used(1)) return false;
  return tuple(last, 2) && last.every(validLast) &&
      last[0][0] + last[1][0] + command[3] <= position;
}

function valid(input) {
  if (!tuple(input, 3)) return false;
  const [pins, expected, certificate] = input;
  if (!pins || typeof pins !== 'object' || Array.isArray(pins) ||
      Object.keys(pins).length !== names.length ||
      !names.every(n => Object.hasOwn(pins, n) && hex32(pins[n])) ||
      new Set(Object.values(pins)).size !== names.length) return false;
  const sorted = Object.fromEntries(names.map(n => [n, pins[n]]));
  if (!tuple(certificate, 3)) return false;
  const [state, request, votes] = certificate;
  if (!tuple(request, 2) || !tuple(request[0], 7) ||
      encode(request) !== encode(expected)) return false;
  const [command, signature] = request;
  const [root, reader, generation, sequence, challenge, recipient, nonce] = command;
  if (root !== digest(['agency25', sorted]) || !readers.has(reader) ||
      !number(generation, 1) || generation !== (reader === 'R' ? 1 : 2) || !number(sequence, 1) ||
      ![challenge, recipient, nonce].every(hex32)) return false;
  if (!validState(state, command) || !signed(pins[reader], 'request', command, signature))
    return false;
  if (!tuple(votes, 3) && !tuple(votes, 4)) return false;
  const seen = new Set();
  for (const vote of votes) {
    if (!tuple(vote, 2)) return false;
    const [seat, proof] = vote;
    if (!voters.has(seat) || seen.has(seat) ||
        !signed(pins[seat], 'checkpoint', [state, request], proof)) return false;
    seen.add(seat);
  }
  return true;
}

// Reject floating-point encodings even if JavaScript rounds them to integers.
const batch = JSON.parse(readFileSync(0, 'utf8'), (_, value, context) =>
  typeof value === 'number' && !/^(0|[1-9][0-9]*)$/.test(context.source) ? null : value);
if (!Array.isArray(batch)) throw new TypeError('Expected an array of test vectors');
process.stdout.write(JSON.stringify(batch.map(item => {
  try { return valid(item); } catch { return false; }
})) + '\n');
