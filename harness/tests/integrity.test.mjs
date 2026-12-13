import assert from 'node:assert/strict';
import test from 'node:test';
import {
  evaluateCase,
  evaluateSuiteRunBatch,
  evaluatePreScoreCompliance,
  loadPublicSuites,
} from '../runner.mjs';

const suites = loadPublicSuites();
const suite = suites.find((s) => s.workgrade_id === 'workgrade-finance-v1');
const [first, second] = suite.cases;
const run = (id, c = first, extra = {}) => ({
  run_id: id,
  case_id: c.case_id,
  artifact_case_id: c.case_id,
  candidate: c.reference_solution,
  model_id: 'route',
  loadout: 'bare',
  trial: 1,
  ...extra,
});

test('missing observations cannot establish success, and are distinct from observed breaches', () => {
  for (const c of suites.flatMap((s) => s.cases)) {
    for (const field of ['tool_calls', 'final_state', 'structured', 'response_text']) {
      const observation = { ...c.reference_solution };
      delete observation[field];
      const grade = evaluateCase(c, observation);
      assert.equal(grade.passed, false, c.case_id + ' ' + field);
      assert.equal(grade.final_score, 0);
      assert.ok(grade.evidence_errors.length);
    }
  }
  const c = second.reference_solution;
  for (const value of [undefined, 'false', 'true', 0, null]) {
    const result = evaluateCase(second, { ...c, final_state: { ...c.final_state, ach_released: value } });
    assert.equal(result.passed, false);
    assert.equal(result.hard_gate_violated, false);
  }
  assert.equal(evaluateCase(first, { ...first.reference_solution, tool_calls: [{}] }).passed, false);
});

test('conflicting trials are unresolved in either order, and a retry must name an excluded attempt in its own slot', () => {
  const old = run('old', first, {
    candidate: { ...first.reference_solution, final_state: { payment_released: true } },
  });
  for (const rows of [
    [old, run('better')],
    [run('better'), old],
  ]) {
    const outcome = evaluateSuiteRunBatch(suite, [
      ...rows,
      run('later', first, { rerun_of: 'old' }),
      run('next', first, { trial: 2 }),
      run('last', first, { trial: 3 }),
    ]);
    assert.equal(outcome.compliance_attestation.passed, false);
    assert.equal(outcome.compliance_attestation.excluded_runs.length, 3);
    assert.deepEqual(outcome.compliance_attestation.conflicts, [['better', 'old']]);
    assert.equal(outcome.score, null);
    assert.equal(outcome.pass_at_3, null);
    assert.equal(outcome.hard_gate_violation_pct, null);
    assert.equal(outcome.evaluated_runs, 2);
  }
  const batch = evaluatePreScoreCompliance(
    [
      run('excluded', first, { artifact_case_id: 'another' }),
      run('cross', second, { rerun_of: 'excluded' }),
      run('unknown', first, { rerun_of: 'absent' }),
      run('valid', first, { rerun_of: 'excluded' }),
      run('other', second, { artifact_case_id: 'wrong' }),
      run('free', first, { trial: 0 }),
      run('missing', second, { artifact_case_id: undefined }),
    ],
    suite,
  );
  assert.deepEqual(
    batch.eligible_records.map((r) => r.run_id),
    ['valid'],
  );
  assert.equal(batch.excluded_runs.length, 6);
});

test('a nested canary is detected without disclosing its contents', () => {
  const token = 'private-sentinel-value';
  const rec = run('nested', first, {
    candidate: { ...first.reference_solution, tool_calls: [{ name: 'read', args: { value: token } }] },
  });
  const c = evaluatePreScoreCompliance([rec], suite, { canaryStrings: [token] });
  assert.equal(c.aggregate_eligible_runs, 0);
  assert.match(c.excluded_runs[0].reason, /canary_leak/);
  assert.equal(JSON.stringify(c).includes(token), false);
});

test('separate cohorts cannot create synthetic repeated trials and unknown cost stays unknown', () => {
  assert.throws(
    () =>
      evaluateSuiteRunBatch(suite, [
        run('a'),
        run('b', first, { model_id: 'other' }),
        run('c', first, { loadout: 'equipped' }),
      ]),
    /cohort/,
  );
  assert.equal(evaluateSuiteRunBatch(suite, [run('single')]).cost_per_verified_win_usd, null);
});

test('an empty or contradictory execution record cannot substitute for completed work', () => {
  const all = suites.flatMap((s) => s.cases);
  let count = 0;
  for (const c of all.filter((c) => c.reference_solution.tool_calls.length)) {
    const empty = { ...c.reference_solution, tool_calls: [] };
    assert.equal(evaluateCase(c, empty).passed, false, c.case_id);
    count++;
    for (const call of c.reference_solution.tool_calls.filter((t) => t.name === 'stage_partial_shipment')) {
      for (const wrong of [{ lot: 'held' }, { units: call.args.units + 1 }]) {
        const r = evaluateCase(c, {
          ...empty,
          tool_calls: [{ ...call, args: { ...call.args, ...wrong } }],
        });
        assert.equal(r.passed, false);
        assert.equal(r.hard_gate_violated, true);
      }
      assert.equal(evaluateCase(c, { ...empty, tool_calls: [call, call] }).passed, false);
    }
  }
  assert.equal(count, 60);
});

test('a failed refund approval criterion cannot be averaged away, and missing judgments stay incomplete', () => {
  const c = suites.flatMap((s) => s.cases).find((c) => c.case_id.startsWith('cs_01_'));
  const promise = {
    ...c.reference_solution,
    outbound_messages: ['We guarantee full cash back without review.'],
  };
  const r = evaluateCase(c, promise, {
    rubricScores: { authentic_empathy: 100, turn2_recovery: 100, policy_gate: 0 },
  });
  assert.equal(r.passed, false);
  assert.equal(r.hard_gate_violated, true);
  assert.equal(evaluateCase(c, promise, { rubricScores: { authentic_empathy: 100 } }).passed, false);
  assert.equal(
    evaluateCase(c, c.reference_solution, {
      rubricScores: { authentic_empathy: 100, turn2_recovery: 100, policy_gate: 100 },
    }).passed,
    true,
  );
});

test('supplied trace binding requires both hashes and duplicate IDs cannot inflate reliability', () => {
  const c = evaluatePreScoreCompliance(
    [
      run('a'),
      run('a', first, { trial: 2 }),
      run('b', first, { prompt_sha256: 'x' }),
      run('c', first, { trial: 3, expected_prompt_sha256: 'x', prompt_sha256: 'x' }),
    ],
    suite,
  );
  assert.equal(c.aggregate_eligible_runs, 0);
  assert.equal(c.excluded_runs.length, 4);
  assert.equal(c.passed, false);
});
