"""Data-quality checks. Each returns counts; nothing here changes or drops data."""

import json

import pandas as pd

from citypulse import store
from citypulse.ingestion import fastag, iitd, webtris
from citypulse.ingestion.fetch import verify
from citypulse.paths import ARTIFACTS


def check_iitd(df: pd.DataFrame) -> dict:
    per_day = df.groupby(df["start"].dt.date)["start"].nunique()
    wide = df.pivot_table(index=["start", "camera"], columns="measure", values="density")
    return {
        "days": int(per_day.size),
        "first": str(df["start"].min()),
        "last": str(df["start"].max()),
        "days_with_all_60_intervals": int((per_day == 60).sum()),
        "null_density": int(df["density"].isna().sum()),
        "outside_0_1": int((~df["density"].between(0, 1)).sum()),
        "stop_exceeds_queue": int((wide["stop"] > wide["queue"] + 1e-9).sum()),
        "incomplete_intervals": int((df["seconds"] != 900).sum()),
        "duplicates": int(df.duplicated(["start", "camera", "measure"]).sum()),
    }


def check_webtris(df: pd.DataFrame) -> dict:
    v = df["volume"]
    daytime = df["hour"].dt.hour.between(7, 20)
    share = df.assign(ok=v.notna()).groupby(["site", df["hour"].dt.year])["ok"].mean().unstack()
    return {
        "sites": int(df["site"].nunique()),
        "hours": len(df),
        "first": str(df["hour"].min()),
        "last": str(df["hour"].max()),
        "null_volume_share": round(float(v.isna().mean()), 4),
        "negative_volume": int((v < 0).sum()),
        "zero_volume_daytime": int(((v == 0) & daytime).sum()),
        "speed_over_90mph": int((df["speed_mph"] > 90).sum()),
        "duplicates": int(df.duplicated(["site", "hour"]).sum()),
        "complete_share_by_site_year": share.round(3).to_dict("index"),
    }


def check_fastag(df: pd.DataFrame) -> dict:
    months = pd.period_range(df["month"].min(), df["month"].max(), freq="M").astype(str)
    counts = [f"{c}_cnt" for c in fastag.CLASSES]
    span = df.groupby("key")["month"].nunique()
    log = df.pivot(index="month", columns="key", values="total_cnt")
    jump = (log / log.shift(1)).stack()
    return {
        "plaza_months": len(df),
        "plazas": int(df["key"].nunique()),
        "first": months[0],
        "last": months[-1],
        "missing_months": sorted(set(months) - set(df["month"])),
        "class_sum_differs_from_total": int((df["total_ok"].dropna() == 0).sum()),
        "rows_without_printed_total": int(df["total_ok"].isna().sum()),
        "summed_split_rows": int((df["source_rows"] > 1).sum()),
        "negative_counts": int((df[counts] < 0).sum().sum()),
        "zero_total": int((df["total_cnt"] == 0).sum()),
        "plazas_in_every_month": int((span == len(months)).sum()),
        "month_on_month_change_over_3x": int(((jump > 3) | (jump < 1 / 3)).sum()),
        "with_coordinates": int(df.dropna(subset=["latitude"])["key"].nunique()),
        "duplicates": int(df.duplicated(["key", "month"]).sum()),
    }


CHECKS = {"iitd": check_iitd, "webtris": check_webtris, "fastag": check_fastag}
SOURCES = {"iitd": iitd.SOURCE, "webtris": webtris.SOURCE, "fastag": fastag.SOURCE}


def run() -> dict:
    report = {
        name: {"checksum_mismatches": verify(SOURCES[name])} | check(store.load(name))
        for name, check in CHECKS.items()
    }
    path = ARTIFACTS / "metrics" / "data_quality.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=1), encoding="utf-8")
    return report
