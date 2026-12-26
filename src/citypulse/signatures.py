"""Mobility signatures: what traffic normally looks like at a place, at an hour of the week.

A signature is a distribution, not one average. Every forecaster here predicts a block of future
hours using only earlier data, and all of them get their intervals from the same split-conformal
step, so differences in the results come from the models and not from the protocol.

Panels are wide frames: hourly local timestamps by location.
"""

import os
from collections.abc import Callable

import lightgbm as lgb
import numpy as np
import pandas as pd

WEEK = 168
# On a busy machine one thread is faster: LightGBM threads wait for each other. Results are identical.
THREADS = int(os.environ.get("CITYPULSE_THREADS", "4"))
Forecaster = Callable[[pd.DataFrame, pd.DatetimeIndex, pd.DatetimeIndex], pd.DataFrame]


def hour_of_week(index: pd.DatetimeIndex) -> np.ndarray:
    return np.asarray(index.dayofweek * 24 + index.hour)


def signature(panel: pd.DataFrame, quantiles: tuple[float, ...] = (0.1, 0.5, 0.9)) -> pd.DataFrame:
    """Hour-of-week quantiles per location, as (location, hour_of_week) rows."""
    q = panel.groupby(hour_of_week(panel.index)).quantile(list(quantiles))
    q.index.names = ["hour_of_week", "q"]
    out = q.stack().unstack("q")
    out.index.names = ["hour_of_week", "location"]
    return out.swaplevel().sort_index().rename(columns=lambda c: f"q{round(c * 100):02d}")


def _by_week(table: pd.DataFrame, index: pd.DatetimeIndex) -> pd.DataFrame:
    return table.reindex(hour_of_week(index)).set_axis(index)


def flat_mean(past: pd.DataFrame, future: pd.DatetimeIndex, hol: pd.DatetimeIndex) -> pd.DataFrame:
    """One number per location. The floor any signature must beat."""
    mean = past.iloc[-52 * WEEK :].mean()
    return pd.DataFrame([mean] * len(future), index=future)


def weekly_mean(past: pd.DataFrame, future: pd.DatetimeIndex, hol: pd.DatetimeIndex) -> pd.DataFrame:
    """Hour-of-week mean over the last year (the usual 'historical average')."""
    past = past.iloc[-52 * WEEK :]
    return _by_week(past.groupby(hour_of_week(past.index)).mean(), future)


def recent_median(
    past: pd.DataFrame, future: pd.DatetimeIndex, hol: pd.DatetimeIndex, weeks: int = 8
) -> pd.DataFrame:
    """Hour-of-week median over recent weeks: robust, and it follows drift."""
    past = past.iloc[-weeks * WEEK :]
    return _by_week(past.groupby(hour_of_week(past.index)).median(), future)


def _features(
    ref: pd.DataFrame, last_year: pd.DataFrame, index: pd.DatetimeIndex, hol: pd.DatetimeIndex
) -> pd.DataFrame:
    """Long feature table. `ref` is the recent median, `last_year` the ratio 52 weeks before."""
    day = index.normalize()
    cal = pd.DataFrame(
        {
            "hour": index.hour,
            "dow": index.dayofweek,
            "doy": index.dayofyear,
            "hol": day.isin(hol).astype(int),
            "near_hol": (day.isin(hol + pd.Timedelta(days=1)) | day.isin(hol - pd.Timedelta(days=1)))
            .astype(int),
        },
        index=index,
    )
    parts = [
        cal.assign(loc=i, ref=np.log1p(ref[c].to_numpy()), last_year=last_year[c].to_numpy())
        for i, c in enumerate(ref.columns)
    ]
    return pd.concat(parts)


def gradient_boosting(
    past: pd.DataFrame, future: pd.DatetimeIndex, hol: pd.DatetimeIndex, horizon: int = 31 * 24
) -> pd.DataFrame:
    """LightGBM (L1 loss) on the log ratio to the recent median, with calendar features.

    Training rows are built the way the forecast is made: the reference for each past block uses
    only weeks before that block.
    """
    n = len(past)
    refs = []
    for end in range(n - horizon, 9 * WEEK, -horizon):
        block = past.index[end : end + horizon]
        refs.append(recent_median(past.iloc[:end], block, hol))
    ref = pd.concat(refs[::-1])

    def ratio_last_year(index: pd.DatetimeIndex, known: pd.DataFrame) -> pd.DataFrame:
        lag = known.reindex(index - pd.Timedelta(weeks=52)).set_axis(index)
        # Level of the same hour of week around that date, from the year before.
        base = known.reindex(index - pd.Timedelta(weeks=60)).set_axis(index)
        return np.log((lag + 1) / (base + 1))

    x = _features(ref, ratio_last_year(ref.index, past), ref.index, hol)
    y = pd.concat([np.log1p(past.loc[ref.index, c]) - np.log1p(ref[c]) for c in past.columns])
    ok = y.notna().to_numpy() & x["ref"].notna().to_numpy()
    model = lgb.LGBMRegressor(
        objective="l1", n_estimators=200, learning_rate=0.05, num_leaves=31, min_child_samples=100,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.9, random_state=0, verbose=-1, n_jobs=THREADS,
        deterministic=True, force_row_wise=True,
    )  # fmt: skip
    model.fit(x[ok], y[ok], categorical_feature=["loc", "dow"])
    ref_f = recent_median(past, future, hol)
    xf = _features(ref_f, ratio_last_year(future, past), future, hol)
    log_ratio = model.predict(xf).reshape(len(past.columns), len(future)).T
    return np.expm1(np.log1p(ref_f) + log_ratio).clip(lower=0)


FORECASTERS: dict[str, Forecaster] = {
    "flat_mean": flat_mean,
    "weekly_mean": weekly_mean,
    "recent_median": recent_median,
    "lightgbm": gradient_boosting,
}


def rolling_forecast(
    panel: pd.DataFrame,
    model: Forecaster,
    months: pd.PeriodIndex,
    hol: pd.DatetimeIndex,
    history_weeks: int = 110,
) -> pd.DataFrame:
    """Refit at the start of each month and predict that month from strictly earlier hours."""
    out = []
    for m in months:
        start = m.to_timestamp()
        future = panel.index[(panel.index >= start) & (panel.index < (m + 1).to_timestamp())]
        past = panel.loc[panel.index < start].iloc[-history_weeks * WEEK :]
        out.append(model(past, future, hol))
    return pd.concat(out)


def conformal_scale(actual: pd.DataFrame, forecast: pd.DataFrame, window: int = 90) -> pd.DataFrame:
    """Spread of recent out-of-sample relative errors, per location and hour of day.

    Uses the 80th percentile of |log error| over the previous `window` days, shifted by a day so a
    value never sees its own error. Dividing an error by this gives a unit-free anomaly score.
    """
    err = np.log((actual + 1) / (forecast + 1)).abs()
    by_hour = [
        g.rolling(window, min_periods=28).quantile(0.8).shift(1)
        for _, g in err.groupby(err.index.hour)
    ]
    return pd.concat(by_hour).sort_index()


def intervals(forecast: pd.DataFrame, scale: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Nominal 80% prediction interval."""
    lo = (np.exp(np.log(forecast + 1) - scale) - 1).clip(lower=0)
    return lo, np.exp(np.log(forecast + 1) + scale) - 1


def forecast_metrics(
    actual: pd.DataFrame, forecast: pd.DataFrame, scale: pd.DataFrame, naive_mae: pd.Series
) -> pd.DataFrame:
    """Per-location MAE, RMSE, MASE, 80% interval coverage, width and pinball loss."""
    lo, hi = intervals(forecast, scale)
    ok = actual.notna() & forecast.notna() & lo.notna()
    a, f, lo, hi = (d.where(ok) for d in (actual, forecast, lo, hi))
    err = a - f

    def pinball(q: float, pred: pd.DataFrame) -> pd.DataFrame:
        d = a - pred
        return pd.DataFrame(np.maximum(q * d, (q - 1) * d), a.index, a.columns)

    return pd.DataFrame(
        {
            "mae": err.abs().mean(),
            "rmse": (err**2).mean() ** 0.5,
            "mase": err.abs().mean() / naive_mae,
            "wape": err.abs().sum() / a.sum(),
            "coverage80": ((a >= lo) & (a <= hi)).where(ok).astype(float).mean(),
            "width80": (hi - lo).mean() / a.mean(),
            "pinball": (pinball(0.1, lo) + pinball(0.5, f) + pinball(0.9, hi)).mean() / 3,
            "hours": ok.sum(),
        }
    )


def fingerprint_accuracy(panel: pd.DataFrame, split: pd.Timestamp, normalise: bool = True) -> dict:
    """Can one later week be matched to its own location's earlier signature?

    Signatures come from before `split`; each complete later week is assigned to the nearest one.
    With `normalise`, weeks are divided by their mean, so only shape can identify a location.
    High accuracy means signatures are both distinct between places and stable over time.
    """
    past, later = panel[panel.index < split], panel[panel.index >= split]
    sig = past.groupby(hour_of_week(past.index)).median()
    if normalise:
        sig = sig / sig.mean()
    hits = total = 0
    confusion = pd.DataFrame(0, index=panel.columns, columns=panel.columns)
    for _, wk in later.groupby(later.index.to_period("W")):
        if len(wk) != WEEK:
            continue
        for loc in wk.columns:
            v = wk[loc].to_numpy()
            if np.isnan(v).any() or v.mean() == 0:
                continue
            v = v / v.mean() if normalise else v
            best = sig.sub(v, axis=0).abs().mean().idxmin()
            confusion.loc[loc, best] += 1
            hits += best == loc
            total += 1
    return {"accuracy": hits / total, "weeks": total, "chance": 1 / panel.shape[1],
            "confusion": confusion}  # fmt: skip
