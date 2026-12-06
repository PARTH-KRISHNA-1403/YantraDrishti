# ML Evaluation Report (CWRU Prepared v2 Held-Out Test Set)

Generated: `2026-12-06T14:02:15.065354+00:00`

## Model A: Random Forest Failure Classifier
- Test rows: 1600 (positives: 54)
- Precision: **0.7027**
- Recall: **0.963**
- F1-score: **0.8125**
- PR-AUC: **0.806**
- ROC-AUC: **0.9938**
- Accuracy: 0.985
- Confusion Matrix: TN=1524, FP=22, FN=2, TP=52

## Model B: Isolation Forest Anomaly Detector
- Overall anomaly rate on test set: 4.0%
- Anomaly rate on non-failure rows (`Machine failure == 0`): 3.75%
- Anomaly rate on failure rows (`Machine failure == 1`): 11.11%
- Score quantiles (`decision_function`, < 0 is anomalous): min=-0.0879, p05=0.0048, median=0.0936, p95=0.1402, max=0.1588

## Simulated Scenario Smoke Checks
| Scenario | RF Class | RF Risk Score | Risk Band | Anomaly Flag | Anomaly Score |
| --- | ---: | ---: | --- | --- | ---: |
| Normal baseline | 0 | 0.0229 | low | False | 0.0968 |
| Gradual temperature increase | 0 | 0.0496 | low | True | -0.0541 |
| Abnormal torque / low RPM | 0 | 0.0 | low | False | 0.0723 |
| High tool wear | 0 | 0.4482 | medium | False | 0.0543 |
| Combined abnormal scenario | 1 | 0.8087 | high | True | -0.1065 |
