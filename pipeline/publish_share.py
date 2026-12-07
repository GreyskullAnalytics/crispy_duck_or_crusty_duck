"""Create the gold share on first run, refresh it on every later run.

The Dive mounts this share. `CREATE OR REPLACE SHARE` would change the share URL, so it is
never used here: the share is created once and then updated in place.
"""
from __future__ import annotations

from common import connect, load_config, get_logger

log = get_logger("share")


def main() -> None:
    cfg = load_config()
    db, share = cfg["database"], cfg["share"]
    con = connect(cfg)
    try:
        con.execute(
            f'CREATE SHARE "{share["name"]}" FROM "{db}" '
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


if __name__ == "__main__":
    main()
