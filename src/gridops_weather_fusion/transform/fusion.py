from __future__ import annotations

import numpy as np
import pandas as pd


def align_to_backbone(backbone: pd.DataFrame, data: pd.DataFrame) -> pd.DataFrame:
    if data.empty:
        return backbone.copy()

    aligned = backbone.merge(data, on=["timestamp_utc", "balancing_authority"], how="left")
    return aligned


def _numeric_columns(df: pd.DataFrame) -> list[str]:
    skip = {
        "timestamp_utc",
        "balancing_authority",
        "grid_source_endpoint",
        "grid_extracted_at_utc",
        "weather_source_endpoint",
        "weather_extracted_at_utc",
        "is_missing_source_value",
        "is_outlier_robust",
        "is_imputed",
    }
    return [c for c in df.columns if c not in skip and pd.api.types.is_numeric_dtype(df[c])]


def _detect_outliers_by_ba(df: pd.DataFrame, numeric_columns: list[str], threshold: float = 6.0) -> pd.Series:
    if not numeric_columns:
        return pd.Series(False, index=df.index)

    flags = pd.Series(False, index=df.index)
    for column in numeric_columns:
        grouped = df.groupby("balancing_authority", observed=True)[column]

        med = grouped.transform("median")
        mad = grouped.transform(lambda s: np.median(np.abs(s.dropna() - np.median(s.dropna()))) if s.dropna().size else np.nan)

        with np.errstate(divide="ignore", invalid="ignore"):
            score = (df[column] - med).abs() / mad.replace(0, np.nan)

        flags = flags | (score > threshold).fillna(False)

    return flags


def apply_flag_first_imputation(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        out = df.copy()
        out["is_missing_source_value"] = False
        out["is_outlier_robust"] = False
        out["is_imputed"] = False
        return out

    out = df.copy()
    numeric_cols = _numeric_columns(out)

    out["is_missing_source_value"] = out[numeric_cols].isna().any(axis=1) if numeric_cols else False
    out["is_outlier_robust"] = _detect_outliers_by_ba(out, numeric_cols)

    if numeric_cols:
        out = out.sort_values(["balancing_authority", "timestamp_utc"]).reset_index(drop=True)
        original_missing = out[numeric_cols].isna()
        for column in numeric_cols:
            out[column] = (
                out.groupby("balancing_authority", observed=True)[column]
                .transform(lambda s: s.interpolate(method="linear", limit=6, limit_direction="both"))
            )
    else:
        original_missing = pd.DataFrame(index=out.index)

    if numeric_cols:
        post_filled = out[numeric_cols].notna() & original_missing
        out["is_imputed"] = post_filled.any(axis=1)
    else:
        out["is_imputed"] = False

    return out


def build_fused_dataset(backbone: pd.DataFrame, grid: pd.DataFrame, weather: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    aligned_grid = align_to_backbone(backbone, grid)
    aligned_weather = align_to_backbone(backbone, weather)

    weather_columns = [
        c
        for c in aligned_weather.columns
        if c not in {"timestamp_utc", "balancing_authority"}
    ]

    fused = aligned_grid.merge(
        aligned_weather[["timestamp_utc", "balancing_authority", *weather_columns]],
        on=["timestamp_utc", "balancing_authority"],
        how="left",
        suffixes=("", "_weather"),
    )

    fused = apply_flag_first_imputation(fused)
    return fused, aligned_weather
