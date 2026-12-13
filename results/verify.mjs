// Portable Wave 1 verifier. Also runs offline with Node 22+ in the bundle directory.
export const rootFingerprint = 'd6e0a11b5a27bf0a3cad3b8fddf4ca3724785b528f224804ec0d88aa4a1105d0';
export const utf8 = (value) => new TextEncoder().encode(value);
export function canonicalJson(value) {
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) return '[' + value.map(canonicalJson).join(',') + ']';
  return (
    '{' +
    Object.keys(value)
      .sort()
      .filter((k) => value[k] !== undefined)
      .map((k) => JSON.stringify(k) + ':' + canonicalJson(value[k]))
      .join(',') +
    '}'
  );
}
const bytes = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
export async function digest(data) {
  const hash = await crypto.subtle.digest('SHA-256', typeof data === 'string' ? utf8(data) : data);
  return Array.from(new Uint8Array(hash), (n) => n.toString(16).padStart(2, '0')).join('');
}

// Four leaves in suite ID order. Parent nodes hash the two child hex digests.
export async function suiteRoot(suites) {
  const ids = Object.keys(suites).sort();
  if (ids.length !== 4) throw Error('Expected four Wave 1 suites.');
  const [a, b, c, d] = await Promise.all(ids.map((id) => digest(canonicalJson(suites[id]))));
  return digest((await digest(a + b)) + (await digest(c + d)));
}

async function verificationKey(pem) {
  const spki = bytes(pem.replace(/-----[^-]+-----|\s/g, ''));
  return crypto.subtle.importKey('spki', spki, { name: 'Ed25519' }, false, ['verify']);
}

export async function checkDirectory({ payload, signing_algorithm, signature_base64 }, pem, catalogText) {
  if (signing_algorithm !== 'Ed25519' || payload.schema_version !== 'workgrade-model-tests/v1' ||
      payload.public_key_fingerprint_sha256 !== rootFingerprint || await digest(pem) !== rootFingerprint ||
      await digest(catalogText) !== payload.catalog_sha256) return false;
  const key = await verificationKey(pem);
  return crypto.subtle.verify('Ed25519', key, bytes(signature_base64), utf8(canonicalJson(payload)));
}

export async function checkBundle({ receipt, pem, catalogText, incidentsText }, altered = false) {
  const { payload } = receipt;
  const catalog = JSON.parse(catalogText);
  const key = await verificationKey(pem);
  const data = utf8(canonicalJson(payload));
  if (altered) data[0] ^= 1;
  const signature = await crypto.subtle.verify('Ed25519', key, bytes(receipt.signature_base64), data);
  const fingerprint = await digest(pem);
  const checks = {
    signature,
    root:
      fingerprint === rootFingerprint &&
      fingerprint === receipt.public_key_fingerprint_sha256 &&
      receipt.public_key_pem === pem,
    payload:
      (await digest(data)) === receipt.signed_payload_sha256 &&
      payload.schema_version === 'workgrade-public-attestation/v1',
    catalog: (await digest(catalogText)) === payload.catalog_sha256,
    incidents: (await digest(incidentsText)) === payload.incidents_sha256,
    merkle: (await suiteRoot(catalog.suites)) === payload.suites_merkle_root,
    independent:
      payload.methodology.self_grading_violations === 0 &&
      Object.entries(payload.judge_family_matrix).every(
        ([family, pair]) =>
          Object.keys(pair).length === 2 && Object.keys(pair).every((j) => !j.endsWith('(' + family + ')')),
      ),
  };
  return { ...checks, valid: Object.values(checks).every(Boolean) };
}

export async function readBundle(read) {
  const [json, pem, catalogText, incidentsText] = await Promise.all(
    ['receipt-latest.json', 'public-key.pem', 'catalog.json', 'incidents.json'].map(read),
  );
  return { receipt: JSON.parse(json), pem, catalogText, incidentsText };
}

if (typeof process !== 'undefined' && process.argv[1]?.endsWith('/verify.mjs')) {
  const { readFile } = await import('node:fs/promises');
  const result = await checkBundle(await readBundle((name) => readFile(name, 'utf8')));
  console.log(result);
  if (!result.valid) process.exitCode = 1;
}
