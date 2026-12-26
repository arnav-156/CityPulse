import numpy as np
import pandas as pd
import pytest

from citypulse import anomaly as an

MONTHS = pd.period_range("2023-09", "2023-10", freq="M")


@pytest.mark.parametrize("detector", [an.historical_average, an.seasonal_robust_z])
def test_planted_drop_gets_the_top_daily_score(traffic, detector):
    v = traffic.copy()
    v.loc["2023-10-11 07:00":"2023-10-11 12:00", "a"] *= 0.2
    day = an.daily_score(detector(v, MONTHS))
    assert day["a"].idxmax() == pd.Timestamp("2023-10-11")


def test_static_threshold_misses_what_context_finds(traffic):
    """A quiet Wednesday rush hour is ordinary by level and strange by context."""
    v = traffic.copy()
    v.loc["2023-10-11 07:00":"2023-10-11 09:00", "a"] = v["a"].mean()
    static = an.daily_score(an.static_threshold(v, MONTHS))["a"]
    context = an.daily_score(an.seasonal_robust_z(v, MONTHS))["a"]
    assert static.idxmax() != pd.Timestamp("2023-10-11") == context.idxmax()


def test_scores_use_only_the_past(traffic):
    changed = traffic.copy()
    changed.loc["2023-10-01":] *= 3
    a = an.seasonal_robust_z(traffic, MONTHS).loc["2023-09"]
    pd.testing.assert_frame_equal(a, an.seasonal_robust_z(changed, MONTHS).loc["2023-09"])


def test_cusum_finds_persistent_small_shift():
    t = pd.date_range("2023-01-01", periods=48, freq="h")
    r = pd.DataFrame({"x": np.where(np.arange(48) >= 30, 1.0, 0.0)}, t)
    c = an.cusum(r)["x"]
    assert c.iloc[:30].max() == 0 and c.iloc[-1] == pytest.approx(9)


def test_episodes_merge_and_measure():
    t = pd.date_range("2023-01-01", periods=24, freq="h")
    s = pd.DataFrame({"x": 0.0}, t)
    s.iloc[[5, 6, 8, 20]] = -4.0
    actual, expected = pd.DataFrame({"x": 50.0}, t), pd.DataFrame({"x": 100.0}, t)
    e = an.episodes(s, actual, expected, 3)
    assert len(e) == 2 and e.deviation.eq(-0.5).all() and e.start[0] == t[5] and e.end[0] == t[9]
