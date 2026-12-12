"""DESTRUCTIVE: drop and recreate silver, serving, dim and fact (bronze is kept unless --bronze).

Requires --yes. The next monthly run (or full_refresh_silver.py) rebuilds everything from bronze.
"""
import argparse

import _bootstrap  # noqa: F401
from common import connect, load_config

p = argparse.ArgumentParser()
p.add_argument("--yes", action="store_true")
p.add_argument("--bronze", action="store_true", help="also drop bronze, losing history that cannot be refetched")
a = p.parse_args()
cfg = load_config()
# A safety catch: nothing happens without --yes.
if not a.yes:
    raise SystemExit(f"Refusing to reset {cfg['database']} without --yes")
con = connect(cfg)
names = ["silver", "serving", "dim", "fact"] + (["bronze"] if a.bronze else [])
# CASCADE drops the schema and everything inside it.
for n in names:
    con.execute(f'DROP SCHEMA IF EXISTS "{n}" CASCADE')
    con.execute(f'CREATE SCHEMA "{n}"')
    print("reset", n)
