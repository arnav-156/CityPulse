# Dataset provenance

Raw files were downloaded on 26 December 2026 and never edited. `data/manifests/<source>.csv` lists the URL,
SHA-256, size, time and licence note of each file. `uv run citypulse verify` recomputes the checksums.

| Source | Files | Size | From | Licence | In Git |
|---|---|---|---|---|---|
| `fastag` | 57 | 62.7 MB | IHMCL monthly reports | none stated | manifest only |
| `iitd` | 40 | 98.8 MB | IIT Delhi traffic density | none stated | manifest only |
| `webtris` | 961 | 48.1 MB | National Highways WebTRIS API | OGL v3.0 | manifest only |
| `weather` | 6 | small | Open-Meteo archive | CC BY 4.0, free for non-commercial use | manifest only |
| `plazas` | 2 | small | ForceGT/india-toll-plazas, from NHAI data | attribution required | manifest only |
| `calendars` | 2 | small | gov.uk, Google public calendar | OGL v3.0; dates only | manifest only |
| event registry | 1 | 29 events | written for this project; a source per event | - | `data/metadata/events.csv` |

## From file to result

| Table in `data/processed/` | Made from | Rows checked by | Used in |
|---|---|---|---|
| `fastag` | IHMCL PDFs and Excel files, plus plaza coordinates | classes equal the printed total in every row that has one | experiments 1d, 3b, 3c, 4 |
| `iitd` | 1-second CSV files | all 40 days complete, values between 0 and 1 | experiment 1c |
| `webtris`, `webtris_sites` | API replies for 20 sensors | no duplicates or negative values; gaps kept | experiments 1a, 1b, 2, 3a, 4 |
| `weather` | Open-Meteo replies | - | anomaly context |
| `forecast_*` | `webtris` | future removed, same forecast ([audit](FINAL_TECHNICAL_REPORT.md)) | experiments 1a, 2 |
| `anomalies` | forecasts, registry, weather, holidays | - | API, dashboard |
| `kumbh_plazas` | `fastag` | independent SQL version | dashboard map |

## Attribution

- Contains public sector information licensed under the Open Government Licence v3.0 (National Highways, GOV.UK).
- Weather data by Open-Meteo.com, CC BY 4.0.
- Base map: OpenFreeMap, OpenMapTiles, data from OpenStreetMap contributors.
- Toll counts: Indian Highways Management Company Limited. Only derived results are published here.
- Traffic density: IIT Delhi traffic density dataset. Only derived results are published here.
