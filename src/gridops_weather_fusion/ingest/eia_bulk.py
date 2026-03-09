from __future__ import annotations

import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

from ..config import DatasetConfig

EIA_BULK_URL = "https://api.eia.gov/bulk/EBA.zip"

FUEL_TO_COLUMN = {
    "COL": "gen_coal_mw",
    "NG": "gen_gas_mw",
    "WAT": "gen_hydro_mw",
    "NUC": "gen_nuclear_mw",
    "OIL": "gen_oil_mw",
    "OTH": "gen_other_mw",
    "SUN": "gen_solar_mw",
    "WND": "gen_wind_mw",
}


def ensure_bulk_zip(raw_dir: Path) -> Path:
    raw_dir.mkdir(parents=True, exist_ok=True)
    destination = raw_dir / "EBA.zip"
    if destination.exists() and destination.stat().st_size > 0:
        return destination

    with requests.get(EIA_BULK_URL, stream=True, timeout=300) as response:
        response.raise_for_status()
        with destination.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)

    return destination


def _parse_series_id(series_id: str) -> tuple[str, str, list[str], str] | None:
    parts = series_id.split(".")
    if len(parts) < 4 or parts[0] != "EBA":
        return None

    region = parts[1]
    indicator = parts[2]
    freq = parts[-1]
    detail = parts[3:-1]
    return region, indicator, detail, freq


def _to_timestamp(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, format="%Y%m%dT%H", errors="coerce", utc=True).dt.floor("h")


def _series_frame(data: list[list[str]], ba_code: str, metric_column: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    if not data:
        return pd.DataFrame(columns=["timestamp_utc", "balancing_authority", metric_column])

    frame = pd.DataFrame(data, columns=["timestamp_raw", "value"])
    frame["timestamp_utc"] = _to_timestamp(frame["timestamp_raw"])
    frame = frame[(frame["timestamp_utc"] >= start) & (frame["timestamp_utc"] <= end)]
    frame[metric_column] = pd.to_numeric(frame["value"], errors="coerce")
    frame["balancing_authority"] = ba_code

    return frame[["timestamp_utc", "balancing_authority", metric_column]]


def fetch_gridops_from_bulk(config: DatasetConfig) -> pd.DataFrame:
    bulk_zip = ensure_bulk_zip(config.pipeline.raw_dir)
    start = pd.Timestamp(config.pipeline.start_date, tz="UTC")
    end = pd.Timestamp(config.pipeline.end_date, tz="UTC") + pd.Timedelta(hours=23)
    extracted_at = datetime.now(UTC).isoformat()

    metric_to_frames: dict[str, list[pd.DataFrame]] = {
        "demand_mw": [],
        "demand_forecast_mw": [],
        "net_generation_mw": [],
        "interchange_mw": [],
    }
    for metric in FUEL_TO_COLUMN.values():
        metric_to_frames[metric] = []

    with zipfile.ZipFile(bulk_zip) as archive:
        text_name = archive.namelist()[0]
        with archive.open(text_name) as handle:
            for raw_line in handle:
                record = json.loads(raw_line)
                series_id = str(record.get("series_id", ""))
                parsed = _parse_series_id(series_id)
                if parsed is None:
                    continue

                region, indicator, detail, freq = parsed
                if freq != "H" or not region.endswith("-ALL"):
                    continue

                ba_code = region.split("-")[0]
                metric_name: str | None = None

                if indicator == "D" and not detail:
                    metric_name = "demand_mw"
                elif indicator == "DF" and not detail:
                    metric_name = "demand_forecast_mw"
                elif indicator == "NG":
                    if not detail:
                        metric_name = "net_generation_mw"
                    elif len(detail) == 1 and detail[0] in FUEL_TO_COLUMN:
                        metric_name = FUEL_TO_COLUMN[detail[0]]
                elif indicator == "TI" and not detail:
                    metric_name = "interchange_mw"

                if not metric_name:
                    continue

                data = record.get("data", [])
                metric_frame = _series_frame(data, ba_code, metric_name, start, end)
                if metric_frame.empty:
                    continue

                metric_to_frames[metric_name].append(metric_frame)

    merged: pd.DataFrame | None = None
    for metric_name, frames in metric_to_frames.items():
        if not frames:
            continue
        metric_df = pd.concat(frames, ignore_index=True)
        metric_df = metric_df.drop_duplicates(subset=["timestamp_utc", "balancing_authority"], keep="first")

        if merged is None:
            merged = metric_df
        else:
            merged = merged.merge(metric_df, on=["timestamp_utc", "balancing_authority"], how="outer")

    if merged is None:
        columns = [
            "timestamp_utc",
            "balancing_authority",
            "demand_mw",
            "demand_forecast_mw",
            "net_generation_mw",
            "interchange_mw",
            *FUEL_TO_COLUMN.values(),
            "grid_source_endpoint",
            "grid_extracted_at_utc",
        ]
        return pd.DataFrame(columns=columns)

    merged["grid_source_endpoint"] = EIA_BULK_URL
    merged["grid_extracted_at_utc"] = extracted_at

    return merged.sort_values(["balancing_authority", "timestamp_utc"]).reset_index(drop=True)
