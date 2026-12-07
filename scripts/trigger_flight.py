"""Start the crispy-duck-refresh Flight, wait for it and print its log.

Needs MOTHERDUCK_TOKEN for the identity that owns the Flight.
"""
import os
import sys
import time

import duckdb

NAME = "crispy-duck-refresh"


def flag(name: str) -> str:
    return "true" if os.environ.get(name, "").lower() == "true" else "false"


def main() -> None:
    con = duckdb.connect("md:")
    ids = con.execute(
        'SELECT flight_id::VARCHAR FROM MD_LIST_FLIGHTS(owner_only := true, "limit" := 500) '
        "WHERE flight_name = ?", [NAME]
    ).fetchall()
    if len(ids) != 1:
        sys.exit(f"expected one Flight named {NAME} owned by this token, found {len(ids)}. Deploy it first.")
    flight = f"flight_id := '{ids[0][0]}'::UUID"
    run = con.execute(
        f"SELECT run_number FROM MD_RUN_FLIGHT({flight}, config := MAP {{"
        f"'FULL_REFRESH_SILVER': '{flag('FULL_REFRESH_SILVER')}', "
        f"'FORCE_OVERTURE': '{flag('FORCE_OVERTURE')}'}})"
    ).fetchone()[0]
    print(f"started run {run}", flush=True)

    status = ""
    while not status.endswith(("SUCCEEDED", "FAILED", "CANCELLED")):
        time.sleep(30)
        status = str(con.execute(
            f"SELECT status FROM MD_GET_FLIGHT_RUN({flight}, run_number := {run})"
        ).fetchone()[0]).upper()
        print(status, flush=True)

    # shortcut: last 2000 log lines only, page with "offset" if a failure scrolls past that.
    lines = con.execute(
        f'SELECT line FROM MD_GET_FLIGHT_LOGS({flight}, run_number := {run}, "limit" := 2000) '
        "ORDER BY line_number"
    ).fetchall()
    print("\n".join(line for (line,) in lines))
    if not status.endswith("SUCCEEDED"):
        sys.exit(f"run {run} ended {status}")


if __name__ == "__main__":
    main()
