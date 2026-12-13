# What counts as a completed job?

A job earns one point if the record, calculated integer or null, and action all match the key. A missing job or wrong field loses that point. An invalid JSON object, duplicate key or unexpected job ID invalidates all 15 decisions in that reply. One surrounding Markdown code block is accepted.

| File | What changed | Maximum |
| --- | --- | ---: |
| single.txt | One relevant record | 15 |
| history.txt | Several records compete | 15 |
| reverse.txt | Same history in reverse order | 15 |
| update.txt | Effective dates changed | 15 |
| exceptions.txt | Missing or withdrawn approvals | 15 |

All five reply files are needed for a score. A run with no reply for a prompt is incomplete. A response containing an empty JSON object is a returned answer with no correct decisions. The report lists every job and condition so you can see what changed.

The [original experiment](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/main/studies/record-changes) repeated the full-history prompt three times. Here it appears once. Do not compare a 75-decision sum with a total including the repeats.
