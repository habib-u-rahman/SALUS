"""Trains the LSTM sepsis risk model on the PhysioNet 2019 Sepsis Challenge
dataset and exports it in the format the backend loads
(backend/app/modules/m02_sepsis_prediction/ml/sepsis_model.py).

Run on Kaggle with a GPU (a CPU works, just slower):

    python ml/sepsis/train_lstm.py --data /kaggle/input/physionet-2019 --out backend/models_store

Writes:
    sepsis_lstm.pt     weights + feature normalisation + architecture config
    split.json         which patients are train / validation / test
    lstm_history.json  loss and validation AUROC per epoch

Copy sepsis_lstm.pt into backend/models_store/ (with PyTorch installed in
the backend) and the API switches from the early warning score to the
LSTM automatically - no code change.

Class imbalance: only about 2% of hours are labelled septic, so the loss
weights positive hours by (negatives / positives).

Belongs to: Module 2 Sepsis Prediction (training side).
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import roc_auc_score
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from data import FEATURE_COLUMNS, WINDOW_HOURS, build, load_stays, save_split, split_ids

VERSION = "1.0"


class SepsisLSTM(nn.Module):
    """Must match the class rebuilt in the backend's _load_lstm()."""

    def __init__(self, n_features: int, hidden: int, layers: int, dropout: float):
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, num_layers=layers, batch_first=True,
                            dropout=dropout if layers > 1 else 0.0)
        self.head = nn.Linear(hidden, 1)

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.head(out).squeeze(-1)  # a logit for every hour of the window


def predict(model, x: np.ndarray, device, batch: int = 4096) -> np.ndarray:
    model.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(x), batch):
            logits = model(torch.tensor(x[i : i + batch], device=device))[:, -1]
            out.append(torch.sigmoid(logits).cpu().numpy())
    return np.concatenate(out)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="folder with the PhysioNet .psv files")
    parser.add_argument("--out", default="backend/models_store")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--hidden", type=int, default=64)
    parser.add_argument("--layers", type=int, default=2)
    parser.add_argument("--dropout", type=float, default=0.2)
    parser.add_argument("--batch", type=int, default=512)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--limit", type=int, default=None, help="only read this many stays (quick test)")
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(7)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    stays = load_stays(args.data, args.limit)
    split = split_ids(list(stays))
    save_split(split, out / "split.json")
    x_tr, y_tr, _ = build(stays, split["train"])
    x_va, y_va, _ = build(stays, split["val"])
    print(f"{len(stays)} stays | train hours {len(y_tr):,} ({y_tr.mean():.2%} septic) | val hours {len(y_va):,}")

    # Normalise with training-set statistics only.
    flat = x_tr.reshape(-1, x_tr.shape[-1])
    mean, std = flat.mean(axis=0), flat.std(axis=0) + 1e-6
    x_tr = (x_tr - mean) / std
    x_va = (x_va - mean) / std

    model = SepsisLSTM(len(FEATURE_COLUMNS), args.hidden, args.layers, args.dropout).to(device)
    pos_weight = torch.tensor([(1 - y_tr.mean()) / max(y_tr.mean(), 1e-6)], device=device)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimiser = torch.optim.Adam(model.parameters(), lr=args.lr)
    loader = DataLoader(TensorDataset(torch.tensor(x_tr), torch.tensor(y_tr)), batch_size=args.batch, shuffle=True)

    history, best_auc, best_state = [], -1.0, None
    for epoch in range(1, args.epochs + 1):
        model.train()
        started, total = time.time(), 0.0
        for xb, yb in loader:
            xb, yb = xb.to(device), yb.to(device)
            optimiser.zero_grad()
            loss = loss_fn(model(xb)[:, -1], yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimiser.step()
            total += loss.item() * len(yb)
        val_auc = roc_auc_score(y_va, predict(model, x_va, device)) if 0 < y_va.sum() < len(y_va) else float("nan")
        history.append({"epoch": epoch, "loss": total / len(y_tr), "val_auroc": val_auc})
        print(f"epoch {epoch:2d} loss {total / len(y_tr):.4f} val AUROC {val_auc:.4f} ({time.time() - started:.0f}s)")
        if val_auc > best_auc:
            best_auc = val_auc
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    torch.save(
        {
            "state_dict": best_state,
            "config": {"n_features": len(FEATURE_COLUMNS), "hidden": args.hidden, "layers": args.layers,
                       "dropout": args.dropout, "window_hours": WINDOW_HOURS},
            "mean": mean.tolist(),
            "std": std.tolist(),
            "features": FEATURE_COLUMNS,
            "version": VERSION,
            "val_auroc": best_auc,
        },
        out / "sepsis_lstm.pt",
    )
    (out / "lstm_history.json").write_text(json.dumps(history, indent=2))
    print(f"Saved {out / 'sepsis_lstm.pt'} (best validation AUROC {best_auc:.4f})")


if __name__ == "__main__":
    main()
