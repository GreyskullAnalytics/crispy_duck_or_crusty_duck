# TUTORIAL: "fixtures" are fake inputs for tests. This file imitates both data
# sources, so the pipeline can be tested with no internet and no token.

"""Synthetic FHRS API and Overture parquet for tests that need no network or token."""

from __future__ import annotations

import json
import random
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import duckdb

CHINESE_NAMES = ["Golden Dragon", "Peking Garden", "Lucky Wok", "Great Wall Takeaway",
                 "Jade Palace", "Panda Express Kitchen", "Szechuan House", "Canton Express"]
OTHER_NAMES = ["Taj Mahal Tandoori", "Tony's Pizza", "The Codfather Fish Bar", "Bella Italia Napoli",
               "Istanbul Kebab", "Burger Shack", "Sushi Zen", "Chicken Cottage", "Corner Cafe"]
AUTHORITIES = [(101, "101", "Preston", "North West"), (102, "102", "Cardiff", "Wales"),
               (103, "103", "Belfast", "Northern Ireland")]
# Preston, Cardiff, Belfast centres
CENTRES = {"101": (53.7632, -2.7031, "PR1"), "102": (51.4816, -3.1791, "CF10"),
           "103": (54.5973, -5.9301, "BT1")}


# Invent 120 businesses. A fixed random seed gives the same ones every time.
def build_establishments(snapshot: int, seed: int = 7) -> list[dict]:
    """The same 120 businesses each run. Snapshot 2 re-rates a handful of them."""
    rng = random.Random(seed)
    rows = []
    for i in range(120):
        auth = AUTHORITIES[i % 3]
        lat0, lon0, outcode = CENTRES[auth[1]]
        names = CHINESE_NAMES if i % 4 == 0 else OTHER_NAMES
        name = names[i % len(names)]
        btype = 7844 if i % 2 else 1
        rating = rng.choice([0, 1, 2, 3, 4, 4, 5, 5, 5, 5])
        if snapshot == 2 and i % 10 == 0:
            rating = min(5, rating + 1)
        has_coords = i % 9 != 0
        rows.append({
            "FHRSID": 900000 + i,
            "LocalAuthorityBusinessID": f"LA{i}",
            "BusinessName": name.upper() if i % 5 == 0 else name,
            "BusinessType": "Takeaway/sandwich shop" if btype == 7844 else "Restaurant/Cafe/Canteen",
            "BusinessTypeID": btype,
            "AddressLine1": f"{i + 1} High Street",
            "AddressLine2": auth[2], "AddressLine3": "", "AddressLine4": "",
            "PostCode": f"{outcode} {1 + i % 9}AB",
            "RatingValue": str(rating),
            "RatingKey": f"fhrs_{rating}_en-gb",
            "RatingDate": f"2025-{1 + i % 12:02d}-{1 + i % 27:02d}T00:00:00",
            "LocalAuthorityCode": auth[1],
            "SchemeType": "FHRS",
            "NewRatingPending": False,
            "geocode": {"latitude": str(round(lat0 + i * 0.0004, 6)) if has_coords else None,
                        "longitude": str(round(lon0 + i * 0.0004, 6)) if has_coords else None},
            "scores": {"Hygiene": rng.choice([0, 5, 10]), "Structural": rng.choice([0, 5, 10]),
                       "ConfidenceInManagement": rng.choice([0, 5, 10])},
        })
    return rows


# The fake replies for the small reference endpoints.
def lookups() -> dict[str, dict]:
    ratings = [{"ratingId": n + 1, "ratingName": str(n), "ratingKey": f"fhrs_{n}_en-gb",
                "ratingKeyName": f"FHRS {n}", "schemeTypeId": 1} for n in range(6)]
    ratings.append({"ratingId": 20, "ratingName": "Pass", "ratingKey": "fhis_pass_en-gb",
                    "ratingKeyName": "Pass", "schemeTypeId": 2})
    return {
        "Authorities": {"authorities": [
            {"LocalAuthorityId": a[0], "LocalAuthorityIdCode": a[1], "Name": a[2],
             "RegionName": a[3], "SchemeType": 1} for a in AUTHORITIES]},
        "BusinessTypes/basic": {"businessTypes": [
            {"BusinessTypeId": 1, "BusinessTypeName": "Restaurant/Cafe/Canteen"},
            {"BusinessTypeId": 7844, "BusinessTypeName": "Takeaway/sandwich shop"}]},
        "Ratings": {"ratings": ratings},
        "Regions/basic": {"regions": [
            {"id": 1, "name": "North West", "nameKey": "north-west", "code": "NW"},
            {"id": 2, "name": "Wales", "nameKey": "wales", "code": "WAL"},
            {"id": 3, "name": "Northern Ireland", "nameKey": "ni", "code": "NI"}]},
        "SchemeTypes": {"schemeTypes": [{"schemeTypeid": 1, "schemeTypeKey": "FHRS"},
                                        {"schemeTypeid": 2, "schemeTypeKey": "FHIS"}]},
    }


# A tiny web server that answers like the FSA API, including its paging.
class _Handler(BaseHTTPRequestHandler):
    snapshot = 1

    def log_message(self, *args):  # keep test output quiet
        pass

    def do_GET(self):  # noqa: N802
        url = urlparse(self.path)
        path = url.path.lstrip("/")
        qs = parse_qs(url.query)
        if path == "Establishments":
            btype = int(qs["businessTypeId"][0])
            page, size = int(qs["pageNumber"][0]), int(qs["pageSize"][0])
            rows = [r for r in build_establishments(type(self).snapshot) if r["BusinessTypeID"] == btype]
            if type(self).snapshot == 2 and btype == 1:
                rows.append(rows[0])  # the live API repeats a few businesses across pages
            chunk = rows[(page - 1) * size: page * size]
            body = {"establishments": chunk,
                    "meta": {"totalCount": len(rows), "totalPages": max(1, -(-len(rows) // size)),
                             "pageNumber": page, "pageSize": size}}
        elif path in lookups():
            body = lookups()[path]
        else:
            self.send_response(404)
            self.end_headers()
            return
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


# Start it on a free port, in the background, and return its address.
def start_api(snapshot: int = 1) -> tuple[HTTPServer, str]:
    handler = type("Handler", (_Handler,), {"snapshot": snapshot})
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


# Write a Parquet file laid out like a real Overture release.
def write_overture(base: Path, release: str) -> None:
    """A parquet file shaped like Overture places for one release."""
    folder = base / release / "theme=places" / "type=place"
    folder.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    rows = []
    for i, est in enumerate(build_establishments(1)):
        if i % 6 == 0:
            continue  # not every FHRS business is in Overture
        g = est["geocode"]
        if g["latitude"] is None:
            lat, lon = CENTRES[est["LocalAuthorityCode"]][:2]
        else:
            lat, lon = float(g["latitude"]) + 0.0001, float(g["longitude"]) + 0.0001
        name = est["BusinessName"].title().replace("'S", "'s")
        chinese = any(w in est["BusinessName"].lower() for w in ("dragon", "peking", "wok", "wall", "jade", "panda", "szechuan", "canton"))
        primary = "chinese_restaurant" if chinese else "restaurant"
        rows.append((f"ov-{release}-{i}", name, primary, ["food_and_drink", "restaurant", primary],
                     0.9, "open", f"{est['AddressLine1']}", est["PostCode"], "GB", lat, lon))
    rows.append(("ov-pub", "The Red Lion", "pub", ["food_and_drink", "bar", "pub"], 0.9, "open",
                 "1 Pub Lane", "PR1 1XX", "GB", 53.76, -2.70))
    rows.append(("ov-shop", "Hardware Shop", "hardware_store", ["shopping", "hardware_store"],
                 0.9, "open", "2 Shop Lane", "PR1 1YY", "GB", 53.76, -2.70))
    con.execute("""CREATE TABLE p (id VARCHAR, name VARCHAR, cat_primary VARCHAR, hier VARCHAR[],
        confidence DOUBLE, operating_status VARCHAR, freeform VARCHAR, postcode VARCHAR,
        country VARCHAR, lat DOUBLE, lon DOUBLE)""")
    con.executemany("INSERT INTO p VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    out = folder / "part-0.parquet"
    con.execute(f"""COPY (SELECT id,
        {{'primary': name}} AS names,
        {{'primary': cat_primary, 'hierarchy': hier, 'alternates': NULL::VARCHAR[]}} AS taxonomy,
        cat_primary AS basic_category, confidence, operating_status,
        [{{'freeform': freeform, 'postcode': postcode, 'country': country}}] AS addresses,
        {{'xmin': lon, 'xmax': lon, 'ymin': lat, 'ymax': lat}} AS bbox
        FROM p) TO '{out}' (FORMAT PARQUET)""")
