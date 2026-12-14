# What changes when the question changes?

December 14, 2026. Internal design record before running the additional systems. This is an exploratory study. Workgrade’s three earlier results were known at design time, including MiniLM’s errors on current requests.

## Study

Use the complete public test split of Cryptojim/workgrade-note-reranking at d4cb9e5cb402d1cd0ffcb17acf622f96d9245848. Each of 90 fictional customer accounts has the same four candidate notes for each of four requests. Each note answers one request. No fine-tuning, task-specific examples, model selection on these results or question edits. Keep the public order. Score each request separately with no answer keys or role labels provided to a model. Account labels and positions are for analysis only.

The list in targets.json specifies three controls, five text embedding models and three models that score a question and note together. Use the submitted MTEB task. Record genuine incompatibilities and any explicit implementation differences. Use publicly downloadable weights on local hardware. Keep raw prediction scores and exact revisions for reproduction. Never describe a search score as a completed delivery or as proof of what a model understands.

## Readouts

The submission metric is the share of requests whose first note matches the key, pooled over 360 requests. Also report results for each role and the more demanding paired question. On how many accounts does a method return the current note for today's question and the previous note for the historical question? Count how often it keeps the same first note despite the change, how often it sends the current question to the older note, and the number of accounts with all four answers correct. Read out the full four by four table of question role against selected role. Include mean reciprocal rank or a tie-aware alternative where justified. Check ties, position and correct-id handling explicitly.

Resample whole accounts within the 15 work areas, with replacement, using a fixed seed for paired descriptive uncertainty. These intervals describe variation across the simulated accounts. They cannot establish reliability in another business. Preserve paired observations and inspect areas separately. Account for question authorship, unmatched writing styles, easy related and routine controls, candidate-order shortcuts, lack of independent human annotation, potential ambiguity and the absence of a held-out set. No claims of state-of-the-art performance. Freeze any additional sensitivity analysis separately.
