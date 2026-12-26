# Tasks

Status: done, partial, open, blocked. Evidence is a file you can open or a command you can run.

| ID | Objective | Priority | Needs | Accepted when | Status | Evidence | Limits |
|---|---|---|---|---|---|---|---|
| P0-1 | Charter, plan, feasibility | high | | gate and scope written | done | [charter](docs/PROJECT_CHARTER.md), [plan](docs/RESEARCH_PLAN.md), [feasibility](docs/DATA_FEASIBILITY.md) | |
| P0-2 | Literature review | high | | matrix with links | done | [review](docs/LITERATURE_REVIEW.md) | abstracts only, not systematic |
| P0-3 | Verify data sources | high | | files opened, licence noted | done | [catalogue](docs/DATA_CATALOG.md) | |
| P0-4 | ATCC data request | medium | P0-3 | ready to send | done | [draft](docs/DATA_REQUEST_ATCC.md) | sending is up to the project owner |
| P1-1 | Resumable downloads with checksums | high | P0-3 | `citypulse verify` finds no mismatch | done | `data/manifests/`, `tests/test_ingestion.py` | |
| P1-2 | Parse FASTag PDF and Excel | high | P1-1 | classes add up to totals in every row | done | `data_quality.json` | October 2026 prints no totals |
| P1-3 | Data-quality report | high | P1-2 | missing, duplicate and impossible values counted | done | `artifacts/metrics/data_quality.json` | |
| P2-1 | Signatures and forecasts | high | P1 | scored on future data only | done | `exp1_signatures.json` | 20 sensors |
| P2-2 | Delhi density patterns | medium | P1 | rolling test by day | done | `exp1_signatures.json` | one location, 40 days |
| P3-1 | Detector comparison | high | P2-1 | thresholds from 2023, tested 2024-25 | done | `exp2_anomaly.json` | labels only from the registry |
| P3-2 | Anomaly records with context | high | P3-1 | all required fields present | done | `anomalies` table, `/api/anomalies` | explanations are coincidences |
| P4-1 | Event registry | high | | every entry sourced | done | `data/metadata/events.csv` | hand-made |
| P4-2 | English event impact | high | P4-1 | placebo inference, neighbour-week checks | done | `exp3_england.json` | 1 to 4 sensors per venue |
| P4-3 | Maha Kumbh impact | high | P1-2 | placebo places and years, second design | done | `exp3_kumbh.json` | monthly |
| P4-4 | Diwali and Eid | medium | P1-2 | identification strength reported | done | `exp3_festivals.json` | null result |
| P5-1 | Distance analysis | high | P4-3 | effect by distance band | done | `exp3_kumbh.json` | 57% of plazas located |
| P5-2 | Road-network analysis | low | P5-1 | effect by route, not straight line | open | | needs the 1.7 GB OSM extract |
| P5-3 | Resolution study | high | P4-2 | same events at three resolutions | done | `exp4_resolution.json` | |
| P6-1 | API | high | P3, P4 | tests pass on real tables | done | `tests/test_api.py` | read-only |
| P6-2 | Dashboard, five areas | high | P6-1 | builds; checked in a browser | done | `dashboard/` | not deployed |
| P7-1 | Independent recomputation of headline results | high | P4 | second implementation agrees | done | [report](docs/FINAL_RESEARCH_REPORT.md) | |
| P7-2 | Final reports | high | all | every number traceable | done | `docs/` | |
| X-1 | Indian festival-day detection | high | ATCC or daily toll data | the gate in DATA_FEASIBILITY opens | blocked | | no suitable data obtained |
