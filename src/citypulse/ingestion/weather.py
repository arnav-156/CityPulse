"""Daily weather at the venues (Open-Meteo reanalysis), used only as context for anomalies."""

import json

import pandas as pd

from citypulse.events import registry
from citypulse.ingestion.fetch import fetch
from citypulse.paths import RAW

SOURCE = "weather"
LICENCE = "CC BY 4.0 (Open-Meteo.com; free for non-commercial use)"
VARIABLES = "precipitation_sum,snowfall_sum,wind_gusts_10m_max,temperature_2m_mean"


def download() -> list[str]:
    v = registry().query("venue != 'prayagraj'").drop_duplicates("venue")
    urls = {
        f"{r.venue}.json": "https://archive-api.open-meteo.com/v1/archive"
        f"?latitude={r.latitude}&longitude={r.longitude}&start_date=2022-01-01"
        f"&end_date=2025-12-31&daily={VARIABLES}&timezone=Europe%2FLondon"
        for r in v.itertuples()
    }
    return fetch(SOURCE, urls, LICENCE, workers=2)


def build() -> pd.DataFrame:
    parts = []
    for path in sorted((RAW / SOURCE).glob("*.json")):
        d = pd.DataFrame(json.loads(path.read_text())["daily"])
        parts.append(d.assign(venue=path.stem, date=pd.to_datetime(d.pop("time"))))
    return pd.concat(parts, ignore_index=True)
