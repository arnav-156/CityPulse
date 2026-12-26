"""Experiment 3: how much did traffic change around events, and could it be chance?"""

import numpy as np
import pandas as pd

from citypulse import events as ev
from citypulse import impact as im
from citypulse import store
from citypulse.experiments.common import panel, records, sites, write
from citypulse.ingestion.fastag import CLASSES
from citypulse.ingestion.plazas import km

SANGAM = (25.43, 81.88)
PASS_START = "2025-08"  # FASTag Annual Pass began on 15 August 2025
RINGS = [0, 50, 100, 150, 200, 300, 400, 600, 5000]


# ---- England: dated events near 15-minute sensors -------------------------------------------


def study(weeks: int = 4) -> tuple[im.EventStudy, pd.DataFrame]:
    s = sites()
    e = ev.registry()
    e = e[e.venue.isin(s.venue)].reset_index(drop=True)
    busy = ev.event_days(e, s)[panel().columns]
    es = im.EventStudy(im.daily_log_volume(panel()), busy, s.set_index("site").venue)
    if weeks != 4:
        es.deviation = im.weekday_deviation(im.daily_log_volume(panel()), busy, weeks)
    return es, e


def england() -> dict:
    es, events = study()
    # Same design on daytime speed: falling volume with falling speed means congestion or closure.
    sp = panel("speed_mph").between_time("07:00", "20:00")
    speed = np.log(sp.groupby(sp.index.normalize()).mean())
    es_speed = im.EventStudy(speed, es.busy, es.venue)
    each, checks, profile = [], [], []
    for e in events.itertuples():
        r = es.effect(e.venue, e.event_start, e.event_end)
        if r is None:
            each.append({"event_id": e.event_id, "venue": e.venue, "status": "no usable data"})
            continue
        v = es_speed.effect(e.venue, e.event_start, e.event_end)
        each.append({"event_id": e.event_id, "venue": e.venue, "status": "ok", **r.__dict__,
                     "percent_change": 100 * (np.exp(r.estimate) - 1),
                     "speed_change_percent": 100 * (np.exp(v.estimate) - 1) if v else None,
                     "speed_p": v.p_value if v else None})  # fmt: skip
        for shift in (-14, -7, 7, 14):
            c = es.effect(e.venue, e.event_start, e.event_end, shift)
            if c:
                checks.append({"event_id": e.event_id, "shift_days": shift,
                               "estimate": c.estimate, "p_value": c.p_value})  # fmt: skip
        d = es.series(e.venue)["diff"]
        for k in range(-7, 11):
            day = e.event_start + pd.Timedelta(days=k)
            profile.append({"event_name": e.event_name, "year": e.event_start.year, "day": k,
                            "effect": d.get(day, np.nan)})  # fmt: skip
    t = pd.DataFrame(each)
    ok = t.status == "ok"
    t.loc[ok, "p_bh"] = im.benjamini_hochberg(t.loc[ok, "p_value"])

    pooled = []
    for weeks in (4, 2, 6):
        s_w, _ = study(weeks)
        for name, g in events.groupby("event_name"):
            spans = list(zip(g.event_start, g.event_end, strict=True))
            r = s_w.pooled(g.venue.iloc[0], spans)
            sp_r = es_speed.pooled(g.venue.iloc[0], spans) if weeks == 4 else {}
            if r:
                pooled.append({"event_name": name, "venue": g.venue.iloc[0], "weeks": weeks} | r
                              | {"percent_change": 100 * (np.exp(r["estimate"]) - 1),
                                 "speed_estimate": sp_r.get("estimate"), "speed_p": sp_r.get("p_value")})  # fmt: skip
    pt = pd.DataFrame(pooled)
    main_rows = pt.weeks == 4
    for c, adjusted in (("p_value", "p_bh"), ("speed_p", "speed_p_bh")):
        pt.loc[main_rows, adjusted] = im.benjamini_hochberg(pt.loc[main_rows, c].astype(float))
    ch = pd.DataFrame(checks)
    prof = pd.DataFrame(profile).groupby(["event_name", "day"])["effect"].agg(["mean", "min", "max"])
    return {
        "events": records(t),
        "pooled": records(pt),
        "neighbouring_weeks": {
            "tests": len(ch), "share_p_below_0.05": round(float((ch.p_value < 0.05).mean()), 4),
            "rows": records(ch),
        },
        "daily_profile": records(prof.reset_index()),
    }  # fmt: skip


# ---- India: monthly toll counts ---------------------------------------------------------------


def monthly(value: str = "car_cnt") -> pd.DataFrame:
    """Log vehicles per day, months by plaza."""
    w = store.load("fastag").pivot(index="month", columns="key", values=value)
    w.index = pd.PeriodIndex(w.index, freq="M")
    return np.log(w.where(w > 0).div(w.index.days_in_month, axis=0))


def places() -> pd.DataFrame:
    d = store.load("fastag").drop_duplicates("key", keep="last").set_index("key")
    d["km"] = km(d.latitude, d.longitude, *SANGAM)
    return d[["plaza", "piu", "ro", "latitude", "longitude", "km"]]


def kumbh() -> dict:
    p = places()
    base = {"2025-01": ["2024-11", "2024-12"], "2025-02": ["2024-11", "2024-12"],
            "2025-03": ["2024-11", "2024-12"]}  # fmt: skip
    out: dict = {"rings": [], "main": [], "placebo_years": [], "sensitivity": []}
    ex = {}
    for value in ("car_cnt", "lcv_cnt", "bus_truck_cnt", "axle4_6_cnt"):
        y = monthly(value)
        for month, b in base.items():
            e = im.excess_change(y, month, b, [2023, 2024, 2026])
            ex[value, month] = e
            r = im.epicentre_effect(e, p.latitude.reindex(e.index), p.longitude.reindex(e.index), SANGAM)
            out["main"].append({"vehicle": value[:-4], "month": month} | r)
            if value == "car_cnt":
                ring = pd.cut(p.km.reindex(e.index), RINGS)
                g = e.groupby(ring, observed=True).agg(["median", "mean", "count", "std"])
                out["rings"] += [{"month": month, "from_km": i.left, "to_km": i.right,
                                  "median": r_["median"], "mean": r_["mean"], "plazas": int(r_["count"]),
                                  "se": r_["std"] / np.sqrt(r_["count"])} for i, r_ in g.iterrows()]  # fmt: skip
    y = monthly()
    lat, lon = p.latitude.reindex(y.columns), p.longitude.reindex(y.columns)
    for year in (2023, 2024, 2026):
        others = [k for k in (2023, 2024, 2026) if k != year]
        e = im.excess_change(y, f"{year}-02", [f"{year - 1}-11", f"{year - 1}-12"], others)
        out["placebo_years"].append({"year": year} | im.epicentre_effect(e, lat, lon, SANGAM))
    for label, b, years in (("base Oct-Dec", ["2024-10", "2024-11", "2024-12"], [2023, 2024, 2026]),
                            ("base April after", ["2025-04"], [2022, 2023, 2024, 2026]),
                            ("control years before only", base["2025-02"], [2023, 2024])):  # fmt: skip
        e = im.excess_change(y, "2025-02", b, years)
        for radius in (50, 100, 200):
            # Only four plazas lie within 50 km, so placebo circles may be that small too.
            r = im.epicentre_effect(e, lat, lon, SANGAM, radius=radius, min_plazas=4)
            out["sensitivity"].append({"variant": label, "radius_km": radius} | r)

    # Plaza passages above expectation. One trip can pass several plazas, so this is not visitors.
    d = store.load("fastag").pivot(index="month", columns="key", values="car_cnt")
    extra = {}
    for month in ("2025-01", "2025-02"):
        e = ex["car_cnt", month]
        e = e - e[p.km.reindex(e.index) > 600].median()
        near = e.index[(p.km.reindex(e.index) <= 200) & e.notna()]
        obs = d.loc[month, near]
        extra[month] = {"plazas_within_200km": len(near), "observed_passages": float(obs.sum()),
                        "excess_passages": float((obs * (1 - np.exp(-e[near]))).sum())}  # fmt: skip
    out["excess_passages"] = extra

    # Second design: weighted combination of far-away regions, fitted on 2022-24.
    w = y.loc["2022-01":"2025-12"]
    w = w.loc[:, w.notna().all()]
    dist = p.km.reindex(w.columns)
    region = p.ro.reindex(w.columns).str.lower()
    donors = w.loc[:, dist > 600].T.groupby(region[dist > 600]).agg(["mean"]).T.droplevel(1)
    size = region[dist > 600].value_counts()
    donors = donors[size.index[size >= 5]]
    treated = w.loc[:, dist <= 100]
    sc = im.synthetic_control(treated.mean(axis=1), donors, slice("2022-01", "2024-12"),
                              slice("2025-01", "2025-02"))  # fmt: skip
    out["synthetic_control"] = sc | {"treated_plazas": treated.shape[1]}
    store.save(
        p.join(ex["car_cnt", "2025-02"].rename("feb")).join(ex["car_cnt", "2025-01"].rename("jan"))
        .dropna(subset=["latitude"]).reset_index(), "kumbh_plazas")  # fmt: skip
    return out


def festivals() -> dict:
    f = ev.indian_festivals()
    f = f[f.date.dt.year.between(2022, 2026)]
    out: dict = {"national": [], "windows": [], "regions": []}
    p = places()
    for value in [f"{c}_cnt" for c in CLASSES]:
        y = monthly(value).loc[:"2026-11"]
        y = y.loc[:, y.notna().all()]
        nat = y.mean(axis=1)
        for name, g in f.groupby("festival"):
            r = im.moving_festival(nat, g.date.reset_index(drop=True), breaks=(PASS_START,))
            out["national"].append({"festival": name, "vehicle": value[:-4], "plazas": y.shape[1]} | r)
        if value != "car_cnt":
            continue
        for name in ("Diwali", "Eid al-Fitr"):
            dates = f[f.festival == name].date.reset_index(drop=True)
            for before, after in ((0, 0), (3, 3), (7, 7), (10, 10), (0, 10)):
                for breaks in ((), (PASS_START,)):
                    r = im.moving_festival(nat, dates, before, after, breaks)
                    out["windows"].append({"festival": name, "days_before": before, "days_after": after,
                                           "pass_break": bool(breaks)} | r)  # fmt: skip
        ro = p.ro.reindex(y.columns).str.lower()
        dates = f[f.festival == "Diwali"].date.reset_index(drop=True)
        for region, cols in ro.groupby(ro).groups.items():
            if len(cols) >= 8:
                r = im.moving_festival(y[cols].mean(axis=1), dates, breaks=(PASS_START,))
                out["regions"].append({"region": region, "plazas": len(cols)} | r)
    reg = pd.DataFrame(out["regions"])
    reg["p_bh"] = im.benjamini_hochberg(reg.p_value)
    out["regions"] = records(reg)
    return out


def main() -> None:
    write("exp3_england", england())
    write("exp3_kumbh", kumbh())
    write("exp3_festivals", festivals())


if __name__ == "__main__":
    main()
