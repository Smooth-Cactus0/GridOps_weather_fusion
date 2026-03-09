from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import DatasetConfig, load_config
from .documentation import render_data_dictionary, render_kaggle_readme
from .export.writer import write_all_artifacts, write_markdown
from .http import HttpClient, RetrySettings
from .ingest.eia import build_balancing_authority_dimension, fetch_gridops_dataset
from .ingest.nasa_power import fetch_weather_dataset
from .qa.validators import run_all_validations
from .transform.backbone import create_ba_hour_backbone
from .transform.fusion import build_fused_dataset
from .transform.splits import build_time_splits


def _expand_dimension_with_grid_bas(ba_dim: pd.DataFrame, grid_data: pd.DataFrame) -> pd.DataFrame:
    if grid_data.empty:
        return ba_dim

    existing = set(ba_dim["balancing_authority"].astype(str))
    observed = set(grid_data["balancing_authority"].dropna().astype(str))
    missing = sorted(observed - existing)
    if not missing:
        return ba_dim

    fallback_rows = pd.DataFrame(
        {
            "balancing_authority": missing,
            "balancing_authority_name": missing,
            "latitude": 39.8283,
            "longitude": -98.5795,
            "coordinate_source": "default_us_centroid",
            "source_endpoint": "bulk_eia_inferred",
            "extracted_at_utc": pd.Timestamp.utcnow().isoformat(),
        }
    )
    return pd.concat([ba_dim, fallback_rows], ignore_index=True).drop_duplicates(
        subset=["balancing_authority"], keep="first"
    )


def _build_http_client(config: DatasetConfig) -> HttpClient:
    retry = RetrySettings(
        max_retries=config.pipeline.max_retries,
        backoff_seconds=config.pipeline.backoff_seconds,
        timeout_seconds=config.pipeline.request_timeout_seconds,
    )
    return HttpClient(retry)


def _build_provenance_manifest(config: DatasetConfig) -> dict[str, object]:
    eia_region_endpoint = f"{config.eia.base_url}{config.eia.region_data_path}"
    eia_fuel_endpoint = f"{config.eia.base_url}{config.eia.fuel_type_data_path}"

    manifest: dict[str, object] = {
        "columns": {
            "timestamp_utc": {"origin": "derived", "transformation": "UTC hourly normalization"},
            "balancing_authority": {"origin": "EIA respondent code"},
            "is_missing_source_value": {"origin": "qa.transform"},
            "is_outlier_robust": {"origin": "qa.transform"},
            "is_imputed": {"origin": "qa.transform"},
        },
        "sources": {
            "eia_region": eia_region_endpoint,
            "eia_fuel": eia_fuel_endpoint,
            "nasa_power": config.nasa.base_url,
        },
    }

    for column in config.eia.region_metric_types.keys():
        manifest["columns"][column] = {"origin": eia_region_endpoint}

    for column in config.eia.fuel_metric_types.keys():
        manifest["columns"][column] = {"origin": eia_fuel_endpoint}

    for canonical in config.nasa.variable_map.values():
        manifest["columns"][canonical] = {"origin": config.nasa.base_url}

    return manifest


def run_pipeline(config_path: str | Path | None = None) -> dict[str, object]:
    config = load_config(config_path)
    client = _build_http_client(config)

    ba_dim = build_balancing_authority_dimension(
        config=config,
        client=client,
        reference_path=Path(__file__).resolve().parents[2] / "references" / "ba_coordinates.csv",
    )

    grid_data = fetch_gridops_dataset(config=config, client=client)
    if not grid_data.empty:
        grid_data["timestamp_utc"] = pd.to_datetime(grid_data["timestamp_utc"], utc=True).dt.floor("h")
        ba_dim = _expand_dimension_with_grid_bas(ba_dim, grid_data)

    weather_data = fetch_weather_dataset(config=config, client=client, ba_dimension=ba_dim)
    if not weather_data.empty:
        weather_data["timestamp_utc"] = pd.to_datetime(weather_data["timestamp_utc"], utc=True).dt.floor("h")

    backbone = create_ba_hour_backbone(config, ba_dim["balancing_authority"])
    fused_gridops, aligned_weather = build_fused_dataset(backbone, grid_data, weather_data)

    splits = build_time_splits(config, backbone)
    qa_report = run_all_validations(
        fused_df=fused_gridops,
        weather_df=aligned_weather,
        config=config,
        ba_dimension=ba_dim,
    )

    provenance_manifest = _build_provenance_manifest(config)
    paths = write_all_artifacts(
        config=config,
        ba_dim=ba_dim,
        gridops=fused_gridops,
        weather=aligned_weather,
        splits=splits,
        qa_report=qa_report,
        provenance_manifest=provenance_manifest,
    )

    data_dictionary = render_data_dictionary(fused_gridops)
    kaggle_readme = render_kaggle_readme(config)
    write_markdown(data_dictionary, config.pipeline.output_dir / config.artifacts.data_dictionary)
    write_markdown(kaggle_readme, config.pipeline.output_dir / config.artifacts.readme_kaggle)

    return {
        "qa_report": qa_report,
        "artifacts": {name: str(path) for name, path in paths.items()},
        "all_passed": qa_report.get("all_passed", False),
    }
