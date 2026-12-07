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

PIPELINE_DIR = Path(__file__).resolve().parent
REPO_DIR = PIPELINE_DIR.parent
CONFIG_PATH = Path(os.environ.get("CRISPY_DUCK_CONFIG", PIPELINE_DIR / "config.yml"))


def get_logger(name: str) -> logging.Logger:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    return logging.getLogger(name)


def load_config() -> dict[str, Any]:
    """Load config.yml and apply environment overrides."""
    with open(CONFIG_PATH, encoding="utf-8") as handle:
        cfg = yaml.safe_load(handle)
    cfg["database"] = os.environ.get("MOTHERDUCK_DATABASE", cfg["database"])
    # Test hooks: point the loaders at local fixtures instead of the live sources.
    cfg["fhrs"]["api_base"] = os.environ.get("FHRS_API_BASE", cfg["fhrs"]["api_base"])
    cfg["overture"]["s3_base"] = os.environ.get("OVERTURE_BASE", cfg["overture"]["s3_base"])
    cfg["overture"]["release"] = os.environ.get("OVERTURE_RELEASE", cfg["overture"]["release"])
    cfg["overture"]["stac_catalog"] = os.environ.get(
        "OVERTURE_STAC", cfg["overture"]["stac_catalog"]
    )
    return cfg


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


def ensure_database(cfg: dict[str, Any]) -> None:
    """Create the DuckLake database and schemas if they do not exist."""
    if LOCAL_DB:
        con = connect(cfg)
        for schema in cfg["schemas"].values():
            con.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
        con.close()
        return
    get_token()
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


def connect(cfg: dict[str, Any]) -> duckdb.DuckDBPyConnection:
    """Open a connection to the project's MotherDuck database."""
    if LOCAL_DB:
        return duckdb.connect(LOCAL_DB)
    get_token()
    return duckdb.connect(f'md:{cfg["database"]}')


def dlt_destination(cfg: dict[str, Any]):
    """The dlt MotherDuck destination for this project's database."""
    import dlt

    if LOCAL_DB:
        return dlt.destinations.duckdb(LOCAL_DB)
    return dlt.destinations.motherduck(
        credentials={"database": cfg["database"], "password": get_token()}
    )
