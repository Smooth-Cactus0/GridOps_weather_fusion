from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
import os

import pandas as pd

from ..config import DatasetConfig
from ..http import HttpClient
from .eia_bulk import fetch_gridops_from_bulk

US_CENTROID_LAT = 39.8283
US_CENTROID_LON = -98.5795


def _to_eia_hour(value: pd.Timestamp) -> str:
    return value.tz_convert("UTC").strftime("%Y-%m-%dT%H")


def _start_end_hours(config: DatasetConfig) -> tuple[pd.Timestamp, pd.Timestamp]:
    start = pd.Timestamp(config.pipeline.start_date, tz="UTC")
    end = pd.Timestamp(config.pipeline.end_date, tz="UTC") + pd.Timedelta(hours=23)
    return start, end


def _base_params(config: DatasetConfig) -> dict[str, object]:
    params: dict[str, object] = {
        "frequency": "hourly",
        "data[0]": "value",
        "sort[0][column]": "period",
        "sort[0][direction]": "asc",
        "offset": 0,
        "length": config.eia.page_size,
    }
    if config.eia.api_key:
        params["api_key"] = config.eia.api_key
    return params


def _extract_text(record: dict, *keys: str) -> str | None:
    for key in keys:
        value = record.get(key)
        if value is not None and str(value).strip() != "":
            return str(value)
    return None


def _fetch_paginated(
    client: HttpClient,
    url: str,
    params: dict[str, object],
    page_size: int,
) -> list[dict]:
    all_rows: list[dict] = []
    offset = 0

    while True:
        page_params = dict(params)
        page_params["offset"] = offset
        page_params["length"] = page_size
        payload = client.get_json(url, page_params)

        response = payload.get("response", {})
        rows = response.get("data", [])
        if not rows:
            break

        all_rows.extend(rows)
        if len(rows) < page_size:
            break

        offset += page_size

    return all_rows


def fetch_balancing_authorities(config: DatasetConfig, client: HttpClient) -> pd.DataFrame:
    start, end = _start_end_hours(config)
    url = f"{config.eia.base_url}{config.eia.region_data_path}"
    params = _base_params(config)
    params.update(
        {
            "start": _to_eia_hour(start),
            "end": _to_eia_hour(end),
            "facets[type][]": "D",
        }
    )

    records = _fetch_paginated(client, url, params, config.eia.page_size)
    rows = []
    for record in records:
        ba = _extract_text(record, "respondent", "respondent-code", "balancing_authority")
        if not ba:
            continue
        rows.append(
            {
                "balancing_authority": ba,
                "balancing_authority_name": _extract_text(
                    record,
                    "respondent-name",
                    "respondent_name",
                    "balancing_authority_name",
                ),
            }
        )

    if not rows:
        return pd.DataFrame(columns=["balancing_authority", "balancing_authority_name"])

    ba_df = pd.DataFrame(rows).drop_duplicates(subset=["balancing_authority"]).reset_index(drop=True)
    return ba_df


def build_balancing_authority_dimension(
    config: DatasetConfig,
    client: HttpClient,
    reference_path: str | Path,
) -> pd.DataFrame:
    api_bas = pd.DataFrame(columns=["balancing_authority", "balancing_authority_name"])
    if os.getenv("EIA_ENABLE_DIM_API", "0") == "1":
        try:
            api_bas = fetch_balancing_authorities(config, client)
        except Exception:  # noqa: BLE001
            api_bas = pd.DataFrame(columns=["balancing_authority", "balancing_authority_name"])
    reference_df = pd.read_csv(reference_path)

    merged = reference_df.merge(api_bas, on="balancing_authority", how="outer", suffixes=("_seed", "_api"))

    merged["balancing_authority_name"] = merged["balancing_authority_name_api"].combine_first(
        merged["balancing_authority_name_seed"]
    )
    merged["latitude"] = merged["latitude"].fillna(US_CENTROID_LAT)
    merged["longitude"] = merged["longitude"].fillna(US_CENTROID_LON)
    merged["coordinate_source"] = merged["coordinate_source"].fillna("default_us_centroid")
    merged["source_endpoint"] = f"{config.eia.base_url}{config.eia.region_data_path}"
    merged["extracted_at_utc"] = datetime.now(UTC).isoformat()

    out = merged[
        [
            "balancing_authority",
            "balancing_authority_name",
            "latitude",
            "longitude",
            "coordinate_source",
            "source_endpoint",
            "extracted_at_utc",
        ]
    ].sort_values("balancing_authority")

    return out.reset_index(drop=True)


def _normalize_period(raw_period: str) -> pd.Timestamp:
    text = str(raw_period).replace("Z", "")
    if "T" in text:
        timestamp = pd.to_datetime(text, utc=True, errors="coerce")
    else:
        timestamp = pd.to_datetime(text, utc=True, errors="coerce")

    if pd.isna(timestamp):
        raise ValueError(f"Unable to parse EIA period value: {raw_period}")

    return timestamp.floor("h")


def _extract_numeric(raw_value: object) -> float | None:
    if raw_value is None or raw_value == "":
        return None
    try:
        return float(raw_value)
    except (TypeError, ValueError):
        return None


def fetch_region_metrics(config: DatasetConfig, client: HttpClient) -> pd.DataFrame:
    start, end = _start_end_hours(config)
    endpoint = f"{config.eia.base_url}{config.eia.region_data_path}"
    extracted_at = datetime.now(UTC).isoformat()

    metric_frames: list[pd.DataFrame] = []
    for canonical_name, type_code in config.eia.region_metric_types.items():
        params = _base_params(config)
        params.update(
            {
                "start": _to_eia_hour(start),
                "end": _to_eia_hour(end),
                "facets[type][]": type_code,
            }
        )
        rows = _fetch_paginated(client, endpoint, params, config.eia.page_size)

        records = []
        for row in rows:
            ba = _extract_text(row, "respondent", "respondent-code", "balancing_authority")
            period = row.get("period")
            if not ba or period is None:
                continue
            records.append(
                {
                    "timestamp_utc": _normalize_period(str(period)),
                    "balancing_authority": ba,
                    canonical_name: _extract_numeric(row.get("value")),
                }
            )

        if records:
            metric_frames.append(pd.DataFrame(records))

    if not metric_frames:
        columns = ["timestamp_utc", "balancing_authority", *config.eia.region_metric_types.keys()]
        return pd.DataFrame(columns=columns)

    merged = metric_frames[0]
    for frame in metric_frames[1:]:
        merged = merged.merge(frame, on=["timestamp_utc", "balancing_authority"], how="outer")

    merged["grid_source_endpoint"] = endpoint
    merged["grid_extracted_at_utc"] = extracted_at
    return merged.sort_values(["balancing_authority", "timestamp_utc"]).reset_index(drop=True)


def fetch_fuel_metrics(config: DatasetConfig, client: HttpClient) -> pd.DataFrame:
    start, end = _start_end_hours(config)
    endpoint = f"{config.eia.base_url}{config.eia.fuel_type_data_path}"

    metric_frames: list[pd.DataFrame] = []
    for canonical_name, fuel_code in config.eia.fuel_metric_types.items():
        params = _base_params(config)
        params.update(
            {
                "start": _to_eia_hour(start),
                "end": _to_eia_hour(end),
                "facets[type][]": "NG",
                "facets[fueltype][]": fuel_code,
            }
        )
        rows = _fetch_paginated(client, endpoint, params, config.eia.page_size)

        records = []
        for row in rows:
            ba = _extract_text(row, "respondent", "respondent-code", "balancing_authority")
            period = row.get("period")
            if not ba or period is None:
                continue
            records.append(
                {
                    "timestamp_utc": _normalize_period(str(period)),
                    "balancing_authority": ba,
                    canonical_name: _extract_numeric(row.get("value")),
                }
            )

        if records:
            metric_frames.append(pd.DataFrame(records))

    if not metric_frames:
        columns = ["timestamp_utc", "balancing_authority", *config.eia.fuel_metric_types.keys()]
        return pd.DataFrame(columns=columns)

    merged = metric_frames[0]
    for frame in metric_frames[1:]:
        merged = merged.merge(frame, on=["timestamp_utc", "balancing_authority"], how="outer")

    return merged.sort_values(["balancing_authority", "timestamp_utc"]).reset_index(drop=True)


def fetch_gridops_dataset(config: DatasetConfig, client: HttpClient) -> pd.DataFrame:
    source_mode = os.getenv("EIA_SOURCE_MODE", "bulk").lower()
    bulk_zip = config.pipeline.raw_dir / "EBA.zip"
    if source_mode == "bulk" or bulk_zip.exists():
        return fetch_gridops_from_bulk(config)

    region = fetch_region_metrics(config, client)
    fuel = fetch_fuel_metrics(config, client)

    if region.empty and fuel.empty:
        columns = [
            "timestamp_utc",
            "balancing_authority",
            *config.eia.region_metric_types.keys(),
            *config.eia.fuel_metric_types.keys(),
            "grid_source_endpoint",
            "grid_extracted_at_utc",
        ]
        return pd.DataFrame(columns=columns)

    if fuel.empty:
        return region
    if region.empty:
        return fuel

    merged = region.merge(fuel, on=["timestamp_utc", "balancing_authority"], how="outer")
    return merged.sort_values(["balancing_authority", "timestamp_utc"]).reset_index(drop=True)
