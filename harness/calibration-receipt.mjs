#!/usr/bin/env node
/**
 * Workgrade Detached Ed25519 CalibrationReceipt Signer & Verifier (MIT)
 *
 * Uses Node.js built-in `node:crypto` exclusively (zero external dependencies).
 * Enforces opposite-family blind judging invariants (`self_grading_violations === 0`)
 * before signing or accepting any receipt.
 */

import { createHash, generateKeyPairSync, randomUUID, sign, verify } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

/**
 * Deterministic recursive key-sorted JSON serializer for canonical signing.
 */
export function canonicalJson(value) {
  if (value === null || typeof value !== 'object') {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => canonicalJson(item)).join(',')}]`;
  }
  const keys = Object.keys(value).sort();
  const entries = keys
    .filter((key) => value[key] !== undefined)
    .map((key) => `${JSON.stringify(key)}:${canonicalJson(value[key])}`);
  return `{${entries.join(',')}}`;
}

export function sha256Hex(input) {
  const buf = typeof input === 'string' ? Buffer.from(input, 'utf8') : input;
  return createHash('sha256').update(buf).digest('hex');
}

export function generateSigningKeyPair() {
  const { publicKey, privateKey } = generateKeyPairSync('ed25519', {
    publicKeyEncoding: { type: 'spki', format: 'pem' },
    privateKeyEncoding: { type: 'pkcs8', format: 'pem' },
  });
  return {
    publicKeyPem: publicKey,
    privateKeyPem: privateKey,
    keyFingerprintSha256: sha256Hex(publicKey),
  };
}

/**
 * Validates that zero candidate models are judged by their own model family.
 */
export function validateOppositeFamilyMatrix(matrix) {
  if (!Array.isArray(matrix)) {
    throw new Error('INVALID_JUDGE_MATRIX: judge_family_matrix must be an array');
  }
  const violations = [];
  for (const row of matrix) {
    if (!row || typeof row !== 'object') {
      throw new Error('INVALID_JUDGE_MATRIX: entry must be an object');
    }
    const candidateFamily = String(row.candidate_family || '').trim().toLowerCase();
    const judgeFamilies = Array.isArray(row.judge_families)
      ? row.judge_families.map((f) => String(f || '').trim().toLowerCase()).filter(Boolean)
      : [];
    if (!candidateFamily || judgeFamilies.length === 0) {
      throw new Error(`INVALID_JUDGE_MATRIX: missing family data for ${row.candidate_model_id || 'unknown'}`);
    }
    if (judgeFamilies.includes(candidateFamily)) {
      violations.push({
        candidate_model_id: row.candidate_model_id,
        candidate_family: candidateFamily,
        judge_families: judgeFamilies,
      });
    }
  }
  return {
    valid: violations.length === 0,
    self_grading_violations: violations.length,
    violations,
  };
}

function buildSignablePayload(receiptWithoutSig) {
  const copy = { ...receiptWithoutSig };
  delete copy.signature_base64;
  return Buffer.from(canonicalJson(copy), 'utf8');
}

/**
 * Signs a detached Ed25519 CalibrationReceipt for a catalog/feed JSON payload.
 */
export function signCalibrationReceipt({
  subjectFile,
  subjectContent,
  suiteIds,
  judgeFamilyMatrix,
  humanCalibration = { status: 'pending', sample_cases: 0, cohens_kappa: null, spearman_rho: null },
  issuer = 'Workgrade Calibration Authority',
  privateKeyPem,
  publicKeyPem,
  issuedAt = new Date().toISOString(),
  receiptId = `wg-rcpt-${randomUUID()}`,
}) {
  if (!privateKeyPem || !publicKeyPem) {
    throw new Error('MISSING_KEYPAIR: privateKeyPem and publicKeyPem are required');
  }
  if (!Array.isArray(suiteIds) || suiteIds.length === 0) {
    throw new Error('MISSING_SUITE_IDS: at least one suite_id is required');
  }

  const matrixCheck = validateOppositeFamilyMatrix(judgeFamilyMatrix);
  if (!matrixCheck.valid) {
    const err = new Error(
      `SELF_GRADING_FORBIDDEN: detected ${matrixCheck.self_grading_violations} self-family grading violation(s)`,
    );
    err.code = 'SELF_GRADING_FORBIDDEN';
    err.violations = matrixCheck.violations;
    throw err;
  }

  const subjectSha256 = sha256Hex(subjectContent);
  const unsignedReceipt = {
    receipt_version: 'workgrade-calibration-receipt/v1',
    receipt_id: receiptId,
    issued_at: issuedAt,
    issuer,
    subject_file: subjectFile,
    subject_sha256: subjectSha256,
    suite_ids: [...suiteIds],
    judge_family_matrix: judgeFamilyMatrix,
    self_grading_violations: 0,
    human_calibration: humanCalibration,
    algorithm: 'Ed25519',
    key_fingerprint_sha256: sha256Hex(publicKeyPem),
    public_key_pem: publicKeyPem,
  };

  const payload = buildSignablePayload(unsignedReceipt);
  const signature = sign(null, payload, privateKeyPem);

  return {
    ...unsignedReceipt,
    signature_base64: signature.toString('base64'),
  };
}

/**
 * Verifies a detached Ed25519 CalibrationReceipt (signature, digest, and opposite-family rules).
 */
export function verifyCalibrationReceipt(receipt, { subjectContent = null, expectedPublicKeyPem = null } = {}) {
  const errors = [];

  if (!receipt || typeof receipt !== 'object') {
    return { valid: false, errors: ['Receipt must be an object'] };
  }
  if (receipt.receipt_version !== 'workgrade-calibration-receipt/v1') {
    errors.push(`Unsupported receipt_version: ${receipt.receipt_version}`);
  }
  if (receipt.algorithm !== 'Ed25519') {
    errors.push(`Unsupported algorithm: ${receipt.algorithm}`);
  }
  if (receipt.self_grading_violations !== 0) {
    errors.push(`self_grading_violations must be 0, got ${receipt.self_grading_violations}`);
  }

  try {
    const matrixCheck = validateOppositeFamilyMatrix(receipt.judge_family_matrix);
    if (!matrixCheck.valid) {
      errors.push(`Opposite-family violation(s): ${JSON.stringify(matrixCheck.violations)}`);
    }
  } catch (err) {
    errors.push(err.message);
  }

  const publicKeyPem = expectedPublicKeyPem || receipt.public_key_pem;
  if (!publicKeyPem) {
    errors.push('Missing public_key_pem');
  } else if (receipt.key_fingerprint_sha256 && sha256Hex(publicKeyPem) !== receipt.key_fingerprint_sha256) {
    errors.push('public_key_pem fingerprint mismatch');
  }

  if (subjectContent !== null) {
    const actualSha = sha256Hex(subjectContent);
    if (actualSha !== receipt.subject_sha256) {
      errors.push(`Subject SHA-256 mismatch: expected ${receipt.subject_sha256}, got ${actualSha}`);
    }
  }

  if (!receipt.signature_base64 || typeof receipt.signature_base64 !== 'string') {
    errors.push('Missing signature_base64');
  } else if (publicKeyPem) {
    try {
      const payload = buildSignablePayload(receipt);
      const sigBuf = Buffer.from(receipt.signature_base64, 'base64');
      const sigOk = verify(null, payload, publicKeyPem, sigBuf);
      if (!sigOk) {
        errors.push('Ed25519 signature verification failed');
      }
    } catch (err) {
      errors.push(`Ed25519 verification error: ${err.message}`);
    }
  }

  return {
    valid: errors.length === 0,
    errors,
    receipt_id: receipt.receipt_id || null,
    subject_sha256: receipt.subject_sha256 || null,
    self_grading_violations: receipt.self_grading_violations ?? null,
  };
}

function runCli() {
  const args = process.argv.slice(2);
  const cmd = args[0];
  if (cmd === 'verify' && args[1]) {
    const receipt = JSON.parse(readFileSync(args[1], 'utf8'));
    const subjectContent = args[2] ? readFileSync(args[2], 'utf8') : null;
    const result = verifyCalibrationReceipt(receipt, { subjectContent });
    process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
    process.exitCode = result.valid ? 0 : 1;
    return;
  }
  process.stderr.write('Usage: node harness/calibration-receipt.mjs verify <receipt.json> [subject.json]\n');
  process.exitCode = 2;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  runCli();
}
