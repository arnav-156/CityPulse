"""Shared data access, fixed evaluation periods and result writing."""

import json
from functools import cache

import pandas as pd

from citypulse import signatures as sig
from citypulse import store
from citypulse.ingestion.calendars import england_bank_holidays
from citypulse.paths import ARTIFACTS

# Frozen before any model or detector was compared. 2022 is only ever history.
DEV = ("2023-03-01", "2023-12-31 23:00")
TEST = ("2024-01-01", "2025-12-31 23:00")
MONTHS = pd.period_range("2023-01", "2025-12", freq="M")


@cache
def panel(value: str = "volume") -> pd.DataFrame:
    return store.load("webtris").pivot(index="hour", columns="site", values=value).asfreq("h")


def sites() -> pd.DataFrame:
    return store.load("webtris_sites")


def forecast(model: str, value: str = "volume") -> pd.DataFrame:
    """Out-of-sample monthly forecasts, cached on disk because several experiments use them."""
    name = f"forecast_{model}_{value}"
    if not store.table_path(name).exists():
        f = sig.rolling_forecast(panel(value), sig.FORECASTERS[model], MONTHS, england_bank_holidays())
        long = f.rename_axis("hour").reset_index().melt("hour", var_name="site", value_name="forecast")
        store.save(long, name)
    f = store.load(name).pivot(index="hour", columns="site", values="forecast")
    return f.reindex(columns=panel(value).columns)


def write(name: str, result: dict) -> None:
    path = ARTIFACTS / "metrics" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=1, default=float), encoding="utf-8")
    print(f"wrote {path}")


def records(df: pd.DataFrame, digits: int = 4) -> list[dict]:
    return json.loads(df.round(digits).to_json(orient="records", date_format="iso"))
