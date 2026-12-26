"""Project locations. Override the data root with CITYPULSE_DATA."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("CITYPULSE_DATA", ROOT / "data"))
RAW = DATA / "raw"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
MANIFESTS = DATA / "manifests"
METADATA = DATA / "metadata"
ARTIFACTS = ROOT / "artifacts"
