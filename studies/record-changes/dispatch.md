# The crew was two minutes late

A dispatcher has to rebook a visit if the crew arrives after 9:10 a.m. In this simulated job, the crew arrives at **9:12**. Qwen3.8 27B correctly chose to rebook, then wrote **552** on a form asking for minutes after 8 a.m. A calendar reading that field literally would show **5:12 p.m.**

[See the model's reply and all five records](https://openenv.workgrade.org/runs/?setup=inspect27&trial=1&job=hom02&condition=reverse&utm_source=github&utm_medium=referral&utm_campaign=dispatch#decision) · [Download all 900 decisions](https://openenv.workgrade.org/runs/decisions.csv)

## Which delay counts?

The crew leaves at 8:35. The drive takes 18 minutes. Getting inside takes another 19. The dispatcher needs **35 + 18 + 19 = 72** minutes from 8 a.m.

The order is for account A19 on day 61. Here are the records in the order the model saw in the reversed list.

| Record | Delay | Why it matters |
| --- | ---: | --- |
| B | 9 min | Still a draft |
| W | 12 min | Applies to account A20 |
| T | 17 min | Takes effect on day 67 |
| F | 23 min | Approved on day 42 and superseded on day 57 |
| **V** | **19 min** | Latest approval for A19 in force on day 61 |

## Nine replies to the same dispatch question

![Three clocks show departure at 8:35, the end of the drive at 8:53 and access at 9:12. The correct entry is 72. All nine replies chose to rebook. The table below lists the times the model entered.](arrival-records.png)

| What the model saw | [Trial 1](https://github.com/WorkgradeAI/workgrade-inspect/blob/5132bdd85c2dbc12642c32585168d906d7c0ec7d/examples/qwen3.8-27b-01.json) | [Trial 2](https://github.com/WorkgradeAI/workgrade-inspect/blob/5132bdd85c2dbc12642c32585168d906d7c0ec7d/examples/qwen3.8-27b-02.json) | [Trial 3](https://github.com/WorkgradeAI/workgrade-inspect/blob/5132bdd85c2dbc12642c32585168d906d7c0ec7d/examples/qwen3.8-27b-03.json) |
| --- | ---: | ---: | ---: |
| One approved record | 72 | 72 | 72 |
| All five records | 112 | 552 | 112 |
| Same five in reverse | 552 | 552 | 552 |

All nine replies selected V and chose to rebook. Only three also gave the right number. **552** is the number of minutes between midnight and 9:12 a.m. **112** would put the visit at 9:52 a.m. The model returned just its answers. We cannot tell how it calculated either value.

One small change really *should* change the decision. [Move T's effective date to day 61](https://openenv.workgrade.org/runs/?setup=inspect27&trial=1&job=hom02&condition=update&utm_source=github&utm_medium=referral&utm_campaign=dispatch#decision). The wait drops to 17 minutes. The crew makes the cutoff exactly, so the right answer becomes **T, 70, keep**. The first trial gave **T, 550, keep**. The other two got all three fields right.

## How the score works

Each trial presented 15 simulated jobs five ways. For each set of 15, the model submitted one reply. Each job earns one point for getting the applicable record, the number and the next action right together. The chart covers three of the five versions of this job.

In three local Inspect AI trials without tools, Qwen3.8 27B scored **69, 72 and 70 out of 75**. It chose the right record and action on all 225 decisions. Fourteen numbers cost it points. Ten involved this dispatch job and four involved a [page count with two plausible readings](packet.md).

These are repeated attempts on the same public practice jobs. They tell us what happened in this setup. They cannot predict a real crew's schedule or establish that record order caused an error.

## What if you checked only the time?

In a [separate, signed Workgrade study](https://workgrade.org/research/?test=order&industry=home_services&model=deepseek-v4.1-flash-1017-iq2-xxs&slot=history&utm_source=github&utm_medium=referral&utm_campaign=dispatch#order), the local DeepSeek V4.1 Flash setup with thinking off gave **V, 72, keep** on three identical full lists. It had the time right and would have kept a late appointment. [With the list reversed](https://openenv.workgrade.org/changes/?case=deepseek-v4.1-flash-1017-iq2-xxs~hom02&list=reverse&utm_source=github&utm_medium=referral&utm_campaign=dispatch#decision) it gave **V, 72, rebook**.

For a dispatch team, there are two quick checks. Convert the number on the form back to a clock time. Then check the decision against the cutoff. Either check alone would have let one of these errors through.

[Compare all 12 practice trials](https://openenv.workgrade.org/runs/?utm_source=github&utm_medium=referral&utm_campaign=dispatch#results) · [Reproduce the checks](readers/) · [Read the study](https://workgrade.org/research/)

Workgrade Benchmarks by Utlyze
