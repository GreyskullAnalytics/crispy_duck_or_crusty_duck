# TUTORIAL: the refresh Flight. It runs after the two ingest Flights.
#
# A MotherDuck Flight is one Python file that MotherDuck runs for you, plus a
# requirements file listing the libraries to install first. This one is a
# "conductor": it does little itself and calls three other tools in order.
#
#     bronze (already loaded by the ingest Flights)
#       -> silver : a Jupyter notebook cleans and matches the data
#       -> gold   : dbt builds the tables people query
#       -> share  : publish_share.py copies the public tables out

"""Crispy Duck refresh: silver, gold, share. Bronze is loaded by the crispy-duck-ingest Flights.

A Flight is a single file, so it clones this public repo and runs the pipeline from it.
MotherDuck supplies MOTHERDUCK_TOKEN. Config values come from whoever starts the run,
so they are only ever compared with "true", never passed through.
"""
# Everything here is in Python's standard library.
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# A Flight only receives this one file, so the rest of the code is fetched from GitHub.
REPO = "https://github.com/GreyskullAnalytics/crispy_duck_or_crusty_duck.git"


# Flight settings arrive as environment variables, which are always text.
# This turns one into True or False. Anything other than "true" means False.
def flag(name: str) -> bool:
    return os.environ.get(name, "false").lower() == "true"


def main() -> None:
    # A new, empty folder for this run.
    root = Path(tempfile.mkdtemp()) / "repo"
    # Download the repo. "--depth 1" takes only the latest commit, not the history.
    # check=True makes Python stop with an error if the command fails.
    subprocess.run(["git", "clone", "--depth", "1", REPO, str(root)], check=True)
    # The folder holding the notebook and helper scripts.
    src = root / "flights" / "crispy-duck-refresh" / "src"
    # The environment variables every step will see: a copy of ours, plus
    #   motherduck_token  the lowercase name DuckDB looks for
    #   DBT_PROFILES_DIR  tells dbt where to find profiles.yml (its connection settings)
    env = dict(
        os.environ,
        motherduck_token=os.environ["MOTHERDUCK_TOKEN"],
        DBT_PROFILES_DIR=str(root / "dbt"),
    )

    # A tiny helper: print a command, run it, stop the whole Flight if it fails.
    # Stopping early matters, so a broken step never publishes half finished data.
    def step(*cmd: str, cwd: Path = src) -> None:
        print("running:", " ".join(cmd), flush=True)
        subprocess.run(cmd, cwd=cwd, env=env, check=True)

    # STEP 1, silver. papermill runs a notebook from top to bottom without anyone
    # opening it. "-p name value" changes a parameter, "--log-output" copies cell
    # output into the Flight log. The executed copy goes to /tmp.
    step("papermill", "silver_fhrs_overture.ipynb", "/tmp/silver_executed.ipynb",
         "-p", "full_refresh", str(flag("FULL_REFRESH_SILVER")), "--log-output",
         cwd=src / "silver")
    # STEP 2, gold. "dbt build" creates every model and runs every test (see the dbt/ folder).
    step("dbt", "build", "--project-dir", str(root / "dbt"), cwd=root / "dbt")
    # STEP 3, share. sys.executable is the Python running this file, so the script
    # gets the same installed libraries.
    step(sys.executable, "publish_share.py")


# True when the file is run directly, as a Flight does, and False when it is imported.
if __name__ == "__main__":
    main()
