from __future__ import annotations

import pandas as pd

from gridops_weather_fusion.config import load_config
from gridops_weather_fusion.transform.backbone import create_ba_hour_backbone


def test_backbone_expected_rows_for_two_bas():
    config = load_config()
    backbone = create_ba_hour_backbone(config, pd.Series(["CISO", "PJM"]))

    expected_hours = int(
        (
            (pd.Timestamp(config.pipeline.end_date, tz="UTC") + pd.Timedelta(hours=23))
            - pd.Timestamp(config.pipeline.start_date, tz="UTC")
        )
        / pd.Timedelta(hours=1)
    ) + 1

    assert len(backbone) == expected_hours * 2
    assert backbone["balancing_authority"].nunique() == 2
