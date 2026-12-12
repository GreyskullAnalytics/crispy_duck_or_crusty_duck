"""dlt tutorial, lesson 2: load files, fast, and only when there is something new.

This file IS the MotherDuck Flight. Read lesson 1 (ingest_fhrs.py) first: it
explains resources, sources, destinations and pipelines.

WHAT THIS LESSON LOADS
    Overture Maps (https://overturemaps.org) publishes a map of the world's places
    as Parquet files in public cloud storage. A new "release" comes out about once
    a month. We load the food and drink places in Great Britain.

WHAT IS NEW COMPARED WITH LESSON 1
    * Rows arrive as Arrow tables (blocks of columns) instead of dictionaries.
      For big data this is much faster.
    * Before loading, we ask the destination whether we already hold this
      release. If we do, we load nothing.

THE STEPS
    0. Imports and settings
    1. Find the newest release
    2. A resource that yields Arrow tables
    3. Check what is already loaded
    4. A pipeline that runs the source
    5. main(), which the Flight runs
"""

# ---------------------------------------------------------------------------
# STEP 0: imports and settings
# ---------------------------------------------------------------------------
import logging
import os
import re

import dlt
import duckdb
import pyarrow as pa
from dlt.destinations.exceptions import DatabaseUndefinedRelation
from dlt.sources.helpers import requests

logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("ingest_overture")

# dlt adds _dlt_load_id (which run) and _dlt_id (which row) to dictionary rows by
# itself, but not to Arrow tables. These two settings turn that on. dlt reads
# settings from environment variables with names like these.
os.environ["NORMALIZE__PARQUET_NORMALIZER__ADD_DLT_LOAD_ID"] = "true"
os.environ["NORMALIZE__PARQUET_NORMALIZER__ADD_DLT_ID"] = "true"

DATABASE = os.environ.get("MOTHERDUCK_DATABASE", "crispy_duck_lake")
DATASET = "bronze"

# "latest" means the newest release. To pin one, write it here, e.g. "2026-11-18.0".
RELEASE = "latest"
CATALOG_URL = "https://stac.overturemaps.org/catalog.json"
OVERTURE_URL = "s3://overturemaps-us-west-2/release"


# ---------------------------------------------------------------------------
# STEP 1: find the newest release
# Plain Python again. Overture publishes a small catalogue file that names it.
# ---------------------------------------------------------------------------
def find_release():
    release = RELEASE
    if release == "latest":
        response = requests.get(CATALOG_URL, timeout=60)
        response.raise_for_status()
        release = response.json()["latest"]

    # This value goes into a file path and into SQL, so check its shape first.
    if not re.match(r"^\d{4}-\d{2}-\d{2}\.\d+$", release):
        raise ValueError(f"unexpected Overture release name: {release!r}")
    return release


# ---------------------------------------------------------------------------
# STEP 2: the resource
#
# We use DuckDB to read the Parquet files straight from cloud storage, filter
# them, and hand the result to dlt 100,000 rows at a time.
# ---------------------------------------------------------------------------
@dlt.resource(name="overture_places", write_disposition="append")
def places(release):
    # A temporary DuckDB inside the Flight, used only to read the files.
    con = duckdb.connect()
    if OVERTURE_URL.startswith("s3://"):
        con.execute("INSTALL httpfs; LOAD httpfs;")  # lets DuckDB read from S3
        con.execute("SET s3_region = 'us-west-2';")

    sql = f"""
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
        FROM read_parquet('{OVERTURE_URL}/{release}/theme=places/type=place/*', hive_partitioning = 1)
        WHERE addresses[1].country = 'GB'
          AND list_has_any(taxonomy.hierarchy, ['food_and_drink', 'eat_and_drink'])
    """

    log.info("reading Overture release %s", release)
    total = 0
    for batch in con.execute(sql).to_arrow_reader(100_000):
        total += batch.num_rows
        yield pa.Table.from_batches([batch])  # dlt accepts Arrow tables directly

    log.info("read %s rows", total)
    if total == 0:
        raise RuntimeError(f"release {release} returned no rows: check the filters")


# A source groups resources. Here there is only one.
@dlt.source(name="overture", max_table_nesting=0)
def overture_source(release):
    yield places(release)


# ---------------------------------------------------------------------------
# STEP 3: have we loaded this release before?
#
# A pipeline can run SQL against its own destination, using sql_client().
# ---------------------------------------------------------------------------
def already_loaded(pipeline, release):
    try:
        with pipeline.sql_client() as client:
            table = client.make_qualified_table_name("overture_places")
            # %s is a placeholder: dlt passes the value in safely.
            rows = client.execute_sql(f"SELECT count(*) FROM {table} WHERE release = %s", release)
            return rows[0][0] > 0
    except DatabaseUndefinedRelation:
        return False  # the table does not exist yet, so this is the first ever run


# ---------------------------------------------------------------------------
# STEP 4: the pipeline
# ---------------------------------------------------------------------------
def load(destination, force=False):
    pipeline = dlt.pipeline(
        pipeline_name="crispy_duck_overture",
        destination=destination,
        dataset_name=DATASET,
    )
    release = find_release()

    # Appending the same release twice would double every place, so skip it.
    if already_loaded(pipeline, release) and not force:
        log.info("release %s is already loaded: nothing to do", release)
        return

    info = pipeline.run(overture_source(release))
    log.info("load finished:\n%s", info)


# ---------------------------------------------------------------------------
# STEP 5: main(), which the Flight runs
# ---------------------------------------------------------------------------
def main():
    token = os.environ["MOTHERDUCK_TOKEN"]
    os.environ["motherduck_token"] = token

    with duckdb.connect("md:") as con:
        con.execute(f'CREATE DATABASE IF NOT EXISTS "{DATABASE}" (TYPE DUCKLAKE)')

    # FORCE_OVERTURE is a Flight setting you can switch on for a single run.
    force = os.environ.get("FORCE_OVERTURE", "false").lower() == "true"
    load(dlt.destinations.motherduck(credentials={"database": DATABASE, "password": token}), force)


if __name__ == "__main__":
    main()
