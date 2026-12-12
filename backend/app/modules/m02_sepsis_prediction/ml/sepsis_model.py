"""Scores a patient's sepsis risk from their recent readings and explains
the score.

Two scorers share one interface:

1. LSTM (main model, Module 2). Trained offline on the PhysioNet 2019
   Sepsis Challenge by ml/sepsis/train_lstm.py, which writes
   MODELS_DIR/sepsis_lstm.pt. When that file exists (and PyTorch is
   installed) it produces the risk score.
2. SALUS Early Warning Score (EWS). A transparent logistic score built on
   published bedside criteria: NEWS2, qSOFA and SIRS, the lab values used
   in Sepsis-3 / SOFA (lactate, white cells, creatinine, platelets,
   bilirubin), 2-hour trends, and how far each vital sign has drifted
   from the patient's own baseline. The weights are set by hand from
   those criteria, not learned. It is used until the LSTM weights are
   present, and its factors always provide the explanation, whichever
   model produced the number.

Every result carries per-factor contributions, so each alert can show
exactly which readings led to it.

Belongs to: Module 2 Sepsis Prediction.
"""

import logging
import math
import time
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from app.core.config import settings
from app.modules.m02_sepsis_prediction.ml.baselines import compute_news2
from app.modules.m02_sepsis_prediction.ml.features import (
    PatientWindow,
    build_sliding_windows,
    personal_baseline,
    rate_of_change,
)
from app.modules.m02_sepsis_prediction.ml.measures import LABELS, UNITS
from app.modules.m02_sepsis_prediction.ml.measures import fmt as _fmt
from app.modules.m02_sepsis_prediction.ml.qsofa import evaluate_qsofa

logger = logging.getLogger(__name__)

EWS_NAME = "salus_ews"
EWS_VERSION = "1.0"
LSTM_NAME = "lstm"

# Logistic weights of the early warning score. The intercept puts a
# patient with normal readings at about 1% risk; NEWS2 >= 7 together with
# a positive qSOFA or a raised lactate crosses the default 0.75 threshold.
_INTERCEPT = -4.6
_W_NEWS2 = 0.42
_W_QSOFA = 0.55

# Readings older than this no longer count as "current" for a vital sign.
_VITAL_FRESH_HOURS = 2
_LAB_FRESH_HOURS = 12

_KEY_VITALS = ["heart_rate", "respiratory_rate", "systolic_bp", "temperature", "spo2", "consciousness"]
_KEY_LABS = ["lactate", "wbc", "creatinine"]


@dataclass
class RiskResult:
    risk_score: float
    confidence: float
    model_name: str
    model_version: str
    news2_score: int
    qsofa_score: int
    factors: list[dict] = field(default_factory=list)
    qsofa_criteria: list[dict] = field(default_factory=list)
    trends: list[dict] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    observation_count: int = 0
    window_start: datetime | None = None
    scored_at: datetime | None = None
    runtime_ms: float = 0.0

    def contributions(self) -> dict:
        return {
            "factors": self.factors,
            "qsofa": {"score": self.qsofa_score, "criteria": self.qsofa_criteria},
            "news2": self.news2_score,
            "trends": self.trends,
            "missing": self.missing,
        }


def _current(window: PatientWindow, kind: str, fresh_hours: float):
    r = window.latest(kind)
    if r is None:
        return None
    if (window.end - r.recorded_at).total_seconds() > fresh_hours * 3600:
        return None
    return r


def _lab_weight(kind: str, value: float) -> tuple[float, str] | None:
    """Extra log-odds for an abnormal lab value, with the reason shown to staff."""
    if kind == "lactate":
        if value >= 4:
            return 1.6, "Lactate ≥ 4 mmol/L (tissue hypoperfusion)"
        if value >= 2:
            return 0.8, "Lactate ≥ 2 mmol/L (Sepsis-3 criterion)"
    if kind == "wbc" and (value > 12 or value < 4):
        return 0.4, "White cell count outside 4-12 ×10³/µL (SIRS criterion)"
    if kind == "creatinine":
        if value >= 2.0:
            return 0.5, "Creatinine ≥ 2.0 mg/dL (kidney dysfunction)"
        if value >= 1.5:
            return 0.3, "Creatinine ≥ 1.5 mg/dL (kidney under strain)"
    if kind == "platelets" and value < 100:
        return 0.4, "Platelets < 100 ×10³/µL (clotting dysfunction)"
    if kind == "bilirubin_total" and value >= 2.0:
        return 0.3, "Bilirubin ≥ 2.0 mg/dL (liver dysfunction)"
    return None


# kind -> (threshold change over 2 h, log-odds, label). Positive threshold
# means a rise is concerning, negative means a fall is.
_TRENDS: dict[str, tuple[float, float, str]] = {
    "heart_rate": (20, 0.4, "Heart rate rising"),
    "systolic_bp": (-20, 0.4, "Systolic BP falling"),
    "respiratory_rate": (6, 0.3, "Breathing getting faster"),
    "temperature": (1.0, 0.2, "Temperature rising"),
}

# kind -> (drift from the patient's own baseline that counts, log-odds, label)
_DRIFT: dict[str, tuple[float, float, str]] = {
    "heart_rate": (20, 0.5, "Heart rate above this patient's usual"),
    "respiratory_rate": (5, 0.5, "Breathing rate above this patient's usual"),
    "systolic_bp": (-15, 0.5, "Blood pressure below this patient's usual"),
    "temperature": (0.8, 0.3, "Temperature above this patient's usual"),
    "spo2": (-3, 0.3, "Oxygen saturation below this patient's usual"),
}
_W_SIRS = 0.7


def _sirs_criteria(values: dict[str, float | None], wbc: float | None) -> list[str]:
    """SIRS criteria met (Bone et al., 1992): two or more suggest a
    systemic response to infection."""
    met = []
    hr, rr, temp = values.get("heart_rate"), values.get("respiratory_rate"), values.get("temperature")
    if hr is not None and hr > 90:
        met.append("heart rate > 90")
    if rr is not None and rr > 20:
        met.append("breathing rate > 20")
    if temp is not None and (temp > 38.0 or temp < 36.0):
        met.append("temperature > 38 °C or < 36 °C")
    if wbc is not None and (wbc > 12 or wbc < 4):
        met.append("white cells > 12 or < 4")
    return met


_NEWS2_REASON = {
    "respiratory_rate": "NEWS2 band for breathing rate",
    "spo2": "NEWS2 band for oxygen saturation",
    "systolic_bp": "NEWS2 band for systolic blood pressure",
    "heart_rate": "NEWS2 band for heart rate",
    "temperature": "NEWS2 band for temperature",
    "consciousness": "New confusion / reduced consciousness",
}


def score_window(window: PatientWindow) -> RiskResult:
    """Score one patient window. Pure function: no database access."""
    started = time.perf_counter()
    latest_vitals = {k: _current(window, k, _VITAL_FRESH_HOURS) for k in _KEY_VITALS}
    latest_values = {k: (r.value if r else None) for k, r in latest_vitals.items()}

    news2, per_sign = compute_news2(latest_values)
    qsofa = evaluate_qsofa(
        latest_values.get("respiratory_rate"), latest_values.get("systolic_bp"), latest_values.get("consciousness")
    )

    factors: list[dict] = []
    z = _INTERCEPT + _W_NEWS2 * news2 + _W_QSOFA * qsofa.score

    for kind, points in per_sign.items():
        if points == 0:
            continue
        r = latest_vitals[kind]
        factors.append({
            "kind": kind,
            "label": LABELS[kind],
            "value": round(r.value, 2),
            "display": _fmt(kind, r.value),
            "points": points,
            "weight": round(_W_NEWS2 * points, 3),
            "reason": f"{_NEWS2_REASON[kind]} ({points} point{'s' if points != 1 else ''})",
            "observation_id": r.observation_id,
            "recorded_at": r.recorded_at.isoformat(),
            "source": "news2",
        })

    for kind in ["lactate", "wbc", "creatinine", "platelets", "bilirubin_total"]:
        r = _current(window, kind, _LAB_FRESH_HOURS)
        if r is None:
            continue
        hit = _lab_weight(kind, r.value)
        if hit is None:
            continue
        weight, reason = hit
        z += weight
        factors.append({
            "kind": kind,
            "label": LABELS[kind],
            "value": round(r.value, 2),
            "display": _fmt(kind, r.value),
            "points": None,
            "weight": weight,
            "reason": reason,
            "observation_id": r.observation_id,
            "recorded_at": r.recorded_at.isoformat(),
            "source": "lab",
        })

    trends: list[dict] = []
    for kind, (threshold, weight, label) in _TRENDS.items():
        change = rate_of_change(window, kind, hours=2)
        if change is None:
            continue
        concerning = change >= threshold if threshold > 0 else change <= threshold
        if concerning:
            z += weight
            unit = UNITS.get(kind, "")
            trends.append({
                "kind": kind,
                "label": label,
                "change": round(change, 1),
                "detail": f"{change:+.1f} {unit} over the last 2 hours".replace("  ", " "),
                "weight": weight,
            })

    wbc = _current(window, "wbc", _LAB_FRESH_HOURS)
    sirs = _sirs_criteria(latest_values, wbc.value if wbc else None)
    if len(sirs) >= 2:
        z += _W_SIRS
        factors.append({
            "kind": "sirs",
            "label": "SIRS criteria",
            "value": len(sirs),
            "display": f"{len(sirs)} of 4 met",
            "points": len(sirs),
            "weight": _W_SIRS,
            "reason": "Systemic response to infection: " + ", ".join(sirs),
            "observation_id": None,
            "recorded_at": window.end.isoformat(),
            "source": "sirs",
        })

    for kind, (threshold, weight, label) in _DRIFT.items():
        base = personal_baseline(window, kind)
        r = latest_vitals.get(kind)
        if base is None or r is None:
            continue
        drift = r.value - base
        if (threshold > 0 and drift >= threshold) or (threshold < 0 and drift <= threshold):
            z += weight
            unit = UNITS.get(kind, "")
            trends.append({
                "kind": kind,
                "label": label,
                "change": round(drift, 1),
                "detail": f"{_fmt(kind, r.value)} now vs {_fmt(kind, base)} usual ({drift:+.1f} {unit})".replace("  ", " "),
                "weight": weight,
            })

    risk = 1.0 / (1.0 + math.exp(-z))
    model_name, model_version = EWS_NAME, EWS_VERSION

    lstm = _load_lstm()
    if lstm is not None:
        try:
            grid = build_sliding_windows(window, lstm.window_hours)
            risk = lstm.predict(grid)
            model_name, model_version = LSTM_NAME, lstm.version
        except Exception:  # pragma: no cover - falls back to EWS if the model breaks
            logger.exception("LSTM scoring failed, using the early warning score")

    missing = [LABELS[k] for k in _KEY_VITALS if latest_vitals[k] is None]
    missing += [
        LABELS[k] for k in _KEY_LABS if _current(window, k, _LAB_FRESH_HOURS) is None
    ]
    present = (len(_KEY_VITALS) + len(_KEY_LABS)) - len(missing)
    completeness = present / (len(_KEY_VITALS) + len(_KEY_LABS))
    decisiveness = abs(risk - 0.5) * 2
    confidence = completeness * (0.7 + 0.3 * decisiveness)

    factors.sort(key=lambda f: f["weight"], reverse=True)
    return RiskResult(
        risk_score=round(risk, 4),
        confidence=round(confidence, 3),
        model_name=model_name,
        model_version=model_version,
        news2_score=news2,
        qsofa_score=qsofa.score,
        factors=factors,
        qsofa_criteria=qsofa.criteria,
        trends=trends,
        missing=missing,
        observation_count=window.count,
        window_start=window.start,
        scored_at=window.end,
        runtime_ms=round((time.perf_counter() - started) * 1000, 2),
    )


# --------------------------------------------------------------------------
# LSTM loading. The architecture must match ml/sepsis/train_lstm.py.
# --------------------------------------------------------------------------


class _LstmScorer:
    def __init__(self, model, mean, std, window_hours: int, version: str):
        self.model = model
        self.mean = mean
        self.std = std
        self.window_hours = window_hours
        self.version = version

    def predict(self, grid) -> float:
        import torch

        x = (grid - self.mean) / self.std
        with torch.no_grad():
            logits = self.model(torch.tensor(x, dtype=torch.float32).unsqueeze(0))
        return float(torch.sigmoid(logits[0, -1]).item())


@lru_cache(maxsize=1)
def _load_lstm() -> _LstmScorer | None:
    path = Path(settings.MODELS_DIR) / "sepsis_lstm.pt"
    if not path.exists():
        return None
    try:
        import numpy as np
        import torch
        from torch import nn

        checkpoint = torch.load(path, map_location="cpu", weights_only=False)
        cfg = checkpoint["config"]

        class SepsisLSTM(nn.Module):
            def __init__(self):
                super().__init__()
                self.lstm = nn.LSTM(cfg["n_features"], cfg["hidden"], num_layers=cfg["layers"],
                                    batch_first=True, dropout=cfg.get("dropout", 0.0))
                self.head = nn.Linear(cfg["hidden"], 1)

            def forward(self, x):
                out, _ = self.lstm(x)
                return self.head(out).squeeze(-1)

        model = SepsisLSTM()
        model.load_state_dict(checkpoint["state_dict"])
        model.eval()
        logger.info("Loaded LSTM sepsis model from %s", path)
        return _LstmScorer(
            model,
            np.array(checkpoint["mean"], dtype=np.float32),
            np.array(checkpoint["std"], dtype=np.float32),
            int(cfg["window_hours"]),
            str(checkpoint.get("version", "1")),
        )
    except Exception:
        logger.exception("Could not load LSTM model from %s; using the early warning score", path)
        return None


def load_model() -> dict:
    """Which scorer is active - shown on the admin panel's system health."""
    lstm = _load_lstm()
    if lstm is not None:
        return {"name": LSTM_NAME, "version": lstm.version, "window_hours": lstm.window_hours,
                "description": "LSTM trained on PhysioNet 2019 Sepsis Challenge data"}
    return {"name": EWS_NAME, "version": EWS_VERSION, "window_hours": settings.SCORING_WINDOW_HOURS,
            "description": "SALUS Early Warning Score (NEWS2, qSOFA, SIRS, labs, trends and drift from the patient's own baseline). "
                           "The LSTM replaces it once ml/sepsis/train_lstm.py has produced weights."}


def predict_risk(window: PatientWindow) -> RiskResult:
    return score_window(window)
