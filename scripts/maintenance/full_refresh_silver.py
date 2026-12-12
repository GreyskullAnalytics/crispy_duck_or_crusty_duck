"""Rebuild silver from every bronze load, then rebuild gold. Needs MOTHERDUCK_TOKEN."""
import subprocess
import sys
from pathlib import Path

# The top folder of the repo, two levels above this file.
root = Path(__file__).resolve().parents[2]
subprocess.run([
    # First rebuild silver from every bronze load, then (below) rebuild gold with dbt.
    "papermill", str(root / "flights/crispy-duck-refresh/src/silver/silver_fhrs_overture.ipynb"),
    str(root / "executed/silver_fhrs_overture.ipynb"), "-p", "full_refresh", "True",
], check=True)
subprocess.run(["dbt", "build", "--project-dir", str(root / "dbt")], check=True,
               env={**__import__("os").environ, "DBT_PROFILES_DIR": str(root / "dbt")})
print("done", file=sys.stderr)
