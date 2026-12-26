"""Event impact estimation with placebo-based inference.

Three designs, matched to what each data source can support:

* `EventStudy`: dated events near hourly sensors. Same weekdays in neighbouring weeks form the
  baseline and sensors near other venues are controls (difference-in-differences).
* `moving_festival`: national festivals whose Gregorian month shifts between years, on monthly data.
* `epicentre_effect`: one mega-event at a known place, on monthly data, by distance.

Estimates are log changes. They measure association under parallel-trends assumptions; whether a
causal reading is justified is argued per experiment in the report, not here.
"""

from dataclasses import dataclass
from itertools import permutations

import numpy as np
import pandas as pd
from scipy.optimize import nnls

from citypulse.ingestion.plazas import km


def daily_log_volume(hourly: pd.DataFrame, min_hours: int = 23) -> pd.DataFrame:
    """Log of daily totals; days missing more than the clock-change hour are null."""
    day = hourly.groupby(hourly.index.normalize())
    return np.log(day.sum().where(day.count() >= min_hours).replace(0, np.nan))


def weekday_deviation(y: pd.DataFrame, busy: pd.DataFrame, weeks: int = 4) -> pd.DataFrame:
    """Each day minus the mean of the same weekday up to `weeks` before and after.

    Event days never serve as reference days. At least three reference days are required.
    """
    clean = y.mask(busy.reindex(y.index, fill_value=False))
    lags = [clean.shift(7 * k) for k in range(-weeks, weeks + 1) if k]
    stack = np.stack([lag.to_numpy() for lag in lags])
    n = (~np.isnan(stack)).sum(axis=0)
    total = np.nansum(stack, axis=0)
    ref = np.divide(total, n, out=np.full_like(total, np.nan), where=n >= 3)
    return y - ref


@dataclass(frozen=True)
class Effect:
    estimate: float
    placebo_sd: float
    p_value: float
    lo95: float
    hi95: float
    n_placebo: int
    n_treated: int
    n_control: int


def _against_placebo(est: float, placebo: np.ndarray) -> dict:
    """Two-sided placebo p-value, and a 95% interval from inverting the placebo distribution."""
    if np.isnan(est) or len(placebo) < 10:
        # Comparisons with NaN are all false, which would otherwise yield the smallest p-value.
        nan = float("nan")
        return {"estimate": est, "placebo_sd": nan, "p_value": nan, "lo95": nan, "hi95": nan,
                "n_placebo": len(placebo)}  # fmt: skip
    centred = placebo - np.median(placebo)
    lo, hi = np.quantile(centred, [0.025, 0.975])
    return {
        "estimate": est,
        "placebo_sd": float(placebo.std(ddof=1)),
        "p_value": float((1 + (np.abs(centred) >= abs(est)).sum()) / (1 + len(placebo))),
        "lo95": est - hi,
        "hi95": est - lo,
        "n_placebo": len(placebo),
    }


class EventStudy:
    """Difference-in-differences for dated events near groups of sensors."""

    def __init__(self, y: pd.DataFrame, busy: pd.DataFrame, venue: pd.Series) -> None:
        self.busy, self.venue = busy, venue  # venue: site -> venue name
        self.deviation = weekday_deviation(y, busy)

    def series(self, venue: str) -> pd.DataFrame:
        """Daily treated-minus-control deviation, with the number of sensors behind it."""
        near = self.venue.index[self.venue == venue]
        far = self.venue.index[self.venue != venue]
        controls = self.deviation[far].mask(self.busy[far])
        treated = self.deviation[near]
        diff = treated.mean(axis=1) - controls.mean(axis=1)
        n_t, n_c = treated.notna().sum(axis=1), controls.notna().sum(axis=1)
        return pd.DataFrame({"diff": diff.where(n_c >= 3), "n_treated": n_t, "n_control": n_c})

    def windows(self, venue: str, days: int) -> tuple[pd.Series, pd.Series]:
        """Mean effect over every `days`-long window by first day, and which windows are null.

        Null windows keep a week's distance from the venue's own events, so spillover cannot
        enter the placebo distribution.
        """
        diff = self.series(venue)["diff"]
        need = max(1, int(np.ceil(days * 0.6)))
        window = diff.rolling(days, min_periods=need).mean().shift(1 - days)
        busy = self.busy[self.venue.index[self.venue == venue]].any(axis=1)
        near = busy.rolling(2 * 7 + days, center=True, min_periods=1).max().astype(bool)
        return window, ~near & window.notna()

    def effect(
        self, venue: str, start: pd.Timestamp, end: pd.Timestamp, shift: int = 0
    ) -> Effect | None:
        """Effect over the event days against all same-weekday windows without an event.

        `shift` moves the window by whole days: a check on the weeks before and after.
        """
        days = (end - start).days + 1
        window, null = self.windows(venue, days)
        at = start + pd.Timedelta(days=shift)
        if np.isnan(window.get(at, np.nan)):
            return None
        placebo = window[null & (window.index.dayofweek == at.dayofweek) & (window.index != at)]
        obs = self.series(venue).loc[at : at + pd.Timedelta(days=days - 1)]
        return Effect(
            **_against_placebo(float(window[at]), placebo.to_numpy()),
            n_treated=int(obs["n_treated"].max()),
            n_control=int(obs["n_control"].max()),
        )

    def pooled(self, venue: str, spans: list[tuple], draws: int = 4999, seed: int = 0) -> dict:
        """Average effect over an event's yearly editions.

        The null redraws one ordinary same-weekday window from each edition's own year.
        """
        rng = np.random.default_rng(seed)
        est, null = [], []
        for start, end in spans:
            window, ok = self.windows(venue, (end - start).days + 1)
            if np.isnan(window.get(start, np.nan)):
                continue
            same = ok & (window.index.dayofweek == start.dayofweek)
            pool = window[same & (window.index.year == start.year)].to_numpy()
            est.append(window[start])
            null.append(rng.choice(pool, draws))
        if not est:
            return {}
        return _against_placebo(float(np.mean(est)), np.mean(null, axis=0)) | {"editions": len(est)}


def window_share(dates: pd.Series, months: pd.PeriodIndex, before: int, after: int) -> np.ndarray:
    """Bell-Hillmer regressor: the share of each festival window that falls in each month."""
    share = pd.Series(0.0, index=months)
    for d in dates:
        days = pd.date_range(d - pd.Timedelta(days=before), d + pd.Timedelta(days=after))
        for m, n in days.to_period("M").value_counts().items():
            if m in share.index:
                share[m] += n / len(days)
    return share.to_numpy()


def _calendar_design(months: pd.PeriodIndex, breaks: list[str]) -> np.ndarray:
    """Intercept, trend, month-of-year dummies, weekend share and level shifts."""
    t = np.arange(len(months))
    month = np.asarray(months.month)
    dummies = np.column_stack([(month == k).astype(float) for k in range(2, 13)])
    weekend = np.array(
        [(pd.date_range(m.start_time, m.end_time, freq="D").dayofweek >= 5).mean() for m in months]
    )
    steps = [(months >= pd.Period(b, "M")).astype(float) for b in breaks]
    return np.column_stack([np.ones(len(t)), t / 12, (t / 12) ** 2, dummies, weekend, *steps])


def moving_festival(
    y: pd.Series, dates: pd.Series, before: int = 7, after: int = 7, breaks: tuple[str, ...] = ()
) -> dict:
    """Effect of a festival window on log monthly volume per day.

    Identified only because the festival changes month between years. The null distribution
    reassigns the observed month-and-day dates to years in every possible order.
    """
    months = pd.PeriodIndex(y.index, freq="M")
    x0 = _calendar_design(months, list(breaks))
    q, _ = np.linalg.qr(x0)

    y_r = y.to_numpy() - q @ (q.T @ y.to_numpy())

    def slope(z: np.ndarray) -> float:
        z_r = z - q @ (q.T @ z)
        return float(z_r @ y_r / (z_r @ z_r)) if z_r @ z_r > 1e-6 else np.nan

    n = len(dates)
    # share[i][j]: regressor contribution if year i had held the festival on year j's date.
    share = [
        [window_share(pd.Series([d.replace(year=own.year)]), months, before, after) for d in dates]
        for own in dates
    ]
    same = tuple(range(n))
    est = slope(sum(share[i][i] for i in same))
    null = [slope(sum(share[i][j] for i, j in enumerate(o))) for o in permutations(same) if o != same]
    null_a = np.array(null)
    null_a = null_a[~np.isnan(null_a)]
    p = (1 + (np.abs(null_a) >= abs(est)).sum()) / (1 + len(null_a)) if np.isfinite(est) else np.nan
    z = sum(share[i][i] for i in same)
    left = z - q @ (q.T @ z)
    return {"estimate": est, "p_value": float(p), "n_placebo": len(null_a),
            # Share of the regressor's variation that month-of-year and trend cannot explain.
            "identifying_share": float(left @ left / ((z - z.mean()) ** 2).sum()),
            "null_sd": float(null_a.std(ddof=1)), "months": len(y)}  # fmt: skip


def excess_change(
    y: pd.DataFrame, month: str, base: list[str], control_years: list[int]
) -> pd.Series:
    """Per location: change from `base` months to `month`, minus the usual change in other years.

    `y` is log volume per day (months by location). `base` months are given for the event year and
    are shifted along with the event month for each control year.
    """
    event = pd.Period(month, "M")
    bases = [pd.Period(b, "M") for b in base]
    y = y.set_axis(pd.PeriodIndex(y.index, freq="M"))

    def change(shift: int) -> pd.Series:
        return y.loc[event + shift] - y.reindex([b + shift for b in bases]).mean(skipna=False)

    usual = pd.DataFrame({yr: change((yr - event.year) * 12) for yr in control_years})
    return change(0) - usual.mean(axis=1, skipna=True)


def epicentre_effect(
    excess: pd.Series, lat: pd.Series, lon: pd.Series, centre: tuple[float, float],
    radius: float = 100, far: float = 600, min_plazas: int = 5,
) -> dict:  # fmt: skip
    """Mean excess change within `radius` km minus that beyond `far` km.

    Placebo in space: the same contrast around every other plaza whose circle does not touch the
    real one.
    """
    ok = excess.notna() & lat.notna() & lon.notna()
    e, la, lo = excess[ok].to_numpy(), lat[ok].to_numpy(), lon[ok].to_numpy()

    def contrast(a: float, b: float) -> float:
        d = km(la, lo, a, b)
        if (d <= radius).sum() < min_plazas or (d >= far).sum() < 30:
            return np.nan
        return float(e[d <= radius].mean() - np.median(e[d >= far]))

    est = contrast(*centre)
    away = km(la, lo, *centre) > far  # nowhere the event could plausibly reach
    null = np.array([contrast(a, b) for a, b in zip(la[away], lo[away], strict=True)])
    null = null[~np.isnan(null)]
    return _against_placebo(est, null) | {"n_treated": int((km(la, lo, *centre) <= radius).sum())}


def benjamini_hochberg(p: pd.Series) -> pd.Series:
    """False-discovery-rate adjusted p-values."""
    order = p.sort_values(ascending=False)
    rank = np.arange(len(p), 0, -1)
    return (order * len(p) / rank).cummin().clip(upper=1).reindex(p.index)


def synthetic_control(treated: pd.Series, donors: pd.DataFrame, pre: slice, post: slice) -> dict:
    """Demeaned synthetic control: non-negative donor weights summing to one.

    Inference compares post/pre error ratios after giving each donor its turn as the treated unit.
    """

    def fit(y: pd.Series, x: pd.DataFrame) -> tuple[pd.Series, np.ndarray]:
        yd, xd = y - y.loc[pre].mean(), x - x.loc[pre].mean()
        big = 1e3  # weight on the adding-up constraint
        a = np.vstack([xd.loc[pre].to_numpy(), np.full(x.shape[1], big)])
        w, _ = nnls(a, np.append(yd.loc[pre].to_numpy(), big))
        return yd - xd @ w, w

    def ratio(gap: pd.Series) -> float:
        return float(np.sqrt((gap.loc[post] ** 2).mean() / (gap.loc[pre] ** 2).mean()))

    gap, w = fit(treated, donors)
    null = np.array([ratio(fit(donors[c], donors.drop(columns=c))[0]) for c in donors])
    top = pd.Series(w, donors.columns).sort_values(ascending=False)
    return {
        "effect": float(gap.loc[post].mean()),
        "pre_rmse": float(np.sqrt((gap.loc[pre] ** 2).mean())),
        "rmspe_ratio": ratio(gap),
        "p_value": float((1 + (null >= ratio(gap)).sum()) / (1 + len(null))),
        "donors": donors.shape[1],
        "weights": top[top > 0.01].round(3).to_dict(),
        "gap": {str(k): round(float(v), 4) for k, v in gap.items()},
    }
