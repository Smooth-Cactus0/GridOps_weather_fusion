from __future__ import annotations

import pandas as pd

from gridops_weather_fusion.config import load_config
from gridops_weather_fusion.transform.splits import build_time_splits


def test_split_boundaries_are_leakage_safe():
    config = load_config()
    backbone = pd.DataFrame(
        {
            "timestamp_utc": pd.to_datetime(
                [
                    "2023-12-31T23:00:00Z",
                    "2024-01-01T00:00:00Z",
                    "2024-12-31T23:00:00Z",
                    "2025-01-01T00:00:00Z",
                    "2025-12-31T23:00:00Z",
                ],
                utc=True,
            ),
            "balancing_authority": ["CISO"] * 5,
        }
    )

    splits = build_time_splits(config, backbone)
    assert splits.loc[0, "split"] == "train"
    assert splits.loc[1, "split"] == "validation"
    assert splits.loc[2, "split"] == "validation"
    assert splits.loc[3, "split"] == "test"
    assert splits.loc[4, "split"] == "test"
