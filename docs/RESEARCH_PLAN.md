# Research plan

## Questions and hypotheses

| | Question | Test | What would count against us |
|---|---|---|---|
| Q1 | Are weekly traffic signatures distinct and stable? | match later weeks to earlier signatures; forecast 2024-25 | accuracy near chance; no gain over a flat mean |
| Q2 | Does context improve anomaly detection? | seven detectors, thresholds from 2023, dated events in 2024-25 | context-aware detectors no better than a fixed threshold |
| Q3a | Did seven yearly English events change traffic? | difference-in-differences, placebo weeks | estimates inside the placebo spread |
| Q3b | How far did the Maha Kumbh 2025 reach on the toll network? | distance contrast, placebo places and years, synthetic control | no distance gradient; same effect in other years |
| Q3c | Can monthly toll counts show Diwali or Eid? | moving-holiday regression, permuted dates | (a null is an informative answer) |
| Q4 | What does coarser data hide? | same events by day, week, month | equal power at all resolutions |

## Why three data sources

No public Indian source is both long and fine-grained. So each question goes to the source that can answer
it, and results are never carried over from one country to the other:

- fine and short: IIT Delhi (Q1 only)
- long and coarse: IHMCL monthly tolls (Q3b, Q3c)
- long and fine, but English: WebTRIS (Q1, Q2, Q3a, Q4)

## Order of work

Data checks, baselines, learned models, detectors, impact, resolution study, product, audit. A step starts
only when the checks of the one before pass. [TASKS](../TASKS.md) has the status of each item.

## Fixed before results were seen

Sensors (chosen on distance and completeness), event dates, the 2023 / 2024-25 split, the alarm budget (one
alarm per sensor every four weeks), the detector used for published anomaly records, the 100 km radius and
the November-December baseline for the Maha Kumbh.

**Exceptions, stated openly.** While the code was being built, three baseline forecasters were scored on
2024 for ten sensors, impact estimates were run on the same ten, and a descriptive look at Maha
Kumbh changes by distance came before the formal test. No setting was changed after these looks, but the
analysis was not pre-registered.
