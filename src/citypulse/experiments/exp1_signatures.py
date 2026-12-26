"""Experiment 1: are mobility signatures distinct, stable and predictive?"""

import numpy as np
import pandas as pd

from citypulse import signatures as sig
from citypulse import store
from citypulse.experiments.common import DEV, TEST, forecast, panel, records, sites, write


def forecasting() -> dict:
    y = panel()
    naive = (y - y.shift(sig.WEEK)).loc[: DEV[0]].abs().mean()
    f = {m: forecast(m) for m in sig.FORECASTERS}
    a = y.loc[f["lightgbm"].index]
    scale = {m: sig.conformal_scale(a, f[m]) for m in f}
    # Score every model on the same hours.
    a = a.where(np.logical_and.reduce([f[m].notna() & scale[m].notna() for m in f]))
    out: dict = {}
    for split, (lo, hi) in {"dev_2023": DEV, "test_2024_25": TEST}.items():
        out[split] = []
        for m, predicted in f.items():
            per_site = sig.forecast_metrics(*(d.loc[lo:hi] for d in (a, predicted, scale[m])), naive)
            out[split].append({"model": m} | per_site.mean().round(4).to_dict())
    out["test_by_site_lightgbm"] = records(per_site.reset_index(names="site"))
    month = a.loc[TEST[0] : TEST[1]].index.to_period("M")
    mae = {m: (a - f[m]).loc[TEST[0] : TEST[1]].abs().groupby(month).mean().stack().dropna() for m in f}
    out["lightgbm_beats"] = {
        m: round(float((mae["lightgbm"] < mae[m]).mean()), 4) for m in f if m != "lightgbm"
    }
    out["sensor_months"] = len(mae["lightgbm"])
    return out


def fingerprints() -> dict:
    y = panel()
    out = {}
    for label, norm in (("shape_only", True), ("with_level", False)):
        r = sig.fingerprint_accuracy(y, pd.Timestamp(TEST[0]), norm)
        c = r.pop("confusion")
        info = sites().set_index("site")
        wrong = c.where(~np.eye(len(c), dtype=bool)).stack()
        same = [info.venue[a] == info.venue[b] for a, b in wrong.index]
        r["errors"] = int(wrong.sum())
        r["errors_within_same_venue_group"] = int(wrong[same].sum())
        r["confusion"] = {"sites": list(map(int, c.columns)), "matrix": c.to_numpy().tolist()}
        out[label] = r
    return out


def delhi() -> dict:
    """IIT Delhi density: rolling-origin by day, plus camera identification. 40 days, 3 roads."""
    d = store.load("iitd").query("measure == 'queue'")
    y = d.pivot(index="start", columns="camera", values="density")
    days = sorted(set(y.index.normalize()))
    slot = pd.Series(y.index.hour * 4 + y.index.minute // 15, index=y.index)
    err: dict[str, list[pd.Series]] = {"flat_mean": [], "slot_mean": [], "slot_median_10d": []}
    hits = {c: 0 for c in y.columns}
    tested = days[14:]
    for day in tested:
        past = y.loc[: day - pd.Timedelta(minutes=1)]
        now = y.loc[str(day.date())]
        s = slot[past.index]
        recent = past.loc[days[days.index(day) - 10] :]
        profile = past.groupby(s).median()
        preds = {
            "flat_mean": pd.DataFrame([past.mean()] * len(now), index=now.index),
            "slot_mean": past.groupby(s).mean().reindex(slot[now.index]).set_axis(now.index),
            "slot_median_10d": recent.groupby(slot[recent.index]).median()
            .reindex(slot[now.index]).set_axis(now.index),
        }  # fmt: skip
        for k, p in preds.items():
            err[k].append((now - p).abs().mean())
        shape = profile / profile.mean()
        for c in y.columns:
            v = now[c].to_numpy() / now[c].mean()
            hits[c] += int(shape.sub(v, axis=0).abs().mean().idxmin() == c)
    mae = {k: pd.concat(v, axis=1).T.mean().round(4).to_dict() for k, v in err.items()}
    weekend = y.index.dayofweek >= 5
    gap = (y[weekend].groupby(slot[weekend]).mean() - y[~weekend].groupby(slot[~weekend]).mean()).abs()
    return {
        "days": len(days),
        "test_days": len(tested),
        "mae_by_camera": mae,
        "mae_mean": {k: round(float(np.mean(list(v.values()))), 4) for k, v in mae.items()},
        "camera_identification_accuracy": round(sum(hits.values()) / (len(tested) * 6), 4),
        "camera_identification_by_camera": {c: round(h / len(tested), 3) for c, h in hits.items()},
        "chance": round(1 / 6, 4),
        "weekday_weekend_mean_abs_gap": gap.mean().round(4).to_dict(),
    }


def plaza_seasonality() -> dict:
    """FASTag: does a monthly car profile from past years identify the plaza later?

    2022-23 against 2024, all before the 2025 Annual Pass.
    """
    d = store.load("fastag")
    w = d.pivot(index="month", columns="key", values="car_cnt")
    w.index = pd.PeriodIndex(w.index, freq="M")
    y = np.log(w.replace(0, np.nan).div(w.index.days_in_month, axis=0))

    def profile(years: list[int]) -> pd.DataFrame:
        parts = []
        for yr in years:
            p = y[y.index.year == yr]
            # Remove the plaza's own yearly level and growth so only seasonality is left.
            t = np.arange(len(p)) - (len(p) - 1) / 2
            slope = p.mul(t, axis=0).sum(min_count=len(p)) / (t**2).sum()
            parts.append((p - p.mean() - np.outer(t, slope)).set_axis(p.index.month))
        return pd.concat(parts).groupby(level=0).mean()

    a, b = profile([2022, 2023]), profile([2024])
    keep = a.columns[a.notna().all() & b.notna().all()]
    a, b = a[keep], b[keep]
    # The part all plazas share says nothing about identity.
    a, b = a.sub(a.median(axis=1), axis=0), b.sub(b.median(axis=1), axis=0)
    az, bz = a / a.std(), b / b.std()
    corr = (bz.T.to_numpy() @ az.to_numpy()) / len(az)
    own = np.diag(corr)
    rank = (corr > own[:, None]).sum(axis=1)
    office = d.drop_duplicates("key").set_index("key").loc[keep, "ro"].str.lower().to_numpy()
    best = corr.argmax(axis=1)
    return {
        "plazas": len(keep),
        "median_own_correlation": round(float(np.median(own)), 4),
        "median_other_correlation": round(float(np.median(corr[~np.eye(len(keep), dtype=bool)])), 4),
        "top1_accuracy": round(float((rank == 0).mean()), 4),
        "top1_chance": round(1 / len(keep), 5),
        "median_rank_percentile": round(float(np.median(rank) / len(keep)), 4),
        "nearest_profile_in_same_region": round(float((office == office[best]).mean()), 4),
        "same_region_chance": round(float((pd.Series(office).value_counts(normalize=True) ** 2).sum()), 4),
    }


def main() -> None:
    write("exp1_signatures", {
        "forecasting": forecasting(), "fingerprint": fingerprints(),
        "delhi": delhi(), "plaza_seasonality": plaza_seasonality(),
    })  # fmt: skip


if __name__ == "__main__":
    main()
