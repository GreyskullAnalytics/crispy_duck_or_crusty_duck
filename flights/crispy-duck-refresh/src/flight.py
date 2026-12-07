"""Crispy Duck refresh: bronze, silver, gold, share.

A Flight is a single file, so it clones this public repo and runs the pipeline from it.
MotherDuck supplies MOTHERDUCK_TOKEN. Config values come from whoever starts the run,
so they are only ever compared with "true", never passed through.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = "https://github.com/GreyskullAnalytics/crispy_duck_or_crusty_duck.git"


def flag(name: str) -> bool:
    return os.environ.get(name, "false").lower() == "true"


def main() -> None:
    root = Path(tempfile.mkdtemp()) / "repo"
    subprocess.run(["git", "clone", "--depth", "1", REPO, str(root)], check=True)
    src = root / "flights" / "crispy-duck-refresh" / "src"
    env = dict(
        os.environ,
        motherduck_token=os.environ["MOTHERDUCK_TOKEN"],
        DBT_PROFILES_DIR=str(root / "dbt"),
    )

    def step(*cmd: str, cwd: Path = src) -> None:
        print("running:", " ".join(cmd), flush=True)
        subprocess.run(cmd, cwd=cwd, env=env, check=True)

    force = ["--force-overture"] if flag("FORCE_OVERTURE") else []
    step(sys.executable, "bronze/run.py", *force)
    step("papermill", "silver_fhrs_overture.ipynb", "/tmp/silver_executed.ipynb",
         "-p", "full_refresh", str(flag("FULL_REFRESH_SILVER")), "--log-output",
         cwd=src / "silver")
    step("dbt", "build", "--project-dir", str(root / "dbt"), cwd=root / "dbt")
    step(sys.executable, "publish_share.py")


if __name__ == "__main__":
    main()
