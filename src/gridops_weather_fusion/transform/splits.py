from __future__ import annotations

import pandas as pd

from ..config import DatasetConfig


def build_time_splits(config: DatasetConfig, backbone: pd.DataFrame) -> pd.DataFrame:
    splits = backbone[["timestamp_utc", "balancing_authority"]].copy()

    train_end = pd.Timestamp(config.splits.train_end, tz="UTC") + pd.Timedelta(hours=23)
    val_end = pd.Timestamp(config.splits.validation_end, tz="UTC") + pd.Timedelta(hours=23)
    test_end = pd.Timestamp(config.splits.test_end, tz="UTC") + pd.Timedelta(hours=23)

    splits["split"] = "unassigned"
    splits.loc[splits["timestamp_utc"] <= train_end, "split"] = "train"
    splits.loc[
        (splits["timestamp_utc"] > train_end) & (splits["timestamp_utc"] <= val_end),
        "split",
    ] = "validation"
    splits.loc[
        (splits["timestamp_utc"] > val_end) & (splits["timestamp_utc"] <= test_end),
        "split",
    ] = "test"

    return splits
