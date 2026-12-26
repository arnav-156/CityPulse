import pandas as pd
import pytest

from citypulse.ingestion import fastag, fetch, webtris


@pytest.mark.parametrize(
    ("cell", "value"), [("1,15,461", 115461), ("-", 0), (None, None), ("RO", None), (12, 12)]
)
def test_number(cell, value):
    assert fastag.number(cell) == value


@pytest.mark.parametrize(
    ("text", "month"),
    [("for the Month of Sept 2026", "2026-09"), ("Jan-2025.pdf", "2025-01"), ("nov-26", "2026-11"),
     ("Annual Report", None)],
)  # fmt: skip
def test_month_of(text, month):
    assert fastag.month_of(text) == month


def test_columns_survive_spelling_changes():
    assert fastag.column("4-6 Axle Cnt") == "axle4_6_cnt"
    assert fastag.column("Bus/Truck Count") == "bus_truck_cnt"
    assert fastag.column("Toll Plaza Name") == "plaza"
    assert fastag.plaza_key("Akshda TOLL PLAZA") == fastag.plaza_key("akshda Toll Plaza")


def _report(rows):
    base = {v: 0 for v in fastag.VALUES}
    return pd.DataFrame([base | r | {"total_cnt": r["car_cnt"], "ro": "r"} for r in rows])


def test_clean_prefers_excel_and_sums_split_rows():
    raw = _report([
        {"plaza": "A Toll Plaza", "piu": "x", "month": "2025-01", "file": "a.pdf", "car_cnt": 9},
        {"plaza": "A Toll Plaza", "piu": "x", "month": "2025-01", "file": "a.xlsx", "car_cnt": 10},
        {"plaza": "A Toll Plaza", "piu": "y", "month": "2025-01", "file": "a.xlsx", "car_cnt": 5},
        {"plaza": "A Toll Plaza", "piu": "x", "month": "2025-02", "file": "b.pdf", "car_cnt": 7},
        {"plaza": "A Toll Plaza", "piu": "x", "month": "2025-03", "file": "c.pdf", "car_cnt": 8},
    ])  # fmt: skip
    out = fastag.clean(raw).set_index("month")["car_cnt"]
    assert out.to_dict() == {"2025-01": 15, "2025-02": 7, "2025-03": 8}


def test_hour_with_missing_quarter_is_null_not_filled():
    q = pd.DataFrame(
        {"site": 1, "hour": pd.Timestamp("2022-01-01 05:00"), "quarter": range(4), "volume": 10.0,
         "speed": 60.0, "v_661_1160": 1.0, "v_1160": 1.0}
    )  # fmt: skip
    full = webtris.to_hourly(q).set_index("hour").loc["2022-01-01 05:00"]
    assert full.volume == 40 and full.speed_mph == 60 and full.long_share == 0.2
    part = webtris.to_hourly(q.iloc[:3]).set_index("hour").loc["2022-01-01 05:00"]
    assert pd.isna(part.volume)


def test_verify_reports_changed_and_missing_files(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "RAW", tmp_path)
    monkeypatch.setattr(fetch, "MANIFESTS", tmp_path / "m")
    (tmp_path / "s").mkdir()
    for n in ("ok", "changed"):
        (tmp_path / "s" / n).write_text(n)
    rec = {n: fetch.Record("s", n, "u", fetch.sha256(tmp_path / "s" / n), 1, "t", "l") for n in ("ok", "changed")}
    rec["gone"] = fetch.Record("s", "gone", "u", "0", 1, "t", "l")
    fetch.write_manifest("s", rec)
    (tmp_path / "s" / "changed").write_text("edited")
    assert fetch.verify("s") == ["changed", "gone"]
