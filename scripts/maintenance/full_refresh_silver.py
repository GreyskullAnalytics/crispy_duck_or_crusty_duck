"""Rebuild silver from every bronze load, then rebuild gold. Needs MOTHERDUCK_TOKEN."""
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
subprocess.run([
    "papermill", str(root / "pipeline/silver/silver_fhrs_overture.ipynb"),
    str(root / "executed/silver_fhrs_overture.ipynb"), "-p", "full_refresh", "True",
], check=True)
subprocess.run(["dbt", "build", "--project-dir", str(root / "pipeline/gold")], check=True,
               env={**__import__("os").environ, "DBT_PROFILES_DIR": str(root / "pipeline/gold")})
print("done", file=sys.stderr)
