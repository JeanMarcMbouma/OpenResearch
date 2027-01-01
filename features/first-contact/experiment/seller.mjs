// One disposable seller process interface. Inputs represent trusted local test controls.
import {createPublicKey, generateKeyPairSync, sign, verify} from 'node:crypto';
import {createInterface} from 'node:readline';

const hex = (s, n) => typeof s === 'string' && s.length === n && /^[0-9a-f]+$/.test(s);
const bytes = (...fields) => Buffer.from(JSON.stringify(fields));
let secret, label, terms, state, age;
function local(x) {
  switch (x.op) {
    case 'new': {
      const pair = generateKeyPairSync('ed25519');
      secret = pair.privateKey;
      label = Buffer.from(pair.publicKey.export({format:'jwk'}).x, 'base64url').toString('hex');
      terms = undefined;
      age = 0;
      state = 'waiting';
      return label;
    }
    case 'advance':
      if (!Number.isSafeInteger(x.seconds) || x.seconds < 0) throw Error();
      age += x.seconds;
      if ((age >= 300 && ['waiting','ready'].includes(state)) ||
          (state === 'confirmed' && age >= 60)) state = 'expired';
      return state;
    case 'leave':
      secret = terms = undefined;
      state = 'left';
      return state;
    case 'ready': {
      if (state !== 'waiting') return null;
      state = 'stopped';
      const t = x.terms;
      // The buyer card (key, enquiry and inbox) must come from a direct local observation.
      if (x.confirm !== true || !Array.isArray(t) || t.length !== 11 ||
          t[0] !== 'fc-lab-1' || t[1] !== 'buyer' || !hex(t[2],64) ||
          t[3] !== 'seller' || t[4] !== label || !hex(t[5],32) ||
          typeof t[6] !== 'string' || !t[6].startsWith('local/') || !hex(t[6].slice(6),32) ||
          t[7] !== 'blue-mug' || t[8] !== 'quote-GBP' || t[9] !== '1' || t[10] !== '60' ||
          JSON.stringify(x.observed) !== JSON.stringify([t[2],t[5],t[6]])) return null;
      terms = t;
      state = 'ready';
      return sign(null, bytes('ready', terms), secret).toString('hex');
    }
    case 'open': {
      if (state !== 'ready') return false;
      state = 'stopped';
      if (!hex(x.receipt,128)) return false;
      const key = createPublicKey({format:'jwk', key:{kty:'OKP',crv:'Ed25519',
        x:Buffer.from(terms[2],'hex').toString('base64url')}});
      if (!verify(null, bytes('open', terms), key, Buffer.from(x.receipt,'hex'))) return false;
      age = 0;
      state = 'confirmed';
      return true;
    }
    case 'send': {
      if (state !== 'confirmed' || x.confirm !== true ||
          !Number.isInteger(x.pence) || x.pence < 1 || x.pence > 999999) return null;
      const proof = sign(null, bytes('price', terms, String(x.pence)), secret);
      state = 'sent';
      secret = terms = undefined;
      return [x.pence, proof.toString('hex')];
    }
    default: throw Error();
  }
}
for await (const line of createInterface({input:process.stdin})) {
  try { console.log(JSON.stringify(local(JSON.parse(line)))); }
  catch { state = 'stopped'; console.log('null'); }
  if (['expired', 'stopped'].includes(state)) secret = terms = undefined;
}
