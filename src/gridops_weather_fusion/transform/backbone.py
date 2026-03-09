from __future__ import annotations

import pandas as pd

from ..config import DatasetConfig


def create_ba_hour_backbone(config: DatasetConfig, balancing_authorities: pd.Series) -> pd.DataFrame:
    start = pd.Timestamp(config.pipeline.start_date, tz="UTC")
    end = pd.Timestamp(config.pipeline.end_date, tz="UTC") + pd.Timedelta(hours=23)
    timestamps = pd.date_range(start=start, end=end, freq="h", tz="UTC")

    bas = pd.Series(balancing_authorities).dropna().astype(str).sort_values().unique()
    if len(bas) == 0:
        return pd.DataFrame(columns=["timestamp_utc", "balancing_authority"])

    backbone = pd.MultiIndex.from_product(
        [timestamps, bas], names=["timestamp_utc", "balancing_authority"]
    ).to_frame(index=False)
    return backbone.sort_values(["balancing_authority", "timestamp_utc"]).reset_index(drop=True)
