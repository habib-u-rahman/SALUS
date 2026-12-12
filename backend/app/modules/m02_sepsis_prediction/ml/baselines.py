"""Baseline risk estimators the main model is compared against:

- NEWS2 (Royal College of Physicians, 2017): the standard bedside early
  warning score. Module 1 computes the full NEWS2 when a nurse saves all
  seven parameters at once (m01_data_intake/services/news2.py); here each
  vital sign is scored from its latest value, so a partial or streamed
  panel still gets per-sign points for the reasoning trace.
- qSOFA: see qsofa.py.
- Gradient boosting: trained offline by ml/sepsis/train_baselines.py on
  PhysioNet 2019 and loaded from MODELS_DIR when present.

Belongs to: Module 2 Sepsis Prediction.
"""

import logging
from functools import lru_cache
from pathlib import Path

import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)


def _band(value: float, bands: list[tuple[float, float, int]]) -> int:
    for low, high, points in bands:
        if low <= value <= high:
            return points
    return 0


# (low, high, points) - inclusive bands from the NEWS2 chart.
NEWS2_BANDS: dict[str, list[tuple[float, float, int]]] = {
    "respiratory_rate": [(0, 8, 3), (9, 11, 1), (12, 20, 0), (21, 24, 2), (25, 999, 3)],
    "spo2": [(0, 91, 3), (92, 93, 2), (94, 95, 1), (96, 100, 0)],
    "systolic_bp": [(0, 90, 3), (91, 100, 2), (101, 110, 1), (111, 219, 0), (220, 999, 3)],
    "heart_rate": [(0, 40, 3), (41, 50, 1), (51, 90, 0), (91, 110, 1), (111, 130, 2), (131, 999, 3)],
    "temperature": [(0, 35.0, 3), (35.01, 36.0, 1), (36.01, 38.0, 0), (38.01, 39.0, 1), (39.01, 99, 2)],
}


def news2_points(kind: str, value: float) -> int:
    """NEWS2 points for one vital sign (consciousness handled separately)."""
    if kind == "consciousness":
        return 3 if value > 0 else 0  # any new confusion or worse (ACVPU)
    bands = NEWS2_BANDS.get(kind)
    if bands is None:
        return 0
    # Round to the precision the chart uses so 90.4 bpm counts as 90.
    rounded = round(value, 1) if kind == "temperature" else round(value)
    return _band(rounded, bands)


def compute_news2(latest: dict[str, float | None]) -> tuple[int, dict[str, int]]:
    """Total NEWS2 and per-sign points from the latest value of each sign."""
    per_sign: dict[str, int] = {}
    for kind in ("respiratory_rate", "spo2", "systolic_bp", "heart_rate", "temperature", "consciousness"):
        value = latest.get(kind)
        if value is not None:
            per_sign[kind] = news2_points(kind, value)
    return sum(per_sign.values()), per_sign


def compute_qsofa(latest: dict[str, float | None]) -> int:
    from app.modules.m02_sepsis_prediction.ml.qsofa import evaluate_qsofa

    return evaluate_qsofa(latest.get("respiratory_rate"), latest.get("systolic_bp"), latest.get("consciousness")).score


@lru_cache(maxsize=1)
def _load_gradient_boosting():
    path = Path(settings.MODELS_DIR) / "sepsis_gb.joblib"
    if not path.exists():
        return None
    try:
        import joblib

        return joblib.load(path)
    except Exception:  # pragma: no cover - depends on optional ML install
        logger.exception("Could not load gradient boosting baseline from %s", path)
        return None


def predict_gradient_boosting(feature_grid: np.ndarray) -> float | None:
    """Risk from the trained gradient boosting baseline (last-hour features
    plus 6 h deltas, exactly as in train_baselines.py), or None if the
    model has not been trained yet."""
    model = _load_gradient_boosting()
    if model is None:
        return None
    last = feature_grid[-1]
    delta = feature_grid[-1] - feature_grid[0]
    x = np.concatenate([last, delta]).reshape(1, -1)
    return float(model.predict_proba(x)[0, 1])
