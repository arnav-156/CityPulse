"""Parquet storage through DuckDB (no pyarrow needed)."""

from pathlib import Path

import duckdb
import pandas as pd

from citypulse.paths import PROCESSED


def table_path(name: str) -> Path:
    return PROCESSED / f"{name}.parquet"


def save(df: pd.DataFrame, name: str) -> Path:
    path = table_path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect() as con:
        con.register("df", df)
        con.execute(f"COPY df TO '{path.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
    return path


def load(name: str) -> pd.DataFrame:
    path = table_path(name)
    if not path.exists():
        raise FileNotFoundError(f"{path} missing: run `citypulse build` first")
    with duckdb.connect() as con:
        return con.execute(f"SELECT * FROM '{path.as_posix()}'").df()
