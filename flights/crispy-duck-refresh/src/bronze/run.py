"""Bronze stage: load FHRS and Overture into DuckLake with dlt, append only.

Usage (from the repo root):
    python flights/crispy-duck-refresh/src/bronze/run.py                  # FHRS + Overture (if a new release exists)
    python flights/crispy-duck-refresh/src/bronze/run.py --only fhrs
    python flights/crispy-duck-refresh/src/bronze/run.py --only overture --force-overture
    python flights/crispy-duck-refresh/src/bronze/run.py --max-pages 1    # quick dry run
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Arrow batches (Overture) get dlt's load id and row id columns too, so every
# bronze table can be traced to the run that wrote it.
os.environ.setdefault("NORMALIZE__PARQUET_NORMALIZER__ADD_DLT_LOAD_ID", "true")
os.environ.setdefault("NORMALIZE__PARQUET_NORMALIZER__ADD_DLT_ID", "true")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import dlt  # noqa: E402

import fhrs  # noqa: E402
import overture  # noqa: E402
from common import (  # noqa: E402
    connect,
    dlt_destination,
    ensure_database,
    get_logger,
    load_config,
)

log = get_logger("bronze")


def _pipeline(cfg, name: str):
    return dlt.pipeline(
        pipeline_name=name,
        destination=dlt_destination(cfg),
        dataset_name=cfg["schemas"]["bronze"],
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=["fhrs", "overture", "all"], default="all")
    parser.add_argument("--force-overture", action="store_true",
                        help="load the release even if bronze already holds it")
    parser.add_argument("--max-pages", type=int, default=None,
                        help="dry run: only this many pages per business type")
    args = parser.parse_args()

    cfg = load_config()
    if args.max_pages:
        cfg["fhrs"]["max_pages"] = args.max_pages
    ensure_database(cfg)

    if args.only in ("fhrs", "all"):
        info = _pipeline(cfg, "crispy_duck_fhrs").run(fhrs.build(cfg))
        log.info("FHRS load finished:\n%s", info)

    if args.only in ("overture", "all"):
        release = overture.resolve_release(cfg)
        con = connect(cfg)
        try:
            have = overture.release_already_loaded(con, cfg["schemas"]["bronze"], release)
        finally:
            con.close()
        if have and not args.force_overture:
            log.info("Overture release %s is already in bronze: nothing to load", release)
        else:
            info = _pipeline(cfg, "crispy_duck_overture").run(overture.overture_source(cfg, release))
            log.info("Overture load finished:\n%s", info)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
