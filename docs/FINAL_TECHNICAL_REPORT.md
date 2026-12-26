# Final technical report

## Overview

```
publishers ──download──> data/raw (never edited) + data/manifests (SHA-256)
                              │ build, validate
                              v
                    data/processed/*.parquet ──experiments──> artifacts/metrics/*.json
                              │                                      │
                              └───────────> FastAPI (read-only) <────┘
                                                 │
                                        Next.js dashboard, 5 pages
```

One Python package (about 2,600 lines), one command line tool, no database server. DuckDB reads and writes Parquet.

| Module | Does |
|---|---|
| `ingestion/` | resumable downloads, and one parser per source |
| `validation.py` | checksums, gaps, duplicates, impossible values |
| `signatures.py` | weekly quantile signatures, four forecasters, intervals, fingerprint test |
| `anomaly.py` | seven detectors, episodes |
| `impact.py` | difference-in-differences, distance contrast, synthetic control, moving-holiday model, placebo tests |
| `experiments/` | the four experiments; every reported number starts here |
| `api.py` | read-only endpoints; loads tables in the background at start |
| `figures.py` | figures in the reports |

## API

`/health`, `/api/overview`, `/api/sites`, `/api/sites/{id}/series`, `/api/sites/{id}/signature`,
`/api/anomalies`, `/api/events`, `/api/results/{name}`, `/api/plazas`, `/api/regions`,
`/api/regions/{region}/report`. Interactive documentation is at `/docs`. Inputs are validated: unknown sensors return 404, a range
over 93 days returns 422, and result names come from a fixed list. If tables are missing, the API answers 503
and says what to run.

An anomaly record holds: id, location, interval, observed, expected, deviation, severity, confidence, method,
nearby anomalies, contextual evidence, possible explanations, and confidence in the explanation.

## Dashboard

Mobility overview, mobility signatures, anomaly explorer, event impact, and regional reports (printable). Every
chart has its numbers in a table below it. Checked in a browser in light and dark mode and at phone width.
There is no sign-in and it has not been deployed.

## Data quality

| Table | Rows | Problems found |
|---|---|---|
| FASTag | 57,928 plaza-months, 1,361 plazas, 59 months | none missing by month; classes add up to the total in every row that prints one (1,273 do not); 387 month-to-month changes above 3x, kept |
| WebTRIS | 701,280 sensor-hours, 20 sensors | 21.9% missing, left missing; 173 daytime hours with zero vehicles; 2 speeds above 90 mph |
| IIT Delhi | 40 days, 60 intervals a day | none |

## Tests

41 tests pass: parsers, forecasts, detectors, impact estimators on data with a planted effect, the real tables,
and the API. Among them: changing future values leaves forecasts unchanged, a planted effect is recovered and
no effect is found where none was planted, and an undefined estimate gets no p-value. CI runs lint, tests and the dashboard build;
tests that need downloaded data skip there. **CI has not run yet**, because nothing has been pushed.

## Audit

Checks made after the results were final, with separate code where possible.

| Check | Result |
|---|---|
| Maha Kumbh estimate rewritten in SQL | 1.0650 in both, 15 plazas |
| Grand Prix effect from raw JSON files, sensor by sensor | fewer vehicles at all 3 sensors on both weekend days in all 4 years (-21% to -62%) |
| Forecast for June 2025 after deleting all data from June on | identical to the forecast in use (13,574 hours), so it uses no later data |
| All tables rebuilt from raw files into an empty folder | all 5 identical to the tables in use |
| LightGBM with 1 and 4 threads (3 sensors, one month) | identical |
| Checksums of FASTag, WebTRIS and IIT Delhi files | no mismatch |
| Raw or processed data in Git | none |

The audit was done by the same author as the analysis, so it finds coding errors better than errors of judgement.

## Performance

Measured on a laptop with 12 threads that was busy with other work: one LightGBM fit about 9 s on one thread, 36 monthly
fits in total; most API replies under 0.3 s once the tables are loaded.

## Known technical debt

- Forecasts are cached on disk. After a change to a model, delete `data/processed/forecast_*.parquet`.
- The map library's worker file is copied to `dashboard/public/` before each build, because the bundler does not serve it.
- The API keeps tables in memory and reads them once. Restart it after running experiments.
