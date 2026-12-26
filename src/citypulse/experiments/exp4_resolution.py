"""Experiment 4: what does coarser data hide?

The same English events are re-estimated after adding the counts up to weeks and months. Then the
noise of monthly toll counts gives the smallest event that monthly FASTag data could reveal.
"""

import numpy as np
import pandas as pd

from citypulse import events as ev
from citypulse import impact as im
from citypulse.experiments.common import panel, records, sites, write
from citypulse.experiments.exp3_impact import monthly, study

POWER = 1.96 + 0.84  # two-sided 5% test, 80% power, normal approximation


def coarse(resolution: str) -> list[dict]:
    """Event effects from weekly or monthly totals with the matching difference-in-differences.

    `week` and `month` use neighbouring periods as reference, as the daily design does.
    `month, other years` uses the same month of other years. Those hold the event too, so for a
    yearly event this baseline absorbs the effect; it shows a pitfall and is not a fair test.
    """
    s = sites().set_index("site").venue
    events = ev.registry()
    events = events[events.venue.isin(s)]
    daily = np.exp(im.daily_log_volume(panel()))
    period = daily.index.to_period("W" if resolution == "week" else "M")
    # Mean per observed day; a period needs 80% of its days.
    g = daily.groupby(period)
    y = np.log(g.mean().where(g.count().ge(0.8 * g.size(), axis=0)))
    if resolution != "month, other years":
        reach = 4 if resolution == "week" else 1
        lags = np.stack([y.shift(k).to_numpy() for k in range(-reach, reach + 1) if k])
        dev = y - (np.nanmean(lags, axis=0) if resolution == "week" else lags.mean(axis=0))
    else:
        rel = y - y.groupby(y.index.year).transform("mean")
        total = rel.groupby(rel.index.month).transform("sum")
        n = rel.groupby(rel.index.month).transform("count")
        dev = rel - (total - rel) / (n - 1).where(n >= 3)
    out = []
    for venue, group in events.groupby("venue"):
        d = dev[s.index[s == venue]].mean(axis=1) - dev[s.index[s != venue]].mean(axis=1)
        touched = {q for e in group.itertuples()
                   for q in pd.period_range(e.event_start, e.event_end, freq=d.index.freq)}  # fmt: skip
        null = d[~d.index.isin(list(touched))].dropna().to_numpy()
        for e in group.itertuples():
            days = pd.date_range(e.event_start, e.event_end).to_period(d.index.freq).value_counts()
            q = days.idxmax()  # the period holding most of the event
            if np.isnan(d.get(q, np.nan)) or len(null) < 10:
                continue
            r = im._against_placebo(float(d[q]), null)
            out.append({"event_id": e.event_id, "resolution": resolution, "days": int(days.sum())} | r)
    return out


def monthly_noise() -> dict:
    """Spread of month-specific changes at toll plazas when nothing in particular happens."""
    y = monthly()
    changes = []
    for year in (2023, 2024):
        for month in (2, 5, 6, 8, 9):  # none holds Diwali or Eid in these years, except May 2022
            m = pd.Period(f"{year}-{month:02d}", "M")
            other = [k for k in (2023, 2024) if k != year]
            e = im.excess_change(y, str(m), [str(m - 1), str(m + 1)], other)
            changes.append(e - e.median())
    e = pd.concat(changes, axis=1).stack().dropna()
    mad = float(1.4826 * (e - e.median()).abs().median())
    return {"plaza_months": len(e), "sd": float(e.std()), "robust_sd": mad}


def main() -> None:
    es, events = study()
    rows = []
    for e in events.itertuples():
        r = es.effect(e.venue, e.event_start, e.event_end)
        if r:
            rows.append({"event_id": e.event_id, "resolution": "day",
                         "days": (e.event_end - e.event_start).days + 1} | r.__dict__)  # fmt: skip
    t = pd.DataFrame(rows + coarse("week") + coarse("month") + coarse("month, other years"))
    t["signal_to_noise"] = t.estimate.abs() / t.placebo_sd
    common = t.groupby("event_id").resolution.nunique()
    t = t[t.event_id.isin(common.index[common == 4])]
    summary = t.groupby("resolution").agg(
        events=("event_id", "size"), detected_5pct=("p_value", lambda p: int((p < 0.05).sum())),
        detected_10pct=("p_value", lambda p: int((p < 0.10).sum())),
        median_abs_effect=("estimate", lambda x: x.abs().median()),
        median_noise_sd=("placebo_sd", "median"), median_signal_to_noise=("signal_to_noise", "median"),
    )  # fmt: skip
    noise = monthly_noise()
    need = []
    for days in (1, 2, 3, 5, 10, 15, 30):
        for plazas in (1, 10, 50):
            # Independent plaza noise is the best case; shared shocks do not average out.
            shift = np.exp(POWER * noise["robust_sd"] / np.sqrt(plazas)) - 1
            need.append({"event_days": days, "plazas": plazas,
                         "min_detectable_daily_change_percent": 100 * shift * 30.4 / days})  # fmt: skip
    write("exp4_resolution", {
        "summary": records(summary.reindex(["day", "week", "month", "month, other years"]).reset_index()),
        "events": records(t), "monthly_toll_noise": noise, "minimum_detectable": records(pd.DataFrame(need), 1),
    })  # fmt: skip


if __name__ == "__main__":
    main()
