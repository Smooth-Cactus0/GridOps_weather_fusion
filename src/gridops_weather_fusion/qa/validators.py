from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from ..config import DatasetConfig


@dataclass(frozen=True)
class ValidationResult:
    name: str
    passed: bool
    details: str


def validate_uniqueness(df: pd.DataFrame) -> ValidationResult:
    duplicate_count = int(df.duplicated(subset=["timestamp_utc", "balancing_authority"]).sum())
    passed = duplicate_count == 0
    details = "No duplicate BA-hour keys" if passed else f"Found {duplicate_count} duplicate BA-hour keys"
    return ValidationResult(name="key_uniqueness", passed=passed, details=details)


def validate_continuity(df: pd.DataFrame, config: DatasetConfig, ba_dimension: pd.DataFrame) -> ValidationResult:
    expected_hours = int(
        ((pd.Timestamp(config.pipeline.end_date, tz="UTC") + pd.Timedelta(hours=23)) - pd.Timestamp(config.pipeline.start_date, tz="UTC"))
        / pd.Timedelta(hours=1)
    ) + 1

    expected_bas = sorted(ba_dimension["balancing_authority"].dropna().astype(str).unique())
    observed = (
        df.groupby("balancing_authority", observed=True)["timestamp_utc"]
        .nunique()
        .reindex(expected_bas, fill_value=0)
    )

    incomplete = observed[observed != expected_hours]
    passed = incomplete.empty
    if passed:
        details = f"All {len(expected_bas)} BAs contain {expected_hours} hourly rows"
    else:
        sample = ", ".join(f"{idx}:{val}" for idx, val in incomplete.head(5).items())
        details = f"{len(incomplete)} BAs missing expected hours; sample -> {sample}"

    return ValidationResult(name="temporal_continuity", passed=passed, details=details)


def validate_required_columns(df: pd.DataFrame, required_columns: list[str]) -> ValidationResult:
    missing = [col for col in required_columns if col not in df.columns]
    passed = len(missing) == 0
    details = "All required columns present" if passed else f"Missing required columns: {', '.join(missing)}"
    return ValidationResult(name="required_columns", passed=passed, details=details)


def validate_ranges(df: pd.DataFrame) -> ValidationResult:
    checks = []

    if "relative_humidity_pct" in df.columns:
        invalid = df["relative_humidity_pct"].dropna()
        checks.append(("relative_humidity_pct", int(((invalid < 0) | (invalid > 100)).sum())))

    if "wind_speed_10m_ms" in df.columns:
        invalid = df["wind_speed_10m_ms"].dropna()
        checks.append(("wind_speed_10m_ms", int((invalid < 0).sum())))

    if "surface_solar_irradiance_wm2" in df.columns:
        invalid = df["surface_solar_irradiance_wm2"].dropna()
        checks.append(("surface_solar_irradiance_wm2", int((invalid < 0).sum())))

    if "precipitation_mm" in df.columns:
        invalid = df["precipitation_mm"].dropna()
        checks.append(("precipitation_mm", int((invalid < 0).sum())))

    violations = [(column, count) for column, count in checks if count > 0]
    passed = len(violations) == 0
    details = "No weather range violations" if passed else f"Range violations: {violations}"
    return ValidationResult(name="value_ranges", passed=passed, details=details)


def run_all_validations(
    fused_df: pd.DataFrame,
    weather_df: pd.DataFrame,
    config: DatasetConfig,
    ba_dimension: pd.DataFrame,
) -> dict[str, object]:
    required_grid_columns = [
        "timestamp_utc",
        "balancing_authority",
        "demand_mw",
        "demand_forecast_mw",
        "net_generation_mw",
        "interchange_mw",
        "is_missing_source_value",
        "is_outlier_robust",
        "is_imputed",
    ]

    required_weather_columns = [
        "timestamp_utc",
        "balancing_authority",
        "temperature_2m_c",
        "relative_humidity_pct",
        "wind_speed_10m_ms",
        "surface_solar_irradiance_wm2",
        "precipitation_mm",
    ]

    results = [
        validate_uniqueness(fused_df),
        validate_continuity(fused_df, config, ba_dimension),
        validate_required_columns(fused_df, required_grid_columns),
        validate_required_columns(weather_df, required_weather_columns),
        validate_ranges(fused_df),
    ]

    return {
        "all_passed": all(result.passed for result in results),
        "results": [
            {
                "name": result.name,
                "passed": result.passed,
                "details": result.details,
            }
            for result in results
        ],
    }
