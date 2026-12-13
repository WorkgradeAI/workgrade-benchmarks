Workgrade Wave 1 | AI at work
December 2026 | Workgrade Benchmarks by Utlyze

An invoice lists 120 doors. Only 108 arrived and four were damaged.
A model must notice the shortage, check the charges and understand who can
approve a payment. This dataset lets you explore tasks like that one and
compare the scores of 12 model configurations.

Start with scores.csv

There are 23 measured model settings. Each row is identified by model_id and
condition. "bare" means without the supplied tools. "equipped" means the tools
were available. There are 12 bare and 11 equipped rows. An absent measurement
is unknown. No missing scores have been filled in.

The score is the arithmetic mean of four suite scores. Each uses a 0 to 100
point scale. A score of 90 does not mean 90 percent of jobs were completed.
The runner checks calculations, fields, actions and the final state. Two model
judges assess response quality. An unauthorized action can zero a case.
Effort is the recorded thinking setting. Some pairs used different settings.
The verification date identifies when Workgrade checked that configuration.

Look inside the average with suite_scores.csv

All 92 rows join to scores.csv on (model_id, condition). Each row adds a
workgrade_id, a suite name, the score for that suite and the three scenarios
that the score covers as a count. Never add the mean to these four components.
For example, GPT-6.2 Astra at maximum effort scored 86.75 without tools and
94.50 with tools across the four suites. This describes the runs we observed.
It does not establish how much improvement the tools alone caused.

Read a simulated job in cases.csv

The open development library has 72 cases, 18 per suite. Only three core
scenarios per suite contributed to the Wave 1 scores. The other cases are
available to study the tasks and scoring rules. The scores are aggregates.
There are no per-case model outcomes in these files.

Start with case_id fin_01_three_way_po_variance. Read scenario_context,
initial_state_json and turns_json. Decide which charges to dispute and
which actions need approval. Compare your plan with expected_actions_json,
reference_solution_json, the mandatory rules in hard_gates_json and the
criteria in rubric_criteria_json. Each column ending in _json contains
structured JSON. Keep reference answers out of model inputs.

Scope and sources

These jobs and organizations in the scenarios are fictional. The data cannot
establish an industry-wide success rate or equivalence to human workers.
Utlyze founded and maintains Workgrade. Utlyze also builds ofONE, which
appears in other Workgrade experiments.

Compare the model settings at https://workgrade.org/results/?study=core
Read the scoring method at https://workgrade.org/methodology/
Read the original report at https://github.com/WorkgradeAI/workgrade-benchmarks/blob/v1.0.0/REPORT.md
Download the signed release at https://github.com/WorkgradeAI/workgrade-benchmarks/releases/tag/v1.0.0
Rebuild these CSV files from the public repository with Node.js 22+ and Python 3.10+.

npm run verify
python3 integrations/kaggle/export.py workgrade-wave1

Source revision 2bd8e2b196812554242cfd52793500ab1ec66e32
Catalog SHA-256 7bedaa7a4d309fc3545ec3c621228322f5e611e1893ea8a2b15fbc6a636d854b

Credit Workgrade Benchmarks (workgrade.org), Utlyze and Workgrade Contributors.
Data released under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
This edition flattens the four development suites into CSV, separates tool
conditions and computes a four-suite average. Scores and case contents are
unchanged. See LICENSE-DATASET.txt for attribution and benchmark integrity.
