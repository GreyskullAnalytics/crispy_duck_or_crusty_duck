"""Run the Crispy Duck Flights in order (ingest, then refresh), waiting for each and printing its log.

Needs MOTHERDUCK_TOKEN for the identity that owns the Flights.
"""
import os
import sys
import time

import duckdb

# name -> the run settings it accepts
FLIGHTS = {
    "crispy-duck-ingest-fhrs": [],
    "crispy-duck-ingest-overture": ["FORCE_OVERTURE"],
    "crispy-duck-refresh": ["FULL_REFRESH_SILVER"],
}


def flag(name: str) -> str:
    return "true" if os.environ.get(name, "").lower() == "true" else "false"


def find(con, name: str) -> str:
    ids = con.execute(
        'SELECT flight_id::VARCHAR FROM MD_LIST_FLIGHTS(owner_only := true, "limit" := 500) '
        "WHERE flight_name = ?", [name]
    ).fetchall()
    if len(ids) != 1:
        sys.exit(f"expected one Flight named {name} owned by this token, found {len(ids)}. Deploy it first.")
    return f"flight_id := '{ids[0][0]}'::UUID"


def run_flight(con, name: str, flight: str) -> None:
    settings = ", ".join(f"'{key}': '{flag(key)}'" for key in FLIGHTS[name])
    config = f", config := MAP {{{settings}}}" if settings else ""
    run = con.execute(f"SELECT run_number FROM MD_RUN_FLIGHT({flight}{config})").fetchone()[0]
    print(f"{name}: started run {run}", flush=True)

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
        sys.exit(f"{name} run {run} ended {status}")


def main() -> None:
    con = duckdb.connect("md:")
    flights = {name: find(con, name) for name in FLIGHTS}  # all must exist before any data is loaded
    for name, flight in flights.items():
        run_flight(con, name, flight)


if __name__ == "__main__":
    main()
