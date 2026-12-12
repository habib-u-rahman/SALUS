"""Evaluates the LSTM against the gradient boosting and qSOFA baselines on
the held-out test patients:

- AUROC, sensitivity, specificity and precision per hour, at the chosen
  alert threshold;
- hours of early warning: for every septic patient, how many hours before
  qSOFA first turned positive did each model first cross the threshold.
  This is the measure that matters clinically.

PhysioNet 2019 has no consciousness score, so qSOFA here uses breathing
rate >= 22 and systolic BP <= 100 (both needed for a score of 2). That
makes qSOFA slightly later than at the bedside; it is stated in the
results rather than hidden.

    python ml/sepsis/evaluate.py --data /kaggle/input/physionet-2019 --models backend/models_store

Belongs to: Module 2 Sepsis Prediction (training side).
"""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import torch
from sklearn.metrics import roc_auc_score

from data import FEATURE_COLUMNS, build, load_split, load_stays
from train_baselines import tabular
from train_lstm import SepsisLSTM, predict

RESP = FEATURE_COLUMNS.index("Resp")
SBP = FEATURE_COLUMNS.index("SBP")


def evaluate_model(scores: np.ndarray, labels: np.ndarray, threshold: float) -> dict:
    flagged = scores >= threshold
    tp = int((flagged & (labels == 1)).sum())
    fp = int((flagged & (labels == 0)).sum())
    fn = int((~flagged & (labels == 1)).sum())
    tn = int((~flagged & (labels == 0)).sum())
    has_both = 0 < labels.sum() < len(labels)
    return {
        "auroc": float(roc_auc_score(labels, scores)) if has_both else None,
        "sensitivity": tp / (tp + fn) if tp + fn else None,
        "specificity": tn / (tn + fp) if tn + fp else None,
        "precision": tp / (tp + fp) if tp + fp else None,
        "alerts_per_100_patient_hours": 100 * (tp + fp) / len(labels),
    }


def hours_of_early_warning(scores, qsofa_positive, labels, owners, threshold) -> dict:
    """Median and mean lead (hours) of the model over qSOFA, across septic
    patients where both fired; plus how often each fired at all."""
    leads, model_caught, qsofa_caught, septic = [], 0, 0, 0
    for owner in np.unique(owners):
        rows = owners == owner
        if labels[rows].max() == 0:
            continue
        septic += 1
        m = np.flatnonzero(scores[rows] >= threshold)
        q = np.flatnonzero(qsofa_positive[rows])
        model_caught += bool(len(m))
        qsofa_caught += bool(len(q))
        if len(m) and len(q):
            leads.append(int(q[0]) - int(m[0]))  # rows are hours
    return {
        "septic_patients": septic,
        "caught_by_model": model_caught,
        "caught_by_qsofa": qsofa_caught,
        "median_lead_hours": float(np.median(leads)) if leads else None,
        "mean_lead_hours": float(np.mean(leads)) if leads else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--models", default="backend/models_store")
    parser.add_argument("--threshold", type=float, default=0.75)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    models = Path(args.models)

    stays = load_stays(args.data, args.limit)
    test_ids = [s for s in load_split(models / "split.json")["test"] if s in stays]
    x, y, owners = build(stays, test_ids)
    raw_last = x[:, -1, :]
    qsofa_positive = (raw_last[:, RESP] >= 22) & (raw_last[:, SBP] <= 100)

    results = {"test_patients": len(test_ids), "test_hours": int(len(y)), "threshold": args.threshold}

    ckpt = torch.load(models / "sepsis_lstm.pt", map_location="cpu", weights_only=False)
    cfg = ckpt["config"]
    lstm = SepsisLSTM(cfg["n_features"], cfg["hidden"], cfg["layers"], cfg["dropout"])
    lstm.load_state_dict(ckpt["state_dict"])
    mean, std = np.array(ckpt["mean"], dtype=np.float32), np.array(ckpt["std"], dtype=np.float32)
    lstm_scores = predict(lstm, (x - mean) / std, torch.device("cpu"))
    results["lstm"] = evaluate_model(lstm_scores, y, args.threshold)
    results["lstm"]["early_warning_vs_qsofa"] = hours_of_early_warning(lstm_scores, qsofa_positive, y, owners, args.threshold)

    gb_path = models / "sepsis_gb.joblib"
    if gb_path.exists():
        gb_scores = joblib.load(gb_path).predict_proba(tabular(x))[:, 1]
        results["gradient_boosting"] = evaluate_model(gb_scores, y, args.threshold)
        results["gradient_boosting"]["early_warning_vs_qsofa"] = hours_of_early_warning(
            gb_scores, qsofa_positive, y, owners, args.threshold)

    results["qsofa"] = evaluate_model(qsofa_positive.astype(float), y, 0.5)

    (models / "evaluation.json").write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
