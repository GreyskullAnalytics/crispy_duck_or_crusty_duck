# TUTORIAL: small helpers shared by the silver notebook, the share script and the
# maintenance scripts, so that "read the settings" and "connect to the database"
# are written once. The ingest Flights do not use this file: a Flight is one file.

"""Shared helpers: config loading, MotherDuck connections, logging.

Secrets are read from the environment only. MOTHERDUCK_TOKEN (or the
lowercase motherduck_token that DuckDB itself looks for) must be set to touch
MotherDuck. Nothing in this repo stores or prints a token.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import duckdb
import yaml

# __file__ is this file's path, so settings are found wherever you run from.
# CRISPY_DUCK_CONFIG lets you point at a different settings file.
PIPELINE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = Path(os.environ.get("CRISPY_DUCK_CONFIG", PIPELINE_DIR / "config.yml"))


# A logger is print() with a timestamp, a level (INFO, WARNING) and a name.
def get_logger(name: str) -> logging.Logger:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    return logging.getLogger(name)


def load_config() -> dict[str, Any]:
    """Load config.yml and apply environment overrides."""
    # safe_load turns YAML into dictionaries and lists, and cannot run code.
    with open(CONFIG_PATH, encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    # An environment variable beats the file, so you can use a dev database without editing it.
    cfg["database"] = os.environ.get("MOTHERDUCK_DATABASE", cfg["database"])
    return cfg


# The token is your MotherDuck password. It comes from the environment only, so
# it never ends up in the code or in Git.
def get_token() -> str:
    token = os.environ.get("MOTHERDUCK_TOKEN") or os.environ.get("motherduck_token")
    if not token:
        raise RuntimeError(
            "MOTHERDUCK_TOKEN is not set. Export it locally or add it as a GitHub "
            "environment secret for the workflow."
        )
    # DuckDB reads this name when it opens an md: connection.
    os.environ["motherduck_token"] = token
    return token


# Point every stage at a local DuckDB file instead of MotherDuck. Used for tests
# and for trying the code without a token: CRISPY_DUCK_LOCAL_DB=/tmp/cd.duckdb
LOCAL_DB = os.environ.get("CRISPY_DUCK_LOCAL_DB")


# "IF NOT EXISTS" makes this safe to run every time.
def ensure_database(cfg: dict[str, Any]) -> None:
    """Create the DuckLake database and schemas if they do not exist."""
    if LOCAL_DB:
        con = connect(cfg)
        for schema in cfg["schemas"].values():
            con.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
        con.close()
        return
    get_token()
    # "md:" with no name connects to MotherDuck itself, which is needed to create a
    # database. TYPE DUCKLAKE picks the DuckLake table format.
    admin = duckdb.connect("md:")
    try:
        admin.execute(f'CREATE DATABASE IF NOT EXISTS "{cfg["database"]}" (TYPE DUCKLAKE)')
    finally:
        admin.close()
    con = connect(cfg)
    try:
        for schema in cfg["schemas"].values():
            con.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
    finally:
        con.close()


# "md:<name>" opens that MotherDuck database. A file path opens a local DuckDB file.
def connect(cfg: dict[str, Any]) -> duckdb.DuckDBPyConnection:
    """Open a connection to the project's MotherDuck database."""
    if LOCAL_DB:
        return duckdb.connect(LOCAL_DB)
    get_token()
    return duckdb.connect(f'md:{cfg["database"]}')
