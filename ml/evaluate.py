"""Evaluate trained Random Forest and Isolation Forest models on the held-out test set."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from ml.preprocess import NUMERIC_FEATURES, load_and_split_data
from ml.train_anomaly_model import MODEL_PATH as ANOMALY_MODEL_PATH
from ml.train_anomaly_model import detect_anomaly
from ml.train_failure_model import MODEL_PATH as FAILURE_MODEL_PATH
from ml.train_failure_model import predict_failure_risk

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_ROOT / "reports"
EVAL_JSON_PATH = REPORTS_DIR / "ml_evaluation_report.json"
EVAL_MD_PATH = REPORTS_DIR / "ml_evaluation_report.md"


PERTURBED_SCENARIOS = [
    {
        "name": "Normal baseline",
        "readings": {
            "Type": "M",
            "Air temperature [K]": 299.5,
            "Process temperature [K]": 309.5,
            "Rotational speed [rpm]": 1520.0,
            "Torque [Nm]": 40.0,
            "Tool wear [min]": 60.0,
        },
    },
    {
        "name": "Gradual temperature increase",
        "readings": {
            "Type": "M",
            "Air temperature [K]": 304.2,
            "Process temperature [K]": 313.6,
            "Rotational speed [rpm]": 1480.0,
            "Torque [Nm]": 45.0,
            "Tool wear [min]": 110.0,
        },
    },
    {
        "name": "Abnormal torque / low RPM",
        "readings": {
            "Type": "L",
            "Air temperature [K]": 300.0,
            "Process temperature [K]": 310.0,
            "Rotational speed [rpm]": 1210.0,
            "Torque [Nm]": 72.0,
            "Tool wear [min]": 140.0,
        },
    },
    {
        "name": "High tool wear",
        "readings": {
            "Type": "L",
            "Air temperature [K]": 300.5,
            "Process temperature [K]": 310.2,
            "Rotational speed [rpm]": 1450.0,
            "Torque [Nm]": 48.0,
            "Tool wear [min]": 242.0,
        },
    },
    {
        "name": "Combined abnormal scenario",
        "readings": {
            "Type": "L",
            "Air temperature [K]": 304.4,
            "Process temperature [K]": 313.8,
            "Rotational speed [rpm]": 1200.0,
            "Torque [Nm]": 74.5,
            "Tool wear [min]": 245.0,
        },
    },
]


def evaluate_models() -> dict:
    """Run evaluation on the untouched held-out test split and perturbed scenarios."""
    if not FAILURE_MODEL_PATH.exists():
        raise FileNotFoundError("Failure model missing. Run python -m ml.train_failure_model first.")
    if not ANOMALY_MODEL_PATH.exists():
        raise FileNotFoundError("Anomaly model missing. Run python -m ml.train_anomaly_model first.")

    _, X_test, _, y_test = load_and_split_data(save_processed=False)

    clf_pipeline = joblib.load(FAILURE_MODEL_PATH)
    y_pred = clf_pipeline.predict(X_test)
    y_prob = clf_pipeline.predict_proba(X_test)[:, 1]
    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()

    classifier_metrics = {
        "test_rows": int(len(y_test)),
        "test_positive_count": int(y_test.sum()),
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "pr_auc": round(float(average_precision_score(y_test, y_prob)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }

    anom_pipeline = joblib.load(ANOMALY_MODEL_PATH)
    X_test_num = X_test[NUMERIC_FEATURES]
    anom_preds = anom_pipeline.predict(X_test_num)  # -1 = anomaly, 1 = normal
    anom_scores = anom_pipeline.decision_function(X_test_num)
    is_anom = anom_preds == -1

    normal_mask = y_test == 0
    failure_mask = y_test == 1

    anomaly_metrics = {
        "test_rows": int(len(X_test_num)),
        "overall_anomaly_rate_pct": round(float(np.mean(is_anom) * 100), 2),
        "anomaly_rate_on_non_failure_pct": round(float(np.mean(is_anom[normal_mask]) * 100), 2),
        "anomaly_rate_on_failure_pct": round(float(np.mean(is_anom[failure_mask]) * 100), 2),
        "score_quantiles": {
            "min": round(float(np.min(anom_scores)), 4),
            "p05": round(float(np.percentile(anom_scores, 5)), 4),
            "median": round(float(np.median(anom_scores)), 4),
            "p95": round(float(np.percentile(anom_scores, 95)), 4),
            "max": round(float(np.max(anom_scores)), 4),
        },
    }

    scenario_checks = []
    for scenario in PERTURBED_SCENARIOS:
        rf_out = predict_failure_risk(scenario["readings"])
        if_out = detect_anomaly(scenario["readings"])
        scenario_checks.append(
            {
                "scenario": scenario["name"],
                "readings": scenario["readings"],
                "failure_classifier": rf_out,
                "anomaly_detector": if_out,
            }
        )

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset": "CWRU Normal Baseline Prepared v2 (held-out 20% stratified test split)",
        "random_forest_classifier": classifier_metrics,
        "isolation_forest_anomaly_detector": anomaly_metrics,
        "scenario_smoke_checks": scenario_checks,
    }
    return report


def write_markdown_report(report: dict) -> str:
    rf = report["random_forest_classifier"]
    cm = rf["confusion_matrix"]
    anom = report["isolation_forest_anomaly_detector"]
    sq = anom["score_quantiles"]

    lines = [
        "# ML Evaluation Report (CWRU Prepared v2 Held-Out Test Set)",
        "",
        f"Generated: `{report['generated_at_utc']}`",
        "",
        "## Model A: Random Forest Failure Classifier",
        f"- Test rows: {rf['test_rows']} (positives: {rf['test_positive_count']})",
        f"- Precision: **{rf['precision']}**",
        f"- Recall: **{rf['recall']}**",
        f"- F1-score: **{rf['f1_score']}**",
        f"- PR-AUC: **{rf['pr_auc']}**",
        f"- ROC-AUC: **{rf['roc_auc']}**",
        f"- Accuracy: {rf['accuracy']}",
        f"- Confusion Matrix: TN={cm['tn']}, FP={cm['fp']}, FN={cm['fn']}, TP={cm['tp']}",
        "",
        "## Model B: Isolation Forest Anomaly Detector",
        f"- Overall anomaly rate on test set: {anom['overall_anomaly_rate_pct']}%",
        f"- Anomaly rate on non-failure rows (`Machine failure == 0`): {anom['anomaly_rate_on_non_failure_pct']}%",
        f"- Anomaly rate on failure rows (`Machine failure == 1`): {anom['anomaly_rate_on_failure_pct']}%",
        f"- Score quantiles (`decision_function`, < 0 is anomalous): min={sq['min']}, p05={sq['p05']}, median={sq['median']}, p95={sq['p95']}, max={sq['max']}",
        "",
        "## Simulated Scenario Smoke Checks",
        "| Scenario | RF Class | RF Risk Score | Risk Band | Anomaly Flag | Anomaly Score |",
        "| --- | ---: | ---: | --- | --- | ---: |",
    ]
    for sc in report["scenario_smoke_checks"]:
        fc = sc["failure_classifier"]
        ad = sc["anomaly_detector"]
        lines.append(
            f"| {sc['scenario']} | {fc['predicted_class']} | {fc['failure_risk_score']} | "
            f"{fc['risk_band']} | {ad['is_anomaly']} | {ad['anomaly_score']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    report = evaluate_models()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    EVAL_JSON_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    EVAL_MD_PATH.write_text(write_markdown_report(report), encoding="utf-8")

    rf = report["random_forest_classifier"]
    anom = report["isolation_forest_anomaly_detector"]
    print("=== Evaluation Complete (Held-Out Test Set) ===")
    print(
        f"Random Forest -> Precision: {rf['precision']}, Recall: {rf['recall']}, "
        f"F1: {rf['f1_score']}, PR-AUC: {rf['pr_auc']}, ROC-AUC: {rf['roc_auc']}"
    )
    print(f"Confusion Matrix: {rf['confusion_matrix']}")
    print(
        f"Isolation Forest -> Non-failure anomaly rate: {anom['anomaly_rate_on_non_failure_pct']}%, "
        f"Failure anomaly rate: {anom['anomaly_rate_on_failure_pct']}%"
    )
    print("\nScenario smoke checks:")
    for sc in report["scenario_smoke_checks"]:
        fc = sc["failure_classifier"]
        ad = sc["anomaly_detector"]
        print(
            f"  - {sc['scenario']}: RF={fc['failure_risk_score']} ({fc['risk_band']}), "
            f"Anomaly={ad['is_anomaly']} (score={ad['anomaly_score']})"
        )
    print(f"\nSaved reports to {EVAL_JSON_PATH} and {EVAL_MD_PATH}")


if __name__ == "__main__":
    main()
