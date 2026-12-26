"""Public holiday calendar for England (known in advance, so safe to use as a feature)."""

import json

import pandas as pd

from citypulse.ingestion.fetch import fetch
from citypulse.paths import RAW

SOURCE = "calendars"
FILES = {"uk_bank_holidays.json": "https://www.gov.uk/bank-holidays.json"}
LICENCE = "Open Government Licence v3.0"


def download() -> list[str]:
    return fetch(SOURCE, FILES, LICENCE)


def england_bank_holidays() -> pd.DatetimeIndex:
    with (RAW / SOURCE / "uk_bank_holidays.json").open(encoding="utf-8") as f:
        events = json.load(f)["england-and-wales"]["events"]
    return pd.DatetimeIndex([e["date"] for e in events])
