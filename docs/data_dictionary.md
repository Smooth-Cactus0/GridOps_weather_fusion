# Data Dictionary (Template)

This file is a template. The pipeline writes a generated copy to `artifacts/data_dictionary.md` on each run.

## Core Keys

- `timestamp_utc`: UTC timestamp at hourly granularity.
- `balancing_authority`: EIA BA code.

## Grid Fields

- `demand_mw`
- `demand_forecast_mw`
- `net_generation_mw`
- `interchange_mw`
- `gen_coal_mw`, `gen_gas_mw`, `gen_hydro_mw`, `gen_nuclear_mw`, `gen_oil_mw`, `gen_other_mw`, `gen_solar_mw`, `gen_wind_mw`

## Weather Fields

- `temperature_2m_c`
- `relative_humidity_pct`
- `wind_speed_10m_ms`
- `surface_solar_irradiance_wm2`
- `precipitation_mm`

## QA Flags

- `is_missing_source_value`
- `is_outlier_robust`
- `is_imputed`
