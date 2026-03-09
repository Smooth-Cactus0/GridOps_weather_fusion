# Notebook Guide For Kaggle Viewers

This dataset ships with 4 notebooks. The idea is to go from trust-building (EDA) to practical, reproducible baseline projects.

## 1) `01_eda.ipynb`

### What it does
- Validates keys, schema, and temporal continuity.
- Checks split coverage and join consistency.
- Profiles missingness and QA flag rates.
- Visualizes distributions and BA-level time behavior.
- Ends with modeling-oriented takeaways.

### What to look at in outputs
- Coverage table (rows, BA count, date range)
- Split balance table
- QA rates (`is_missing_source_value`, `is_outlier_robust`, `is_imputed`)
- Distribution histograms and correlation heatmap

### Result commentary
This notebook should reassure users that the dataset is structurally sound and modeling-ready. It is mostly about confidence and context.

---

## 2) `02_baseline_forecasting.ipynb` (Project 1)

### What it does
- Builds a next-hour demand forecasting baseline on one BA (default CISO).
- Compares naive persistence vs feature-based Ridge model.
- Saves metrics, predictions, feature importance, and visuals.

### What to look at in outputs
- Test metrics comparison figure
- Time-series overlay (actual vs predicted)
- Residual distribution
- Actual-vs-predicted scatter
- Permutation-importance chart

### Result commentary (latest run)
- Naive (test): MAE 1602.079, RMSE 1990.445, sMAPE 6.245%
- Ridge (test): MAE 751.337, RMSE 1049.156, sMAPE 2.951%

Interpretation: even a simple linear model with lag/weather/calendar context dramatically beats persistence. This is a strong baseline to improve upon with sequence models.

---

## 3) `03_net_load_risk_forecasting.ipynb` (Project 4)

### What it does
- Predicts next-hour net load (regression).
- Predicts next-hour risk event probability (classification).
- Uses train-only quantiles for leakage-safe risk labeling.
- Saves outputs and operationally useful figures.

### What to look at in outputs
- Regression metric comparison figure
- Net-load time-series overlay
- Precision-recall curves
- Test confusion matrix
- Top coefficient profile

### Result commentary (latest run)
Regression:
- Naive (test) MAE 2989.888 vs Ridge 1214.994

Classification:
- Test PR-AUC 0.5963
- Test ROC-AUC 0.8662
- Test F1 0.5505

Interpretation: the pipeline gives a practical two-signal output: expected net-load trajectory + risk probability. Useful for screening high-stress intervals.

---

## 4) `04_anomaly_detection.ipynb` (Project 6)

### What it does
- Builds anomaly scores from:
  - Isolation Forest telemetry score
  - residual-based score from demand forecast errors
  - rank-averaged ensemble
- Selects alert threshold on validation.
- Evaluates on test with proxy anomaly labels.
- Exports top anomalies for investigation.

### What to look at in outputs
- Score distribution with threshold
- PR curves
- Test confusion matrix
- Demand timeline with top anomaly markers
- Feature profile: top 1% anomalies vs normal

### Result commentary (latest run)
- Test PR-AUC: 0.9498
- Test ROC-AUC: 0.8222
- Precision: 0.9985
- Recall: 0.1979
- F1: 0.3303
- Precision@k: 0.8697

Interpretation: the detector is very precise on highest-score alerts (good for triage), but recall is conservative. This is a common and often desirable first operating point in ops workflows.
