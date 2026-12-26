"""National Highways WebTRIS (England): 15-minute volume, vehicle length class and speed.

Used as the high-resolution, multi-year benchmark that Indian open data does not offer.
Sites sit near venues of large recurring events. Because the events fall on different
dates, sites near one venue are controls for the others.
"""

import gzip
import json
from calendar import monthrange
from pathlib import Path

import pandas as pd

from citypulse.ingestion.fetch import fetch
from citypulse.paths import RAW

SOURCE = "webtris"
API = "https://webtris.nationalhighways.co.uk/api/v1.0"
LICENCE = "Open Government Licence v3.0"
YEARS = range(2022, 2026)
# Chosen on proximity (<20 km) and the API's own completeness score, before any
# event analysis was run.
SITES: dict[str, list[int]] = {
    "silverstone": [9083, 9478, 9479],
    "glastonbury": [7425, 7426, 7429],
    "donington": [8486, 2488, 9322, 9323],
    "creamfields": [8262, 8266, 8268],
    "goodwood": [7719, 7732, 7733],
    "aintree": [8620, 8630, 8632, 8633],
}
COLUMNS = {
    "661 - 1160 cm": "v_661_1160",
    "1160+ cm": "v_1160",
    "Avg mph": "speed",
    "Total Volume": "volume",
}


def month_url(site: int, year: int, month: int) -> str:
    last = monthrange(year, month)[1]
    return (
        f"{API}/reports/01{month:02d}{year}/to/{last}{month:02d}{year}/Daily"
        f"?sites={site}&page=1&page_size=10000"
    )


def download() -> list[str]:
    files = {"sites.json": f"{API}/sites"}
    for sites in SITES.values():
        for s in sites:
            for y in YEARS:
                for m in range(1, 13):
                    files[f"daily/{s}_{y}{m:02d}.json.gz"] = month_url(s, y, m)
    return fetch(SOURCE, files, LICENCE, workers=8)


def parse_month(path: Path) -> pd.DataFrame:
    """One raw file to 15-minute rows. Timestamps are the API's local clock time."""
    with gzip.open(path) as f:
        rows = json.load(f)["Rows"]
    raw = pd.DataFrame(rows)
    num = raw[list(COLUMNS)].apply(pd.to_numeric, errors="coerce").rename(columns=COLUMNS)
    # Intervals are labelled by their last minute ("00:14:00"), so the hour is unambiguous.
    num["hour"] = pd.to_datetime(raw["Report Date"]) + pd.to_timedelta(
        raw["Time Period Ending"].str[:2].astype(int), unit="h"
    )
    num["quarter"] = raw["Time Period Ending"].str[3:5].astype(int) // 15
    num["site"] = int(path.name.split("_")[0])
    return num


def to_hourly(q: pd.DataFrame) -> pd.DataFrame:
    """Hourly volume, speed and long-vehicle share. An hour missing any quarter is null.

    The autumn clock change repeats 01:00-02:00; repeated quarters are averaged so that hour
    stays comparable with others. The spring change leaves one hour absent, which stays null.
    """
    q = q.groupby(["site", "hour", "quarter"], as_index=False).mean()
    q["speed_x_volume"] = q["speed"] * q["volume"]
    q["long"] = q["v_661_1160"] + q["v_1160"]
    g = q.groupby(["site", "hour"])
    h = g[["volume", "long", "speed_x_volume"]].sum(min_count=4)
    h["speed_mph"] = (h["speed_x_volume"] / h["volume"]).where(h["volume"] > 0)
    h["long_share"] = (h["long"] / h["volume"]).where(h["volume"] > 0)
    h = h[["volume", "speed_mph", "long_share"]]
    # Make gaps explicit: every site gets every hour in the study period.
    sites = h.index.get_level_values("site").unique()
    hours = pd.date_range(f"{YEARS[0]}-01-01", f"{YEARS[-1]}-12-31 23:00", freq="h", name="hour")
    return h.reindex(pd.MultiIndex.from_product([sites, hours])).reset_index()


def build() -> pd.DataFrame:
    files = sorted((RAW / SOURCE / "daily").glob("*.json.gz"))
    return to_hourly(pd.concat([parse_month(f) for f in files], ignore_index=True))


def site_table() -> pd.DataFrame:
    with (RAW / SOURCE / "sites.json").open(encoding="utf-8") as f:
        meta = {int(s["Id"]): s for s in json.load(f)["sites"]}
    rows = [
        {
            "site": s,
            "venue": venue,
            "name": meta[s]["Name"],
            "description": meta[s]["Description"].split(";")[0],
            "latitude": meta[s]["Latitude"],
            "longitude": meta[s]["Longitude"],
        }
        for venue, sites in SITES.items()
        for s in sites
    ]
    return pd.DataFrame(rows)
