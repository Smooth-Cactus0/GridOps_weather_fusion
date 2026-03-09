from __future__ import annotations

import pandas as pd

from gridops_weather_fusion.transform.fusion import apply_flag_first_imputation


def test_imputation_and_flags_work_for_missing_values():
    df = pd.DataFrame(
        {
            "timestamp_utc": pd.to_datetime(
                [
                    "2024-01-01T00:00:00Z",
                    "2024-01-01T01:00:00Z",
                    "2024-01-01T02:00:00Z",
                ],
                utc=True,
            ),
            "balancing_authority": ["CISO", "CISO", "CISO"],
            "demand_mw": [100.0, None, 104.0],
            "temperature_2m_c": [10.0, 11.0, 12.0],
        }
    )

    out = apply_flag_first_imputation(df)

    assert bool(out["is_missing_source_value"].iloc[1]) is True
    assert bool(out["is_imputed"].iloc[1]) is True
    assert out["demand_mw"].iloc[1] == 102.0
