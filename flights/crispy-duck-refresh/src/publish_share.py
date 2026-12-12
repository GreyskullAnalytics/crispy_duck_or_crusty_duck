# TUTORIAL: publishing. A MotherDuck "share" is a read only view of a database
# that other people can attach. We do not share the whole project, only a small
# database holding the four tables the dashboard reads.

"""Copy the Dive's tables into a small native database and share only that.

The share is public, so only the tables listed in config.yml are copied. `CREATE OR REPLACE
SHARE` would change the share URL, so the share is created once and updates itself.
"""
from __future__ import annotations

# Our own helpers, from common.py in this folder.
from common import connect, load_config, get_logger

log = get_logger("share")


# Copy each listed table from the "source" database to the "target" database.
def copy_tables(con, source: str, target: str, tables: list[str]) -> None:
    con.execute(f'CREATE SCHEMA IF NOT EXISTS "{target}".serving')
    con.execute("BEGIN")  # viewers never see a mix of old and new tables
    # "CREATE OR REPLACE TABLE x AS FROM y" is DuckDB shorthand for
    # "make x a fresh copy of everything in y". Inside BEGIN ... COMMIT (a
    # transaction), all the replacements appear at once or not at all.
    for table in tables:
        con.execute(f'CREATE OR REPLACE TABLE "{target}".serving."{table}" AS FROM "{source}".serving."{table}"')
    con.execute("COMMIT")


# Settings come from the "share" section of config.yml.
def main() -> None:
    cfg = load_config()
    share = cfg["share"]
    if cfg["database"] != share["source"]:  # a dev run must not overwrite the public data
        log.info("database is %s, not %s: nothing published", cfg["database"], share["source"])
        return
    # try ... finally (below) closes the connection even if something fails.
    con = connect(cfg)
    try:
        con.execute(f'CREATE DATABASE IF NOT EXISTS "{share["database"]}"')
        copy_tables(con, share["source"], share["database"], share["tables"])
        # Ask MotherDuck whether we already own a share with this name. "?" is a placeholder for a value.
        find = "SELECT url FROM md_information_schema.owned_shares WHERE name = ?"
        if not con.execute(find, [share["name"]]).fetchone():  # UPDATE AUTOMATIC keeps it current after this
            con.execute(
                f'CREATE SHARE "{share["name"]}" FROM "{share["database"]}" '
                f'(ACCESS {share["access"]}, VISIBILITY {share["visibility"]}, UPDATE AUTOMATIC)'
            )
            log.info("created share %s", share["name"])
        # Print the share's address, which is what other people attach.
        url = con.execute(find, [share["name"]]).fetchone()
        log.info("share url: %s", url[0] if url else "(not listed)")
    finally:
        con.close()


if __name__ == "__main__":
    main()
