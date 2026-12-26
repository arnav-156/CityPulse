import numpy as np
import pandas as pd
import pytest

from citypulse import impact as im


@pytest.fixture(scope="module")
def sensors():
    """Eight sensors, two venues, shared daily shocks, one +20% three-day event a year at 'v'."""
    rng = np.random.default_rng(3)
    t = pd.date_range("2022-01-01", "2024-12-31")
    shared = np.cumsum(rng.normal(0, 0.01, len(t))) + 0.2 * np.sin(2 * np.pi * t.dayofweek / 7)
    y = pd.DataFrame(8 + np.asarray(shared)[:, None] + rng.normal(0, 0.03, (len(t), 8)), t, range(8))
    venue = pd.Series(["v"] * 4 + ["w"] * 4, range(8))
    busy = pd.DataFrame(False, t, range(8))
    spans = [(pd.Timestamp(f"{yr}-07-0{d}"),) for yr, d in ((2022, 1), (2023, 7), (2024, 5))]
    spans = [(s, s + pd.Timedelta(days=2)) for (s,) in spans]
    for a, b in spans:
        y.loc[a:b, [0, 1, 2, 3]] += np.log(1.2)
        busy.loc[a:b, [0, 1, 2, 3]] = True
    return im.EventStudy(y, busy, venue), spans


def test_event_study_recovers_planted_effect(sensors):
    es, spans = sensors
    r = es.effect("v", *spans[0])
    assert r.estimate == pytest.approx(np.log(1.2), abs=0.05)
    assert r.p_value < 0.02 and r.lo95 < np.log(1.2) < r.hi95
    p = es.pooled("v", spans)
    assert p["editions"] == 3 and p["p_value"] < 0.01


def test_event_study_is_quiet_without_an_event(sensors):
    es, _ = sensors
    days = pd.date_range("2022-02-04", "2024-12-06", freq="21D")
    r = [es.effect("w", d, d + pd.Timedelta(days=2)) for d in days]
    p = [x.p_value for x in r if x]  # None where the controls had their own event
    assert len(p) > 40 and np.mean(np.array(p) < 0.05) < 0.15


def test_moving_festival_is_separated_from_its_usual_month():
    rng = np.random.default_rng(0)
    months = pd.period_range("2022-01", "2026-11", freq="M")
    dates = pd.Series(pd.to_datetime(["2022-10-24", "2023-11-12", "2024-10-31", "2025-10-20", "2026-11-08"]))
    season = np.where(months.month == 10, 0.1, 0) + 0.01 * np.arange(len(months)) / 12
    z = im.window_share(dates, months, 7, 7)
    assert z.sum() == pytest.approx(5)
    y = pd.Series(season + 0.05 * z + rng.normal(0, 0.004, len(months)), months)
    r = im.moving_festival(y, dates)
    assert r["estimate"] == pytest.approx(0.05, abs=0.015) and r["p_value"] < 0.05


def test_epicentre_effect_and_placebo():
    rng = np.random.default_rng(0)
    n = 600
    lat, lon = pd.Series(rng.uniform(10, 30, n)), pd.Series(rng.uniform(72, 88, n))
    d = im.km(lat, lon, 25.4, 81.9)
    e = pd.Series(rng.normal(0, 0.1, n)) + np.where(d < 150, 0.6, 0)
    r = im.epicentre_effect(e, lat, lon, (25.4, 81.9), radius=150)
    assert r["estimate"] == pytest.approx(0.6, abs=0.12) and r["p_value"] < 0.02


def test_synthetic_control_recovers_gap():
    rng = np.random.default_rng(0)
    m = pd.period_range("2022-01", "2025-06", freq="M")
    x = pd.DataFrame(rng.normal(0, 0.1, (len(m), 12)).cumsum(0), m)
    y = 0.6 * x[0] + 0.4 * x[1] + 3 + rng.normal(0, 0.01, len(m))
    y.loc["2025-01":] += 0.5
    r = im.synthetic_control(y, x, slice("2022-01", "2024-12"), slice("2025-01", None))
    assert r["effect"] == pytest.approx(0.5, abs=0.05) and r["p_value"] < 0.1


def test_benjamini_hochberg():
    p = im.benjamini_hochberg(pd.Series([0.01, 0.04, 0.03, 0.5]))
    assert p.round(4).tolist() == [0.04, 0.0533, 0.0533, 0.5]


def test_undefined_estimate_has_no_p_value():
    e = pd.Series(np.zeros(100))
    lat, lon = pd.Series(np.linspace(8, 20, 100)), pd.Series(np.linspace(72, 80, 100))
    r = im.epicentre_effect(e, lat, lon, (34.0, 90.0))
    assert np.isnan(r["estimate"]) and np.isnan(r["p_value"])
