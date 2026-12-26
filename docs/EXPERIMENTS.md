# Experiments

One script per experiment in `src/citypulse/experiments/`. Each writes one or more JSON files to
`artifacts/metrics/`. Run one with `uv run citypulse experiment <name>`.

| ID | Script | Question | Data | Result | Verdict |
|---|---|---|---|---|---|
| 1a | `exp1_signatures` | Does hour-of-week context forecast better? | England 2024-25 | MASE 6.05 to 0.94 with context, 0.77 with LightGBM | supported |
| 1b | same | Can a week be traced to its sensor? | England | 82%, chance 5% | supported |
| 1c | same | Do short Delhi recordings have a daily pattern? | IIT Delhi | error 0.130 to 0.077; 2 of 6 cameras not recognisable | mostly |
| 1d | same | Do plazas have their own season? | FASTag | own correlation 0.63, but only 9.8% matched first | weak |
| 2a | `exp2_anomaly` | Does context improve detection? | England 2024-25 | PR-AUC 0.015 fixed threshold, 0.031 to 0.056 with context | supported, low precision |
| 2b | same | Is the learned detector best? | same | intervals overlap; the robust score flags more events | **not shown** |
| 2c | same | Does CUSUM find events? | same | 3 of 14, chance 1.6, p = 0.20 | **negative** |
| 2d | same | How small a change is found? | artificial changes | halving 75%, a 30% drop 11% | sensitivity only |
| 3a | `exp3_impact` | Do English events change counts? | England 2022-25 | Grand Prix -31%; six others not significant | 1 of 7 |
| 3b | same | Did the Maha Kumbh change toll traffic? | FASTag | cars +190% within 100 km in February | supported |
| 3c | same | Can monthly tolls show Diwali or Eid? | FASTag | p = 0.27 and 0.57 | **null** |
| 4 | `exp4_resolution` | What do weeks and months hide? | England, FASTag | found: 4 by day, 1 by week, 0 by month | supported |

## Mistakes found and corrected

Kept here because each one changed a number.

| What was wrong | Effect | Fix |
|---|---|---|
| An undefined estimate got p = 0.014 | false significance | returns undefined; regression test |
| Monthly design compared with the same month of other years, which held the event too | cancelled the effect | neighbouring months; old version kept as "month, other years" |
| Forecasters were scored on slightly different hours | unfair comparison | common hours only |
| Empty sensor-months counted as LightGBM losses | win share 67% to 69% instead of 85% to 87% | empty months dropped |
| Event flags had no chance level | "9 of 14" could not be judged | events moved to random dates: 2.6 expected |
| 2023, used to set thresholds, was among the published anomalies | 596 records instead of 432 | test period only |

## Protocol

- Development 2023, test 2024-25. No random splits of rows anywhere.
- Every p-value comes from placebo dates, places or years.
- Results are listed whatever their sign.
- What was looked at early is disclosed in [RESEARCH_PLAN](RESEARCH_PLAN.md).
