"""IHMCL monthly FASTag transaction reports (toll plaza x vehicle class x month)."""

import io
import logging
import re
import zipfile
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import openpyxl
import pandas as pd
import pypdfium2 as pdfium
import requests

from citypulse.ingestion.fetch import HEADERS, fetch
from citypulse.paths import RAW

log = logging.getLogger(__name__)

SOURCE = "fastag"
PAGE = "https://ihmcl.co.in/etc-transaction-reports/"
LICENCE = "Public government-company report; no explicit open licence, do not redistribute raw"
# Report links only: the page also carries annual reports, policies and booklets.
REPORT = re.compile(
    r"/(?:[A-Z][a-z]{2,3}[a-z]*-20\d\d(?:-1)?(?:_2)?|(?:Aug|Sept|Oct)-2025-ETC-Data"
    r"|VC[-_]wise[-_]etc[-_]data[-_].*|vcwisemonthly.*|reupload.*"
    r"|[A-Z][a-z]+-2\d+-Annual-Pass-Data.*|Annual-Pass-Data.*"
    r"|MLFF.*|VC_Wise_Monthly_Data.*)\.(?:pdf|xlsx|zip)$",
    re.IGNORECASE,
)


def report_urls(html: str) -> dict[str, str]:
    """Map a unique local name (upload year-month + file name) to each report URL."""
    urls = [u for u in re.findall(r'href="([^"]+)"', html) if REPORT.search(u)]
    return {"_".join(u.split("/uploads/")[1].split("/")): u for u in urls}


def download() -> list[str]:
    r = requests.get(PAGE, headers=HEADERS, timeout=60)
    r.raise_for_status()
    return fetch(SOURCE, report_urls(r.text), LICENCE, workers=8)


CLASSES = ["car", "lcv", "bus_truck", "axle3", "axle4_6", "oversize"]
VALUES = [f"{c}_{x}" for c in [*CLASSES, "total"] for x in ("cnt", "amt")]
MONTH_CELL = re.compile(r"month([_ ]?-?[_ ]?year)?|[A-Za-z]{3,9}-\d\d(\d\d)?", re.IGNORECASE)
HEADER_WORD = re.compile(r"[A-Z0-9_-]+")
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def column(header: str) -> str | None:
    """Canonical name for a report column. Spelling differs between months."""
    h = re.sub(r"[^a-z0-9]+", "_", header.lower()).strip("_")
    kind = "cnt" if re.search(r"cnt|count", h) else "amt" if re.search(r"amt|amount", h) else None
    if kind is None:
        return {"plaza_name": "plaza", "toll_plaza_name": "plaza", "piu": "piu", "ro": "ro"}.get(h)
    for pattern, name in [
        ("car", "car"),
        ("lcv", "lcv"),
        ("bus", "bus_truck"),
        ("4.*6|mav", "axle4_6"),
        ("3", "axle3"),
        ("osv|over", "oversize"),
        ("total", "total"),
    ]:
        if re.search(pattern, h):
            return f"{name}_{kind}"
    return None


def number(cell: object) -> float | None:
    """'1,15,461' -> 115461; '-' -> 0 (the reports print a dash for zero); blank -> None."""
    if cell is None:
        return None
    text = re.sub(r"[,\s]", "", str(cell))
    if text in {"-", "\u2013"}:
        return 0.0
    return float(text) if re.fullmatch(r"\d+(\.\d+)?", text) else None


def month_of(text: str) -> str | None:
    """'...for the Month of Sept 2026' or 'Jan-2025.pdf' -> '2026-09' / '2025-01'."""
    m = re.search(r"([A-Za-z]{3,9})[a-z]*[\s_'\u2019-]*(20\d\d|\d\d)(?!\d)", text)
    while m:
        mon = m.group(1).lower()[-9:]
        for i, name in enumerate(MONTHS, 1):
            if mon.startswith(name):
                year = int(m.group(2)) % 100 + 2000
                return f"{year}-{i:02d}"
        m = re.compile(m.re.pattern).search(text, m.end())
    return None


def table_rows(rows: list[list], columns: list[str | None] | None) -> tuple[list[dict], list]:
    """Turn raw table rows into records, picking up the header row whenever one appears."""
    out = []
    for row in rows:
        named = [column(str(c)) if c else None for c in row]
        if "plaza" in named and "car_cnt" in named:
            columns = named
            continue
        if columns is None or len(row) != len(columns):
            if columns is not None and any(row):
                log.warning("row width %d does not match header %d", len(row), len(columns))
            continue
        rec = {c: v for c, v in zip(columns, row, strict=True) if c}
        for c in VALUES:
            rec[c] = number(rec.get(c))
        for c in ("plaza", "piu", "ro"):
            rec[c] = " ".join(str(rec.get(c) or "").replace("\u200b", "").split())
        if rec["plaza"] and rec["car_cnt"] is not None:
            out.append(rec)
    return out, columns


def page_words(page: pdfium.PdfPage) -> list[tuple[float, str]]:
    """(x centre, word) in the order the PDF draws them, which is cell by cell, row by row."""
    tp = page.get_textpage()
    out = []
    for m in re.finditer(r"\S+", tp.get_text_range()):
        left = tp.get_charbox(m.start())[0]
        right = tp.get_charbox(m.end() - 1)[2]
        out.append(((left + right) / 2, m.group()))
    return out


def parse_pdf(data: bytes) -> list[dict]:
    """Read a report as records: name words, then one number for every numeric column.

    Words are told apart by position, because names may contain numbers ("Raipur 2"). A record
    ends once all numeric columns are filled.
    """
    out: list[dict] = []
    centres: dict[str, float] = {}
    names: list[tuple[float, str]] = []
    numbers: list[float] = []
    for page in pdfium.PdfDocument(data):
        for x, word in page_words(page):
            head = column(word) if HEADER_WORD.fullmatch(word) else None
            if head:
                # The first page's header sets the layout; repeated headers only reset the state.
                if head not in centres:
                    centres[head] = x
                names, numbers = [], []
                continue
            if "car_cnt" not in centres:
                continue  # title above the header
            columns = [c for c in centres if c in VALUES]
            is_number = x > (centres["ro"] + centres["car_cnt"]) / 2
            if not is_number:
                if numbers:
                    log.warning("incomplete row %s %s", " ".join(w for _, w in names), numbers)
                    names, numbers = [], []
                if not MONTH_CELL.fullmatch(word):
                    names.append((x, word))
                continue
            value = number(word)
            if value is None or not names:
                continue  # title and footer text to the right of the name columns
            numbers.append(value)
            if len(numbers) == len(columns):
                out.append(_record(names, numbers, columns, centres))
                names, numbers = [], []
    return out


def _record(names: list, numbers: list, columns: list[str], centres: dict[str, float]) -> dict:
    rec: dict = dict.fromkeys(VALUES) | dict(zip(columns, numbers, strict=True))
    cells: dict[str, list[str]] = {"plaza": [], "piu": [], "ro": []}
    for x, word in names:
        cells[min(cells, key=lambda c: abs(centres[c] - x))].append(word)
    return rec | {k: " ".join(v) for k, v in cells.items()}


def parse_xlsx(data: bytes) -> list[dict]:
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    out: list[dict] = []
    for ws in wb:
        out += table_rows([list(r) for r in ws.iter_rows(values_only=True)], None)[0]
    return out


def parse_report(job: tuple[str, bytes]) -> tuple[str, list[dict]]:
    name, data = job
    return name, parse_xlsx(data) if name.lower().endswith("xlsx") else parse_pdf(data)


def reports() -> Iterator[tuple[str, bytes]]:
    """Every monthly vehicle-class report, looking inside the yearly zip archives."""
    skip = re.compile(r"annual.?pass|MLFF|VC_Wise_Monthly_Data", re.IGNORECASE)
    for path in sorted((RAW / SOURCE).iterdir()):
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as z:
                for n in z.namelist():
                    if n.lower().endswith((".pdf", ".xlsx")) and not skip.search(Path(n).name):
                        yield f"{path.name}/{n}", z.read(n)
        elif path.suffix in {".pdf", ".xlsx"} and not skip.search(path.name):
            yield path.name, path.read_bytes()


def build(workers: int = 6) -> pd.DataFrame:
    """All reports as one row per plaza and month, before cleaning."""
    frames = []
    with ProcessPoolExecutor(workers) as pool:
        for name, recs in pool.map(parse_report, reports()):
            month = month_of(Path(name).name)
            log.info("%s -> %s: %d rows", name, month, len(recs))
            if month is None or not recs:
                log.error("could not read %s", name)
                continue
            frames.append(pd.DataFrame(recs).assign(month=month, file=name))
    return pd.concat(frames, ignore_index=True)


def plaza_key(name: str) -> str:
    """Spelling-insensitive identity: 'Akshda TOLL PLAZA' and 'Akshda Toll Plaza' match."""
    return re.sub(r"\b(toll|fee|plaza)\b|[^a-z0-9]", "", name.lower())


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """One row per plaza and month.

    * The same month may be published as PDF and Excel; Excel wins.
    * A plaza moved between offices mid-month appears as two rows, which are summed. Where a name
      regularly has several rows, those are different plazas and get an office suffix instead.
    * `total_ok` records whether the classes add up to the printed total.
    """
    df = raw.assign(key=raw["plaza"].map(plaza_key))
    is_xlsx = df["file"].str.endswith("xlsx")
    df = df[is_xlsx | ~df["month"].isin(df.loc[is_xlsx, "month"].unique())].copy()
    rows = df.groupby(["key", "month"]).size().groupby("key").median()
    shared = df["key"].isin(rows[rows > 1].index)
    df.loc[shared, "key"] += "@" + df.loc[shared, "piu"].str.lower()
    counts = [f"{c}_cnt" for c in CLASSES]
    printed = df["total_cnt"].notna()
    df["total_ok"] = (df[counts].sum(axis=1) == df["total_cnt"]).where(printed)
    df["total_cnt"] = df["total_cnt"].fillna(df[counts].sum(axis=1))
    df["total_amt"] = df["total_amt"].fillna(df[[f"{c}_amt" for c in CLASSES]].sum(axis=1))
    names = df.sort_values("month").groupby("key")[["plaza", "piu", "ro"]].last()
    out = df.groupby(["key", "month"]).agg(
        **{v: (v, "sum") for v in VALUES}, source_rows=("file", "size"), total_ok=("total_ok", "min")
    )
    return out.reset_index().merge(names, left_on="key", right_index=True)
