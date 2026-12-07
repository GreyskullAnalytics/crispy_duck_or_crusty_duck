"""Copy FHRS bronze loads older than N months to parquet, then optionally delete them.

Bronze is append only, so it grows by one full FHRS snapshot a month. The archive keeps a cheap
copy; silver already holds the history the trend chart needs. Dry run unless --delete is given.
Usage: archive_old_bronze.py --keep-months 12 --out archive/ [--delete]
"""
import argparse
from pathlib import Path

import _bootstrap  # noqa: F401
from common import connect, load_config

p = argparse.ArgumentParser()
p.add_argument("--keep-months", type=int, default=12)
p.add_argument("--out", default="archive")
p.add_argument("--delete", action="store_true")
a = p.parse_args()

cfg = load_config()
con = connect(cfg)
b = cfg["schemas"]["bronze"]
old = [r[0] for r in con.execute(f"""
    SELECT load_id FROM {b}._dlt_loads
    WHERE status = 0 AND schema_name = 'fhrs'
      AND inserted_at < now() - INTERVAL '{a.keep_months} months'
    ORDER BY inserted_at""").fetchall()]
print(f"{len(old)} load(s) older than {a.keep_months} months")
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
for lid in old:
    dest = out / f"fhrs_establishment_{lid}.parquet"
    con.execute(f"COPY (SELECT * FROM {b}.fhrs_establishment WHERE _dlt_load_id = ?) TO '{dest}' (FORMAT parquet)", [lid])
    print("archived", dest)
    if a.delete:
        con.execute(f"DELETE FROM {b}.fhrs_establishment WHERE _dlt_load_id = ?", [lid])
        print("deleted from bronze", lid)
