"""Toll plaza coordinates. IHMCL reports carry names only, so locations come from elsewhere."""

import gzip
import json

import numpy as np
import pandas as pd

from citypulse.ingestion.fastag import plaza_key
from citypulse.ingestion.fetch import fetch
from citypulse.paths import RAW

SOURCE = "plazas"
BASE = "https://raw.githubusercontent.com/ForceGT/india-toll-plazas/main/"
FILES = {"forcegt_latest.json.gz": BASE + "data/latest.json", "forcegt_readme.md": BASE + "README.md"}
LICENCE = "ForceGT/india-toll-plazas: derived from NHAI RajMargyatra, attribution required"


def download() -> list[str]:
    return fetch(SOURCE, FILES, LICENCE)


def coordinates(keys: pd.DataFrame, max_km: float = 250) -> pd.DataFrame:
    """Match report plazas (`key`, `piu`) to coordinates by name.

    Names repeat across India, so a match is kept only if it lies within `max_km` of the median
    position of the plazas run by the same office (PIU). Ambiguous names take the nearest candidate.
    """
    with gzip.open(RAW / SOURCE / "forcegt_latest.json.gz") as f:
        geo = pd.DataFrame(json.load(f))[["tollplaza_name", "latitude", "longitude"]]
    for c in ("latitude", "longitude"):
        geo[c] = pd.to_numeric(geo[c], errors="coerce")
    geo = geo[geo["latitude"].between(6, 37.5) & geo["longitude"].between(68, 97.5)]
    geo["name_key"] = geo["tollplaza_name"].map(plaza_key)
    m = keys.assign(name_key=keys["key"].str.split("@").str[0]).merge(geo, on="name_key")
    centre = m.groupby("piu")[["latitude", "longitude"]].transform("median")
    m["piu_km"] = km(m["latitude"], m["longitude"], centre["latitude"], centre["longitude"])
    m = m[m["piu_km"] <= max_km].sort_values("piu_km").drop_duplicates("key")
    return m[["key", "latitude", "longitude", "piu_km"]].reset_index(drop=True)


def km(lat1, lon1, lat2, lon2):  # noqa: ANN001, ANN201 - scalars or arrays
    """Great-circle distance."""
    a1, o1, a2, o2 = (np.radians(v) for v in (lat1, lon1, lat2, lon2))
    h = np.sin((a2 - a1) / 2) ** 2 + np.cos(a1) * np.cos(a2) * np.sin((o2 - o1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(h))
