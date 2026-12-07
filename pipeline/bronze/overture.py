"""dlt source for Overture Maps Places (GB, food and drink).

Append only, one block of rows per Overture release. Every row carries the
release it came from, so the monthly run can skip a release it already holds and
silver can always pick the newest one.

Table written (schema bronze): overture_places
"""

from __future__ import annotations

import re
from typing import Any, Iterator

import dlt
import duckdb
import pyarrow as pa
import requests

from common import get_logger

log = get_logger("bronze.overture")

RELEASE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}\.\d+$")


def resolve_release(cfg: dict[str, Any]) -> str:
    """Turn 'latest' into a concrete release string using Overture's STAC catalog."""
    wanted = cfg["overture"]["release"]
    if wanted != "latest":
        if not RELEASE_PATTERN.match(wanted):
            raise ValueError(f"overture.release must look like 2026-11-18.0, got {wanted!r}")
        return wanted
    catalog = requests.get(cfg["overture"]["stac_catalog"], timeout=60)
    catalog.raise_for_status()
    body = catalog.json()
    release = body.get("latest")
    if not release:  # fall back to the newest child link
        children = [
            link["href"].split("/")[-2]
            for link in body.get("links", [])
            if link.get("rel") == "child"
        ]
        release = max((c for c in children if RELEASE_PATTERN.match(c)), default=None)
    if not release or not RELEASE_PATTERN.match(release):
        raise RuntimeError("Could not work out the latest Overture release from the STAC catalog")
    return release


def release_already_loaded(con: duckdb.DuckDBPyConnection, schema: str, release: str) -> bool:
    """True if bronze.overture_places already holds this release."""
    exists = con.execute(
        "SELECT count(*) FROM information_schema.tables "
        "WHERE table_schema = ? AND table_name = 'overture_places'",
        [schema],
    ).fetchone()[0]
    if not exists:
        return False
    return bool(
        con.execute(
            f'SELECT count(*) FROM "{schema}"."overture_places" WHERE release = ?', [release]
        ).fetchone()[0]
    )


def _places_sql(cfg: dict[str, Any], release: str) -> str:
    overture = cfg["overture"]
    roots = ", ".join(f"'{r}'" for r in overture["category_roots"])
    path = f"{overture['s3_base']}/{release}/theme=places/type=place/*"
    return f"""
        SELECT
            id,
            names.primary                       AS name,
            taxonomy.primary                    AS cat_primary,
            taxonomy.hierarchy                  AS cat_hierarchy,
            taxonomy.alternates                 AS cat_alternates,
            basic_category,
            confidence,
            operating_status,
            addresses[1].freeform               AS address,
            addresses[1].postcode               AS postcode,
            addresses[1].country                AS country,
            (bbox.ymin + bbox.ymax) / 2         AS lat,
            (bbox.xmin + bbox.xmax) / 2         AS lon,
            '{release}'                         AS release
        FROM read_parquet('{path}', hive_partitioning = 1)
        WHERE addresses[1].country = '{overture['country']}'
          AND list_has_any(taxonomy.hierarchy, [{roots}])
    """


def _open_s3_connection(base: str) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()  # local DuckDB on the runner, not MotherDuck
    if base.startswith("s3://"):
        con.execute("INSTALL httpfs; LOAD httpfs;")
        con.execute("SET s3_region = 'us-west-2';")
    return con


@dlt.source(name="overture", max_table_nesting=0)
def overture_source(cfg: dict[str, Any], release: str):
    @dlt.resource(name="overture_places", write_disposition="append")
    def places() -> Iterator[pa.Table]:
        con = _open_s3_connection(cfg["overture"]["s3_base"])
        sql = _places_sql(cfg, release)
        log.info("reading Overture places release %s", release)
        reader = con.execute(sql).fetch_record_batch(rows_per_batch=100_000)
        total = 0
        for batch in reader:
            total += batch.num_rows
            yield pa.Table.from_batches([batch])
        log.info("Overture release %s: %s rows read", release, total)
        if total == 0:
            raise RuntimeError(f"Overture release {release} returned no rows: check the filters")

    return places
