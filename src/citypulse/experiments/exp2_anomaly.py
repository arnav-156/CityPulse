"""Experiment 2: do detectors flag days on which something verifiable happened?

Labels are the dated events in the registry. An unlabelled day is not a proven normal day (crashes,
roadworks and storms are not in the registry), so precision here is a lower bound and the
false-alarm rate an upper bound. Thresholds are fixed on 2023 and then applied to 2024-25.
"""

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from citypulse import anomaly as an
from citypulse import events as ev
from citypulse import signatures as sig
from citypulse import store
from citypulse.experiments.common import DEV, MONTHS, TEST, forecast, panel, records, sites, write
from citypulse.ingestion.calendars import england_bank_holidays

ALARMS_PER_WEEK = 0.25  # budget per location: about one alarm a month
BEST = "residual_lightgbm"  # detector used for the published anomaly records; see DECISIONS.md


def scores(volume: pd.DataFrame, speed: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Hourly scores of every detector, over MONTHS."""
    out = {
        "static_threshold": an.static_threshold(volume, MONTHS),
        "historical_average": an.historical_average(volume, MONTHS),
        "seasonal_robust_z": an.seasonal_robust_z(volume, MONTHS),
        "isolation_forest": an.isolation_forest(volume, speed, MONTHS),
    }
    for model in ("recent_median", "lightgbm"):
        f = forecast(model)
        a = volume.loc[f.index]
        # The error scale comes from the untouched series, so an injected fault cannot widen it.
        scale = sig.conformal_scale(panel().loc[f.index], f)
        out[f"residual_{model}"] = an.forecast_residual(a, f, scale)
    out["cusum_lightgbm"] = an.cusum(out["residual_lightgbm"])
    return out


def labels() -> pd.DataFrame:
    s = sites()
    e = ev.registry()
    return ev.event_days(e[e.venue.isin(s.venue)], s)[panel().columns]


def event_hits(day: pd.DataFrame, threshold: float, hourly: pd.DataFrame) -> pd.DataFrame:
    """One row per test-period event: was any nearby sensor flagged, and how soon?"""
    s = sites()
    rows = []
    run = hourly.abs().rolling(3, min_periods=3).mean()
    for e in ev.registry().itertuples():
        near = s.loc[s.venue == e.venue, "site"]
        if e.event_start < pd.Timestamp(TEST[0]) or len(near) == 0:
            continue
        end = e.event_end + pd.Timedelta(days=1)
        d = day.loc[e.event_start : end, near]
        if d.notna().sum().sum() == 0:
            continue
        first = run.loc[e.event_start : end + pd.Timedelta(hours=23), near].max(axis=1)
        when = first.index[first >= threshold]
        delay = (when[0] - e.event_start) / pd.Timedelta(hours=1) + 1 if len(when) else np.nan
        rows.append((e.event_id, bool((d >= threshold).any().any()), delay))
    return pd.DataFrame(rows, columns=["event_id", "detected", "delay_hours"])


def events_by_chance(day: pd.DataFrame, threshold: float) -> tuple[float, float]:
    """How many events would be flagged if their dates meant nothing?

    Moves every event 3 to 20 weeks earlier or later, away from the venue's real events. Returns the
    mean count and the share of 5,000 random redraws that flag at least as many as the real dates.
    """
    s, busy = sites(), labels()
    rng = np.random.default_rng(0)
    real, null = 0, []
    for e in ev.registry().itertuples():
        near = s.loc[s.venue == e.venue, "site"]
        if e.event_start < pd.Timestamp(TEST[0]) or len(near) == 0:
            continue
        end = e.event_end + pd.Timedelta(days=1)
        if day.loc[e.event_start : end, near].notna().sum().sum() == 0:
            continue
        real += int((day.loc[e.event_start : end, near] >= threshold).any().any())
        hits = []
        for k in (*range(-20, -2), *range(3, 21)):
            a, b = e.event_start + pd.Timedelta(weeks=k), end + pd.Timedelta(weeks=k)
            d = day.loc[a:b, near]
            if a >= pd.Timestamp(TEST[0]) and d.notna().any().any() and not busy.loc[a:b, near].any().any():
                hits.append(bool((d >= threshold).any().any()))
        null.append(rng.choice(hits, 5000))
    total = np.sum(null, axis=0)
    return float(total.mean()), float((1 + (total >= real).sum()) / 5001)


def pr_auc_interval(day: pd.DataFrame, y: pd.DataFrame, n: int = 300) -> list[float]:
    """95% bootstrap interval, resampling whole weeks so correlated days stay together."""
    rng = np.random.default_rng(0)
    week = pd.factorize(day.index.to_period("W"))[0]
    blocks = [np.flatnonzero(week == w) for w in range(week.max() + 1)]
    s, t = day.to_numpy(), y.to_numpy()
    out = []
    for _ in range(n):
        rows = np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))])
        a, b = s[rows].ravel(), t[rows].ravel()
        ok = ~np.isnan(a)
        if b[ok].any():
            out.append(average_precision_score(b[ok], a[ok]))
    return [round(float(q), 4) for q in np.quantile(out, [0.025, 0.975])]


def evaluate(hourly: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict[str, float]]:
    y_all = labels()
    hol = england_bank_holidays()
    special = hol.union(hol + pd.Timedelta(days=1)).union(hol - pd.Timedelta(days=1))
    rows, thresholds = [], {}
    for name, h in hourly.items():
        day = an.daily_score(h)
        dev, test = day.loc[DEV[0] : DEV[1]], day.loc[TEST[0] : TEST[1]]
        thr = float(np.nanquantile(dev.to_numpy(), 1 - ALARMS_PER_WEEK / 7))
        thresholds[name] = thr
        y = y_all.loc[test.index]
        ok = test.notna()
        alarm = (test >= thr) & ok
        tp = int((alarm & y).sum().sum())
        unlabelled = alarm & ~y
        weeks = ok.sum().sum() / 7
        hits = event_hits(day, thr, h)
        by_chance, p_events = events_by_chance(day, thr)
        prec, rec = tp / max(1, alarm.sum().sum()), tp / (y & ok).sum().sum()
        rows.append({
            "detector": name,
            "pr_auc": average_precision_score(y.to_numpy()[ok.to_numpy()], test.to_numpy()[ok.to_numpy()]),
            "pr_auc_ci95": pr_auc_interval(test, y),
            "base_rate": float((y & ok).sum().sum() / ok.sum().sum()),
            "precision_lower_bound": prec,
            "recall_site_days": rec,
            "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0,
            "events_detected": int(hits.detected.sum()),
            "events": len(hits),
            "events_expected_by_chance": by_chance,
            "p_events": p_events,
            "median_delay_hours": hits.delay_hours[hits.detected].median(),
            "unlabelled_alarms_per_site_week": float(unlabelled.sum().sum() / weeks),
            "alarms_near_bank_holiday": float(alarm[alarm.index.isin(special)].sum().sum() / max(1, alarm.sum().sum())),
            "days_near_bank_holiday": float(test.index.isin(special).mean()),
        })  # fmt: skip
    return pd.DataFrame(rows).sort_values("pr_auc", ascending=False), thresholds


def injection(thresholds: dict[str, float], seed: int = 0) -> list[dict]:
    """SYNTHETIC, supplementary: scale six daytime hours of random unlabelled site-days."""
    rng = np.random.default_rng(seed)
    y = labels()
    days = y.loc[TEST[0] : TEST[1]].index
    out = []
    for factor in (0.5, 0.7, 0.85, 1.15, 1.3, 1.5):
        v = panel().copy()
        picked = []
        while len(picked) < 150:
            d, c = rng.choice(days), rng.choice(v.columns)
            start = pd.Timestamp(d) + pd.Timedelta(hours=int(rng.integers(7, 15)))
            span = pd.date_range(start, periods=6, freq="h")
            if y.at[pd.Timestamp(d), c] or v.loc[span, c].isna().any():
                continue
            v.loc[span, c] *= factor
            picked.append((pd.Timestamp(d), c))
        for name, h in scores_fast(v).items():
            day = an.daily_score(h)
            hit = np.mean([day.at[p] >= thresholds[name] for p in picked])
            out.append({"factor": factor, "detector": name, "detected_share": float(hit)})
    return out


def scores_fast(volume: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """The detectors that rescore in seconds; enough for the injection check."""
    f = forecast("lightgbm")
    scale = sig.conformal_scale(panel().loc[f.index], f)
    months = pd.period_range("2024-01", "2025-12", freq="M")
    return {
        "historical_average": an.historical_average(volume, months),
        "seasonal_robust_z": an.seasonal_robust_z(volume, months),
        "residual_lightgbm": an.forecast_residual(volume.loc[f.index], f, scale),
    }


def anomaly_records(score: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """Episodes with context. Explanations are candidates from coincidence, never findings."""
    f = forecast("lightgbm")
    run = score.rolling(3, min_periods=3).mean()
    # Back-fill two hours so an episode covers the whole run that triggered it.
    flagged = run.where(run.abs() >= threshold).bfill(limit=2).fillna(0)
    e = an.episodes(flagged, panel().loc[f.index], f, threshold)
    s = sites().set_index("site")
    e["venue_group"] = e.location.map(s.venue)
    dev = an.daily_score(score).loc[DEV[0] : DEV[1]].to_numpy().ravel()
    dev = np.sort(dev[~np.isnan(dev)])
    # Share of 2023 site-days with a lower daily score.
    e["confidence"] = np.searchsorted(dev, e.severity) / len(dev)
    speed, sp_ref = panel("speed_mph"), panel("speed_mph").rolling(24 * 28, min_periods=200).median()
    weather = store.load("weather").set_index(["venue", "date"])
    registry, hol = ev.registry(), england_bank_holidays()
    rows = []
    for a in e.itertuples():
        same = e[(e.location != a.location) & (e.start < a.end) & (e.end > a.start)]
        near = same[same.venue_group == a.venue_group]
        window = slice(a.start, a.end - pd.Timedelta(hours=1))
        drop = float((speed.loc[window, a.location] / sp_ref.loc[window, a.location]).min())
        day = a.start.normalize()
        w = weather.loc[(a.venue_group, day)]
        zeros = float((panel().loc[window, a.location] == 0).mean())
        why = []
        ev_near = registry[(registry.venue == a.venue_group) & (registry.event_start <= a.end)
                           & (registry.event_end + pd.Timedelta(days=1) >= day)]  # fmt: skip
        if zeros >= 0.5:
            why.append(("possible sensor fault or full closure: mostly zero counts", "medium"))
        for r in ev_near.itertuples():
            why.append((f"coincides with {r.event_name} at {r.event_location}", "medium"))
        gap = np.abs((hol - day).days).min()
        if gap <= 1:
            why.append(("bank holiday" if gap == 0 else "day next to a bank holiday", "medium"))
        elif day.month == 12 and day.day >= 20 or day.month == 1 and day.day <= 3:
            why.append(("Christmas and New Year period", "medium"))
        if w.snowfall_sum >= 1:
            why.append((f"snow ({w.snowfall_sum:.1f} cm that day)", "medium"))
        if w.wind_gusts_10m_max >= 90 or w.precipitation_sum >= 25:
            why.append(((f"severe weather (gusts {w.wind_gusts_10m_max:.0f} km/h, "
                        f"rain {w.precipitation_sum:.0f} mm)"), "low"))  # fmt: skip
        if drop < 0.7:
            why.append((f"congestion or incident: speed fell to {drop:.0%} of normal", "low"))
        rows.append({
            "nearby_anomalies": len(near), "min_speed_ratio": drop,
            "explanations": "; ".join(x for x, _ in why) or "none found in available context",
            "explanation_confidence": ("medium" if any(c == "medium" for _, c in why) else "low") if why else "none",
        })  # fmt: skip
    e = pd.concat([e, pd.DataFrame(rows, index=e.index)], axis=1)
    e.insert(0, "anomaly_id", [f"{r.location}-{r.start:%Y%m%dT%H}" for r in e.itertuples()])
    e["direction"] = np.where(e.deviation >= 0, "above", "below")
    return e.assign(method="residual_lightgbm, 3-hour mean")


def main() -> None:
    v, s = panel(), panel("speed_mph")
    hourly = scores(v, s)
    table, thresholds = evaluate(hourly)
    found = anomaly_records(hourly[BEST], thresholds[BEST])
    found = found[found.start >= TEST[0]]  # 2023 set the threshold, so it is not published
    store.save(found, "anomalies")
    known = found.explanation_confidence != "none"
    hits = event_hits(an.daily_score(hourly[BEST]), thresholds[BEST], hourly[BEST])
    write("exp2_anomaly", {
        "alarm_budget_per_site_week": ALARMS_PER_WEEK,
        "thresholds_from_2023": thresholds,
        "detectors_test_2024_25": records(table),
        "events_best_detector": records(hits),
        "records": {"count": len(found), "with_candidate_explanation": round(float(known.mean()), 4),
                    "by_explanation_confidence": found.explanation_confidence.value_counts().to_dict()},
        "synthetic_injection": injection(thresholds),
    })  # fmt: skip


if __name__ == "__main__":
    main()
