import numpy as np
import pandas as pd
import pytest

from citypulse import signatures as sig

HOL = pd.DatetimeIndex(["2022-12-25", "2023-12-25"])


@pytest.mark.parametrize("name", sig.FORECASTERS)
def test_forecast_never_sees_the_future(traffic, name):
    months = pd.period_range("2023-10", "2023-10", freq="M")
    changed = traffic.copy()
    changed.loc["2023-10-01":] *= 7
    a = sig.rolling_forecast(traffic, sig.FORECASTERS[name], months, HOL)
    b = sig.rolling_forecast(changed, sig.FORECASTERS[name], months, HOL)
    pd.testing.assert_frame_equal(a, b)


def test_signature_beats_flat_mean_and_intervals_cover(traffic):
    months = pd.period_range("2023-01", "2023-12", freq="M")
    res = {}
    for name in ("flat_mean", "recent_median"):
        f = sig.rolling_forecast(traffic, sig.FORECASTERS[name], months, HOL)
        a = traffic.loc[f.index]
        m = sig.forecast_metrics(a, f, sig.conformal_scale(a, f), pd.Series(1.0, a.columns))
        res[name] = m
    assert res["recent_median"].mae["a"] < 0.3 * res["flat_mean"].mae["a"]
    assert res["recent_median"].coverage80.between(0.76, 0.84).all()


def test_scale_excludes_own_error(traffic):
    f = traffic.rolling(24).mean()
    a = traffic.copy()
    s1 = sig.conformal_scale(a, f)
    a.iloc[-1] *= 100
    assert np.allclose(s1.iloc[-1], sig.conformal_scale(a, f).iloc[-1])


def test_fingerprint_identifies_distinct_places(traffic):
    assert sig.fingerprint_accuracy(traffic, pd.Timestamp("2023-01-01"))["accuracy"] > 0.95
