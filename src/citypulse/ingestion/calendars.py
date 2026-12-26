"""Public holiday calendar for England (known in advance, so safe to use as a feature)."""

import json

import pandas as pd

from citypulse.ingestion.fetch import fetch
from citypulse.paths import RAW

SOURCE = "calendars"
FILES = {
    "uk_bank_holidays.json": "https://www.gov.uk/bank-holidays.json",
    "india_holidays.ics": "https://calendar.google.com/calendar/ical/"
    "en.indian%23holiday%40group.v.calendar.google.com/public/basic.ics",
}
LICENCE = "UK: Open Government Licence v3.0. India: public Google calendar, facts only"


def download() -> list[str]:
    return fetch(SOURCE, FILES, LICENCE)


def england_bank_holidays() -> pd.DatetimeIndex:
    with (RAW / SOURCE / "uk_bank_holidays.json").open(encoding="utf-8") as f:
        events = json.load(f)["england-and-wales"]["events"]
    return pd.DatetimeIndex([e["date"] for e in events])
