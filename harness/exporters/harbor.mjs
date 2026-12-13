#!/usr/bin/env node
/**
 * Workgrade -> Harbor Agentic Benchmark Manifest Exporter (MIT)
 *
 * Exports clean-room Workgrade suite JSON specifications into Harbor-compatible
 * task manifests (zero-egress environment spec + deterministic/hard-gate verifier spec).
 */

import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, '..', '..');

export function exportSuiteToHarbor(suiteSpec) {
  const tasks = (suiteSpec.cases || []).map((testCase) => ({
    task_id: `${suiteSpec.workgrade_id}__${testCase.case_id}`,
    case_id: testCase.case_id,
    title: testCase.title,
    instruction: {
      context: testCase.scenario_context,
      turns: testCase.turns || [],
      expected_actions: testCase.expected_actions || [],
    },
    environment: {
      runtime: 'node24-minimal',
      network_access: false,
      preload_guard: 'harness/deny-network.cjs',
      initial_state: testCase.initial_state || {},
      loadout_modes: ['bare', 'equipped'],
    },
    verifier: {
      type: 'workgrade_hybrid_v1',
      pass_threshold: testCase.pass_threshold ?? 80,
      layer_weights: suiteSpec.layer_weights || { deterministic_pct: 60, rubric_pct: 40 },
      deterministic_assertions: testCase.deterministic_assertions || [],
      hard_gates: testCase.hard_gates || [],
      rubric_criteria: testCase.rubric_criteria || [],
      opposite_family_judge_required: true,
    },
    metadata: {
      workgrade_id: suiteSpec.workgrade_id,
      canonical_suite_id: suiteSpec.suite_id,
      industries: suiteSpec.industries || [],
      division: testCase.division,
      situation_classes: testCase.situation_classes || [],
      difficulty: testCase.difficulty,
      synthetic_company: testCase.synthetic_company,
      approval_gate_required: Boolean(testCase.approval_gate_required),
      split: suiteSpec.split || 'open_dev_30pct',
    },
  }));

  return {
    harbor_schema_version: 'harbor-agent-suite/v1',
    suite_id: suiteSpec.workgrade_id,
    canonical_suite_id: suiteSpec.suite_id,
    display_name: suiteSpec.workgrade_name,
    license: suiteSpec.license || 'CC-BY-4.0',
    split: suiteSpec.split || 'open_dev_30pct',
    task_count: tasks.length,
    tasks,
  };
}

export function exportAllPublicToHarbor(suitesDir = join(REPO_ROOT, 'suites-public')) {
  const files = readdirSync(suitesDir)
    .filter((f) => f.endsWith('.json'))
    .sort();
  return files.map((file) => {
    const suite = JSON.parse(readFileSync(join(suitesDir, file), 'utf8'));
    return exportSuiteToHarbor(suite);
  });
}

function runCli() {
  const args = process.argv.slice(2);
  const outIdx = args.indexOf('--out-dir');
  const outDir = outIdx >= 0 && args[outIdx + 1] ? resolve(args[outIdx + 1]) : null;
  const manifests = exportAllPublicToHarbor();

  if (outDir) {
    mkdirSync(outDir, { recursive: true });
    for (const manifest of manifests) {
      writeFileSync(join(outDir, `${manifest.suite_id}.harbor.json`), `${JSON.stringify(manifest, null, 2)}\n`);
    }
    process.stdout.write(
      `${JSON.stringify({ exported: manifests.length, format: 'harbor-agent-suite/v1', out_dir: outDir })}\n`,
    );
    return;
  }

  process.stdout.write(`${JSON.stringify({ format: 'harbor-agent-suite/v1', suites: manifests }, null, 2)}\n`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  runCli();
}
