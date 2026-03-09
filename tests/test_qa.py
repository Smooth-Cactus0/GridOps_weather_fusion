from __future__ import annotations

import pandas as pd

from gridops_weather_fusion.config import load_config
from gridops_weather_fusion.qa.validators import run_all_validations


def test_qa_detects_duplicate_keys_and_range_violations():
    config = load_config()

    fused = pd.DataFrame(
        {
            "timestamp_utc": pd.to_datetime(["2024-01-01T00:00:00Z", "2024-01-01T00:00:00Z"], utc=True),
            "balancing_authority": ["CISO", "CISO"],
            "demand_mw": [100.0, 100.0],
            "demand_forecast_mw": [95.0, 95.0],
            "net_generation_mw": [80.0, 80.0],
            "interchange_mw": [10.0, 10.0],
            "temperature_2m_c": [20.0, 21.0],
            "relative_humidity_pct": [55.0, 125.0],
            "wind_speed_10m_ms": [4.0, 5.0],
            "surface_solar_irradiance_wm2": [10.0, 20.0],
            "precipitation_mm": [0.0, 0.0],
            "is_missing_source_value": [False, False],
            "is_outlier_robust": [False, False],
            "is_imputed": [False, False],
        }
    )

    weather = fused[
        [
            "timestamp_utc",
            "balancing_authority",
            "temperature_2m_c",
            "relative_humidity_pct",
            "wind_speed_10m_ms",
            "surface_solar_irradiance_wm2",
            "precipitation_mm",
        ]
    ].copy()

    ba_dim = pd.DataFrame(
        {
            "balancing_authority": ["CISO"],
            "balancing_authority_name": ["CAISO"],
            "latitude": [38.5],
            "longitude": [-121.5],
        }
    )

    report = run_all_validations(fused, weather, config, ba_dim)
    checks = {result["name"]: result for result in report["results"]}

    assert checks["key_uniqueness"]["passed"] is False
    assert checks["value_ranges"]["passed"] is False
