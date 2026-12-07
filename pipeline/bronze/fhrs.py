"""dlt source for the Food Standards Agency Food Hygiene Rating Scheme (FHRS).

Bronze is append only. Every run adds a full snapshot of the configured business
types plus the lookup tables, each stamped with dlt's _dlt_load_id. Nothing is
updated or deleted, so every monthly run stays in bronze as a point in time.

Tables written (schema bronze):
  fhrs_establishment   one row per establishment per run
  fhrs_load_manifest   one row per business type per run: what the API said, what we loaded
  fhrs_authorities, fhrs_business_types, fhrs_ratings, fhrs_regions, fhrs_scheme_types
"""

from __future__ import annotations

from typing import Any, Iterator

import dlt
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from common import get_logger

log = get_logger("bronze.fhrs")


def _session(api_version: str) -> requests.Session:
    session = requests.Session()
    session.headers.update({"x-api-version": api_version, "accept": "application/json"})
    retry = Retry(
        total=6,
        backoff_factor=2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def _get(session: requests.Session, base: str, path: str, **params: Any) -> Any:
    response = session.get(f"{base}/{path}", params=params, timeout=120)
    response.raise_for_status()
    return response.json()


def _stringify_geocode(record: dict[str, Any]) -> dict[str, Any]:
    """The API sometimes sends coordinates as numbers and sometimes as text.

    Pin them to text so the bronze column type never changes between runs.
    Silver casts them to DOUBLE.
    """
    geocode = record.get("geocode")
    if isinstance(geocode, dict):
        for key in ("latitude", "longitude"):
            value = geocode.get(key)
            geocode[key] = None if value in (None, "") else str(value)
    return record


@dlt.source(name="fhrs", max_table_nesting=0)
def fhrs_source(cfg: dict[str, Any]):
    fhrs = cfg["fhrs"]
    base = fhrs["api_base"]
    session = _session(fhrs["api_version"])

    def make_lookup(name: str, spec: dict[str, str]):
        @dlt.resource(name=f"fhrs_{name}", write_disposition="append")
        def lookup() -> Iterator[list[dict[str, Any]]]:
            payload = _get(session, base, spec["path"])
            rows = payload.get(spec["key"]) if isinstance(payload, dict) else payload
            if rows is None:
                raise RuntimeError(
                    f"{spec['path']}: expected a '{spec['key']}' list, got keys {list(payload)}"
                )
            log.info("lookup %s: %s rows", name, len(rows))
            yield rows

        return lookup

    @dlt.resource(name="fhrs_establishment", write_disposition="append")
    def establishments() -> Iterator[Any]:
        for business_type_id in fhrs["business_type_ids"]:
            page, total_pages, loaded, api_total = 1, 1, 0, 0
            while page <= total_pages:
                payload = _get(
                    session,
                    base,
                    "Establishments",
                    businessTypeId=business_type_id,
                    schemeTypeKey=fhrs["scheme_type_key"],
                    pageNumber=page,
                    pageSize=fhrs["page_size"],
                )
                total_pages = payload["meta"]["totalPages"]
                api_total = payload["meta"]["totalCount"]
                batch = [_stringify_geocode(r) for r in payload["establishments"]]
                loaded += len(batch)
                log.info(
                    "business type %s page %s/%s: %s rows",
                    business_type_id, page, total_pages, len(batch),
                )
                yield dlt.mark.with_table_name(batch, "fhrs_establishment")
                if fhrs.get("max_pages") and page >= fhrs["max_pages"]:
                    log.warning("max_pages=%s reached: this is a dry run", fhrs["max_pages"])
                    break
                page += 1

            dry_run = bool(fhrs.get("max_pages"))
            if not dry_run and loaded != api_total:
                raise RuntimeError(
                    f"business type {business_type_id}: loaded {loaded} rows "
                    f"but the API reports {api_total}"
                )
            manifest = {
                "business_type_id": business_type_id,
                "scheme_type_key": fhrs["scheme_type_key"],
                "api_total_count": api_total,
                "rows_loaded": loaded,
                "dry_run": dry_run,
            }
            yield dlt.mark.with_table_name([manifest], "fhrs_load_manifest")

    resources = [make_lookup(name, spec)() for name, spec in fhrs["lookups"].items()]
    return [*resources, establishments]


def build(cfg: dict[str, Any]):
    source = fhrs_source(cfg)
    # Keep every API string as text. Without this dlt turns date-like strings into
    # timestamps, which can change a column's type from one load to the next.
    for detection in ("iso_timestamp", "iso_date"):
        try:
            source.schema.remove_type_detection(detection)
        except Exception:  # pragma: no cover - detection already absent
            pass
    return source
