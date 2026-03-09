# GridOps Weather Fusion (v1)

## What this dataset is

This dataset is a fused, hourly view of U.S. balancing-authority operations and weather conditions, designed for practical ML/DL work.

In plain terms: each row represents one balancing authority at one UTC hour, with grid behavior (load, generation, interchange, fuel mix), weather context, and QA flags.

It was built to support tasks like:
- next-hour load forecasting
- day-ahead peak load forecasting
- net-load/ramp risk prediction
- anomaly detection on operational telemetry

## Coverage

- Geography: U.S. balancing authorities (83 BAs in this release)
- Time window: 2018-01-01 00:00 UTC to 2025-12-31 23:00 UTC
- Frequency: hourly, UTC-normalized
- Total rows: 5,820,624

## Main files

- `gridops_hourly.parquet`
  - Core fused table (grid + weather + QA)
- `weather_hourly.parquet`
  - Weather table aligned on BA-hour keys
- `balancing_authority_dim.parquet`
  - BA metadata and representative coordinates
- `splits.parquet`
  - Leakage-safe train/validation/test assignment per BA-hour key
- `data_dictionary.md`
  - Column definitions, units, and QA notes
- `README_kaggle.md`
  - Dataset card summary

## Why this is useful

Many public grid datasets are either hard to join, inconsistent in timestamps, or missing practical QA flags.

This release focuses on being:
- model-ready
- reproducible
- interpretable
- easy to use in Kaggle notebooks

You can jump straight into modeling without spending days on schema stitching and time alignment.
