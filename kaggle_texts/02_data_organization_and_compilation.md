# How The Dataset Is Organized And Built

## Organization

The primary key across core tables is:
- `timestamp_utc`
- `balancing_authority`

That means every core modeling table can be joined safely on BA-hour keys.

### Core table structure

`gridops_hourly.parquet` contains:
- load and forecast (`demand_mw`, `demand_forecast_mw`)
- system-level context (`net_generation_mw`, `interchange_mw`)
- fuel-mix generation slices (`gen_wind_mw`, `gen_solar_mw`, `gen_gas_mw`, etc.)
- weather features (`temperature_2m_c`, `wind_speed_10m_ms`, etc.)
- QA flags (`is_missing_source_value`, `is_outlier_robust`, `is_imputed`)

`weather_hourly.parquet` contains weather values keyed by BA-hour before/after fusion.

`balancing_authority_dim.parquet` contains BA metadata and representative coordinates used for weather retrieval.

`splits.parquet` contains time-based split labels:
- train: 2018-01-01 through 2023-12-31
- validation: 2024-01-01 through 2024-12-31
- test: 2025-01-01 through 2025-12-31

## How it was compiled

1. **Grid operations ingestion (EIA-930 family)**
   - Pulled from official EIA sources (bulk/API-compatible pathways).
   - Canonicalized into shared field names.
   - Timestamps normalized to UTC hourly boundaries.

2. **Weather ingestion (NASA POWER)**
   - Hourly weather and irradiance pulled per BA representative coordinate.
   - Requests chunked by year to remain API-safe.
   - Variables mapped into stable canonical feature names.

3. **Backbone generation**
   - Built a complete BA × hourly UTC backbone over full time range.
   - Left-joined grid and weather onto that backbone to enforce continuity.

4. **QA and flag-first policy**
   - Suspicious values are kept and flagged (not dropped).
   - Added:
     - `is_missing_source_value`
     - `is_outlier_robust`
     - `is_imputed`
   - Conservative interpolation used where needed for usability.

5. **Validation and export**
   - Validated uniqueness of (`timestamp_utc`, `balancing_authority`).
   - Validated continuity and required schema.
   - Exported parquet artifacts + split table + provenance + QA report.

## QA status at build time

All pipeline checks passed in the latest build:
- key uniqueness: PASS
- temporal continuity: PASS
- required columns: PASS
- weather ranges: PASS
