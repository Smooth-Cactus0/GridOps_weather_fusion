from __future__ import annotations

from datetime import UTC, datetime

import pandas as pd

from ..config import DatasetConfig
from ..http import HttpClient

NASA_MISSING_VALUE = -999.0


def _format_nasa_date(value: pd.Timestamp) -> str:
    return value.strftime("%Y%m%d")


def _parse_nasa_hour_key(hour_key: str) -> pd.Timestamp:
    return pd.to_datetime(hour_key, format="%Y%m%d%H", utc=True)


def _coerce_numeric(value: object) -> float | None:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None

    if numeric == NASA_MISSING_VALUE:
        return None
    return numeric


def _fetch_single_ba_weather(
    config: DatasetConfig,
    client: HttpClient,
    balancing_authority: str,
    latitude: float,
    longitude: float,
) -> pd.DataFrame:
    start = pd.Timestamp(config.pipeline.start_date, tz="UTC")
    end = pd.Timestamp(config.pipeline.end_date, tz="UTC")

    source_endpoint = config.nasa.base_url
    extracted_at = datetime.now(UTC).isoformat()
    rows: dict[pd.Timestamp, dict[str, object]] = {}

    for year in range(start.year, end.year + 1):
        chunk_start = max(start, pd.Timestamp(f"{year}-01-01", tz="UTC"))
        chunk_end = min(end, pd.Timestamp(f"{year}-12-31", tz="UTC"))

        params = {
            "community": config.nasa.community,
            "format": config.nasa.response_format,
            "time-standard": config.nasa.time_standard,
            "latitude": latitude,
            "longitude": longitude,
            "start": _format_nasa_date(chunk_start),
            "end": _format_nasa_date(chunk_end),
            "parameters": ",".join(config.nasa.variable_map.keys()),
        }

        payload = client.get_json(config.nasa.base_url, params)
        parameter_block = payload.get("properties", {}).get("parameter", {})
        if not parameter_block:
            continue

        for source_name, canonical_name in config.nasa.variable_map.items():
            series = parameter_block.get(source_name, {})
            if not isinstance(series, dict):
                continue

            for hour_key, raw_value in series.items():
                timestamp = _parse_nasa_hour_key(hour_key)
                entry = rows.setdefault(timestamp, {})
                entry[canonical_name] = _coerce_numeric(raw_value)

    records = []
    for timestamp, values in rows.items():
        record = {
            "timestamp_utc": timestamp,
            "balancing_authority": balancing_authority,
            "weather_source_endpoint": source_endpoint,
            "weather_extracted_at_utc": extracted_at,
        }
        for canonical_name in config.nasa.variable_map.values():
            record[canonical_name] = values.get(canonical_name)
        records.append(record)

    return pd.DataFrame(records)


def fetch_weather_dataset(
    config: DatasetConfig,
    client: HttpClient,
    ba_dimension: pd.DataFrame,
) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for row in ba_dimension.itertuples(index=False):
        frame = _fetch_single_ba_weather(
            config=config,
            client=client,
            balancing_authority=str(row.balancing_authority),
            latitude=float(row.latitude),
            longitude=float(row.longitude),
        )
        if not frame.empty:
            frames.append(frame)

    if not frames:
        columns = [
            "timestamp_utc",
            "balancing_authority",
            *config.nasa.variable_map.values(),
            "weather_source_endpoint",
            "weather_extracted_at_utc",
        ]
        return pd.DataFrame(columns=columns)

    weather = pd.concat(frames, ignore_index=True)
    weather["timestamp_utc"] = pd.to_datetime(weather["timestamp_utc"], utc=True).dt.floor("h")

    deduped = weather.drop_duplicates(subset=["timestamp_utc", "balancing_authority"], keep="last")
    return deduped.sort_values(["balancing_authority", "timestamp_utc"]).reset_index(drop=True)
