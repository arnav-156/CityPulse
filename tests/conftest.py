import numpy as np
import pandas as pd
import pytest


@pytest.fixture(scope="session")
def traffic() -> pd.DataFrame:
    """Two years of hourly counts at three places with different weekly shapes."""
    rng = np.random.default_rng(1)
    t = pd.date_range("2022-01-01", "2023-12-31 23:00", freq="h")
    h, weekend = t.hour.to_numpy(), t.dayofweek.to_numpy() >= 5
    commute = 200 + 800 * (np.exp(-((h - 8) ** 2) / 4) + np.exp(-((h - 17) ** 2) / 4)) * np.where(weekend, 0.3, 1)
    leisure = 200 + 900 * np.exp(-((h - 14) ** 2) / 10) * np.where(weekend, 1.6, 0.7)
    flat = np.full(len(t), 500.0)
    noise = np.exp(rng.normal(0, 0.08, (len(t), 3)))
    return pd.DataFrame(np.column_stack([commute, leisure, flat]) * noise, t, ["a", "b", "c"])
