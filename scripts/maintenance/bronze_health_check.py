"""Report on bronze: loads per source, row counts per load, and gaps. Read only."""
import _bootstrap  # noqa: F401
from common import connect, load_config

# Three reports: loads per source, FHRS rows per load, places per Overture release.
cfg = load_config()
con = connect(cfg)
b = cfg["schemas"]["bronze"]
print(con.execute(f"""
    SELECT schema_name, count(*) AS loads, min(inserted_at) AS first_load, max(inserted_at) AS last_load
    FROM {b}._dlt_loads WHERE status = 0 GROUP BY 1 ORDER BY 1""").df().to_string(index=False))
print()
print(con.execute(f"""
    SELECT _dlt_load_id AS load_id, count(*) AS rows FROM {b}.fhrs_establishment
    GROUP BY 1 ORDER BY 1""").df().to_string(index=False))
print()
print(con.execute(f"""
    SELECT release, count(*) AS rows FROM {b}.overture_places GROUP BY 1 ORDER BY 1""").df().to_string(index=False))
