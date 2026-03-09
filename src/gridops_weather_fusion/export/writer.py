from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from ..config import DatasetConfig


def ensure_directories(config: DatasetConfig) -> None:
    config.pipeline.output_dir.mkdir(parents=True, exist_ok=True)
    config.pipeline.raw_dir.mkdir(parents=True, exist_ok=True)
    config.pipeline.report_dir.mkdir(parents=True, exist_ok=True)


def write_parquet(df: pd.DataFrame, path: Path, compression: str = "zstd") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False, compression=compression)


def write_json(data: dict[str, object], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def write_markdown(content: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def artifact_path(config: DatasetConfig, artifact_name: str) -> Path:
    filename = getattr(config.artifacts, artifact_name)
    return config.pipeline.output_dir / filename


def write_all_artifacts(
    config: DatasetConfig,
    ba_dim: pd.DataFrame,
    gridops: pd.DataFrame,
    weather: pd.DataFrame,
    splits: pd.DataFrame,
    qa_report: dict[str, object],
    provenance_manifest: dict[str, object],
) -> dict[str, Path]:
    ensure_directories(config)

    paths = {
        "balancing_authority_dim": artifact_path(config, "balancing_authority_dim"),
        "gridops_hourly": artifact_path(config, "gridops_hourly"),
        "weather_hourly": artifact_path(config, "weather_hourly"),
        "splits": artifact_path(config, "splits"),
        "qa_report": config.pipeline.report_dir / config.artifacts.qa_report,
        "provenance_manifest": config.pipeline.report_dir / "provenance_manifest.json",
    }

    write_parquet(ba_dim, paths["balancing_authority_dim"])
    write_parquet(gridops, paths["gridops_hourly"])
    write_parquet(weather, paths["weather_hourly"])
    write_parquet(splits, paths["splits"])
    write_json(qa_report, paths["qa_report"])
    write_json(provenance_manifest, paths["provenance_manifest"])

    return paths
