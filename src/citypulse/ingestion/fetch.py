"""Download files once, keep them immutable, and record provenance.

Every file gets a row in ``data/manifests/<source>.csv`` with URL, SHA-256, size,
retrieval time and licence note. An existing raw file is never overwritten.
"""

import csv
import gzip
import hashlib
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, fields
from datetime import UTC, datetime
from pathlib import Path

import requests

from citypulse.paths import MANIFESTS, RAW

log = logging.getLogger(__name__)
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; academic traffic research downloader)"}
ATTEMPTS = 6
BINARY = {".pdf", ".xlsx", ".zip", ".gz"}


@dataclass(frozen=True)
class Record:
    source: str
    path: str
    url: str
    sha256: str
    bytes: int
    retrieved_at: str
    licence: str


def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_manifest(source: str) -> dict[str, Record]:
    path = MANIFESTS / f"{source}.csv"
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as f:
        rows = [Record(**{**r, "bytes": int(r["bytes"])}) for r in csv.DictReader(f)]
    return {r.path: r for r in rows}


def write_manifest(source: str, records: dict[str, Record]) -> None:
    MANIFESTS.mkdir(parents=True, exist_ok=True)
    with (MANIFESTS / f"{source}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, [x.name for x in fields(Record)], lineterminator="\n")
        w.writeheader()
        w.writerows(asdict(records[k]) for k in sorted(records))


def _download(source: str, name: str, url: str, licence: str) -> Record:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return _download_once(source, name, url, licence)
        except (requests.ConnectionError, requests.Timeout, OSError) as e:
            permanent = isinstance(e, requests.HTTPError) and e.response.status_code < 500
            if attempt == ATTEMPTS or permanent:
                raise
            log.warning("%s: %s attempt %d failed: %s", source, name, attempt, e)
            time.sleep(2**attempt)
    raise AssertionError("unreachable")


def _download_once(source: str, name: str, url: str, licence: str) -> Record:
    dest = RAW / source / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():  # renames are atomic, so this is a complete file whose record was lost
        got = datetime.fromtimestamp(dest.stat().st_mtime, UTC).isoformat(timespec="seconds")
        return Record(source, name, url, sha256(dest), dest.stat().st_size, got, licence)
    tmp = dest.with_name(dest.name + ".part")
    # JSON APIs are verbose; names ending in .json.gz are compressed on disk (not resumable).
    compress = name.endswith(".json.gz")
    have = tmp.stat().st_size if tmp.exists() and not compress else 0
    # Byte ranges refer to the encoded body, so resuming is only safe without content encoding.
    headers = HEADERS | ({} if compress else {"Accept-Encoding": "identity"})
    if have:
        headers["Range"] = f"bytes={have}-"
    with requests.get(url, headers=headers, stream=True, timeout=(15, 60)) as r:
        if r.status_code == 416:  # the partial file is stale or already complete: start over
            tmp.unlink()
            raise requests.ConnectionError(f"cannot resume {url}")
        r.raise_for_status()
        if r.status_code == 204:
            raise requests.HTTPError(f"no content at {url}", response=r)
        resumed = r.status_code == 206
        total = r.headers.get("Content-Range", "").rpartition("/")[2] if resumed else None
        with gzip.open(tmp, "wb") if compress else tmp.open("ab" if resumed else "wb") as f:
            for chunk in r.iter_content(1 << 16):
                f.write(chunk)
    if total and tmp.stat().st_size != int(total):
        tmp.unlink()
        raise OSError(f"resumed download has wrong size: {url}")
    if tmp.stat().st_size == 0:
        raise OSError(f"empty response from {url}")
    if dest.suffix in BINARY and tmp.open("rb").read(64).lstrip()[:1] == b"<":
        tmp.unlink()
        raise OSError(f"server returned an HTML page instead of {dest.suffix}: {url}")
    os.replace(tmp, dest)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    return Record(source, name, url, sha256(dest), dest.stat().st_size, now, licence)


def fetch(source: str, files: dict[str, str], licence: str, workers: int = 6) -> list[str]:
    """Download ``{relative_name: url}``; return the names that failed (also logged)."""
    records = read_manifest(source)
    todo = {n: u for n, u in files.items() if n not in records or not (RAW / source / n).exists()}
    log.info("%s: %d files, %d to download", source, len(files), len(todo))
    failed: list[str] = []
    with ThreadPoolExecutor(workers) as pool:
        jobs = {pool.submit(_download, source, n, u, licence): n for n, u in todo.items()}
        for job in as_completed(jobs):
            name = jobs[job]
            try:
                new = job.result()
            except (requests.RequestException, OSError) as e:
                log.error("%s: %s failed: %s", source, name, e)
                failed.append(name)
                continue
            old = records.get(name)
            if old and old.sha256 != new.sha256:
                log.warning("%s: %s changed upstream since %s", source, name, old.retrieved_at)
            records[name] = new
            write_manifest(source, records)  # after each file, so an interruption loses nothing
    return sorted(failed)


def verify(source: str) -> list[str]:
    """Return raw files that are missing or whose checksum differs from the manifest."""
    bad = []
    for name, rec in read_manifest(source).items():
        path = RAW / source / name
        if not path.exists() or sha256(path) != rec.sha256:
            bad.append(name)
    return bad
