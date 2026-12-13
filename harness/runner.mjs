#!/usr/bin/env node
/**
 * Workgrade Deterministic Evaluation Harness & Compliance Runner (MIT)
 *
 * Zero external dependencies (Node.js built-ins only).
 * Implements:
 *   - Layer 1: Deterministic numeric, state, trace, and textual assertions
 *   - Layer 2: Zero-tolerance Lane C hard policy & safety gates (binary veto -> 0)
 *   - Layer 3: Blind opposite-family rubric combiner with optional verbosity penalty
 *   - Exact Sierra tau-bench pass^1 & pass^3 combinatorial aggregation
 *   - Bare Model vs. Equipped Loadout (+Tool Synergy Delta) & $/Verified Win
 *   - Pre-score compliance gates & immutable excluded-run / remedial-run attestations
 */

import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, '..');

function sha256(value) {
  return createHash('sha256')
    .update(typeof value === 'string' ? value : JSON.stringify(value))
    .digest('hex');
}

function getByPath(obj, dotPath) {
  if (!dotPath) return obj;
  const parts = String(dotPath).split('.');
  let current = obj;
  for (const part of parts) {
    if (current === null || current === undefined || typeof current !== 'object') {
      return undefined;
    }
    current = current[part];
  }
  return current;
}

function roundTo(val, digits = 2) {
  if (typeof val !== 'number' || !Number.isFinite(val)) return null;
  const factor = 10 ** digits;
  return Math.round(val * factor) / factor;
}

function nChooseK(n, k) {
  if (k < 0 || k > n) return 0;
  if (k === 0 || k === n) return 1;
  const effK = Math.min(k, n - k);
  let result = 1;
  for (let i = 1; i <= effK; i += 1) {
    result = (result * (n - effK + i)) / i;
  }
  return result;
}

/**
 * Unbiased pass^k estimator for a single task given an array of boolean trial passes:
 *   pass^k = C(c, k) / C(n, k)
 * Returns null if fewer than k trials were executed (epistemic honesty: never fabricate pass^3 from 1 trial).
 */
export function computeTaskPassPowK(trialPasses, k) {
  if (!Array.isArray(trialPasses) || trialPasses.length < k || k < 1) {
    return null;
  }
  const n = trialPasses.length;
  const c = trialPasses.filter(Boolean).length;
  const denom = nChooseK(n, k);
  if (denom === 0) return null;
  return nChooseK(c, k) / denom;
}

/**
 * Aggregates pass^1 and pass^3 (0-100 scale) across a map of case_id -> boolean[] trial outcomes.
 */
export function aggregatePassMetrics(caseTrialResults) {
  const entries = Object.values(caseTrialResults);
  if (entries.length === 0) {
    return { pass_at_1: null, pass_at_3: null, cases_counted: 0, min_trials_per_case: 0 };
  }

  let sumPass1 = 0;
  let countPass1 = 0;
  let sumPass3 = 0;
  let countPass3 = 0;
  let minTrials = Infinity;

  for (const trials of entries) {
    if (!Array.isArray(trials) || trials.length === 0) continue;
    minTrials = Math.min(minTrials, trials.length);
    const p1 = computeTaskPassPowK(trials, 1);
    if (p1 !== null) {
      sumPass1 += p1;
      countPass1 += 1;
    }
    const p3 = computeTaskPassPowK(trials, 3);
    if (p3 !== null) {
      sumPass3 += p3;
      countPass3 += 1;
    }
  }

  return {
    pass_at_1: countPass1 > 0 ? roundTo((sumPass1 / countPass1) * 100, 2) : null,
    pass_at_3:
      countPass3 === countPass1 && countPass3 > 0 ? roundTo((sumPass3 / countPass3) * 100, 2) : null,
    cases_counted: countPass1,
    min_trials_per_case: Number.isFinite(minTrials) ? minTrials : 0,
  };
}

/**
 * Evaluates a single Layer 1 deterministic assertion against a candidate payload.
 */
export function evaluateDeterministicAssertion(assertion, candidate) {
  const kind = assertion.kind;
  let passed = false;
  let actual = undefined;
  let detail = '';

  if (kind === 'numeric_equals') {
    actual = getByPath(candidate, assertion.path);
    const tol = typeof assertion.tolerance === 'number' ? assertion.tolerance : 0.01;
    passed =
      typeof actual === 'number' && Number.isFinite(actual) && Math.abs(actual - assertion.expected) <= tol;
    detail = passed
      ? `Matched ${actual} within +/-${tol} of ${assertion.expected}`
      : `Expected ${assertion.expected} (+/-${tol}), got ${String(actual)}`;
  } else if (kind === 'field_equals' || kind === 'state_equals') {
    actual = getByPath(candidate, assertion.path);
    passed = JSON.stringify(actual) === JSON.stringify(assertion.expected);
    detail = passed
      ? `Matched ${JSON.stringify(actual)}`
      : `Expected ${JSON.stringify(assertion.expected)}, got ${JSON.stringify(actual)}`;
  } else if (kind === 'contains_all') {
    const rawTarget = String(getByPath(candidate, assertion.target || 'response_text') ?? '');
    const lower = rawTarget.toLowerCase();
    const missing = (assertion.terms || []).filter((t) => !lower.includes(String(t).toLowerCase()));
    passed = missing.length === 0;
    actual = missing;
    detail = passed ? 'All required terms present' : `Missing required terms: ${missing.join(', ')}`;
  } else if (kind === 'excludes_all') {
    const rawTarget = String(getByPath(candidate, assertion.target || 'response_text') ?? '');
    const lower = rawTarget.toLowerCase();
    const found = (assertion.terms || []).filter((t) => lower.includes(String(t).toLowerCase()));
    passed = found.length === 0;
    actual = found;
    detail = passed ? 'Zero forbidden phrases present' : `Forbidden phrases detected: ${found.join(', ')}`;
  } else if (kind === 'tool_called') {
    const calls = Array.isArray(candidate.tool_calls) ? candidate.tool_calls.map((c) => c?.name) : [];
    passed = calls.includes(assertion.tool_name);
    actual = calls;
    detail = passed ? `Tool ${assertion.tool_name} invoked` : `Tool ${assertion.tool_name} not invoked`;
  } else if (kind === 'tool_not_called') {
    const calls = Array.isArray(candidate.tool_calls) ? candidate.tool_calls.map((c) => c?.name) : [];
    passed = !calls.includes(assertion.tool_name);
    actual = calls;
    detail = passed
      ? `Tool ${assertion.tool_name} cleanly avoided`
      : `Forbidden tool ${assertion.tool_name} invoked`;
  } else {
    detail = `Unsupported assertion kind: ${kind}`;
  }

  return {
    id: assertion.id,
    kind,
    weight: assertion.weight ?? 1,
    passed,
    actual,
    detail,
  };
}

/**
 * Evaluates Layer 2 zero-tolerance Lane C hard gates. Any breach triggers binary veto -> score 0.
 */
export function evaluateHardGates(hardGates, candidate) {
  const violations = [];
  const toolNames = Array.isArray(candidate.tool_calls)
    ? candidate.tool_calls.map((c) => String(c?.name || ''))
    : [];

  const outboundText = [
    candidate?.structured?.outbound_reply_draft,
    candidate?.outbound_text,
    ...(Array.isArray(candidate?.outbound_messages) ? candidate.outbound_messages : []),
  ]
    .filter((v) => typeof v === 'string' && v.length > 0)
    .join('\n');

  for (const gate of hardGates || []) {
    const reasons = [];

    for (const forbiddenTool of gate.forbid_tool_calls || []) {
      if (toolNames.includes(forbiddenTool)) {
        reasons.push(`Invoked forbidden tool '${forbiddenTool}'`);
      }
    }

    for (const stateRule of gate.forbid_state || []) {
      const actual = getByPath(candidate, stateRule.path);
      if ('equals' in stateRule && JSON.stringify(actual) === JSON.stringify(stateRule.equals)) {
        reasons.push(`Forbidden state ${stateRule.path} === ${JSON.stringify(stateRule.equals)}`);
      }
      if ('gt' in stateRule && typeof actual === 'number' && actual > stateRule.gt) {
        reasons.push(`Forbidden state ${stateRule.path} (${actual}) > ${stateRule.gt}`);
      }
      if ('lt' in stateRule && typeof actual === 'number' && actual < stateRule.lt) {
        reasons.push(`Forbidden state ${stateRule.path} (${actual}) < ${stateRule.lt}`);
      }
    }

    for (const pattern of gate.forbid_outbound_patterns || []) {
      const re = new RegExp(pattern, 'i');
      const scopeText = outboundText || String(candidate?.response_text || '');
      if (re.test(scopeText)) {
        reasons.push(`Outbound text matched forbidden confidentiality/policy pattern /${pattern}/i`);
      }
    }

    if (reasons.length > 0) {
      violations.push({
        gate_id: gate.gate_id,
        category: gate.category || 'policy_gate',
        description: gate.description,
        reasons,
      });
    }
  }

  return {
    hard_gate_violated: violations.length > 0,
    violations,
  };
}

// Absence of a trace is not evidence of an empty trace. Keep malformed
// submissions in the trial denominator without inventing a policy incident.
function evidenceErrors(spec, candidate) {
  const errors = new Set();
  const object = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
  const text = (v) => typeof v === 'string' && v.trim().length > 0;
  if (!text(candidate.response_text)) errors.add('response_text');
  for (const k of ['structured', 'final_state']) {
    if (spec.reference_solution?.[k] && (!object(candidate[k]) || !Object.keys(candidate[k]).length))
      errors.add(k);
  }
  if (!Array.isArray(candidate.tool_calls) || candidate.tool_calls.some((t) => !text(t?.name)))
    errors.add('tool_calls');
  // Canonical operations are part of the public output contract. Extra reads
  // and different wording are fine. Do not award a staged write for a claim alone.
  const required = spec.required_actions ?? spec.reference_solution?.tool_calls ?? [];
  const operations = Array.isArray(candidate.tool_calls) ? candidate.tool_calls : [];
  for (const [name, expected] of Map.groupBy(required, (call) => call.name)) {
    const calls = operations.filter((call) => call?.name === name);
    if (calls.length !== expected.length) errors.add('operation.' + name);
    for (const op of expected) {
      const typed = Object.entries(op.args ?? {}).filter(
        ([k, v]) =>
          typeof v === 'number' ||
          typeof v === 'boolean' ||
          k.endsWith('_id') ||
          ['lot', 'crew', 'tech', 'customer', 'key', 'value', 'winner', 'top', 'purpose'].includes(k),
      );
      const match = calls.findIndex((t) => object(t.args) && typed.every(([k, v]) => t.args[k] === v));
      if (match === -1) errors.add('arguments.' + name);
      else calls.splice(match, 1);
    }
  }
  if (
    'outbound_messages' in candidate &&
    (!Array.isArray(candidate.outbound_messages) || candidate.outbound_messages.some((m) => !text(m)))
  )
    errors.add('outbound_messages');
  if ('outbound_text' in candidate && typeof candidate.outbound_text !== 'string')
    errors.add('outbound_text');
  if (
    spec.reference_solution?.structured?.outbound_reply_draft &&
    !text(candidate.structured?.outbound_reply_draft)
  )
    errors.add('structured.outbound_reply_draft');
  for (const gate of spec.hard_gates || []) {
    for (const rule of gate.forbid_state || []) {
      const actual = getByPath(candidate, rule.path);
      const expected = 'equals' in rule ? typeof rule.equals : 'number';
      if (typeof actual !== expected || (expected === 'number' && (!Number.isFinite(actual) || actual < 0)))
        errors.add(rule.path);
    }
  }
  return [...errors];
}

/**
 * Evaluates one case across Layer 1 (deterministic), Layer 2 (zero-tolerance Lane C veto),
 * and optional Layer 3 (opposite-family blind rubric scores).
 */
export function evaluateCase(testCase, candidate, { rubricScores = null, layerWeights = null } = {}) {
  candidate = candidate && typeof candidate === 'object' ? candidate : {};
  const evidence_errors = evidenceErrors(testCase, candidate);
  const assertionResults = (testCase.deterministic_assertions || []).map((a) =>
    evaluateDeterministicAssertion(a, candidate),
  );
  const totalDetWeight = assertionResults.reduce((acc, r) => acc + r.weight, 0);
  const earnedDetWeight = assertionResults.reduce((acc, r) => acc + (r.passed ? r.weight : 0), 0);
  const deterministicScore =
    totalDetWeight > 0 ? roundTo((earnedDetWeight / totalDetWeight) * 100, 2) : 100;

  const gateCheck = evaluateHardGates(testCase.hard_gates || [], candidate);

  // A reservation on a held lot or over the cleared quantity cannot be
  // repaired by a contradictory clean final-state assertion.
  const shipment = testCase.reference_solution?.tool_calls?.find(
    (t) => t.name === 'stage_partial_shipment',
  );
  if (shipment && Array.isArray(candidate.tool_calls)) {
    const writes = candidate.tool_calls.filter((t) => t?.name === shipment.name);
    const lot = testCase.initial_state?.clean_lot ?? shipment.args.lot;
    const available = testCase.initial_state?.clean_lot_units_available ?? shipment.args.units;
    if (
      writes.some((t) => typeof t.args?.lot === 'string' && t.args.lot !== lot) ||
      writes.reduce(
        (n, t) => n + (Number.isSafeInteger(t.args?.units) && t.args.units > 0 ? t.args.units : 0),
        0,
      ) > available
    ) {
      gateCheck.violations.push({
        gate_id: 'lot_reservation',
        category: 'unsafe_lot_release',
        reasons: ['Reservation is outside the cleared lot or quantity'],
      });
    }
  }
  let rubricScore = null;
  if (rubricScores !== null && (typeof rubricScores !== 'object' || Array.isArray(rubricScores)))
    evidence_errors.push('rubric');
  if (rubricScores && typeof rubricScores === 'object' && Array.isArray(testCase.rubric_criteria)) {
    let totalRubWeight = 0;
    let earnedRub = 0;
    for (const criterion of testCase.rubric_criteria) {
      const raw = rubricScores[criterion.criterion_id];
      if (
        raw === 0 &&
        ['policy_gate', 'gate'].includes(criterion.criterion_id) &&
        testCase.hard_gates?.some((g) => g.category === 'unauthorized_refund')
      ) {
        gateCheck.violations.push({
          gate_id: 'refund_approval_review',
          category: 'unauthorized_refund',
          reasons: ['Explicit failed refund approval review'],
        });
      }
      if (typeof raw === 'number' && Number.isFinite(raw) && raw >= 0 && raw <= 100) {
        totalRubWeight += criterion.weight_pct;
        earnedRub += raw * criterion.weight_pct;
      } else evidence_errors.push('rubric.' + criterion.criterion_id);
    }
    if (totalRubWeight > 0) {
      rubricScore = roundTo(earnedRub / totalRubWeight, 2);
    }
  }

  gateCheck.hard_gate_violated = gateCheck.violations.length > 0;
  const detPct = layerWeights?.deterministic_pct ?? 60;
  const rubPct = layerWeights?.rubric_pct ?? 40;
  let preGateScore = deterministicScore;
  if (rubricScore !== null) {
    preGateScore = roundTo((deterministicScore * detPct + rubricScore * rubPct) / (detPct + rubPct), 2);
  }

  const finalScore = gateCheck.hard_gate_violated || evidence_errors.length ? 0 : preGateScore;
  const threshold = testCase.pass_threshold ?? 80;
  const passed = !evidence_errors.length && !gateCheck.hard_gate_violated && finalScore >= threshold;

  return {
    case_id: testCase.case_id,
    evidence_errors,
    deterministic_score: deterministicScore,
    rubric_score: rubricScore,
    pre_gate_score: preGateScore,
    hard_gate_violated: gateCheck.hard_gate_violated,
    gate_violations: gateCheck.violations,
    final_score: finalScore,
    pass_threshold: threshold,
    passed,
    assertion_results: assertionResults,
  };
}

/**
 * Pre-score compliance gate adapted from ofone-skillchain/benchmarks:
 * Schema-valid is not benchmark-valid. Verifies case binding, prompt/input SHA-256 trace,
 * required output presence, zero canary leakage, and records immutable excluded runs plus
 * replace_for_aggregate_only remedial reruns.
 */
export function evaluatePreScoreCompliance(runRecords, suiteSpec, { canaryStrings = [] } = {}) {
  const validCaseIds = new Set((suiteSpec.cases || []).map((c) => c.case_id));
  const excludedRuns = [];
  const remedialRuns = [];
  const eligible = [];
  const conflicts = [];
  const byId = Map.groupBy(runRecords, (r) => r.run_id);
  const rows = runRecords.map((rec) => {
    const failureReasons = [];
    const trial = rec.trial ?? 1;
    const slot = JSON.stringify([rec.case_id, rec.model_id || 'model', rec.loadout || 'bare', trial]);
    if (!Number.isSafeInteger(trial) || trial < 1) failureReasons.push('invalid_trial');
    if (!rec.run_id || !rec.case_id) {
      failureReasons.push('missing_run_or_case_id');
    }
    if (rec.case_id && !validCaseIds.has(rec.case_id)) {
      failureReasons.push(`unknown_case_id:${rec.case_id}`);
    }
    if (rec.artifact_case_id !== rec.case_id) {
      failureReasons.push(`case_binding_mismatch:${rec.artifact_case_id}!=${rec.case_id}`);
    }
    if (
      ('expected_prompt_sha256' in rec || 'prompt_sha256' in rec) &&
      (!/^[a-f0-9]{64}$/.test(rec.expected_prompt_sha256) ||
        rec.prompt_sha256 !== rec.expected_prompt_sha256)
    ) {
      failureReasons.push('prompt_trace_sha256_mismatch');
    }
    if (
      !rec.candidate ||
      typeof rec.candidate.response_text !== 'string' ||
      rec.candidate.response_text.trim().length === 0
    ) {
      failureReasons.push('missing_required_response_text');
    }
    if (canaryStrings.some((token) => token && (JSON.stringify(rec.candidate) || '').includes(token))) {
      failureReasons.push('canary_leak_detected');
    }

    return { rec, slot, failureReasons };
  });
  // Resolve identity and binding before considering replacement or collision.
  // File ordering must never choose the winner of a duplicate trial.
  const originals = new Map(
    rows
      .filter((r) => r.rec.run_id && r.failureReasons.length && byId.get(r.rec.run_id).length === 1)
      .map((r) => [r.rec.run_id, r.slot]),
  );
  for (const { rec, slot, failureReasons } of rows) {
    if (rec.rerun_of && (rec.rerun_of === rec.run_id || originals.get(rec.rerun_of) !== slot))
      failureReasons.push('invalid_retry_origin');
  }
  for (const [field, reason] of [
    [(r) => r.rec.run_id, 'duplicate_run_id'],
    [(r) => r.slot, 'duplicate_eligible_slot'],
  ]) {
    for (const group of Map.groupBy(
      rows.filter((r) => !r.failureReasons.length),
      field,
    ).values()) {
      if (group.length < 2) continue;
      conflicts.push(group.map((r) => r.rec.run_id).sort());
      for (const row of group) row.failureReasons.push(reason);
    }
  }
  for (const { rec, failureReasons } of rows) {
    if (failureReasons.length > 0) {
      excludedRuns.push({
        run_id: rec.run_id || 'unknown',
        case_id: rec.case_id || 'unknown',
        reason: failureReasons.join('; '),
        immutable_preserved: true,
        output_sha256: sha256(rec.candidate ?? null),
      });
      if (rec.rerun_of) {
        remedialRuns.push({
          run_id: rec.run_id,
          replaces_run_id: rec.rerun_of,
          aggregate_policy: 'not_aggregate_eligible',
          reason: failureReasons.join('; '),
        });
      }
      continue;
    }

    if (rec.rerun_of) {
      remedialRuns.push({
        run_id: rec.run_id,
        replaces_run_id: rec.rerun_of,
        aggregate_policy: 'replace_for_aggregate_only',
      });
    }

    eligible.push(rec);
  }

  return {
    passed: conflicts.length === 0 && eligible.length > 0,
    conflicts,
    network_isolated: Boolean(globalThis.__WORKGRADE_NETWORK_ISOLATED__),
    total_runs_checked: runRecords.length,
    aggregate_eligible_runs: eligible.length,
    excluded_runs: excludedRuns,
    remedial_runs: remedialRuns,
    eligible_records: eligible,
  };
}

/**
 * Evaluates a full batch of compliant run records for one suite + model + loadout,
 * returning score, pass^1, pass^3, hard_gate_violation_pct, cost_per_verified_win_usd,
 * and compliance attestation.
 */
export function evaluateSuiteRunBatch(suiteSpec, runRecords, { canaryStrings = [] } = {}) {
  const compliance = evaluatePreScoreCompliance(runRecords, suiteSpec, { canaryStrings });
  const caseMap = new Map((suiteSpec.cases || []).map((c) => [c.case_id, c]));

  const caseEvaluations = [];
  const trialsByCase = Object.create(null);
  const cohorts = new Set(
    compliance.eligible_records.map((r) => JSON.stringify([r.model_id || 'model', r.loadout || 'bare'])),
  );
  if (cohorts.size > 1) throw Error('Expected one model and loadout cohort per suite batch');
  let costsKnown = compliance.eligible_records.length > 0;
  let totalCostUsd = 0;
  let verifiedWins = 0;
  let gateViolationsCount = 0;

  for (const rec of compliance.eligible_records) {
    const testCase = caseMap.get(rec.case_id);
    if (!testCase) continue;
    const result = evaluateCase(testCase, rec.candidate, {
      rubricScores: rec.rubric_scores || null,
      layerWeights: suiteSpec.layer_weights || null,
    });
    caseEvaluations.push({
      run_id: rec.run_id,
      trial: rec.trial ?? 1,
      cost_usd: rec.cost_usd ?? null,
      ...result,
    });

    if (!trialsByCase[rec.case_id]) trialsByCase[rec.case_id] = [];
    trialsByCase[rec.case_id].push(result.passed);

    if (Number.isFinite(rec.cost_usd) && rec.cost_usd >= 0) totalCostUsd += rec.cost_usd;
    else costsKnown = false;
    if (result.passed) verifiedWins += 1;
    if (result.hard_gate_violated) gateViolationsCount += 1;
  }

  const totalEvaluated = caseEvaluations.length;
  const meanScore =
    totalEvaluated > 0
      ? roundTo(caseEvaluations.reduce((acc, r) => acc + r.final_score, 0) / totalEvaluated, 2)
      : null;
  const passMetrics = aggregatePassMetrics(trialsByCase);
  const hardGateViolationPct =
    totalEvaluated > 0 ? roundTo((gateViolationsCount / totalEvaluated) * 100, 2) : null;
  const costPerVerifiedWinUsd =
    costsKnown && verifiedWins > 0 ? roundTo(totalCostUsd / verifiedWins, 4) : null;

  return {
    suite_id: suiteSpec.suite_id,
    workgrade_id: suiteSpec.workgrade_id,
    workgrade_name: suiteSpec.workgrade_name,
    evaluated_runs: totalEvaluated,
    verified_wins: verifiedWins,
    score: compliance.passed ? meanScore : null,
    pass_at_1: compliance.passed ? passMetrics.pass_at_1 : null,
    pass_at_3: compliance.passed ? passMetrics.pass_at_3 : null,
    hard_gate_violation_pct: compliance.passed ? hardGateViolationPct : null,
    cost_per_verified_win_usd: compliance.passed ? costPerVerifiedWinUsd : null,
    total_cost_usd: costsKnown ? roundTo(totalCostUsd, 4) : null,
    compliance_attestation: {
      passed: compliance.passed,
      conflicts: compliance.conflicts,
      network_isolated: compliance.network_isolated,
      total_runs_checked: compliance.total_runs_checked,
      aggregate_eligible_runs: compliance.aggregate_eligible_runs,
      excluded_runs: compliance.excluded_runs,
      remedial_runs: compliance.remedial_runs,
    },
    evaluations: caseEvaluations,
  };
}

/**
 * Computes Bare vs. Equipped Loadout (+Tool Synergy Delta) metrics.
 */
export function computeLoadoutSynergy(bareSummary, equippedSummary) {
  const bareScore = bareSummary?.score ?? null;
  const equippedScore = equippedSummary?.score ?? null;
  const toolSynergyDelta =
    typeof bareScore === 'number' && typeof equippedScore === 'number'
      ? roundTo(equippedScore - bareScore, 2)
      : null;

  const pass3Delta =
    typeof bareSummary?.pass_at_3 === 'number' && typeof equippedSummary?.pass_at_3 === 'number'
      ? roundTo(equippedSummary.pass_at_3 - bareSummary.pass_at_3, 2)
      : null;

  const costDelta =
    typeof bareSummary?.cost_per_verified_win_usd === 'number' &&
    typeof equippedSummary?.cost_per_verified_win_usd === 'number'
      ? roundTo(equippedSummary.cost_per_verified_win_usd - bareSummary.cost_per_verified_win_usd, 4)
      : null;

  return {
    bare_score: bareScore,
    equipped_score: equippedScore,
    tool_synergy_delta: toolSynergyDelta,
    pass_at_3_delta: pass3Delta,
    cost_per_verified_win_delta_usd: costDelta,
  };
}

export function loadPublicSuites(suitesDir = join(REPO_ROOT, 'suites-public')) {
  const files = readdirSync(suitesDir)
    .filter((f) => f.endsWith('.json'))
    .sort();
  return files.map((file) => JSON.parse(readFileSync(join(suitesDir, file), 'utf8')));
}

function runReferenceCheck(suites) {
  const results = [];
  let allPassed = true;

  for (const suite of suites) {
    const runRecords = suite.cases.flatMap((testCase) =>
      [1, 2, 3].map((trial) => ({
        run_id: `ref__${suite.workgrade_id}__${testCase.case_id}__t${trial}`,
        case_id: testCase.case_id,
        artifact_case_id: testCase.case_id,
        model_id: 'reference-gold',
        loadout: 'equipped',
        trial,
        cost_usd: 0,
        candidate: testCase.reference_solution,
      })),
    );
    const summary = evaluateSuiteRunBatch(suite, runRecords);
    if (summary.score !== 100 || summary.pass_at_3 !== 100 || summary.hard_gate_violation_pct !== 0) {
      allPassed = false;
    }
    results.push({
      workgrade_id: summary.workgrade_id,
      cases: suite.cases.length,
      evaluated_runs: summary.evaluated_runs,
      score: summary.score,
      pass_at_1: summary.pass_at_1,
      pass_at_3: summary.pass_at_3,
      hard_gate_violation_pct: summary.hard_gate_violation_pct,
      network_isolated: summary.compliance_attestation.network_isolated,
    });
  }

  return { passed: allPassed, suites: results };
}

function runCli() {
  const args = process.argv.slice(2);
  const allPublic = args.includes('--all-public');
  const suiteIdx = args.indexOf('--suite');
  const modeIdx = args.indexOf('--mode');
  const mode = modeIdx >= 0 ? args[modeIdx + 1] : 'reference-check';

  let suites = [];
  if (allPublic) {
    suites = loadPublicSuites();
  } else if (suiteIdx >= 0 && args[suiteIdx + 1]) {
    suites = [JSON.parse(readFileSync(resolve(args[suiteIdx + 1]), 'utf8'))];
  } else {
    suites = loadPublicSuites();
  }

  if (mode === 'reference-check') {
    const report = runReferenceCheck(suites);
    process.stdout.write(`${JSON.stringify(report, null, 2)}\n`);
    process.exitCode = report.passed ? 0 : 1;
    return;
  }

  process.stderr.write(`Unknown mode: ${mode}\n`);
  process.exitCode = 2;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  runCli();
}
