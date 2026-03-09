# Additional ML/DL Project Ideas

If you want to go beyond the shipped notebooks, here are strong next projects you can run directly on this dataset.

## 1) Next-day peak load forecasting
- Target: daily maximum demand by BA
- Why useful: planning and reserve decisions
- Candidate models: LightGBM, CatBoost, TFT
- Suggested metrics: MAE on peak magnitude, peak-day hit rate

## 2) Probabilistic load forecasting
- Target: quantiles (P10/P50/P90) for next-hour load
- Why useful: uncertainty-aware operations
- Candidate models: quantile GBM, DeepAR, TFT quantile heads
- Suggested metrics: pinball loss, interval coverage

## 3) Ramp-event prediction
- Target: binary event for extreme next-hour load/net-load ramps
- Why useful: reliability and alerting
- Candidate models: XGBoost classifier, temporal CNN/LSTM
- Suggested metrics: PR-AUC, recall@fixed precision

## 4) Multi-BA spatio-temporal forecasting
- Target: joint prediction across multiple BAs
- Why useful: captures inter-BA dependency patterns
- Candidate models: temporal transformers, graph neural networks
- Suggested metrics: weighted MAE across BAs

## 5) Weather-stress sensitivity analysis
- Target: quantify impact of heat/cold/wind/irradiance extremes
- Why useful: resilience and scenario planning
- Candidate methods: partial dependence, SHAP, scenario sweeps

## 6) Regime detection + anomaly triage
- Target: operational regimes + high-risk anomaly buckets
- Why useful: human-in-the-loop monitoring workflows
- Candidate methods: clustering + anomaly score calibration

## 7) Transfer learning across BAs
- Target: forecast on low-data BAs using shared representations
- Why useful: practical when some BAs are sparse/noisy
- Candidate models: multi-task networks, fine-tuned global model

## 8) Event-driven explainability
- Target: interpretable root-cause signals for high-risk or anomalous hours
- Why useful: turns model outputs into decision support
- Candidate methods: SHAP, local counterfactual analysis

---

## Practical sequence to implement
1. Keep Project 1 baseline as reference.
2. Add probabilistic forecasting.
3. Expand to Project 4-style joint value+risk.
4. Add Project 6 anomaly triage layer.
5. Explore multi-BA deep models once baselines are stable.
