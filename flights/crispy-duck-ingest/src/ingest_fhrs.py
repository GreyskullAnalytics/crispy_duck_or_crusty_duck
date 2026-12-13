# dlt tutorial, lesson 1: load a REST API into MotherDuck.
#
# This file is a marimo notebook AND the MotherDuck Flight.
#   Read and explore it:  marimo edit ingest_fhrs.py   (nothing loads until you press the button)
#   Run it:               python ingest_fhrs.py        (this is what the Flight does; it LOADS DATA)

import marimo

__generated_with = "0.26.1"
app = marimo.App()

with app.setup:
    # The "setup" block: imports and settings that every cell below can use.
    import logging
    import os
    from contextlib import suppress

    import dlt
    import duckdb
    import marimo as mo

    # dlt ships its own copy of the popular "requests" library. It works the same way,
    # but it also retries by itself when an API is busy or briefly broken.
    from dlt.sources.helpers import requests

    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(message)s")
    log = logging.getLogger("ingest_fhrs")

    # Where the data goes. The environment variable lets you point at a dev database.
    DATABASE = os.environ.get("MOTHERDUCK_DATABASE", "crispy_duck_lake")
    # dlt calls a schema a "dataset".
    DATASET = "bronze"
    # For tests: load into a DuckDB file on this machine instead of MotherDuck.
    LOCAL_DB = os.environ.get("CRISPY_DUCK_LOCAL_DB")

    # Where the data comes from (the tests point this at a fake API).
    API_URL = os.environ.get("FHRS_API_BASE", "https://api.ratings.food.gov.uk")
    API_HEADERS = {"x-api-version": "2", "accept": "application/json"}

    # The kinds of business we want: 1 = restaurant/cafe/canteen, 7844 = takeaway/sandwich shop.
    BUSINESS_TYPE_IDS = [1, 7844]
    # "FHRS" is the scheme used by England, Wales and Northern Ireland.
    SCHEME = "FHRS"
    PAGE_SIZE = 5000
    # While learning, set this to 1 to fetch only the first page of each business type.
    # Those loads are flagged as dry runs, and the later cleaning step ignores them.
    MAX_PAGES = None

    # Small reference lists. table name suffix -> (API path, key holding the list in the reply)
    LOOKUPS = {
        "authorities": ("Authorities", "authorities"),
        "business_types": ("BusinessTypes/basic", "businessTypes"),
        "ratings": ("Ratings", "ratings"),
        "regions": ("Regions/basic", "regions"),
        "scheme_types": ("SchemeTypes", "schemeTypes"),
    }


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    # Lesson 1: a REST API into MotherDuck

    [dlt](https://dlthub.com/docs) ("data load tool") is a Python library that moves data into a
    database. You write code that **fetches** the data. dlt creates the tables, works out the column
    types, loads the rows and keeps a record of every load.

    | Word | Meaning |
    |---|---|
    | **resource** | a Python generator that yields rows. Roughly, one resource = one table |
    | **source** | a group of related resources |
    | **destination** | where the data goes: here, MotherDuck |
    | **pipeline** | takes a source and loads it into a destination |

    We load food hygiene ratings from the Food Standards Agency (FSA) into the **bronze** schema:
    raw data, kept as the source sent it.

    **This pipeline appends.** Every run adds a complete new copy, on purpose, so each month is kept
    as history. Running it twice in one month gives you two copies for that month.

    ## Step 1: calling the API
    Nothing dlt specific yet. Ask for one URL, get the JSON reply.
    """)
    return


@app.function
def call_api(path, **params):
    response = requests.get(f"{API_URL}/{path}", params=params, headers=API_HEADERS, timeout=120)
    response.raise_for_status()  # stop loudly if the API returned an error
    return response.json()


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 2: the lookup lists
    The simplest resource: a function that uses `yield` to hand rows to dlt. Each row is a plain
    dictionary. We never write CREATE TABLE or INSERT: dlt reads the dictionaries and builds the table.
    """)
    return


@app.function
def lookup_rows(path, key):
    rows = call_api(path)[key]
    log.info("%s: %s rows", path, len(rows))
    yield rows  # yielding a whole list is fine, and faster than one row at a time


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 3: the businesses
    There are far too many for one request, so the API splits them into **pages**. We fetch a page,
    yield it, then fetch the next, so we never hold the whole dataset in memory.

    `@dlt.resource` turns a function into a resource. `write_disposition` says what to do with rows
    already in the table: `append` adds underneath (**used here**), `replace` throws the old rows away,
    `merge` updates rows that match a key.
    """)
    return


@app.function
def coordinates_as_text(row):
    # The API sends latitude and longitude as numbers sometimes and text other times.
    # A column has one type, so we always send text and convert to numbers later.
    geocode = row.get("geocode")
    if isinstance(geocode, dict):
        for key in ("latitude", "longitude"):
            value = geocode.get(key)
            geocode[key] = None if value in (None, "") else str(value)
    return row


@app.function
@dlt.resource(name="fhrs_establishment", write_disposition="append")
def establishments():
    for business_type_id in BUSINESS_TYPE_IDS:
        page, total_pages, loaded, api_total = 1, 1, 0, 0

        while page <= total_pages:
            reply = call_api(
                "Establishments",
                businessTypeId=business_type_id,
                schemeTypeKey=SCHEME,
                pageNumber=page,
                pageSize=PAGE_SIZE,
            )
            total_pages = reply["meta"]["totalPages"]
            api_total = reply["meta"]["totalCount"]

            rows = [coordinates_as_text(row) for row in reply["establishments"]]
            loaded += len(rows)
            log.info("business type %s, page %s of %s: %s rows", business_type_id, page, total_pages, len(rows))

            # "with_table_name" says which table these rows belong to. It lets one
            # resource feed more than one table, as we do with the manifest below.
            yield dlt.mark.with_table_name(rows, "fhrs_establishment")

            if MAX_PAGES and page >= MAX_PAGES:
                break
            page += 1

        # A data quality check: did we get as many rows as the API says exist?
        # Raising an error here stops the load, so half a dataset is never kept.
        if not MAX_PAGES and loaded != api_total:
            raise RuntimeError(f"business type {business_type_id}: got {loaded} rows, API says {api_total}")

        # Write down what happened, one row per business type, in a second table.
        manifest = {
            "business_type_id": business_type_id,
            "scheme_type_key": SCHEME,
            "api_total_count": api_total,
            "rows_loaded": loaded,
            "dry_run": bool(MAX_PAGES),
        }
        yield dlt.mark.with_table_name([manifest], "fhrs_load_manifest")


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 4: the source
    A source bundles resources so they load together.

    Rows contain nested objects (for example `scores` inside a business). By default dlt splits nested
    data into extra columns and tables. `max_table_nesting=0` keeps each one as JSON in one column.
    """)
    return


@app.function
@dlt.source(name="fhrs", max_table_nesting=0)
def fhrs_source():
    # One resource per lookup list. dlt.resource() is the same tool as the
    # @dlt.resource decorator above, called as an ordinary function.
    for name, (path, key) in LOOKUPS.items():
        yield dlt.resource(lookup_rows(path, key), name=f"fhrs_{name}", write_disposition="append")

    yield establishments


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 5: the pipeline
    `pipeline.run()` does the work in three stages: **extract** (run the resources, save rows to local
    files), **normalize** (work out tables and column types) and **load** (write to the destination).

    dlt also adds bookkeeping you can query: `_dlt_load_id` on every row says which run wrote it, and
    `_dlt_loads` has one row per finished run.
    """)
    return


@app.function
def load(destination):
    source = fhrs_source()

    # dlt normally spots text that looks like a date and makes a date column. For raw data we keep
    # text as text, so a column never changes type between months: switch the date detectors off.
    for detector in ("iso_timestamp", "iso_date"):
        with suppress(Exception):  # fine if it was already off
            source.schema.remove_type_detection(detector)

    pipeline = dlt.pipeline(
        # dlt remembers its history under this name, so changing it starts a new history.
        pipeline_name="crispy_duck_fhrs",
        destination=destination,
        dataset_name=DATASET,
    )
    log.info("load finished:\n%s", pipeline.run(source))


@app.function
def main():
    if LOCAL_DB:
        load(dlt.destinations.duckdb(LOCAL_DB))
        return

    # MotherDuck gives every Flight a MOTHERDUCK_TOKEN. DuckDB looks for the lowercase name.
    token = os.environ["MOTHERDUCK_TOKEN"]
    os.environ["motherduck_token"] = token

    # The database has to exist before dlt can load into it. Ordinary DuckDB, not dlt.
    with duckdb.connect("md:") as con:
        con.execute(f'CREATE DATABASE IF NOT EXISTS "{DATABASE}" (TYPE DUCKLAKE)')

    load(dlt.destinations.motherduck(credentials={"database": DATABASE, "password": token}))


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 6: run it
    A Flight runs this file as a script, straight through. In the marimo editor nothing is loaded
    until you press the button, because every load appends another copy.
    """)
    return


@app.cell
def _():
    run_button = mo.ui.run_button(label="Load FSA data (appends a new copy)")
    run_button
    return (run_button,)


@app.cell
def _(run_button):
    # mo.stop() halts this cell when its first argument is true.
    mo.stop(mo.app_meta().mode != "script" and not run_button.value, mo.md("Nothing loaded."))
    main()
    return


if __name__ == "__main__":
    app.run()
