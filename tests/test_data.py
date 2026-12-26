"""Checks on the built tables and the event registry. Table checks skip if data is not built."""

import pandas as pd
import pytest

from citypulse import events, store, validation

pytestmark = pytest.mark.filterwarnings("ignore")


def _load(name):
    if not store.table_path(name).exists():
        pytest.skip(f"{name} not built")
    return store.load(name)


def test_event_registry_is_complete_and_sourced():
    e = events.registry()
    assert e.event_id.is_unique and e.notna().drop(columns="notes").all().all()
    assert (e.event_end >= e.event_start).all() and e.source_url.str.startswith("https://").all()


def test_fastag_table():
    r = validation.check_fastag(_load("fastag"))
    assert r["missing_months"] == [] and r["class_sum_differs_from_total"] == 0
    assert r["negative_counts"] == r["duplicates"] == 0


def test_webtris_table():
    d = _load("webtris")
    r = validation.check_webtris(d)
    assert r["negative_volume"] == r["duplicates"] == 0 and r["sites"] == 20
    assert r["hours"] == 20 * len(pd.date_range("2022-01-01", "2025-12-31 23:00", freq="h"))


def test_iitd_table():
    r = validation.check_iitd(_load("iitd"))
    assert r["days"] == 40 and r["outside_0_1"] == 0 and r["duplicates"] == 0
