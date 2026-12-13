# dlt tutorial, lesson 2: load files, fast, and only when there is something new.
# Read lesson 1 (ingest_fhrs.py) first.
#
# This file is a marimo notebook AND the MotherDuck Flight.
#   Read and explore it:  marimo edit ingest_overture.py   (nothing loads until you press the button)
#   Run it:               python ingest_overture.py        (this is what the Flight does; it LOADS DATA)

import marimo

__generated_with = "0.26.1"
app = marimo.App()

with app.setup:
    import logging
    import os
    import re

    import dlt
    import duckdb
    import marimo as mo
    import pyarrow as pa
    from dlt.destinations.exceptions import DatabaseUndefinedRelation
    from dlt.sources.helpers import requests

    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(message)s")
    log = logging.getLogger("ingest_overture")

    # dlt adds _dlt_load_id (which run) and _dlt_id (which row) to dictionary rows by itself,
    # but not to Arrow tables. These two settings turn that on.
    os.environ["NORMALIZE__PARQUET_NORMALIZER__ADD_DLT_LOAD_ID"] = "true"
    os.environ["NORMALIZE__PARQUET_NORMALIZER__ADD_DLT_ID"] = "true"

    DATABASE = os.environ.get("MOTHERDUCK_DATABASE", "crispy_duck_lake")
    DATASET = "bronze"
    # For tests: load into a DuckDB file on this machine instead of MotherDuck.
    LOCAL_DB = os.environ.get("CRISPY_DUCK_LOCAL_DB")

    # "latest" means the newest release. To pin one, write it here, e.g. "2026-11-18.0".
    RELEASE = os.environ.get("OVERTURE_RELEASE", "latest")
    CATALOG_URL = "https://stac.overturemaps.org/catalog.json"
    OVERTURE_URL = os.environ.get("OVERTURE_BASE", "s3://overturemaps-us-west-2/release")


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    # Lesson 2: Parquet files into MotherDuck

    [Overture Maps](https://overturemaps.org) publishes a map of the world's places as Parquet files in
    public cloud storage, with a new **release** about once a month. We load the food and drink places
    in Great Britain.

    New compared with lesson 1:

    * Rows arrive as **Arrow tables** (blocks of columns), which is much faster for big data.
    * Before loading, we ask the destination whether it **already holds** this release.

    ## Step 1: find the newest release
    Overture publishes a small catalogue file that names it.
    """)
    return


@app.function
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


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 2: the resource
    DuckDB reads the Parquet files straight from cloud storage, filters them, and hands the result to
    dlt 100,000 rows at a time.
    """)
    return


@app.function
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


@app.function
@dlt.source(name="overture", max_table_nesting=0)
def overture_source(release):
    # A source groups resources. Here there is only one.
    yield places(release)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 3: have we loaded this release before?
    A pipeline can run SQL against its own destination, using `sql_client()`.
    """)
    return


@app.function
def already_loaded(pipeline, release):
    try:
        with pipeline.sql_client() as client:
            table = client.make_qualified_table_name("overture_places")
            # %s is a placeholder: dlt passes the value in safely.
            rows = client.execute_sql(f"SELECT count(*) FROM {table} WHERE release = %s", release)
            return rows[0][0] > 0
    except DatabaseUndefinedRelation:
        return False  # the table does not exist yet, so this is the first ever run


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 4: the pipeline
    Appending the same release twice would double every place, so we skip it.
    """)
    return


@app.function
def load(destination, force=False):
    pipeline = dlt.pipeline(
        pipeline_name="crispy_duck_overture",
        destination=destination,
        dataset_name=DATASET,
    )
    release = find_release()

    if already_loaded(pipeline, release) and not force:
        log.info("release %s is already loaded: nothing to do", release)
        return

    log.info("load finished:\n%s", pipeline.run(overture_source(release)))


@app.function
def main():
    # FORCE_OVERTURE is a Flight setting you can switch on for a single run.
    force = os.environ.get("FORCE_OVERTURE", "false").lower() == "true"
    if LOCAL_DB:
        load(dlt.destinations.duckdb(LOCAL_DB), force)
        return

    token = os.environ["MOTHERDUCK_TOKEN"]
    os.environ["motherduck_token"] = token
    with duckdb.connect("md:") as con:
        con.execute(f'CREATE DATABASE IF NOT EXISTS "{DATABASE}" (TYPE DUCKLAKE)')

    load(dlt.destinations.motherduck(credentials={"database": DATABASE, "password": token}), force)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 5: run it
    A Flight runs this file as a script. In the marimo editor nothing is loaded until you press the button.
    """)
    return


@app.cell
def _():
    run_button = mo.ui.run_button(label="Load Overture places")
    run_button
    return (run_button,)


@app.cell
def _(run_button):
    mo.stop(mo.app_meta().mode != "script" and not run_button.value, mo.md("Nothing loaded."))
    main()
    return


if __name__ == "__main__":
    app.run()
