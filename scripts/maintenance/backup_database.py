"""Export every table to parquet in a local folder. Usage: backup_database.py --out backup/"""
import argparse
from pathlib import Path

import _bootstrap  # noqa: F401
from common import connect, load_config

p = argparse.ArgumentParser()
p.add_argument("--out", default="backup")
a = p.parse_args()
cfg = load_config()
con = connect(cfg)
# information_schema is the database's own list of its tables.
tables = con.execute(
    "SELECT table_schema, table_name FROM information_schema.tables "
    "WHERE table_catalog = ? AND table_type = 'BASE TABLE' AND table_schema NOT IN ('information_schema')",
    [cfg["database"]],
).fetchall()
# One folder per schema, one Parquet file per table.
for schema, table in tables:
    d = Path(a.out) / schema
    d.mkdir(parents=True, exist_ok=True)
    con.execute(f'COPY "{schema}"."{table}" TO \'{d / (table + ".parquet")}\' (FORMAT parquet)')
    print("exported", schema, table)
