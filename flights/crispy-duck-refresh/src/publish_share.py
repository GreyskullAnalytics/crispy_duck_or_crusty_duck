"""Copy the Dive's tables into a small native database and share only that.

The share is public, so only the tables listed in config.yml are copied. `CREATE OR REPLACE
SHARE` would change the share URL, so the share is created once and then updated in place.
"""
from __future__ import annotations

from common import connect, load_config, get_logger

log = get_logger("share")


def copy_tables(con, source: str, target: str, tables: list[str]) -> None:
    con.execute(f'CREATE SCHEMA IF NOT EXISTS "{target}".serving')
    con.execute("BEGIN")  # viewers never see a mix of old and new tables
    for table in tables:
        con.execute(f'CREATE OR REPLACE TABLE "{target}".serving."{table}" AS FROM "{source}".serving."{table}"')
    con.execute("COMMIT")


def main() -> None:
    cfg = load_config()
    share = cfg["share"]
    if cfg["database"] != share["source"]:  # a dev run must not overwrite the public data
        log.info("database is %s, not %s: nothing published", cfg["database"], share["source"])
        return
    con = connect(cfg)
    try:
        con.execute(f'CREATE DATABASE IF NOT EXISTS "{share["database"]}"')
        copy_tables(con, share["source"], share["database"], share["tables"])
        try:
            con.execute(
                f'CREATE SHARE "{share["name"]}" FROM "{share["database"]}" '
                f'(ACCESS {share["access"]}, VISIBILITY {share["visibility"]}, UPDATE AUTOMATIC)'
            )
            log.info("created share %s", share["name"])
        except Exception as exc:  # already exists is expected on every run after the first
            if "already exists" not in str(exc).lower():
                raise
            con.execute(f'UPDATE SHARE "{share["name"]}"')
            log.info("updated share %s", share["name"])
        url = con.execute(
            "SELECT url FROM md_information_schema.owned_shares WHERE name = ?", [share["name"]]
        ).fetchone()
        log.info("share url: %s", url[0] if url else "(not listed)")
    finally:
        con.close()


if __name__ == "__main__":
    main()
