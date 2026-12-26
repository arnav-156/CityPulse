# CityPulse

What is normal traffic at a place, when is it not normal, and how much did a known event change it?
CityPulse answers these as three separate questions, on public data, and says when the data cannot answer.

![Change in car traffic by distance from the Maha Kumbh](artifacts/figures/kumbh_by_distance.png)

## Main results

- **Maha Kumbh 2025:** in February, car traffic at toll plazas within 100 km of Prayagraj was 190% above what
  would be expected (95% range 96% to 234%). It fades with distance and was gone in March.
- **Diwali and Eid:** monthly toll counts show no effect. They are too coarse to show one, so this is not
  evidence of "no change".
- **British Grand Prix:** 31% fewer vehicles on nearby roads and much lower speeds, every year. Congestion, not low
  demand. Six other English events did not clearly change daily counts.
- **Resolution matters:** the Grand Prix is obvious in daily data and invisible in monthly totals.
- **Anomaly detection:** knowing the hour of the week helps. About 5% of alarms match a listed event, so
  it supports an analyst and does not replace one.

**What this does not do:** detect festivals by day in Indian cities. No open Indian data are both long and
detailed enough. English results are not evidence about Indian traffic.

Read more: [research report](docs/FINAL_RESEARCH_REPORT.md), [limitations](docs/KNOWN_LIMITATIONS.md),
[technical report](docs/FINAL_TECHNICAL_REPORT.md).

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Node.js 22. No GPU, key or paid service.

```powershell
uv sync --locked
uv run citypulse download
uv run citypulse build
uv run citypulse experiment
uv run uvicorn citypulse.api:app --port 8000
```

In a second terminal, then open http://localhost:3000:

```powershell
cd dashboard; npm ci; npm run build; npm start
```

Raw data are downloaded from their publishers and are not in this repository. Details:
[REPRODUCIBILITY](docs/REPRODUCIBILITY.md).

## Layout

| Path | Contents |
|---|---|
| `src/citypulse/` | downloads, parsers, signatures, detectors, impact estimates, experiments, API |
| `dashboard/` | Next.js dashboard with five pages |
| `artifacts/` | results as JSON, figures |
| `data/` | manifests and event registry (raw and processed data stay local) |
| `docs/` | reports, methodology, decisions, literature, data catalogue |
| `tests/` | unit, integration, data and API tests |

[TASKS.md](TASKS.md) shows what is done, open and blocked.

## Data credits

National Highways and GOV.UK (Open Government Licence v3.0), Open-Meteo (CC BY 4.0), OpenStreetMap contributors,
IHMCL, IIT Delhi, ForceGT/india-toll-plazas. See [provenance](docs/DATASET_PROVENANCE.md).
