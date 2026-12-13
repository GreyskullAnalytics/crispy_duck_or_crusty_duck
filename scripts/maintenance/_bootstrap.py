# Shared by the maintenance scripts in this folder: the database name, its schemas and how to connect.
import os

import duckdb

DATABASE = os.environ.get("MOTHERDUCK_DATABASE", "crispy_duck_lake")
# For trying the scripts without MotherDuck: a DuckDB file on this machine.
LOCAL_DB = os.environ.get("CRISPY_DUCK_LOCAL_DB")


def load_config() -> dict:
    return {"database": DATABASE, "schemas": {"bronze": "bronze", "silver": "silver", "serving": "serving"}}


def connect(cfg: dict) -> duckdb.DuckDBPyConnection:
    if LOCAL_DB:
        return duckdb.connect(LOCAL_DB)
    # The token comes from the environment only, so it never ends up in the code or in Git.
    token = os.environ.get("MOTHERDUCK_TOKEN") or os.environ.get("motherduck_token")
    if not token:
        raise RuntimeError("MOTHERDUCK_TOKEN is not set.")
    os.environ["motherduck_token"] = token  # the name DuckDB looks for
    return duckdb.connect(f'md:{cfg["database"]}')
