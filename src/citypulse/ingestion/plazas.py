"""Toll plaza coordinates. IHMCL reports carry names only, so locations come from elsewhere."""

from citypulse.ingestion.fetch import fetch

SOURCE = "plazas"
BASE = "https://raw.githubusercontent.com/ForceGT/india-toll-plazas/main/"
FILES = {"forcegt_latest.json.gz": BASE + "data/latest.json", "forcegt_readme.md": BASE + "README.md"}
LICENCE = "ForceGT/india-toll-plazas: derived from NHAI RajMargyatra, attribution required"


def download() -> list[str]:
    return fetch(SOURCE, FILES, LICENCE)
