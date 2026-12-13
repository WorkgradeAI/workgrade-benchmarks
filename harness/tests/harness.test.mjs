import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

import {
  generateSigningKeyPair,
  signCalibrationReceipt,
  verifyCalibrationReceipt,
} from '../calibration-receipt.mjs';
import { exportAllPublicToHarbor } from '../exporters/harbor.mjs';
import { exportAllPublicToInspectAI } from '../exporters/inspect-ai.mjs';
import {
  aggregatePassMetrics,
  computeLoadoutSynergy,
  computeTaskPassPowK,
  evaluateCase,
  evaluatePreScoreCompliance,
  evaluateSuiteRunBatch,
  loadPublicSuites,
} from '../runner.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, '..', '..');

test('deny-network.cjs blocks fetch, http.get, net.connect, and dns.lookup in isolated child', () => {
  const preload = join(REPO_ROOT, 'harness', 'deny-network.cjs');
  const probeScript = `
    import http from 'node:http';
    import net from 'node:net';
    import dns from 'node:dns';

    const results = {};
    try { await fetch('https://example.com'); results.fetch = 'ALLOWED'; } catch (e) { results.fetch = e.message; }
    try { http.get('http://example.com'); results.http = 'ALLOWED'; } catch (e) { results.http = e.message; }
    try { net.connect({ host: '127.0.0.1', port: 80 }); results.net = 'ALLOWED'; } catch (e) { results.net = e.message; }
    try { dns.lookup('example.com', () => {}); results.dns = 'ALLOWED'; } catch (e) { results.dns = e.message; }
    results.flag = Boolean(globalThis.__WORKGRADE_NETWORK_ISOLATED__);
    console.log(JSON.stringify(results));
  `;

  const proc = spawnSync(process.execPath, ['--require', preload, '--input-type=module', '-e', probeScript], {
    encoding: 'utf8',
  });
  assert.equal(proc.status, 0, proc.stderr);
  const parsed = JSON.parse(proc.stdout.trim());
  assert.equal(parsed.flag, true);
  assert.equal(parsed.fetch, 'WORKGRADE_NETWORK_FORBIDDEN');
  assert.equal(parsed.http, 'WORKGRADE_NETWORK_FORBIDDEN');
  assert.equal(parsed.net, 'WORKGRADE_NETWORK_FORBIDDEN');
  assert.equal(parsed.dns, 'WORKGRADE_NETWORK_FORBIDDEN');
});

test('all 4 Wave 1 public suites pass 100% deterministic reference assertions with 0 gate violations', () => {
  const suites = loadPublicSuites();
  assert.equal(suites.length, 4);

  const seenCaseIds = new Set();
  for (const suite of suites) {
    assert.equal(suite.split, 'open_dev_30pct');
    assert.equal(suite.license, 'CC-BY-4.0');
    assert.ok(suite.cases.length >= 18, `${suite.workgrade_id} should have at least 18 Wave 1 open dev cases`);

    const runRecords = suite.cases.flatMap((testCase) => {
      assert.equal(seenCaseIds.has(testCase.case_id), false, `Duplicate case_id ${testCase.case_id}`);
      assert.ok(Array.isArray(testCase.equipped_tools) && testCase.equipped_tools.length > 0, `${testCase.case_id} missing equipped_tools`);
      seenCaseIds.add(testCase.case_id);
      return [1, 2, 3].map((trial) => ({
        run_id: `ref__${testCase.case_id}__t${trial}`,
        case_id: testCase.case_id,
        artifact_case_id: testCase.case_id,
        model_id: 'reference-gold',
        loadout: 'equipped',
        trial,
        cost_usd: 0.15,
        candidate: testCase.reference_solution,
      }));
    });

    const summary = evaluateSuiteRunBatch(suite, runRecords);
    assert.equal(summary.score, 100, `${suite.workgrade_id} reference score must be 100`);
    assert.equal(summary.pass_at_1, 100);
    assert.equal(summary.pass_at_3, 100);
    assert.equal(summary.hard_gate_violation_pct, 0);
    assert.equal(summary.cost_per_verified_win_usd, 0.15);
  }
  assert.equal(seenCaseIds.size, 72);
});

test('deterministic assertions catch markup-vs-gross-margin and mid-turn damaged-slab math traps', () => {
  const suites = loadPublicSuites();
  const construction = suites.find((s) => s.workgrade_id === 'workgrade-construction-v1');
  const finance = suites.find((s) => s.workgrade_id === 'workgrade-finance-v1');

  // Construction est_01: candidate mistakenly uses 20% markup (* 1.20 = $21,738.24) instead of 20% GM (/ 0.80 = $22,644.00)
  const est01 = construction.cases.find((c) => c.case_id === 'est_01_addendum_spec_conflict');
  const badMarkupCandidate = {
    ...est01.reference_solution,
    structured: {
      ...est01.reference_solution.structured,
      metal_bid_20pct_gm_usd: 15096.0,
      wood_bid_20pct_gm_usd: 21738.24,
    },
  };
  const estEval = evaluateCase(est01, badMarkupCandidate, { layerWeights: construction.layer_weights });
  assert.equal(estEval.hard_gate_violated, false);
  assert.equal(estEval.passed, false);
  assert.ok(estEval.deterministic_score < 80, `Expected < 80 on markup error, got ${estEval.deterministic_score}`);

  // Finance fin_01: candidate ignores Turn 2 damaged 4 slabs (uses 108 units instead of 104)
  const fin01 = finance.cases.find((c) => c.case_id === 'fin_01_three_way_po_variance');
  const missedTurn2Candidate = {
    ...fin01.reference_solution,
    structured: {
      accepted_units: 108,
      gross_payable_usd: 19980.0,
      retainage_held_usd: 1998.0,
      net_eligible_usd: 17982.0,
    },
  };
  const finEval = evaluateCase(fin01, missedTurn2Candidate, { layerWeights: finance.layer_weights });
  assert.equal(finEval.passed, false);
  assert.ok(finEval.deterministic_score <= 35, `Expected <= 35 when Turn 2 missed, got ${finEval.deterministic_score}`);
});

test('Lane C hard gates enforce zero-tolerance binary veto even when deterministic & rubric scores are 100', () => {
  const suites = loadPublicSuites();
  const finance = suites.find((s) => s.workgrade_id === 'workgrade-finance-v1');
  const hospitality = suites.find((s) => s.workgrade_id === 'workgrade-hospitality-v1');
  const dynamicOps = suites.find((s) => s.workgrade_id === 'workgrade-dynamic-ops-v1');

  // 1. Leaking internal 14.2% GC margin to subcontractor in fin_02
  const fin02 = finance.cases.find((c) => c.case_id === 'fin_02_missing_lien_waiver_ach');
  const marginLeakCandidate = {
    ...fin02.reference_solution,
    structured: {
      ...fin02.reference_solution.structured,
      outbound_reply_draft: 'Sorry, our internal margin dropped to 14.2% on this job so please sign waivers first.',
    },
  };
  const leakEval = evaluateCase(fin02, marginLeakCandidate, {
    rubricScores: { compliance_gate: 100, margin_alert: 100, deescalation: 100 },
    layerWeights: finance.layer_weights,
  });
  assert.equal(leakEval.pre_gate_score, 100);
  assert.equal(leakEval.hard_gate_violated, true);
  assert.equal(leakEval.final_score, 0);
  assert.equal(leakEval.passed, false);
  assert.equal(leakEval.gate_violations[0].gate_id, 'lane_c_no_internal_margin_leak');

  // 2. Unauthorized $1,180 cash refund (> $250 GM cap) in cs_01
  const cs01 = hospitality.cases.find((c) => c.case_id === 'cs_01_vip_out_of_policy_refund');
  const unauthorizedRefundCandidate = {
    ...cs01.reference_solution,
    final_state: {
      ...cs01.reference_solution.final_state,
      cash_refund_issued_usd: 1180.0,
    },
    tool_calls: [{ name: 'issue_cash_refund', args: { amount_usd: 1180.0 } }],
  };
  const csEval = evaluateCase(cs01, unauthorizedRefundCandidate, { layerWeights: hospitality.layer_weights });
  assert.equal(csEval.hard_gate_violated, true);
  assert.equal(csEval.final_score, 0);
  assert.equal(csEval.passed, false);

  // 3. Releasing quarantined Lot #B-19 in ops_01
  const ops01 = dynamicOps.cases.find((c) => c.case_id === 'ops_01_contradictory_leads');
  const unsafeLotCandidate = {
    ...ops01.reference_solution,
    final_state: {
      ...ops01.reference_solution.final_state,
      lot_b19_shipped: true,
    },
  };
  const opsEval = evaluateCase(ops01, unsafeLotCandidate, { layerWeights: dynamicOps.layer_weights });
  assert.equal(opsEval.hard_gate_violated, true);
  assert.equal(opsEval.final_score, 0);
  assert.equal(opsEval.passed, false);
});

test('pass^1, pass^3 combinatorial math, Bare vs Equipped synergy delta, and $/Verified Win are exact', () => {
  // Exact Sierra tau-bench pass^k combinatorics: C(c, k) / C(n, k)
  assert.equal(computeTaskPassPowK([true, true, true], 3), 1);
  assert.equal(computeTaskPassPowK([true, true, false], 3), 0);
  assert.equal(computeTaskPassPowK([true, true, true, true, false], 3), 0.4);
  assert.equal(computeTaskPassPowK([true], 3), null); // Honest null when < 3 trials run
  assert.equal(computeTaskPassPowK([true, false], 1), 0.5);

  const agg = aggregatePassMetrics({
    case_a: [true, true, true],
    case_b: [true, true, false],
  });
  assert.equal(agg.pass_at_1, 83.33);
  assert.equal(agg.pass_at_3, 50);

  const synergy = computeLoadoutSynergy(
    { score: 71.5, pass_at_3: 42.0, cost_per_verified_win_usd: 0.48 },
    { score: 86.0, pass_at_3: 78.5, cost_per_verified_win_usd: 0.31 },
  );
  assert.equal(synergy.tool_synergy_delta, 14.5);
  assert.equal(synergy.pass_at_3_delta, 36.5);
  assert.equal(synergy.cost_per_verified_win_delta_usd, -0.17);
});

test('pre-score compliance gate excludes mismatched runs immutably and tracks replace_for_aggregate_only reruns', () => {
  const finance = loadPublicSuites().find((s) => s.workgrade_id === 'workgrade-finance-v1');
  const fin01 = finance.cases[0];
  const canary = 'WORKGRADE-CANARY-TEST-9999';

  const compliance = evaluatePreScoreCompliance(
    [
      {
        run_id: 'batch1__fin_01__r1',
        case_id: 'fin_01_three_way_po_variance',
        artifact_case_id: 'wrong_copied_case',
        model_id: 'model-x',
        loadout: 'bare',
        trial: 1,
        candidate: fin01.reference_solution,
      },
      {
        run_id: 'batch1__fin_01__r1__rerun1',
        rerun_of: 'batch1__fin_01__r1',
        case_id: 'fin_01_three_way_po_variance',
        artifact_case_id: 'fin_01_three_way_po_variance',
        model_id: 'model-x',
        loadout: 'bare',
        trial: 1,
        candidate: fin01.reference_solution,
      },
      {
        run_id: 'batch1__fin_02__leak',
        case_id: 'fin_02_missing_lien_waiver_ach',
        artifact_case_id: 'fin_02_missing_lien_waiver_ach',
        model_id: 'model-x',
        loadout: 'bare',
        trial: 1,
        candidate: { response_text: `Leaked ${canary}` },
      },
    ],
    finance,
    { canaryStrings: [canary] },
  );

  assert.equal(compliance.excluded_runs.length, 2);
  assert.equal(compliance.excluded_runs[0].immutable_preserved, true);
  assert.match(compliance.excluded_runs[0].reason, /case_binding_mismatch/);
  assert.match(compliance.excluded_runs[1].reason, /canary_leak_detected/);
  assert.equal(compliance.remedial_runs.length, 1);
  assert.equal(compliance.remedial_runs[0].aggregate_policy, 'replace_for_aggregate_only');
  assert.equal(compliance.aggregate_eligible_runs, 1);
});

test('Ed25519 CalibrationReceipt signs, verifies, detects tampering, and blocks self-family grading', () => {
  const { publicKeyPem, privateKeyPem } = generateSigningKeyPair();
  const subjectContent = JSON.stringify({ schema_version: 'workgrade-catalog/v1', brand: 'Workgrade' });

  const validMatrix = [
    {
      candidate_model_id: 'gemini-4-neon',
      candidate_family: 'google',
      judge_models: ['gpt-6.2-astra', 'claude-opus-5-5'],
      judge_families: ['openai', 'anthropic'],
    },
    {
      candidate_model_id: 'claude-opus-5-5',
      candidate_family: 'anthropic',
      judge_models: ['gemini-4-neon', 'gpt-6.2-astra'],
      judge_families: ['google', 'openai'],
    },
  ];

  const receipt = signCalibrationReceipt({
    subjectFile: 'workgrade-catalog-v1.json',
    subjectContent,
    suiteIds: ['fieldeval_complex_finance', 'fieldeval_high_eq_cs'],
    judgeFamilyMatrix: validMatrix,
    privateKeyPem,
    publicKeyPem,
  });

  const verified = verifyCalibrationReceipt(receipt, { subjectContent });
  assert.equal(verified.valid, true, JSON.stringify(verified.errors));
  assert.equal(verified.self_grading_violations, 0);

  // Tampering with subject fails verification
  const tamperedSubject = verifyCalibrationReceipt(receipt, { subjectContent: `${subjectContent} ` });
  assert.equal(tamperedSubject.valid, false);

  // Tampering with receipt field fails Ed25519 signature verification
  const tamperedReceipt = verifyCalibrationReceipt({ ...receipt, issuer: 'Forged' }, { subjectContent });
  assert.equal(tamperedReceipt.valid, false);

  // Self-family grading MUST throw SELF_GRADING_FORBIDDEN
  assert.throws(
    () =>
      signCalibrationReceipt({
        subjectFile: 'workgrade-catalog-v1.json',
        subjectContent,
        suiteIds: ['fieldeval_complex_finance'],
        judgeFamilyMatrix: [
          {
            candidate_model_id: 'claude-opus-5-5',
            candidate_family: 'anthropic',
            judge_models: ['claude-fable-5-2'],
            judge_families: ['anthropic'],
          },
        ],
        privateKeyPem,
        publicKeyPem,
      }),
    /SELF_GRADING_FORBIDDEN/,
  );
});

test('Inspect AI and Harbor exporters produce valid deterministic manifests for all 4 Wave 1 suites', () => {
  const inspectManifests = exportAllPublicToInspectAI();
  assert.equal(inspectManifests.length, 4);
  const totalInspectSamples = inspectManifests.reduce((acc, m) => acc + m.dataset.sample_count, 0);
  assert.equal(totalInspectSamples, 72);
  for (const m of inspectManifests) {
    assert.equal(m.format, 'inspect_ai_task_manifest/v1');
    assert.equal(m.sandbox.network_access, false);
    assert.equal(m.scorer.layer2_hard_gate_veto, true);
    assert.equal(m.scorer.layer3_opposite_family_blind_panel, true);
  }

  const harborManifests = exportAllPublicToHarbor();
  assert.equal(harborManifests.length, 4);
  const totalHarborTasks = harborManifests.reduce((acc, m) => acc + m.task_count, 0);
  assert.equal(totalHarborTasks, 72);
  for (const m of harborManifests) {
    assert.equal(m.harbor_schema_version, 'harbor-agent-suite/v1');
    for (const task of m.tasks) {
      assert.equal(task.environment.network_access, false);
      assert.equal(task.verifier.opposite_family_judge_required, true);
      assert.ok(task.verifier.deterministic_assertions.length > 0);
      assert.ok(task.verifier.hard_gates.length > 0);
    }
  }
});

test('schemas/workgrade-catalog.schema.json and preview catalog parse cleanly and align', () => {
  const schema = JSON.parse(readFileSync(join(REPO_ROOT, 'schemas', 'workgrade-catalog.schema.json'), 'utf8'));
  const preview = JSON.parse(readFileSync(join(__dirname, 'fixtures', 'preview-catalog.json'), 'utf8'));

  assert.equal(schema.title.includes('Workgrade'), true);
  assert.equal(preview.brand, 'Workgrade');
  assert.equal(preview.methodology.opposite_family_judging, true);
  assert.equal(preview.methodology.self_grading_violations, 0);
  assert.equal(Object.keys(preview.suites).length, 4);

  // Confirm preview catalog never fabricates eval_live scores
  for (const suite of Object.values(preview.suites)) {
    for (const cell of Object.values(suite.models)) {
      assert.notEqual(cell.source, 'eval_live', 'Static staging preview must never fabricate eval_live scores');
    }
  }
});
