"""Command line: download, build, validate and run experiments."""

import argparse
import importlib
import logging
import time

from citypulse import store, validation
from citypulse.ingestion import calendars, fastag, iitd, plazas, weather, webtris
from citypulse.ingestion.fetch import verify

log = logging.getLogger(__name__)
SOURCES = {"calendars": calendars, "iitd": iitd, "fastag": fastag, "plazas": plazas,
           "webtris": webtris, "weather": weather}  # fmt: skip
EXPERIMENTS = ["exp1_signatures", "exp2_anomaly", "exp3_impact", "exp4_resolution"]


def build(names: list[str]) -> None:
    for name in names:
        t = time.perf_counter()
        if name == "webtris":
            store.save(webtris.build(), name)
            store.save(webtris.site_table(), "webtris_sites")
        elif name == "fastag":
            d = fastag.clean(fastag.build())
            geo = plazas.coordinates(d.drop_duplicates("key", keep="last")[["key", "piu"]])
            store.save(d.merge(geo, on="key", how="left"), name)
        else:
            store.save(SOURCES[name].build(), name)
        log.info("built %s in %.0f s", name, time.perf_counter() - t)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="citypulse", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for cmd, choices, text in (
        ("download", list(SOURCES), "fetch raw data (resumable)"),
        ("verify", list(SOURCES), "compare raw files with recorded checksums"),
        ("build", ["iitd", "fastag", "webtris", "weather"], "turn raw files into tables"),
        ("experiment", EXPERIMENTS, "run experiments and write artifacts/metrics"),
    ):
        c = sub.add_parser(cmd, help=text)
        c.add_argument("names", nargs="*", help=f"any of {', '.join(choices)}; default all")
        c.set_defaults(choices=choices)
    sub.add_parser("validate", help="data-quality report")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    if args.command == "validate":
        report = validation.run()
        return int(any(r["checksum_mismatches"] for r in report.values()))
    names = args.names or args.choices
    if unknown := set(names) - set(args.choices):
        p.error(f"unknown: {', '.join(sorted(unknown))}")
    failed: list[str] = []
    if args.command == "download":
        for n in names:
            failed += SOURCES[n].download()
    elif args.command == "verify":
        for n in names:
            failed += verify(n)
    elif args.command == "build":
        build(names)
    else:
        for n in names:
            importlib.import_module(f"citypulse.experiments.{n}").main()
    for f in failed:
        log.error("failed: %s", f)
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
