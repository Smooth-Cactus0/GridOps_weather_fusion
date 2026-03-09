from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class PipelineConfig:
    start_date: date
    end_date: date
    timezone: str
    output_dir: Path
    raw_dir: Path
    report_dir: Path
    request_timeout_seconds: int
    max_retries: int
    backoff_seconds: float


@dataclass(frozen=True)
class EIAConfig:
    base_url: str
    api_key: str | None
    region_data_path: str
    fuel_type_data_path: str
    page_size: int
    region_metric_types: dict[str, str]
    fuel_metric_types: dict[str, str]


@dataclass(frozen=True)
class NASAConfig:
    base_url: str
    community: str
    response_format: str
    time_standard: str
    variable_map: dict[str, str]


@dataclass(frozen=True)
class ArtifactConfig:
    gridops_hourly: str
    weather_hourly: str
    balancing_authority_dim: str
    splits: str
    data_dictionary: str
    readme_kaggle: str
    qa_report: str


@dataclass(frozen=True)
class SplitConfig:
    train_end: date
    validation_end: date
    test_end: date


@dataclass(frozen=True)
class DatasetConfig:
    pipeline: PipelineConfig
    eia: EIAConfig
    nasa: NASAConfig
    artifacts: ArtifactConfig
    splits: SplitConfig


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def _resolve_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_config(path: str | Path | None = None) -> DatasetConfig:
    root = _resolve_root()
    config_path = Path(path) if path else root / "config" / "default_config.toml"

    with config_path.open("rb") as handle:
        raw = tomllib.load(handle)

    pipeline = raw["pipeline"]
    eia = raw["eia"]
    nasa = raw["nasa"]
    artifacts = raw["artifacts"]
    splits = raw["splits"]

    pipeline_cfg = PipelineConfig(
        start_date=_parse_date(pipeline["start_date"]),
        end_date=_parse_date(pipeline["end_date"]),
        timezone=pipeline["timezone"],
        output_dir=root / pipeline["output_dir"],
        raw_dir=root / pipeline["raw_dir"],
        report_dir=root / pipeline["report_dir"],
        request_timeout_seconds=int(pipeline["request_timeout_seconds"]),
        max_retries=int(pipeline["max_retries"]),
        backoff_seconds=float(pipeline["backoff_seconds"]),
    )

    eia_cfg = EIAConfig(
        base_url=eia["base_url"],
        api_key=os.getenv(eia["api_key_env"]),
        region_data_path=eia["region_data_path"],
        fuel_type_data_path=eia["fuel_type_data_path"],
        page_size=int(eia["page_size"]),
        region_metric_types={str(k): str(v) for k, v in raw["eia"]["region_metric_types"].items()},
        fuel_metric_types={str(k): str(v) for k, v in raw["eia"]["fuel_metric_types"].items()},
    )

    nasa_cfg = NASAConfig(
        base_url=nasa["base_url"],
        community=nasa["community"],
        response_format=nasa["format"],
        time_standard=nasa["time_standard"],
        variable_map={str(k): str(v) for k, v in raw["nasa"]["variable_map"].items()},
    )

    artifact_cfg = ArtifactConfig(
        gridops_hourly=artifacts["gridops_hourly"],
        weather_hourly=artifacts["weather_hourly"],
        balancing_authority_dim=artifacts["balancing_authority_dim"],
        splits=artifacts["splits"],
        data_dictionary=artifacts["data_dictionary"],
        readme_kaggle=artifacts["readme_kaggle"],
        qa_report=artifacts["qa_report"],
    )

    split_cfg = SplitConfig(
        train_end=_parse_date(splits["train_end"]),
        validation_end=_parse_date(splits["validation_end"]),
        test_end=_parse_date(splits["test_end"]),
    )

    return DatasetConfig(
        pipeline=pipeline_cfg,
        eia=eia_cfg,
        nasa=nasa_cfg,
        artifacts=artifact_cfg,
        splits=split_cfg,
    )
