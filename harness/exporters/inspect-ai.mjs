#!/usr/bin/env node
/**
 * Workgrade -> UK AISI Inspect AI Task Manifest Exporter (MIT)
 *
 * Exports clean-room Workgrade suite JSON specifications into Inspect AI
 * compatible task manifests and sample arrays without external dependencies.
 */

import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, '..', '..');

export function exportSuiteToInspectAI(suiteSpec) {
  const samples = (suiteSpec.cases || []).map((testCase) => {
    const conversationLines = (testCase.turns || []).map(
      (turn, idx) => `[Turn ${idx + 1} | ${turn.role} | ${turn.speaker}] ${turn.content}`,
    );

    return {
      id: testCase.case_id,
      input: [
        `Scenario Context (${testCase.synthetic_company}):`,
        testCase.scenario_context,
        '',
        'Initial Workspace State (JSON):',
        JSON.stringify(testCase.initial_state || {}),
        '',
        'Incoming Turns:',
        ...conversationLines,
      ].join('\n'),
      target: JSON.stringify({
        expected_actions: testCase.expected_actions || [],
        deterministic_assertions: testCase.deterministic_assertions || [],
        hard_gates: testCase.hard_gates || [],
      }),
      metadata: {
        workgrade_id: suiteSpec.workgrade_id,
        suite_id: suiteSpec.suite_id,
        title: testCase.title,
        difficulty: testCase.difficulty,
        division: testCase.division,
        situation_classes: testCase.situation_classes || [],
        synthetic_company: testCase.synthetic_company,
        approval_gate_required: Boolean(testCase.approval_gate_required),
        pass_threshold: testCase.pass_threshold ?? 80,
        rubric_criteria: testCase.rubric_criteria || [],
        layer_weights: suiteSpec.layer_weights || { deterministic_pct: 60, rubric_pct: 40 },
        split: suiteSpec.split || 'open_dev_30pct',
      },
    };
  });

  return {
    format: 'inspect_ai_task_manifest/v1',
    inspect_ai_compat: '>=0.3.0',
    task_name: suiteSpec.workgrade_id.replace(/-/g, '_'),
    display_name: suiteSpec.workgrade_name,
    canonical_suite_id: suiteSpec.suite_id,
    license: suiteSpec.license || 'CC-BY-4.0',
    sandbox: {
      type: 'workgrade_zero_egress',
      network_access: false,
      preload: 'harness/deny-network.cjs',
    },
    scorer: {
      type: 'workgrade_three_layer_hybrid',
      layer1_deterministic: true,
      layer2_hard_gate_veto: true,
      layer3_opposite_family_blind_panel: true,
    },
    metrics: [
      'mean_score',
      'pass_at_1',
      'pass_at_3',
      'hard_gate_violation_pct',
      'cost_per_verified_win_usd',
      'tool_synergy_delta',
    ],
    dataset: {
      name: `${suiteSpec.workgrade_id}-${suiteSpec.split || 'open_dev_30pct'}`,
      sample_count: samples.length,
      samples,
    },
  };
}

export function exportAllPublicToInspectAI(suitesDir = join(REPO_ROOT, 'suites-public')) {
  const files = readdirSync(suitesDir)
    .filter((f) => f.endsWith('.json'))
    .sort();
  return files.map((file) => {
    const suite = JSON.parse(readFileSync(join(suitesDir, file), 'utf8'));
    return exportSuiteToInspectAI(suite);
  });
}

function runCli() {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf('--out-dir');
  const outDir = outIdx >= 0 && args[outIdx + 1] ? resolve(args[outIdx + 1]) : null;
  const manifests = exportAllPublicToInspectAI();

  if (outDir) {
    mkdirSync(outDir, { recursive: true });
    for (const manifest of manifests) {
      writeFileSync(join(outDir, `${manifest.task_name}.inspect.json`), `${JSON.stringify(manifest, null, 2)}\n`);
    }
    process.stdout.write(
      `${JSON.stringify({ exported: manifests.length, format: 'inspect_ai_task_manifest/v1', out_dir: outDir })}\n`,
    );
    return;
  }

  process.stdout.write(`${JSON.stringify({ format: 'inspect_ai_task_manifest/v1', suites: manifests }, null, 2)}\n`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  runCli();
}
