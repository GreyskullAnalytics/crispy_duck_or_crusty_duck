# Gold and share: the last step. Bronze is loaded by the ingest Flights, silver by crispy-duck-silver.
#
# This file is a marimo notebook AND the crispy-duck-refresh MotherDuck Flight.
#   Read and explore it:  marimo edit flight.py   (nothing runs until you press the button)
#   Run it:               python flight.py        (this is what the Flight does)

import marimo

__generated_with = "0.26.1"
app = marimo.App()

with app.setup:
    import os
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    import duckdb
    import marimo as mo

    REPO = "https://github.com/GreyskullAnalytics/crispy_duck_or_crusty_duck.git"
    DATABASE = os.environ.get("MOTHERDUCK_DATABASE", "crispy_duck_lake")

    # What gets published. Only these serving tables are copied into a small native database,
    # and only that database is shared.
    SHARE_NAME = "crispy_duck_gold"
    SHARE_SOURCE = "crispy_duck_lake"
    SHARE_DATABASE = "crispy_duck_public"
    SHARE_TABLES = ["chinese_food_businesses", "cuisine_ratings", "cuisine_ratings_by_area",
                    "name_stats", "rating_snapshots"]
    # UNRESTRICTED lets anyone with the URL attach it (needed for the Dive Gallery).
    # ACCESS and VISIBILITY only apply when the share is first created.
    SHARE_ACCESS = "UNRESTRICTED"
    SHARE_VISIBILITY = "DISCOVERABLE"


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    # Gold and share

    A MotherDuck **Flight** is one Python file that MotherDuck runs for you, plus a list of libraries to
    install first. This one builds the **gold** tables with dbt and then publishes the public ones.

    A dbt project is a folder of many files, so this is the one Flight that downloads the repository.
    The dbt models are in the `dbt/` folder.

    ## Step 1: get the dbt project
    """)
    return


@app.cell
def _():
    run_button = mo.ui.run_button(label="Build gold and publish (changes live tables)")
    run_button
    return (run_button,)


@app.cell
def _(run_button):
    # The editor waits for the button. A script (the Flight) runs straight through.
    mo.stop(mo.app_meta().mode != "script" and not run_button.value, mo.md("Nothing run."))

    root = Path(tempfile.mkdtemp()) / "repo"
    # "--depth 1" takes only the latest commit. check=True stops with an error if the command fails.
    subprocess.run(["git", "clone", "--depth", "1", REPO, str(root)], check=True)
    return (root,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 2: gold
    `dbt build` creates every model and runs every test. A failed test stops the Flight, so nothing
    is published from a bad build.
    """)
    return


@app.cell
def _(root):
    env = dict(
        os.environ,
        motherduck_token=os.environ["MOTHERDUCK_TOKEN"],  # the lowercase name DuckDB looks for
        DBT_PROFILES_DIR=str(root / "dbt"),  # where profiles.yml, the connection settings, lives
    )
    subprocess.run(["dbt", "build", "--project-dir", str(root / "dbt")], cwd=root / "dbt", env=env, check=True)
    gold_built = True
    return (gold_built,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Step 3: publish
    A MotherDuck **share** is a read only view of a database that other people can attach.

    `CREATE OR REPLACE TABLE x AS FROM y` means "make x a fresh copy of everything in y". Inside
    `BEGIN ... COMMIT`, all the replacements appear at once or not at all.
    """)
    return


@app.function
def copy_tables(con, source: str, target: str, tables: list[str]) -> None:
    con.execute(f'CREATE SCHEMA IF NOT EXISTS "{target}".serving')
    con.execute("BEGIN")  # viewers never see a mix of old and new tables
    for table in tables:
        con.execute(f'CREATE OR REPLACE TABLE "{target}".serving."{table}" AS FROM "{source}".serving."{table}"')
    con.execute("COMMIT")


@app.function
def publish():
    if DATABASE != SHARE_SOURCE:  # a dev run must not overwrite the public data
        print(f"database is {DATABASE}, not {SHARE_SOURCE}: nothing published")
        return
    os.environ["motherduck_token"] = os.environ["MOTHERDUCK_TOKEN"]
    with duckdb.connect(f"md:{DATABASE}") as con:
        con.execute(f'CREATE DATABASE IF NOT EXISTS "{SHARE_DATABASE}"')
        copy_tables(con, SHARE_SOURCE, SHARE_DATABASE, SHARE_TABLES)
        # "?" is a placeholder for a value.
        find = "SELECT url FROM md_information_schema.owned_shares WHERE name = ?"
        if not con.execute(find, [SHARE_NAME]).fetchone():
            # UPDATE AUTOMATIC keeps the share current after this. It is never replaced,
            # because that would change its address.
            con.execute(
                f'CREATE SHARE "{SHARE_NAME}" FROM "{SHARE_DATABASE}" '
                f"(ACCESS {SHARE_ACCESS}, VISIBILITY {SHARE_VISIBILITY}, UPDATE AUTOMATIC)"
            )
            print("created share", SHARE_NAME)
        url = con.execute(find, [SHARE_NAME]).fetchone()
        print("share url:", url[0] if url else "(not listed)")


@app.cell
def _(gold_built):
    if gold_built:
        publish()
    return


if __name__ == "__main__":
    app.run()
