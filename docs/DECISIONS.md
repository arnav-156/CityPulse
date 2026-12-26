# Decisions

| # | Decision | Why | Given up |
|---|---|---|---|
| 1 | Use English sensors for dated events and Indian tolls for the Maha Kumbh; never mix the claims | no public Indian source is long and fine-grained | a single national story |
| 2 | Pick sensors on distance and completeness before looking at events | picking on results would invent effects | some closer sensors with gaps |
| 3 | Leave gaps empty | an invented hour can hide or create an anomaly | simpler matrices |
| 4 | Counts, not toll amounts | the Annual Pass (August 2025) cut amounts per car by a third while counts ran on | revenue analysis |
| 5 | Baselines first, then LightGBM; no neural network | 20 sensors and a strong weekly cycle leave little for a deep model to learn; benchmarks also favour simple models ([review](LITERATURE_REVIEW.md)) | possible gains on dense networks |
| 6 | Same interval step for all forecasters | differences then come from the models | model-specific intervals |
| 7 | Fix the alarm budget, not a score threshold | an operator can only check so many alarms | best possible F1 |
| 8 | Forecast error from LightGBM is the published detector | chosen before the comparison, for its expected value and range; kept whatever the ranking | the hour-of-week score flags 11 of 14 events, this one 9 |
| 9 | Placebo inference instead of regression standard errors | sensor and plaza errors are correlated in time and space | small p-values with few donors |
| 10 | Report undefined estimates as undefined | a NaN estimate once received p = 0.014, because comparisons with NaN are false. Fixed, with a regression test | none |
| 11 | Neighbouring months as the monthly reference | the same month of other years contains the yearly event too, so that baseline cancels the effect. First version had this flaw | none; both versions are reported |
| 12 | DuckDB and Parquet, no database server | tables fit in memory | concurrent writes |
| 13 | Read-only API and a separate dashboard | nobody edits results in a browser | live updates |
| 14 | Untrusted TLS certificate on the ATCC viewer not bypassed; no paid source used | rules of the brief | ATCC and probe data |
