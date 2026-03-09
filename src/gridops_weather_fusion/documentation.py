from __future__ import annotations

from datetime import UTC, datetime

import pandas as pd

from .config import DatasetConfig

COLUMN_DICTIONARY: dict[str, tuple[str, str]] = {
    "timestamp_utc": ("UTC timestamp at hourly granularity", "datetime64[ns, UTC]"),
    "balancing_authority": ("Balancing authority code", "string"),
    "demand_mw": ("Observed demand", "MW"),
    "demand_forecast_mw": ("Forecasted demand", "MW"),
    "net_generation_mw": ("Net generation", "MW"),
    "interchange_mw": ("Total interchange", "MW"),
    "gen_coal_mw": ("Coal generation", "MW"),
    "gen_gas_mw": ("Gas generation", "MW"),
    "gen_hydro_mw": ("Hydro generation", "MW"),
    "gen_nuclear_mw": ("Nuclear generation", "MW"),
    "gen_oil_mw": ("Oil generation", "MW"),
    "gen_other_mw": ("Other generation", "MW"),
    "gen_solar_mw": ("Solar generation", "MW"),
    "gen_wind_mw": ("Wind generation", "MW"),
    "temperature_2m_c": ("2m air temperature", "C"),
    "relative_humidity_pct": ("Relative humidity", "%"),
    "wind_speed_10m_ms": ("10m wind speed", "m/s"),
    "surface_solar_irradiance_wm2": ("All-sky surface shortwave irradiance", "W/m^2"),
    "precipitation_mm": ("Corrected total precipitation", "mm"),
    "is_missing_source_value": ("True when source had missing values in row", "bool"),
    "is_outlier_robust": ("True when robust MAD threshold exceeded", "bool"),
    "is_imputed": ("True when interpolation filled at least one value", "bool"),
}


def render_data_dictionary(gridops: pd.DataFrame) -> str:
    lines = [
        "# Data Dictionary",
        "",
        f"Generated at: {datetime.now(UTC).isoformat()}",
        "",
        "| Column | Description | Units / Type |",
        "|---|---|---|",
    ]

    for column in gridops.columns:
        description, units = COLUMN_DICTIONARY.get(column, ("No description yet", "unknown"))
        lines.append(f"| {column} | {description} | {units} |")

    lines.extend(
        [
            "",
            "## Missingness and QA",
            "",
            "- Missing source values are retained as nulls and flagged via `is_missing_source_value`.",
            "- Outliers are detected with a robust MAD-based rule and flagged via `is_outlier_robust`.",
            "- Interpolation-based fills are marked by `is_imputed`.",
        ]
    )

    return "\n".join(lines)


def render_kaggle_readme(config: DatasetConfig) -> str:
    return "\n".join(
        [
            "# GridOps Weather Fusion (v1)",
            "",
            "Fused hourly US balancing-authority grid operations and weather features for ML use cases.",
            "",
            "## Coverage",
            "",
            f"- Time window: {config.pipeline.start_date.isoformat()} to {config.pipeline.end_date.isoformat()} (UTC, hourly)",
            "- Geography: US balancing authorities (BA)",
            "",
            "## Files",
            "",
            f"- `{config.artifacts.gridops_hourly}`: Core fused BA-hour table",
            f"- `{config.artifacts.weather_hourly}`: Weather table aligned to BA-hour keys",
            f"- `{config.artifacts.balancing_authority_dim}`: BA metadata and representative coordinates",
            f"- `{config.artifacts.splits}`: Leakage-safe train/validation/test split assignment",
            f"- `{config.artifacts.data_dictionary}`: Full schema and units",
            "",
            "## Split Strategy",
            "",
            "- Train: 2018-01-01 through 2023-12-31",
            "- Validation: 2024-01-01 through 2024-12-31",
            "- Test: 2025-01-01 through 2025-12-31",
            "",
            "## Licensing and Compliance",
            "",
            "- EIA: public domain (acknowledgment requested)",
            "- NASA POWER: open access under NASA policy",
            "- Dataset release target: CC BY (or CC0 if legal review approves)",
            "",
            "## Suggested Tasks",
            "",
            "- Next-hour load forecasting",
            "- Next-day peak load forecasting",
            "- Net-load / ramp event prediction",
            "- Anomaly detection",
        ]
    )
