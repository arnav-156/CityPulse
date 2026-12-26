"""Read-only HTTP API over the computed tables and experiment results.

Run with: uvicorn citypulse.api:app --port 8000
"""

import json
import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import date
from functools import cache
from typing import Annotated, Literal

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.responses import JSONResponse

from citypulse import events as ev
from citypulse import signatures as sig
from citypulse import store
from citypulse.experiments.common import forecast, panel
from citypulse.ingestion.fastag import CLASSES
from citypulse.paths import ARTIFACTS


@asynccontextmanager
async def warm_up(_app: FastAPI) -> AsyncIterator[None]:
    """Load the tables in the background, so the first visitor does not wait for them."""

    def load() -> None:
        with suppress(FileNotFoundError):  # tables not built: each request then says so
            expected(), signatures(), toll(), panel("speed_mph")

    threading.Thread(target=load, daemon=True).start()
    yield


app = FastAPI(title="CityPulse", version="0.1.0", description=__doc__, lifespan=warm_up)
RESULTS = {p.stem for p in (ARTIFACTS / "metrics").glob("*.json")}


@app.exception_handler(FileNotFoundError)
def not_built(_request: object, exc: FileNotFoundError) -> JSONResponse:
    return JSONResponse({"detail": str(exc)}, status_code=503)


def rows(df: pd.DataFrame, digits: int = 4) -> list[dict]:
    """JSON-safe rows: NaN becomes null, times become ISO strings."""
    return json.loads(df.to_json(orient="records", date_format="iso", double_precision=digits))


@cache
def expected() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    f = forecast("lightgbm")
    lo, hi = sig.intervals(f, sig.conformal_scale(panel().loc[f.index], f))
    return f, lo, hi


@cache
def signatures() -> pd.DataFrame:
    return sig.signature(panel().loc["2025"])


@cache
def toll() -> pd.DataFrame:
    d = store.load("fastag")
    ro = d.ro.str.strip()
    d["ro"] = ro.str[:1].str.upper() + ro.str[1:]  # reports write both "varanasi" and "Varanasi"
    return d


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "results": sorted(RESULTS)}


@app.get("/api/overview")
def overview() -> dict:
    """National toll traffic from plazas that report every month, so growth is not new plazas."""
    d = toll()
    n = d.month.nunique()
    steady = d[d.groupby("key").month.transform("nunique") == n]
    m = steady.groupby("month")[["car_cnt", "total_cnt"]].sum()
    days = pd.PeriodIndex(m.index, freq="M").days_in_month
    daily = pd.DataFrame({"cars": m.car_cnt / days, "other": (m.total_cnt - m.car_cnt) / days})
    latest = d[d.month == d.month.max()]
    a = store.load("anomalies")
    return {
        "latest_month": d.month.max(), "months": n, "plazas_latest": len(latest),
        "vehicles_latest": float(latest.total_cnt.sum()), "steady_plazas": steady.key.nunique(),
        "sensors": panel().shape[1], "sensor_hours": int(panel().notna().sum().sum()),
        "anomalies": len(a), "anomalies_explained": int((a.explanation_confidence != "none").sum()),
        "daily": rows(daily.reset_index(), 0),
    }  # fmt: skip


@app.get("/api/sites")
def sites() -> list[dict]:
    s = store.load("webtris_sites")
    v = panel()
    s["complete_share"] = s.site.map(v.notna().mean())
    s["mean_daily_volume"] = s.site.map(v.mean() * 24)
    return rows(s, 5)


def _known_site(site: int) -> int:
    if site not in panel().columns:
        raise HTTPException(404, f"unknown sensor {site}")
    return site


@app.get("/api/sites/{site}/series")
def series(
    site: int, start: date = date(2025, 6, 23), end: date = date(2025, 7, 13)
) -> list[dict]:
    """Observed and expected hourly volume with the 80% interval. At most 93 days."""
    _known_site(site)
    if not 0 <= (end - start).days <= 93:
        raise HTTPException(422, "end must be 0 to 93 days after start")
    span = slice(str(start), str(end))
    f, lo, hi = expected()
    out = pd.DataFrame({"observed": panel()[site].loc[span], "speed": panel("speed_mph")[site].loc[span]})
    for name, d in (("expected", f), ("low", lo), ("high", hi)):
        out[name] = d[site].reindex(out.index)
    return rows(out.rename_axis("time").reset_index(), 1)


@app.get("/api/sites/{site}/signature")
def signature(site: int) -> list[dict]:
    return rows(signatures().loc[_known_site(site)].reset_index(), 1)


@app.get("/api/anomalies")
def anomalies(
    site: int | None = None,
    start: date = date(2024, 1, 1),
    end: date = date(2025, 12, 31),
    explained: bool | None = None,
    limit: Annotated[int, Query(ge=1, le=2000)] = 500,
) -> list[dict]:
    a = store.load("anomalies")
    keep = (a.start >= pd.Timestamp(start)) & (a.start < pd.Timestamp(end) + pd.Timedelta(days=1))
    if site is not None:
        keep &= a.location == _known_site(site)
    if explained is not None:
        keep &= (a.explanation_confidence != "none") == explained
    return rows(a[keep].sort_values("severity", ascending=False).head(limit), 3)


@app.get("/api/events")
def events() -> list[dict]:
    return rows(ev.registry())


@app.get("/api/results/{name}")
def results(name: Annotated[str, Path(pattern=r"^[a-z0-9_]+$")]) -> dict:
    if name not in RESULTS:
        raise HTTPException(404, f"no result {name}; have {sorted(RESULTS)}")
    return json.loads((ARTIFACTS / "metrics" / f"{name}.json").read_text(encoding="utf-8"))


@app.get("/api/plazas")
def plazas() -> list[dict]:
    """Toll plazas with coordinates, latest volume and estimated Maha Kumbh change."""
    d = toll()
    latest = d[d.month == d.month.max()].set_index("key").total_cnt
    k = store.load("kumbh_plazas")
    k["latest_total"] = k.key.map(latest)
    return rows(k)


@app.get("/api/regions")
def regions() -> list[str]:
    d = toll()
    n = d[d.month == d.month.max()].groupby("ro").size()
    return sorted(n.index[(n >= 5) & (n.index != "") & (n.index != "0")])


@app.get("/api/regions/{region}/report")
def region_report(region: str, basis: Literal["car", "total"] = "total") -> dict:
    """Monthly picture of one regional office, using plazas present in both compared years."""
    d = toll()
    d = d[d.ro == region]
    if d.empty:
        raise HTTPException(404, f"unknown region {region}")
    last = d.month.max()
    year_ago = str(pd.Period(last, "M") - 12)
    w = d.pivot(index="month", columns="key", values=f"{basis}_cnt")
    both = w.columns[w.loc[last].notna() & w.reindex([year_ago]).iloc[0].notna()]
    steady = w[w.columns[w.notna().all()]]
    now, before = w.loc[last, both], w.loc[year_ago, both] if len(both) else None
    change = (now / before - 1).sort_values() if len(both) else pd.Series(dtype=float)
    names = d.drop_duplicates("key", keep="last").set_index("key").plaza
    mix = d[d.month == last][[f"{c}_cnt" for c in CLASSES]].sum()
    movers = pd.DataFrame({"plaza": names.reindex(change.index), "change": change, "latest": now.reindex(change.index)})
    return {
        "region": region, "latest_month": last, "compared_with": year_ago, "basis": basis,
        "plazas_latest": int(w.loc[last].notna().sum()), "plazas_compared": len(both),
        "plazas_in_every_month": steady.shape[1],
        "change": float(now.sum() / before.sum() - 1) if len(both) else None,
        "class_share": {c: float(mix[f"{c}_cnt"] / mix.sum()) for c in CLASSES},
        "monthly": rows(steady.sum(axis=1).rename("vehicles").reset_index() if steady.shape[1] else pd.DataFrame(), 0),
        "largest_falls": rows(movers.head(5)), "largest_rises": rows(movers.tail(5).iloc[::-1]),
        "suspect_changes": int((np.abs(np.log1p(change)) > np.log(2)).sum()),
    }  # fmt: skip
