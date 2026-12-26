"""Context-aware anomaly detection.

All detectors return an hourly score per location (bigger is stranger) and use only data from
before each scored hour's month, so they can be compared like for like. A score says that traffic
was unusual. It does not say why.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from citypulse.signatures import WEEK, hour_of_week, recent_median

YEAR = 52 * WEEK


def _monthly(panel: pd.DataFrame, months: pd.PeriodIndex, score) -> pd.DataFrame:  # noqa: ANN001
    """Apply `score(past, block)` month by month, where `past` ends before the block starts."""
    out = []
    for m in months:
        block = panel.loc[str(m)]
        out.append(score(panel.loc[panel.index < block.index[0]].iloc[-YEAR:], block))
    return pd.concat(out)


def static_threshold(volume: pd.DataFrame, months: pd.PeriodIndex) -> pd.DataFrame:
    """Distance from the location's overall mean. Ignores time of day on purpose (baseline)."""
    return _monthly(volume, months, lambda p, b: ((b - p.mean()) / p.std()).abs())


def historical_average(volume: pd.DataFrame, months: pd.PeriodIndex) -> pd.DataFrame:
    """Distance from the hour-of-week mean, in units of the location's overall spread."""

    def score(p: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
        mean = p.groupby(hour_of_week(p.index)).mean().reindex(hour_of_week(b.index))
        return ((b - mean.set_axis(b.index)) / p.std()).abs()

    return _monthly(volume, months, score)


def seasonal_robust_z(volume: pd.DataFrame, months: pd.PeriodIndex) -> pd.DataFrame:
    """Hour-of-week median and MAD, so each hour has its own idea of normal spread."""

    def score(p: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
        g = hour_of_week(p.index)
        med = p.groupby(g).median()
        mad = (p - med.reindex(g).set_axis(p.index)).abs().groupby(g).median() * 1.4826
        how = hour_of_week(b.index)
        spread = mad.reindex(how).set_axis(b.index).clip(lower=1)
        return ((b - med.reindex(how).set_axis(b.index)) / spread).abs()

    return _monthly(volume, months, score)


def forecast_residual(
    actual: pd.DataFrame, forecast: pd.DataFrame, scale: pd.DataFrame
) -> pd.DataFrame:
    """Signed log error over its recent spread. Beyond +-1 is outside the 80% interval."""
    return np.log((actual + 1) / (forecast + 1)) / scale


def isolation_forest(
    volume: pd.DataFrame, speed: pd.DataFrame, months: pd.PeriodIndex, seed: int = 0
) -> pd.DataFrame:
    """Isolation Forest on volume and speed relative to the recent hour-of-week median."""
    out = []
    for m in months:
        block = volume.loc[str(m)].index
        start = block[0]
        cols = {}
        past_idx = volume.index[volume.index < start][-YEAR:]
        rel_v, rel_s = [], []
        for idx, known in ((past_idx, start), (block, start)):
            v0 = recent_median(volume.loc[volume.index < known], idx, None, weeks=26)
            s0 = recent_median(speed.loc[speed.index < known], idx, None, weeks=26)
            rel_v.append(np.log((volume.loc[idx] + 1) / (v0 + 1)))
            rel_s.append(speed.loc[idx] / s0)
        for c in volume.columns:
            train = np.column_stack([rel_v[0][c], rel_s[0][c]])
            train = train[~np.isnan(train).any(axis=1)]
            test = np.column_stack([rel_v[1][c], rel_s[1][c]])
            ok = ~np.isnan(test).any(axis=1)
            s = np.full(len(test), np.nan)
            if len(train) > 1000 and ok.any():
                forest = IsolationForest(n_estimators=100, max_samples=256, random_state=seed)
                s[ok] = -forest.fit(train).score_samples(test[ok])
            cols[c] = s
        out.append(pd.DataFrame(cols, index=block))
    return pd.concat(out)


def cusum(residual: pd.DataFrame, slack: float = 0.5, cap: float = 50) -> pd.DataFrame:
    """Two-sided CUSUM of residual scores, reset daily: finds shifts that persist for hours."""
    r = residual.fillna(0).clip(-5, 5).to_numpy()
    up, down = np.zeros(r.shape[1]), np.zeros(r.shape[1])
    out = np.empty_like(r)
    midnight = np.asarray(residual.index.hour == 0)
    for i in range(len(r)):
        if midnight[i]:
            up[:], down[:] = 0, 0
        up = np.clip(up + r[i] - slack, 0, cap)
        down = np.clip(down - r[i] - slack, 0, cap)
        out[i] = np.maximum(up, down)
    return pd.DataFrame(out, residual.index, residual.columns).where(residual.notna())


def daily_score(hourly: pd.DataFrame, hours: int = 3) -> pd.DataFrame:
    """A day's score is its worst run of `hours` consecutive hours. Sparse days are null."""
    run = hourly.abs().rolling(hours, min_periods=hours).mean()
    day = run.groupby(run.index.normalize())
    return day.max().where(day.count() >= 12)


def episodes(
    score: pd.DataFrame, actual: pd.DataFrame, forecast: pd.DataFrame, threshold: float
) -> pd.DataFrame:
    """Merge flagged hours into episodes (gaps of up to two hours are bridged)."""
    rows = []
    for c in score.columns:
        s = score[c]
        hit = s.abs() >= threshold
        t = s.index[hit]
        if len(t) == 0:
            continue
        run = (t.to_series().diff() > pd.Timedelta(hours=3)).cumsum().to_numpy()
        for _, idx in t.to_series().groupby(run):
            span = slice(idx.iloc[0], idx.iloc[-1])
            a, f = actual.loc[span, c].sum(), forecast.loc[span, c].sum()
            peak = s.loc[span].abs().max()
            rows.append((c, idx.iloc[0], idx.iloc[-1] + pd.Timedelta(hours=1), len(idx), a, f,
                         a / f - 1 if f else np.nan, peak))  # fmt: skip
    cols = ["location", "start", "end", "hours", "observed", "expected", "deviation", "severity"]
    return pd.DataFrame(rows, columns=cols)
