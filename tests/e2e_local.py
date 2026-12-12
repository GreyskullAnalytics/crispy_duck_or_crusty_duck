# TUTORIAL: an "end to end" test runs the whole pipeline and checks the results.
# "assert x" stops with an error if x is not true.

"""End to end run on synthetic data, no network and no token.

    python tests/e2e_local.py

Two simulated months: bronze appends twice, silver runs incrementally, dbt builds
the star schema. Exits non-zero if anything is off.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
PIPELINE = ROOT / "flights" / "crispy-duck-refresh" / "src"
INGEST = ROOT / "flights" / "crispy-duck-ingest" / "src"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fixtures  # noqa: E402


# Run a command and, if it fails, print the end of its output.
def sh(cmd: list[str], env: dict[str, str], cwd: Path | None = None) -> None:
    result = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        print(result.stdout[-4000:], result.stderr[-4000:])
        raise SystemExit(f"FAILED: {' '.join(cmd)}")


# Runs both ingest Flights' load() against a local file and the fake sources.
RUN_INGEST = """
import sys, dlt, ingest_fhrs, ingest_overture
db, ingest_fhrs.API_URL, ingest_overture.OVERTURE_URL, ingest_overture.RELEASE = sys.argv[1:]
destination = dlt.destinations.duckdb(db)
ingest_fhrs.load(destination)
ingest_overture.load(destination)
ingest_overture.load(destination)  # same release again: must load nothing
"""


# Run both ingest Flights against the fake sources.
def ingest(env: dict[str, str], db: Path, api: str, overture: Path, release: str) -> None:
    sh([sys.executable, "-c", RUN_INGEST, str(db), api, str(overture), release],
       dict(env, PYTHONPATH=str(INGEST)))


# Run the silver notebook the same way the refresh Flight does.
def silver(env: dict[str, str], tmp: Path, name: str, full_refresh: bool = False) -> None:
    import papermill as pm

    old = os.environ.copy()
    os.environ.update(env)
    try:
        pm.execute_notebook(
            str(PIPELINE / "silver" / "silver_fhrs_overture.ipynb"),
            str(tmp / f"silver_{name}.ipynb"),
            parameters={"full_refresh": full_refresh},
            cwd=str(PIPELINE / "silver"),
            progress_bar=False,
            kernel_name="python3",
        )
    finally:
        os.environ.clear()
        os.environ.update(old)


def main() -> None:
    # Everything is written to a new temporary folder.
    tmp = Path(tempfile.mkdtemp(prefix="crispy_e2e_"))
    db = tmp / "e2e.duckdb"
    ov = tmp / "overture"
    fixtures.write_overture(ov, "2026-11-18.0")
    fixtures.write_overture(ov, "2026-12-17.0")
    base_env = dict(
        os.environ,
        CRISPY_DUCK_LOCAL_DB=str(db),
        motherduck_token="not-a-token",  # nothing here may reach MotherDuck
        DLT_DATA_DIR=str(tmp / "dlt"),
    )
    # First run: everything is new.
    # Month 1
    server, url = fixtures.start_api(1)
    env = base_env
    ingest(env, db, url, ov, "2026-11-18.0")
    silver(env, tmp, "m1")
    server.shutdown()

    con = duckdb.connect(str(db), read_only=True)
    assert con.execute("select count(*) from silver.establishment_snapshot").fetchone()[0] > 0
    n1 = con.execute("select count(*) from silver.establishments").fetchone()[0]
    snaps1 = con.execute("select count(distinct load_id) from silver.establishment_snapshot").fetchone()[0]
    con.close()
    assert snaps1 == 1, snaps1
    print(f"month 1 ok: {n1} establishments")

    # Month 2: re-rated businesses and a new Overture release
    server, url = fixtures.start_api(2)
    env = base_env
    ingest(env, db, url, ov, "2026-12-17.0")
    silver(env, tmp, "m2")
    server.shutdown()

    con = duckdb.connect(str(db), read_only=True)
    snaps2 = con.execute("select count(distinct load_id) from silver.establishment_snapshot").fetchone()[0]
    assert snaps2 == 2, snaps2
    assert con.execute("select count(*) from bronze.fhrs_establishment").fetchone()[0] == 241, "bronze must append"
    assert con.execute("select count(distinct release) from bronze.overture_places").fetchone()[0] == 2
    assert con.execute("select count(*) = count(distinct (release, id)) from bronze.overture_places").fetchone()[0]
    assert con.execute("select max(release) from silver.overture_places").fetchone()[0] == "2026-12-17.0"
    assert con.execute("select count(*) from silver.establishments where post_code like 'BT%'").fetchone()[0] == 0
    chinese = con.execute("select count(*) from silver.establishment_cuisine where cuisine = 'Chinese'").fetchone()[0]
    assert chinese > 0
    print("month 2 ok: incremental silver, appended bronze, newest Overture release matched")
    con.close()

    # A rerun with nothing new must not add snapshots
    # Incremental processing: nothing new in bronze means nothing added to silver.
    silver(env, tmp, "m2b")
    con = duckdb.connect(str(db), read_only=True)
    assert con.execute("select count(distinct load_id) from silver.establishment_snapshot").fetchone()[0] == 2
    con.close()

    # Full refresh rebuilds the same thing
    silver(env, tmp, "m2c", full_refresh=True)
    con = duckdb.connect(str(db), read_only=True)
    assert con.execute("select count(distinct load_id) from silver.establishment_snapshot").fetchone()[0] == 2
    con.close()
    print("rerun and full refresh ok")

    # Optionally test gold and publishing too.
    if "--with-dbt" in sys.argv:
        dbt_env = dict(base_env, DBT_PROFILES_DIR=str(ROOT / "dbt"))
        sh(["dbt", "build", "--project-dir", str(ROOT / "dbt")], dbt_env, cwd=ROOT / "dbt")
        print("dbt build ok")

        sys.path.insert(0, str(PIPELINE))
        import yaml
        from publish_share import copy_tables

        share = yaml.safe_load((PIPELINE / "config.yml").read_text(encoding="utf-8"))["share"]
        con = duckdb.connect(str(db))
        con.execute(f"ATTACH '{tmp / 'public.duckdb'}' AS public_copy")
        for _ in range(2):  # the second run replaces the first
            copy_tables(con, db.stem, "public_copy", share["tables"])
        copied = con.execute(
            "SELECT schema_name || '.' || table_name FROM duckdb_tables() WHERE database_name = 'public_copy'"
        ).fetchall()
        con.close()
        assert sorted(t for (t,) in copied) == sorted(f"serving.{t}" for t in share["tables"]), copied
        print("public copy ok")

    print("E2E PASSED", tmp)


if __name__ == "__main__":
    main()
