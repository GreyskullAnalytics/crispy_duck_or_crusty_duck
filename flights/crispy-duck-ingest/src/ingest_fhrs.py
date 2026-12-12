"""dlt tutorial, lesson 1: load a REST API into MotherDuck.

This file IS the MotherDuck Flight. Read it from top to bottom.

WHAT IS dlt?
    dlt ("data load tool", https://dlthub.com/docs) is a Python library that moves
    data into a database. You write code that FETCHES the data. dlt does the rest:
    it creates the tables, works out the column types, loads the rows and keeps a
    record of every load.

THE FOUR WORDS YOU NEED
    resource     a Python generator that yields rows. Roughly, one resource = one table.
    source       a group of related resources.
    destination  where the data goes. Here, MotherDuck.
    pipeline     the thing that takes a source and loads it into a destination.

WHAT THIS LESSON LOADS
    Food hygiene ratings from the Food Standards Agency (FSA) API, into the
    "bronze" schema. Bronze means raw: keep the data as the source sent it and
    clean it later.

WATCH OUT
    This pipeline APPENDS. Every run adds a complete new copy of the data, on
    purpose, so each month is kept as history. Running it twice in one month
    gives you two copies for that month.

THE STEPS
    0. Imports and settings
    1. A helper that calls the API
    2. Resources for the small lookup lists
    3. A resource for the big, paged list of businesses
    4. A source that groups the resources
    5. A pipeline that runs the source
    6. main(), which the Flight runs
"""

# ---------------------------------------------------------------------------
# STEP 0: imports and settings
# ---------------------------------------------------------------------------
import logging
import os
from contextlib import suppress

import dlt
import duckdb

# dlt ships its own copy of the popular "requests" library. It works the same way,
# but it also retries by itself when an API is busy or briefly broken.
from dlt.sources.helpers import requests

logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("ingest_fhrs")

# Where the data goes. The environment variable lets you point at a dev database.
DATABASE = os.environ.get("MOTHERDUCK_DATABASE", "crispy_duck_lake")
# dlt calls a schema a "dataset".
DATASET = "bronze"

# Where the data comes from.
API_URL = "https://api.ratings.food.gov.uk"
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


# ---------------------------------------------------------------------------
# STEP 1: a helper that calls the API
# Nothing dlt-specific here. It asks for one URL and returns the JSON reply.
# ---------------------------------------------------------------------------
def call_api(path, **params):
    response = requests.get(f"{API_URL}/{path}", params=params, headers=API_HEADERS, timeout=120)
    response.raise_for_status()  # stop loudly if the API returned an error
    return response.json()


# ---------------------------------------------------------------------------
# STEP 2: the lookup lists
#
# This is the simplest possible resource: a function that uses "yield" to hand
# rows to dlt. Each row is a plain dictionary. We never write CREATE TABLE or
# INSERT: dlt looks at the dictionaries and builds the table for us.
# ---------------------------------------------------------------------------
def lookup_rows(path, key):
    rows = call_api(path)[key]
    log.info("%s: %s rows", path, len(rows))
    yield rows  # yielding a whole list is fine, and faster than one row at a time


# ---------------------------------------------------------------------------
# STEP 3: the businesses
#
# There are far too many to fetch in one request, so the API splits them into
# pages. We fetch a page, yield it, then fetch the next. dlt writes rows to disk
# as they arrive, so we never hold the whole dataset in memory.
#
# @dlt.resource turns a function into a resource.
#   name              the name of the resource (and normally of its table)
#   write_disposition what to do with rows already in the table:
#                       "append"  add the new rows underneath  <- we use this
#                       "replace" throw the old rows away first
#                       "merge"   update rows that match a key
# ---------------------------------------------------------------------------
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


def coordinates_as_text(row):
    """The API sends latitude and longitude as numbers sometimes and text other times.

    A column has one type, so we always send text and convert to numbers later.
    """
    geocode = row.get("geocode")
    if isinstance(geocode, dict):
        for key in ("latitude", "longitude"):
            value = geocode.get(key)
            geocode[key] = None if value in (None, "") else str(value)
    return row


# ---------------------------------------------------------------------------
# STEP 4: the source
#
# A source bundles resources so that they load together.
#
# max_table_nesting=0: rows contain nested objects (for example "scores" inside a
# business). By default dlt splits nested data into extra columns and tables.
# 0 means "don't", keep each nested object as a JSON value in one column.
# ---------------------------------------------------------------------------
@dlt.source(name="fhrs", max_table_nesting=0)
def fhrs_source():
    # One resource per lookup list. dlt.resource() is the same tool as the
    # @dlt.resource decorator above, called as an ordinary function.
    for name, (path, key) in LOOKUPS.items():
        yield dlt.resource(lookup_rows(path, key), name=f"fhrs_{name}", write_disposition="append")

    yield establishments


# ---------------------------------------------------------------------------
# STEP 5: the pipeline
# ---------------------------------------------------------------------------
def load(destination):
    source = fhrs_source()

    # dlt normally spots text that looks like a date and makes a date column.
    # For raw data we would rather keep text as text, so a column never changes
    # type from one month to the next. We switch the two date detectors off.
    for detector in ("iso_timestamp", "iso_date"):
        with suppress(Exception):  # fine if it was already off
            source.schema.remove_type_detection(detector)

    pipeline = dlt.pipeline(
        # The pipeline's name. dlt remembers its history under this name, so
        # changing it starts a new history.
        pipeline_name="crispy_duck_fhrs",
        destination=destination,
        dataset_name=DATASET,
    )

    # This one line does the work, in three stages:
    #   extract    run our resources and save the rows to local files
    #   normalize  work out the tables and column types
    #   load       write it all into the destination
    info = pipeline.run(source)

    # dlt also adds bookkeeping you can query afterwards:
    #   _dlt_load_id  a column on every row saying which run wrote it
    #   _dlt_loads    a table with one row per finished run
    log.info("load finished:\n%s", info)


# ---------------------------------------------------------------------------
# STEP 6: main(), which the Flight runs
# ---------------------------------------------------------------------------
def main():
    # MotherDuck gives every Flight a MOTHERDUCK_TOKEN. DuckDB looks for the
    # same value under the lowercase name.
    token = os.environ["MOTHERDUCK_TOKEN"]
    os.environ["motherduck_token"] = token

    # The database has to exist before dlt can load into it. This is ordinary
    # DuckDB, not dlt. It does nothing if the database is already there.
    with duckdb.connect("md:") as con:
        con.execute(f'CREATE DATABASE IF NOT EXISTS "{DATABASE}" (TYPE DUCKLAKE)')

    # Choose the destination and run. To try this without MotherDuck, call
    # load(dlt.destinations.duckdb("local.duckdb")) instead.
    load(dlt.destinations.motherduck(credentials={"database": DATABASE, "password": token}))


if __name__ == "__main__":
    main()
