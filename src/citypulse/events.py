"""Event registry. Every entry carries a source URL; nothing is inferred from traffic."""

import re

import pandas as pd

from citypulse.paths import METADATA, RAW

FESTIVALS = {
    "Diwali": r"^Diwali",
    "Eid al-Fitr": r"^Ramzan Id",
    "Dussehra": r"^Dussehra",
    "Holi": r"^Holi\b",
    "Ganesh Chaturthi": r"^Ganesh Chaturthi",
    "Raksha Bandhan": r"^Raksha Bandhan",
}


def registry() -> pd.DataFrame:
    return pd.read_csv(METADATA / "events.csv", parse_dates=["event_start", "event_end"])


def indian_festivals() -> pd.DataFrame:
    """National festival dates (festival, date) from the public holiday calendar."""
    text = (RAW / "calendars" / "india_holidays.ics").read_text(encoding="utf-8")
    rows = []
    for block in text.split("BEGIN:VEVENT")[1:]:
        day = re.search(r"DTSTART;VALUE=DATE:(\d{8})", block)
        name = re.search(r"SUMMARY:(.*)", block)
        if day and name:
            for festival, pattern in FESTIVALS.items():
                if re.search(pattern, name[1].strip()):
                    rows.append((festival, pd.Timestamp(day[1])))
    out = pd.DataFrame(rows, columns=["festival", "date"])
    return out.drop_duplicates().sort_values("date", ignore_index=True)


def event_days(events: pd.DataFrame, sites: pd.DataFrame) -> pd.DataFrame:
    """Boolean date-by-site table: is this site near a venue on one of its event days?

    The day after the end is included, because that is when festival campsites empty.
    """
    dates = pd.date_range("2022-01-01", "2025-12-31")
    out = pd.DataFrame(False, index=dates, columns=sites["site"])
    for e in events.itertuples():
        near = sites.loc[sites["venue"] == e.venue, "site"]
        out.loc[e.event_start : e.event_end + pd.Timedelta(days=1), near] = True
    return out
