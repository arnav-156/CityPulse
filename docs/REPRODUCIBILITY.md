# Reproducibility

Needs [uv](https://docs.astral.sh/uv/), Node.js 22, about 1 GB of disk space. No GPU, key or paid service.

```powershell
uv sync --locked
uv run citypulse download     # resumable; IHMCL is slow and may need a second run
uv run citypulse verify       # compares raw files with data/manifests
uv run citypulse build
uv run citypulse validate
uv run citypulse experiment   # all four, writes artifacts/metrics/*.json
uv run pytest
```

Dashboard, in two terminals:

```powershell
uv run uvicorn citypulse.api:app --port 8000
```
```powershell
cd dashboard; npm ci; npm run build; npm start
```

- **Versions** are pinned in `uv.lock` and `dashboard/package-lock.json`.
- **Randomness:** bootstraps, placebo draws, injections, Isolation Forest and LightGBM use fixed seeds.
- **Cached forecasts:** `data/processed/forecast_*.parquet` are reused. Delete them after changing a model.
- **Busy machine:** set `CITYPULSE_THREADS=1`. LightGBM threads otherwise wait for each other.
- **Changed sources:** publishers may replace files. `verify` then reports a different checksum, and results
  may differ. The public holiday calendar moves forward over time.
- **CI** runs lint, tests and the dashboard build without raw data; checks that need tables skip there.
