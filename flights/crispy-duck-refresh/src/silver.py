# Silver: clean the raw bronze data and match each business to a cuisine.
#
# This file is a marimo notebook AND the crispy-duck-silver MotherDuck Flight.
#   Read and explore it:  marimo edit silver.py   (nothing is written until you press the button)
#   Run it:               python silver.py        (this is what the Flight does)

import marimo

__generated_with = "0.26.1"
app = marimo.App()

with app.setup:
    import logging
    import os

    import duckdb
    import marimo as mo

    logging.basicConfig(level="INFO", format="%(asctime)s %(levelname)s %(message)s")
    log = logging.getLogger("silver")

    DATABASE = os.environ.get("MOTHERDUCK_DATABASE", "crispy_duck_lake")
    # For tests: work on a DuckDB file on this machine instead of MotherDuck.
    LOCAL_DB = os.environ.get("CRISPY_DUCK_LOCAL_DB")
    # true = ignore what was done before and rebuild silver from every bronze load.
    FULL_REFRESH = os.environ.get("FULL_REFRESH_SILVER", "false").lower() == "true"


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    # Silver: FHRS and Overture

    Reads the append-only **bronze** tables written by dlt and builds typed, cleaned **silver** tables in the same DuckLake database. This file is a marimo notebook **and** the `crispy-duck-silver` MotherDuck Flight.

    | Silver table | What it holds | How it is built |
    |---|---|---|
    | `authorities`, `business_types`, `ratings`, `regions`, `scheme_types` | FHRS lookups | replaced from the newest bronze load |
    | `establishment_snapshot` | every establishment in every bronze load, typed | **incremental**, watermark on the bronze load id |
    | `establishments` | the current rating of every establishment (latest load only) | rebuilt from the snapshot |
    | `overture_places` | food and drink places from the newest Overture release | rebuilt when a new release lands |
    | `establishment_overture_match` | best Overture place for each establishment | rebuilt every run |
    | `establishment_cuisine` | cuisine and match confidence per establishment | rebuilt every run |
    | `run_log` | one row per notebook run | appended |

    Set the Flight setting `FULL_REFRESH_SILVER` to `true` to ignore the watermarks and rebuild everything from every bronze load.

    **New to this?** A notebook is code in small "cells" that run top to bottom, with notes like this between them. **Bronze** is raw data, **silver** is cleaned data, **gold** is data shaped for questions. Most cells here build a SQL statement as text and ask MotherDuck to run it: an `f'...'` string drops Python values into the `{ }` gaps.

    In the marimo editor nothing is written until you press the button. `python silver.py` runs it all.
    """)
    return


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Settings
    """)
    return


@app.cell
def _():
    # The settings you are most likely to change.

    # Schemas: B reads bronze (raw), S writes silver (cleaned).
    B, S = "bronze", "silver"

    # Northern Ireland postcodes are left out.
    EXCLUDE_POSTCODE_PREFIXES = ["BT"]

    # Matching thresholds. H3 cuts the map into hexagons (higher number = smaller), and we only compare
    # businesses in the same or a neighbouring one. Name similarity runs from 0 to 1.
    M = {
        "h3_resolution": 9,
        "max_distance_m": 120,
        "min_name_similarity": 0.8,
        "postcode_min_name_similarity": 0.9,
        "high": {"min_name_similarity": 0.95, "max_distance_m": 60},
        "medium": {"min_name_similarity": 0.88, "postcode_min_name_similarity": 0.95},
    }

    # cuisine label -> Overture categories that count as that cuisine. Anything else matched is "Other".
    CUISINES = {
        "Chinese": ["chinese_restaurant", "cantonese_restaurant", "dim_sum_restaurant",
                    "hong_kong_style_cafe", "szechuan_restaurant", "indo_chinese_restaurant"],
        "Indian": ["indian_restaurant"],
        "Fish and chips": ["fish_and_chips_restaurant"],
        "Pizza": ["pizza_restaurant"],
        "Italian": ["italian_restaurant"],
        "Kebab": ["doner_kebab_restaurant"],
        "Thai": ["thai_restaurant"],
        "Burgers": ["burger_restaurant"],
        "Japanese": ["japanese_restaurant", "sushi_restaurant", "ramen_restaurant"],
        "Turkish": ["turkish_restaurant"],
        "Chicken": ["chicken_restaurant"],
    }

    # A business with no match is called Chinese ("name_only") if its name contains one of these words.
    CHINESE_NAME_REGEX = ("wok|dragon|peking|beijing|szechuan|sichuan|canton|chop suey|china|chinese|"
                          "dim sum|mandarin|great wall|shanghai|hong kong|panda")
    return (B, CHINESE_NAME_REGEX, CUISINES, EXCLUDE_POSTCODE_PREFIXES, M, S,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Connect
    marimo runs a cell after the cells whose variables it uses. Where one step only needs another to have **happened**, the earlier cell returns a small flag such as `bronze_checked`.
    """)
    return


@app.cell
def _():
    run_button = mo.ui.run_button(label="Build silver (rewrites the silver tables)")
    run_button
    return (run_button,)


@app.cell
def _(S, run_button):
    # Writing starts here, so the editor waits for the button. A script (the Flight) runs straight through.
    mo.stop(mo.app_meta().mode != "script" and not run_button.value, mo.md("Nothing written."))

    if LOCAL_DB:
        con = duckdb.connect(LOCAL_DB)
    else:
        # MotherDuck gives every Flight a MOTHERDUCK_TOKEN. DuckDB looks for the lowercase name.
        os.environ["motherduck_token"] = os.environ.get("MOTHERDUCK_TOKEN") or os.environ["motherduck_token"]
        with duckdb.connect("md:") as admin:
            admin.execute(f'CREATE DATABASE IF NOT EXISTS "{DATABASE}" (TYPE DUCKLAKE)')
        con = duckdb.connect(f"md:{DATABASE}")
    con.execute("SET TimeZone = 'UTC'")
    con.execute(f'CREATE SCHEMA IF NOT EXISTS "{S}"')


    # run() executes SQL; scalar() returns a single value from it.
    def run(sql, params=None):
        return con.execute(sql, params or [])


    def scalar(sql, params=None):
        return run(sql, params).fetchone()[0]


    def table_exists(schema, table):
        return bool(scalar(
            "SELECT count(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
            [schema, table],
        ))


    print(f"database={LOCAL_DB or DATABASE}  full_refresh={FULL_REFRESH}")
    return (con, run, scalar, table_exists,)


@app.cell
def _(con):
    # The h3 extension gives us hexagon cells for the location join. MotherDuck runs it server
    # side, so a failed client load is not fatal on its own: what matters is whether it works.
    # An "extension" adds functions to DuckDB. h3 adds the hexagon functions.
    for statement in ("LOAD h3", "INSTALL h3 FROM community; LOAD h3"):
        try:
            con.execute(statement)
            break
        except Exception as exc:
            log.warning("%s failed: %s", statement, exc)

    h3_ok, h3_error = True, None
    try:
        con.execute("SELECT h3_grid_disk(h3_latlng_to_cell(51.5, -0.1, 9), 1)").fetchall()
    except Exception as exc:
        h3_ok, h3_error = False, exc

    if not h3_ok:
        if not LOCAL_DB:
            raise RuntimeError(f"h3 functions are not available: {h3_error}")
        log.warning("h3 not available: using a plain grid (local tests only)")
        con.execute(
            "CREATE OR REPLACE TEMP MACRO h3_latlng_to_cell(lat, lon, res) AS "
            "(floor(lat * 500)::BIGINT * 100000 + floor(lon * 500)::BIGINT)"
        )
        con.execute(
            "CREATE OR REPLACE TEMP MACRO h3_grid_disk(cell, k) AS "
            "[cell - 100001, cell - 100000, cell - 99999, cell - 1, cell, cell + 1, "
            "cell + 99999, cell + 100000, cell + 100001]"
        )
    h3_ready = True
    return (h3_ready,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Helpers
    Each returns a piece of SQL, so one cleaning rule is written once and the work stays on MotherDuck.
    """)
    return


@app.function
def norm_name(col):
    # lower case, accents stripped, punctuation to spaces, spaces collapsed, leading 'the' dropped
    return (
        "regexp_replace(trim(regexp_replace(regexp_replace(strip_accents(lower(" + col + ")), "
        "'[^a-z0-9 ]', ' ', 'g'), '\\s+', ' ', 'g')), '^the ', '')"
    )


@app.function
def norm_postcode(col):
    return "lower(regexp_replace(coalesce(" + col + ", ''), '[^A-Za-z0-9]', '', 'g'))"


@app.function
def haversine_m(lat1, lon1, lat2, lon2):
    return (
        f"(2 * 6371008.8 * asin(sqrt(pow(sin(radians({lat2} - {lat1}) / 2), 2) + "
        f"cos(radians({lat1})) * cos(radians({lat2})) * pow(sin(radians({lon2} - {lon1}) / 2), 2))))"
    )


@app.function
def clean(col):
    return f"nullif(trim({col}), '')"


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 1. Which bronze loads can we trust?

    dlt records every finished load in `_dlt_loads`. Only loads with `status = 0` count. A dry run (`MAX_PAGES`) is flagged in `fhrs_load_manifest` and is ignored.

    A "load" is one run of an ingest Flight. `OK_FHRS` below is a reusable query listing the good ones.
    """)
    return


@app.cell
def _(B, scalar):
    OK_FHRS = f'''
        SELECT load_id, load_id::DOUBLE AS load_num, inserted_at AS load_ts
        FROM "{B}"._dlt_loads
        WHERE status = 0 AND schema_name = 'fhrs'
          AND load_id NOT IN (SELECT _dlt_load_id FROM "{B}".fhrs_load_manifest WHERE dry_run)
    '''
    # Fail early and clearly if there is nothing to work on.
    n_loads = scalar(f"SELECT count(*) FROM ({OK_FHRS})")
    assert n_loads > 0, "No usable FHRS loads in bronze. Run the crispy-duck-ingest Flights first."
    print(f"{n_loads} usable FHRS load(s) in bronze")
    return (OK_FHRS,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 2. FHRS lookups

    Small tables, so each is replaced from the newest bronze load that holds it.
    """)
    return


@app.cell
def _(B, OK_FHRS, S, run, scalar):
    # Find the most recent load that contains rows for this table.
    def newest_load(table):
        return scalar(f'''
            SELECT t._dlt_load_id
            FROM "{B}"."{table}" t JOIN ({OK_FHRS}) l ON l.load_id = t._dlt_load_id
            GROUP BY t._dlt_load_id ORDER BY max(l.load_num) DESC LIMIT 1
        ''')


    # For each table: where it comes from, and which columns to keep. "::INT" converts a type, "AS" renames.
    lookups = {
        "authorities": ("fhrs_authorities", f'''
            local_authority_id::INT                          AS local_authority_id,
            {clean("local_authority_id_code::VARCHAR")}      AS local_authority_code,
            {clean("name")}                                  AS local_authority_name,
            {clean("region_name")}                           AS region_name,
            scheme_type::INT                                 AS scheme_type_id'''),
        "business_types": ("fhrs_business_types", f'''
            business_type_id::INT                            AS business_type_id,
            {clean("business_type_name")}                    AS business_type_name'''),
        "ratings": ("fhrs_ratings", f'''
            rating_id::INT                                   AS rating_id,
            {clean("rating_name")}                           AS rating_name,
            {clean("rating_key")}                            AS rating_key,
            {clean("rating_key_name")}                       AS rating_key_name,
            scheme_type_id::INT                              AS scheme_type_id'''),
        "regions": ("fhrs_regions", f'''
            id::INT                                          AS region_id,
            {clean("name")}                                  AS region_name,
            {clean("name_key")}                              AS region_name_key,
            {clean("code")}                                  AS region_code'''),
        "scheme_types": ("fhrs_scheme_types", f'''
            scheme_typeid::INT                               AS scheme_type_id,
            {clean("scheme_type_key")}                       AS scheme_type_key'''),
    }

    # Build all five tables with the same loop.
    for silver_name, (bronze_name, columns) in lookups.items():
        load_id = newest_load(bronze_name)
        run(f'''CREATE OR REPLACE TABLE "{S}"."{silver_name}" AS
                SELECT {columns} FROM "{B}"."{bronze_name}" WHERE _dlt_load_id = ?''', [load_id])
        print(silver_name, scalar(f'SELECT count(*) FROM "{S}"."{silver_name}"'))
    lookups_done = True
    return (lookups_done,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 3. Establishments: incremental by bronze load

    Every bronze load is a full snapshot of the configured business types. The **snapshot** table keeps all of them (typed), which is what gives the trend its history. The watermark is the highest bronze load id already in the snapshot table. Northern Ireland (BT postcodes) is dropped here.

    **Incremental** means only processing what is new. The **watermark** remembers how far we got last time.
    """)
    return


@app.cell
def _(B, EXCLUDE_POSTCODE_PREFIXES, OK_FHRS, S, run, scalar, table_exists):
    # Build a condition that drops unwanted postcodes.
    exclude = " AND ".join(
        f"upper(coalesce(e.post_code, '')) NOT LIKE '{p.upper()}%'"
        for p in EXCLUDE_POSTCODE_PREFIXES
    ) or "TRUE"


    # The cleaning query. try_cast gives NULL, not an error, for bad values; ->> reads a field from JSON.
    def snapshot_select(after_load_num):
        return f'''
            SELECT
                l.load_id,
                l.load_num,
                l.load_ts,
                l.load_ts::DATE                                   AS snapshot_date,
                e.fhrsid::INT                                     AS fhrs_id,
                {clean("e.business_name")}                        AS business_name,
                e.business_type_id::INT                           AS business_type_id,
                {clean("e.local_authority_code::VARCHAR")}        AS local_authority_code,
                {clean("e.address_line1")}                        AS address_line_1,
                {clean("e.address_line2")}                        AS address_line_2,
                {clean("e.address_line3")}                        AS address_line_3,
                {clean("e.address_line4")}                        AS address_line_4,
                {clean("e.post_code")}                            AS post_code,
                try_cast(e.geocode ->> 'latitude'  AS DOUBLE)     AS latitude,
                try_cast(e.geocode ->> 'longitude' AS DOUBLE)     AS longitude,
                {clean("e.scheme_type")}                          AS scheme_type,
                {clean("e.rating_value::VARCHAR")}                AS rating_value,
                {clean("e.rating_key")}                           AS rating_key,
                try_cast(left(e.rating_date::VARCHAR, 10) AS DATE) AS rating_date,
                try_cast(e.scores ->> 'Hygiene'                AS INT) AS hygiene_score,
                try_cast(e.scores ->> 'Structural'             AS INT) AS structural_score,
                try_cast(e.scores ->> 'ConfidenceInManagement' AS INT) AS confidence_in_management_score,
                e.new_rating_pending::BOOLEAN                     AS new_rating_pending
            FROM "{B}".fhrs_establishment e
            JOIN ({OK_FHRS}) l ON l.load_id = e._dlt_load_id
            WHERE l.load_num > {after_load_num} AND {exclude}
            QUALIFY row_number() OVER (PARTITION BY l.load_id, e.fhrsid ORDER BY e._dlt_id) = 1
        '''


    # Where did we get to last time? 0 means start from the beginning.
    snap_exists = table_exists(S, "establishment_snapshot")
    watermark = 0.0
    if snap_exists and not FULL_REFRESH:
        watermark = scalar(f'SELECT coalesce(max(load_num), 0) FROM "{S}".establishment_snapshot')

    new_loads = run(f"SELECT load_id FROM ({OK_FHRS}) WHERE load_num > {watermark} ORDER BY load_num").fetchall()
    print(f"watermark {watermark}, {len(new_loads)} bronze load(s) to process")
    return (new_loads, snap_exists, snapshot_select, watermark,)


@app.cell
def _(B, new_loads, run, scalar):
    # Safety check against the bronze receipt before anything is written: for each new load,
    # rows read must equal the rows dlt recorded in the manifest. The live API repeats a few
    # businesses across pages (about 0.07% seen), which the snapshot removes. More than 0.5% fails.
    # Data quality check, done before writing anything.
    def check_manifests():
        bad = []
        for (load_id,) in new_loads:
            bronze_rows, distinct_ids = run(
                f'SELECT count(*), count(DISTINCT fhrsid) FROM "{B}".fhrs_establishment WHERE _dlt_load_id = ?',
                [load_id],
            ).fetchone()
            manifest_rows = scalar(
                f'SELECT sum(rows_loaded) FROM "{B}".fhrs_load_manifest WHERE _dlt_load_id = ?', [load_id]
            )
            repeats = bronze_rows - distinct_ids
            if repeats:
                log.warning("load %s: %s repeated establishment rows", load_id, repeats)
            if bronze_rows != manifest_rows or repeats > max(1, bronze_rows * 0.005):
                bad.append((load_id, bronze_rows, distinct_ids, manifest_rows))
        assert not bad, f"bronze loads do not match their manifest (load, rows, distinct ids, manifest): {bad}"
        print("bronze loads match their manifests")

    check_manifests()
    bronze_checked = True
    return (bronze_checked,)


@app.cell
def _(S, bronze_checked, new_loads, run, scalar, snap_exists, snapshot_select, watermark):
    # Either rebuild the history table, or add only the new loads to the end.
    snapshots_added = 0
    if new_loads:
        if FULL_REFRESH or not snap_exists:
            run(f'CREATE OR REPLACE TABLE "{S}".establishment_snapshot AS {snapshot_select(0)}')
        else:
            run(f'INSERT INTO "{S}".establishment_snapshot {snapshot_select(watermark)}')
        snapshots_added = len(new_loads)

    print(scalar(f'SELECT count(*) FROM "{S}".establishment_snapshot'), "rows in establishment_snapshot")
    return (snapshots_added,)


@app.cell
def _(S, run, scalar, snapshots_added):
    # Current state: the establishments in the newest load. Each load is a full snapshot, so a
    # business that has dropped out of the FSA data does not linger here (it stays in the snapshot).
    # "* EXCLUDE (x)" means every column except x.
    run(f'''
        CREATE OR REPLACE TABLE "{S}".establishments AS
        SELECT
            * EXCLUDE (load_num),
            {norm_name("business_name")} AS name_norm,
            {norm_postcode("post_code")} AS pc_norm
        FROM "{S}".establishment_snapshot
        WHERE load_num = (SELECT max(load_num) FROM "{S}".establishment_snapshot)
    ''')
    n_est = scalar(f'SELECT count(*) FROM "{S}".establishments')
    assert n_est == scalar(f'SELECT count(DISTINCT fhrs_id) FROM "{S}".establishments'), "duplicate fhrs_id"
    print(n_est, "current establishments")
    return (n_est,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 4. Overture places

    Bronze holds every release that has been loaded. Silver holds food and drink places from the newest one, with a normalised name, normalised postcode and an H3 cell for the location join. Places Overture marks as permanently closed are dropped.
    """)
    return


@app.cell
def _(B, M, S, h3_ready, run, scalar, table_exists):
    # Only rebuild the places table when a newer release has arrived.
    latest_release = scalar(f'SELECT max(release) FROM "{B}".overture_places')
    assert latest_release, "No Overture places in bronze. Run the crispy-duck-ingest Flights first."
    have_release = (
        scalar(f'SELECT max(release) FROM "{S}".overture_places') if table_exists(S, "overture_places") else None
    )

    overture_rebuilt = False
    if FULL_REFRESH or have_release != latest_release:
        run(f'''
            CREATE OR REPLACE TABLE "{S}".overture_places AS
            SELECT
                id                                       AS overture_id,
                name,
                cat_primary,
                confidence,
                lat,
                lon,
                {norm_postcode("postcode")}              AS pc_norm,
                {norm_name("name")}                      AS name_norm,
                h3_latlng_to_cell(lat, lon, {M["h3_resolution"]}) AS cell,
                release
            FROM "{B}".overture_places
            WHERE release = ?
              AND lat IS NOT NULL AND lon IS NOT NULL AND name IS NOT NULL
              AND operating_status IS DISTINCT FROM 'permanently_closed'
            QUALIFY row_number() OVER (PARTITION BY id ORDER BY _dlt_load_id DESC) = 1
        ''', [latest_release])
        overture_rebuilt = True

    print(latest_release, scalar(f'SELECT count(*) FROM "{S}".overture_places'), "places", "(rebuilt)" if overture_rebuilt else "(unchanged)")
    return (latest_release, overture_rebuilt,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 5. Match establishments to Overture places

    Two passes, best candidate per establishment:

    1. **Geo.** Same or neighbouring H3 cell, within `max_distance_m`, name similarity at least `min_name_similarity` (Jaro-Winkler on the normalised names).
    2. **Postcode.** Only for establishments the FSA holds no coordinates for: same postcode and a higher name similarity bar.

    Confidence tiers come from the matching settings `M` near the top.

    In plain words: for each business, look for places on the map very close by with a very similar name, and keep the best one.
    """)
    return


@app.cell
def _(M, S, latest_release, n_est, run):
    # The query is built from named steps (CTEs): f, the businesses; fc, each with its nine nearby hexagons; geo and geo_best, matches by location; pc, matches by postcode.
    hi, md_ = M["high"], M["medium"]
    run(f'''
        CREATE OR REPLACE TABLE "{S}".establishment_overture_match AS
        WITH f AS (
            SELECT fhrs_id, latitude AS lat, longitude AS lon, name_norm, pc_norm FROM "{S}".establishments
        ),
        fc AS (
            SELECT fhrs_id, lat, lon, name_norm,
                   unnest(h3_grid_disk(h3_latlng_to_cell(lat, lon, {M["h3_resolution"]}), 1)) AS cell
            FROM f WHERE lat IS NOT NULL AND lon IS NOT NULL
        ),
        geo AS (
            SELECT fc.fhrs_id, o.overture_id, o.name AS overture_name, o.cat_primary,
                   jaro_winkler_similarity(fc.name_norm, o.name_norm) AS name_sim,
                   {haversine_m("fc.lat", "fc.lon", "o.lat", "o.lon")} AS dist_m,
                   'geo' AS method
            FROM fc JOIN "{S}".overture_places o ON o.cell = fc.cell
        ),
        geo_best AS (
            SELECT * FROM geo
            WHERE dist_m <= {M["max_distance_m"]} AND name_sim >= {M["min_name_similarity"]}
            QUALIFY row_number() OVER (PARTITION BY fhrs_id ORDER BY name_sim DESC, dist_m ASC) = 1
        ),
        pc AS (
            SELECT f.fhrs_id, o.overture_id, o.name AS overture_name, o.cat_primary,
                   jaro_winkler_similarity(f.name_norm, o.name_norm) AS name_sim,
                   NULL::DOUBLE AS dist_m,
                   'postcode' AS method
            FROM f JOIN "{S}".overture_places o ON o.pc_norm = f.pc_norm
            WHERE (f.lat IS NULL OR f.lon IS NULL) AND f.pc_norm <> ''
            QUALIFY name_sim >= {M["postcode_min_name_similarity"]}
                AND row_number() OVER (PARTITION BY f.fhrs_id ORDER BY name_sim DESC) = 1
        )
        SELECT *,
            CASE
                WHEN method = 'geo' AND name_sim >= {hi["min_name_similarity"]} AND dist_m <= {hi["max_distance_m"]} THEN 'high'
                WHEN method = 'geo' AND name_sim >= {md_["min_name_similarity"]} THEN 'medium'
                WHEN method = 'postcode' AND name_sim >= {md_["postcode_min_name_similarity"]} THEN 'medium'
                ELSE 'low'
            END AS confidence_tier
        FROM geo_best
        UNION ALL
        SELECT *,
            CASE WHEN name_sim >= {md_["postcode_min_name_similarity"]} THEN 'medium' ELSE 'low' END
        FROM pc
    ''')
    print(run(f'SELECT method, confidence_tier, count(*) AS n FROM "{S}".establishment_overture_match GROUP BY ALL ORDER BY 1, 2').fetchall())
    matched = True
    return (matched,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 6. Cuisine and confidence per establishment

    The cuisine comes from the matched Overture category (mapping in `CUISINES`, near the top). An establishment with no match is tagged **Chinese** with confidence `name_only` when its name looks Chinese, and **Unknown** otherwise.
    """)
    return


@app.cell
def _(CHINESE_NAME_REGEX, CUISINES, S, matched, run):
    # Turn the CUISINES lists into a small two column table of (category, cuisine). Quotes are doubled so SQL reads them safely.
    values = ", ".join(
        f"('{category}', '{cuisine.replace(chr(39), chr(39) * 2)}')"
        for cuisine, categories in CUISINES.items()
        for category in categories
    )
    name_regex = CHINESE_NAME_REGEX.replace("'", "''")

    # CASE is SQL's if / else if / else.
    run(f'''
        CREATE OR REPLACE TABLE "{S}".establishment_cuisine AS
        SELECT
            e.fhrs_id,
            CASE
                WHEN m.fhrs_id IS NOT NULL THEN coalesce(cm.cuisine, 'Other')
                WHEN regexp_matches(e.name_norm, '{name_regex}') THEN 'Chinese'
                ELSE 'Unknown'
            END AS cuisine,
            CASE
                WHEN m.fhrs_id IS NOT NULL THEN m.confidence_tier
                WHEN regexp_matches(e.name_norm, '{name_regex}') THEN 'name_only'
                ELSE 'unmatched'
            END AS cuisine_confidence,
            CASE
                WHEN m.fhrs_id IS NOT NULL THEN m.method
                WHEN regexp_matches(e.name_norm, '{name_regex}') THEN 'name_only'
                ELSE 'none'
            END AS match_method,
            m.overture_id,
            m.overture_name,
            m.cat_primary                      AS overture_category,
            round(m.name_sim, 4)               AS name_similarity,
            round(m.dist_m, 1)                 AS distance_m,
            (SELECT max(release) FROM "{S}".overture_places) AS overture_release
        FROM "{S}".establishments e
        LEFT JOIN "{S}".establishment_overture_match m USING (fhrs_id)
        LEFT JOIN (VALUES {values}) AS cm(cat_primary, cuisine) ON cm.cat_primary = m.cat_primary
    ''')
    print(run(f'SELECT cuisine, count(*) AS n FROM "{S}".establishment_cuisine GROUP BY 1 ORDER BY 2 DESC').fetchall())
    cuisine_done = True
    return (cuisine_done,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 7. Checks and run log
    """)
    return


@app.cell
def _(S, con, cuisine_done, latest_release, lookups_done, n_est, overture_rebuilt, run, scalar, snapshots_added):
    # Sanity checks: one cuisine row per business.
    n_cuisine = scalar(f'SELECT count(*) FROM "{S}".establishment_cuisine')
    assert n_cuisine == n_est, f"establishment_cuisine has {n_cuisine} rows, establishments has {n_est}"
    n_matched = scalar(f'SELECT count(*) FROM "{S}".establishment_overture_match')
    assert n_matched <= n_est

    # Keep a diary of every run.
    run(f'''CREATE TABLE IF NOT EXISTS "{S}".run_log (
        run_ts TIMESTAMPTZ, full_refresh BOOLEAN, snapshot_loads_added INTEGER,
        establishments BIGINT, overture_release VARCHAR, overture_rebuilt BOOLEAN, matched BIGINT)''')
    run(f'INSERT INTO "{S}".run_log VALUES (now(), ?, ?, ?, ?, ?, ?)',
        [FULL_REFRESH, snapshots_added, n_est, latest_release, overture_rebuilt, n_matched])
    print(f"done: {n_est} establishments, {n_matched} matched to Overture ({latest_release})")
    con.close()
    return


if __name__ == "__main__":
    app.run()
