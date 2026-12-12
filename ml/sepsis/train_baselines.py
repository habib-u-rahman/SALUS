"""Trains the gradient boosting baseline the LSTM is compared against, on
the same patients and the same windows. Its inputs are the latest hour's
features plus their change over the 6-hour window - exactly what the
backend's predict_gradient_boosting() builds. qSOFA needs no training
(see evaluate.py).

    python ml/sepsis/train_baselines.py --data /kaggle/input/physionet-2019 --out backend/models_store

Run train_lstm.py first so both models use the same split.json.

Belongs to: Module 2 Sepsis Prediction (training side; mirrors
backend/app/modules/m02_sepsis_prediction/ml/baselines.py).
"""

import argparse
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

from data import build, load_split, load_stays, save_split, split_ids


def tabular(x: np.ndarray) -> np.ndarray:
    """[n, hours, features] -> [n, 2*features]: last hour + change over the window."""
    return np.concatenate([x[:, -1, :], x[:, -1, :] - x[:, 0, :]], axis=1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", default="backend/models_store")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    stays = load_stays(args.data, args.limit)
    split_path = out / "split.json"
    split = load_split(split_path) if split_path.exists() else split_ids(list(stays))
    save_split(split, split_path)
    x_tr, y_tr, _ = build(stays, [s for s in split["train"] if s in stays])
    x_va, y_va, _ = build(stays, [s for s in split["val"] if s in stays])

    model = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, class_weight="balanced",
                                           random_state=7)
    model.fit(tabular(x_tr), y_tr)
    if 0 < y_va.sum() < len(y_va):
        print(f"Validation AUROC {roc_auc_score(y_va, model.predict_proba(tabular(x_va))[:, 1]):.4f}")
    joblib.dump(model, out / "sepsis_gb.joblib")
    print(f"Saved {out / 'sepsis_gb.joblib'}")


if __name__ == "__main__":
    main()
