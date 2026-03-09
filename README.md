# GridOps Weather Fusion - Project Initialization

## Project Objective
Build a Kaggle-ready, ML-ready dataset that fuses:
- US hourly grid operations data (EIA-930 family)
- Hourly weather and solar features (NASA POWER)

Primary modeling targets:
- Next-hour load forecasting
- Next-day peak load forecasting
- Net-load/ramp event prediction
- Anomaly detection on operational telemetry

## Scope (v1)
- Geography: US balancing authorities (BAs)
- Time window: 2018-01-01 to 2025-12-31 (hourly UTC)
- Split policy:
  - Train: 2018-01-01 through 2023-12-31
  - Validation: 2024-01-01 through 2024-12-31
  - Test: 2025-01-01 through 2025-12-31

## Repository Layout
- `config/default_config.toml`: dataset + API configuration
- `references/ba_coordinates.csv`: BA representative coordinates seed
- `src/gridops_weather_fusion/`: ingestion, transform, QA, export pipeline code
- `tests/`: schema/split/QA/fusion unit tests
- `docs/`: static docs templates
- `notebooks/`: baseline EDA and forecasting notebooks

## Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .[dev]
```

Optional EIA API key:
```powershell
$env:EIA_API_KEY = "your_api_key"
```

## Run Pipeline
```powershell
gridops-weather-fusion
```

Or with explicit config:
```powershell
gridops-weather-fusion --config config/default_config.toml
```

## Produced Artifacts
Written to `artifacts/`:
- `gridops_hourly.parquet`
- `weather_hourly.parquet`
- `balancing_authority_dim.parquet`
- `splits.parquet`
- `data_dictionary.md`
- `README_kaggle.md`

Written to `reports/`:
- `qa_report.json`
- `provenance_manifest.json`

## Data Quality Rules
- Normalize all times to UTC and enforce hourly continuity per BA
- Keep suspicious values; flag instead of dropping
- Validate uniqueness on (`timestamp_utc`, `balancing_authority`)
- Track provenance in manifest + extraction metadata columns

## Test Suite
```powershell
pytest
```

## Official Data Sources
- EIA Open Data API docs: https://www.eia.gov/opendata/documentation.php
- EIA Grid Monitor (EIA-930): https://www.eia.gov/electricity/gridmonitor/
- NASA POWER Hourly API: https://power.larc.nasa.gov/docs/services/api/temporal/hourly/

## Licensing and Compliance
- EIA data: public domain (acknowledgment requested)
- NASA POWER: open access under NASA data policy terms
- Kaggle dataset license target: CC BY by default (CC0 only after legal check)
