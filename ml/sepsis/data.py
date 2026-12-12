"""Loads the PhysioNet 2019 Sepsis Challenge data (one .psv file per ICU
stay, one row per hour) and turns it into the exact inputs the backend
feeds the models at run time:

- the same 11 features, in the same order (backend
  app/modules/m02_sepsis_prediction/ml/features.py FEATURE_COLUMNS),
- forward-filled per patient, never-measured values set to the same
  population defaults,
- 6-hour sliding windows ending at every hour of the stay.

Patients are split into train / validation / test sets by patient, never
by row, and time order inside a stay is kept - shuffling hours would let
the model see the future and report falsely good results.

Dataset: https://physionet.org/content/challenge-2019/1.0.0/ (training
sets A and B). On Kaggle it is available as a public dataset; point
--data at the folder containing training_setA/ and training_setB/.

Belongs to: Module 2 Sepsis Prediction (training side).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

FEATURE_COLUMNS = ["HR", "O2Sat", "Temp", "SBP", "DBP", "Resp", "Lactate", "WBC", "Creatinine",
                   "Platelets", "Bilirubin_total"]
POPULATION_DEFAULTS = {"HR": 84.0, "O2Sat": 97.5, "Temp": 36.9, "SBP": 121.0, "DBP": 62.0, "Resp": 18.0,
                       "Lactate": 1.4, "WBC": 10.0, "Creatinine": 0.9, "Platelets": 200.0,
                       "Bilirubin_total": 0.8}
LABEL = "SepsisLabel"
WINDOW_HOURS = 6


def load_stays(data_dir: str | Path, limit: int | None = None) -> dict[str, pd.DataFrame]:
    """Read every .psv file under data_dir into {stay_id: DataFrame}."""
    files = sorted(Path(data_dir).rglob("*.psv"))
    if limit:
        files = files[:limit]
    if not files:
        raise SystemExit(f"No .psv files found under {data_dir}")
    stays = {}
    for f in files:
        df = pd.read_csv(f, sep="|")
        stays[f.stem] = df[FEATURE_COLUMNS + [LABEL]].copy()
    return stays


def prepare(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Forward-fill, then population defaults - identical to the backend's
    handle_missing_values(). Returns (features [hours, 11], labels [hours])."""
    x = df[FEATURE_COLUMNS].ffill()
    for col in FEATURE_COLUMNS:
        x[col] = x[col].fillna(POPULATION_DEFAULTS[col])
    return x.to_numpy(dtype=np.float32), df[LABEL].to_numpy(dtype=np.float32)


def windows(features: np.ndarray, hours: int = WINDOW_HOURS) -> np.ndarray:
    """One window per hour of the stay, each ending at that hour. The start
    of a stay is padded with its first row (the backend does the same by
    carrying the earliest reading back). Shape [n_hours, hours, n_features]."""
    padded = np.concatenate([np.repeat(features[:1], hours - 1, axis=0), features], axis=0)
    return np.stack([padded[i : i + hours] for i in range(len(features))])


def split_ids(ids: list[str], seed: int = 7) -> dict[str, list[str]]:
    """70 / 15 / 15 split by patient."""
    rng = np.random.default_rng(seed)
    ids = sorted(ids)
    rng.shuffle(ids)
    n = len(ids)
    a, b = int(n * 0.70), int(n * 0.85)
    return {"train": ids[:a], "val": ids[a:b], "test": ids[b:]}


def build(stays: dict[str, pd.DataFrame], ids: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Stack windows and labels for a set of stays; also return each row's stay index."""
    xs, ys, owners = [], [], []
    for n, sid in enumerate(ids):
        feats, labels = prepare(stays[sid])
        xs.append(windows(feats))
        ys.append(labels)
        owners.append(np.full(len(labels), n))
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(owners)


def save_split(split: dict, path: Path) -> None:
    path.write_text(json.dumps(split))


def load_split(path: Path) -> dict:
    return json.loads(path.read_text())
