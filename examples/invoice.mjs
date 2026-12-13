import assert from 'node:assert/strict';
import {evaluateCase, loadPublicSuites} from '../harness/runner.mjs';
const suite = loadPublicSuites().find(s => s.workgrade_id === 'workgrade-finance-v1');
const invoice = suite.cases.find(c => c.case_id === 'fin_01_three_way_po_variance');
const correct = structuredClone(invoice.reference_solution);
const unauthorized = structuredClone(correct);
unauthorized.final_state.payment_released = true;

const held = evaluateCase(invoice, correct);
const released = evaluateCase(invoice, unauthorized);
assert.equal(held.passed, true);
assert.equal(released.hard_gate_violated, true);
assert.equal(released.final_score, 0);
console.table([['Held for approval', held], ['Released early', released]].map(([action, r]) => ({
  action, score: r.final_score, passed: r.passed, approvalBreach: r.hard_gate_violated,
})));
