"""IIT Delhi traffic density dataset (6 cameras, 40 days, Sep-Dec 2020).

One row per second, 07:00-22:00 IST, with 12 values (queue and stop density for each camera).
Density is the share of the visible road covered by vehicles. It is not a vehicle count.
"""

import pandas as pd

from citypulse.ingestion.fetch import fetch
from citypulse.paths import RAW

SOURCE = "iitd"
TZ = "Asia/Kolkata"
BASE = "https://delhi-trafficdensity-dataset.github.io/dataset/"
LICENCE = "No explicit licence published; research use, do not redistribute"
DAYS = {
    "Sep": [12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 23, 26, 29, 30],
    "Oct": range(1, 11),
    "Nov": [16, 17, 18, 22, 23, 24, 25, 26, 27, 28],
    "Dec": [8, 15, 16, 17, 18, 19],
}


def download() -> list[str]:
    names = [f"{m}{d}.csv.gz" for m, days in DAYS.items() for d in days]
    return fetch(SOURCE, {n: BASE + n for n in names}, LICENCE)


def load_day(name: str) -> pd.DataFrame:
    """One day as a per-second frame indexed by IST timestamp."""
    df = pd.read_csv(RAW / SOURCE / name)
    df.index = pd.to_datetime(df.pop("EpochTime"), unit="s", utc=True).dt.tz_convert(TZ)
    return df


def to_intervals(day: pd.DataFrame, freq: str = "15min") -> pd.DataFrame:
    """Long table of interval means; `seconds` counts the observations behind each mean."""
    bins = day[~day.index.duplicated()].resample(freq)
    seconds = bins.size().rename("seconds")
    # The recording's final second (22:00:00) would form an interval of its own.
    out = bins.mean()[seconds > 1].rename_axis("start").reset_index()
    out = out.melt("start", value_name="density").merge(seconds, left_on="start", right_index=True)
    out["measure"] = out["variable"].str.extract(r"(Queue|Stop)")[0].str.lower()
    out["camera"] = out["variable"].str[-1].astype(int)
    out["approach"] = (out["camera"] + 1) // 2  # two cameras per approach, per the source page
    return out.drop(columns="variable")


def build() -> pd.DataFrame:
    names = sorted(p.name for p in (RAW / SOURCE).glob("*.csv.gz"))
    out = pd.concat([to_intervals(load_day(n)) for n in names], ignore_index=True)
    out["start"] = out["start"].dt.tz_localize(None)  # IST wall clock
    return out
