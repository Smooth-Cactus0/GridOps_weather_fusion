# Kaggle Notebook Blurbs (Short Versions)

Use these short descriptions directly in Kaggle notebook summaries.

## 01_eda.ipynb
A practical trust-building walkthrough of the fused BA-hour dataset: schema checks, key integrity, split coverage, QA flags, missingness, and core distribution/time-series diagnostics.

## 02_baseline_forecasting.ipynb
Next-hour load forecasting baseline (CISO by default), comparing naive persistence against a feature-based Ridge model. Includes saved metrics, prediction diagnostics, and feature influence plots.

## 03_net_load_risk_forecasting.ipynb
Dual-task operational baseline: next-hour net-load regression + next-hour risk-event classification. Includes leakage-safe thresholding, calibration diagnostics, and test-time risk interpretation.

## 04_anomaly_detection.ipynb
Ensemble anomaly detection on telemetry using Isolation Forest + forecast residual scoring. Produces ranked anomaly candidates, thresholded alerts, and diagnostic visuals for triage workflows.
