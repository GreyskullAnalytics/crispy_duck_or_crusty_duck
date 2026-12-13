# Rebuild silver from every bronze load, then rebuild gold. Needs MOTHERDUCK_TOKEN.
import os
import subprocess
import sys
from pathlib import Path

# The top folder of the repo, two levels above this file.
root = Path(__file__).resolve().parents[2]
env = dict(os.environ, FULL_REFRESH_SILVER="true", DBT_PROFILES_DIR=str(root / "dbt"))
# First silver (the same notebook the Flight runs), then gold with dbt.
subprocess.run([sys.executable, str(root / "flights/crispy-duck-refresh/src/silver.py")], check=True, env=env)
subprocess.run(["dbt", "build", "--project-dir", str(root / "dbt")], check=True, env=env)
print("done", file=sys.stderr)
