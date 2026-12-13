# TUTORIAL: starting Flights from code. MotherDuck exposes Flights as SQL table
# functions (names starting MD_), so plain DuckDB can start and watch them.
# RUNNING THIS LOADS DATA.

"""Run the Crispy Duck Flights in order (ingest, silver, then refresh), waiting for each and printing its log.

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
    "crispy-duck-silver": ["FULL_REFRESH_SILVER"],
    "crispy-duck-refresh": [],
}


# Turn an environment variable into the text "true" or "false".
def flag(name: str) -> str:
    return "true" if os.environ.get(name, "").lower() == "true" else "false"


# Look up a Flight by name and return the SQL argument that identifies it.
def find(con, name: str) -> str:
    ids = con.execute(
        'SELECT flight_id::VARCHAR FROM MD_LIST_FLIGHTS(owner_only := true, "limit" := 500) '
        "WHERE flight_name = ?", [name]
    ).fetchall()
    if len(ids) != 1:
        sys.exit(f"expected one Flight named {name} owned by this token, found {len(ids)}. Deploy it first.")
    return f"flight_id := '{ids[0][0]}'::UUID"


# Start one Flight, wait for it to finish, then print its log.
def run_flight(con, name: str, flight: str) -> None:
    settings = ", ".join(f"'{key}': '{flag(key)}'" for key in FLIGHTS[name])
    config = f", config := MAP {{{settings}}}" if settings else ""
    run = con.execute(f"SELECT run_number FROM MD_RUN_FLIGHT({flight}{config})").fetchone()[0]
    print(f"{name}: started run {run}", flush=True)

    status = ""
    # Ask every 30 seconds until the run reaches a final state.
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


# The script starts here (see the bottom of the file).
def main() -> None:
    con = duckdb.connect("md:")
    flights = {name: find(con, name) for name in FLIGHTS}  # all must exist before any data is loaded
    for name, flight in flights.items():
        run_flight(con, name, flight)


if __name__ == "__main__":
    main()
