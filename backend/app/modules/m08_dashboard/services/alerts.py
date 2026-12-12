"""Turns a risk prediction into an alert, with a reasoning trace that lists
exactly which readings, baselines and trends led to it.

Rules (proposal Module 5/8 "fewer but better alerts"):
- Below the admin-set threshold nothing happens - the system stays quiet.
- One open alert per patient: further high scores update it (latest and
  peak risk, occurrence count, fresh trace) rather than raising another.
- After an alert is resolved the patient is quiet for the admin-set
  number of minutes, so one episode is never reported twice.
- 90% risk or more is critical; otherwise a warning.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.modules.m02_sepsis_prediction.ml.sepsis_model import RiskResult
from app.modules.m02_sepsis_prediction.models.prediction import Prediction
from app.modules.m08_dashboard.models.alert import (
    OPEN_ALERT_STATUSES,
    Alert,
    AlertSeverity,
    AlertStatus,
)
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m10_admin.models.audit_log import ActorType
from app.modules.m10_admin.services.audit import log_action
from app.modules.m10_admin.services.settings_service import (
    get_alert_repeat_minutes,
    get_sepsis_alert_threshold,
)

CRITICAL_RISK = 0.90


def _pct(value: float) -> str:
    """Percent for messages; a score that rounds to 100% reads ">99%"."""
    return ">99%" if value >= 0.995 else f"{value:.0%}"


def open_alert_for(db: Session, patient_id) -> Alert | None:
    return (
        db.query(Alert)
        .filter(Alert.patient_id == patient_id, Alert.status.in_(OPEN_ALERT_STATUSES))
        .order_by(Alert.raised_at.desc())
        .first()
    )


def build_reasoning_trace(prediction: Prediction, result: RiskResult, threshold: float) -> dict:
    return {
        "prediction_id": str(prediction.id),
        "model": {"name": result.model_name, "version": result.model_version},
        "risk_score": result.risk_score,
        "confidence": result.confidence,
        "threshold": threshold,
        "scored_at": prediction.scored_at.isoformat(),
        "window": {
            "start": prediction.window_start.isoformat(),
            "end": prediction.scored_at.isoformat(),
            "observations": result.observation_count,
        },
        "factors": result.factors,
        "trends": result.trends,
        "qsofa": {"score": result.qsofa_score, "criteria": result.qsofa_criteria},
        "news2": result.news2_score,
        "missing": result.missing,
        "medicines": {
            "status": "not_checked",
            "note": "Medicine re-check (RiskBridge) is added in the next development stage.",
        },
    }


def _summary(result: RiskResult, threshold: float) -> str:
    reasons = [f"{f['label']} {f['display']}" for f in result.factors[:3]]
    reasons += [t["label"].lower() for t in result.trends[:2]]
    text = f"Sepsis risk {_pct(result.risk_score)} is above the alert threshold of {_pct(threshold)}."
    if reasons:
        text += " Main reasons: " + ", ".join(reasons) + "."
    if result.qsofa_score >= 2:
        text += f" qSOFA is also positive ({result.qsofa_score}/3)."
    else:
        text += f" qSOFA is {result.qsofa_score}/3, so the standard bedside rule has not fired yet."
    return text


def _title(patient: Patient, risk: float) -> str:
    where = f", bed {patient.bed.label}" if patient.bed else ""
    return f"Sepsis risk {_pct(risk)}: {patient.full_name}{where}"


def evaluate_prediction(
    db: Session, patient: Patient, prediction: Prediction, result: RiskResult
) -> tuple[Alert | None, bool]:
    """Raise or update an alert for this prediction. Returns (alert, created);
    (None, False) when no alert is warranted."""
    threshold = get_sepsis_alert_threshold(db)
    if prediction.risk_score < threshold:
        return None, False

    severity = AlertSeverity.CRITICAL if prediction.risk_score >= CRITICAL_RISK else AlertSeverity.WARNING
    trace = build_reasoning_trace(prediction, result, threshold)

    existing = open_alert_for(db, patient.id)
    if existing is not None:
        existing.risk_score = prediction.risk_score
        existing.peak_risk_score = max(existing.peak_risk_score, prediction.risk_score)
        existing.prediction_id = prediction.id
        existing.last_seen_at = prediction.scored_at
        existing.occurrence_count += 1
        existing.reasoning_trace = trace
        existing.summary = _summary(result, threshold)
        existing.title = _title(patient, existing.peak_risk_score)
        if severity == AlertSeverity.CRITICAL:
            existing.severity = AlertSeverity.CRITICAL
        db.flush()
        return existing, False

    repeat_minutes = get_alert_repeat_minutes(db)
    if repeat_minutes > 0:
        recent = (
            db.query(Alert)
            .filter(
                Alert.patient_id == patient.id,
                Alert.status == AlertStatus.RESOLVED,
                Alert.resolved_at >= datetime.now(UTC) - timedelta(minutes=repeat_minutes),
            )
            .first()
        )
        if recent is not None:
            return None, False

    alert = Alert(
        patient_id=patient.id,
        prediction_id=prediction.id,
        kind="sepsis_risk",
        severity=severity,
        status=AlertStatus.NEW,
        title=_title(patient, prediction.risk_score),
        summary=_summary(result, threshold),
        risk_score=prediction.risk_score,
        peak_risk_score=prediction.risk_score,
        threshold=threshold,
        reasoning_trace=trace,
        raised_at=prediction.scored_at,
        last_seen_at=prediction.scored_at,
        occurrence_count=1,
    )
    db.add(alert)
    db.flush()
    log_action(
        db,
        action="alert.raised",
        actor_type=ActorType.SYSTEM,
        entity="alert",
        entity_id=alert.id,
        details={"patient_mrn": patient.mrn, "risk_score": prediction.risk_score,
                 "severity": severity.value, "threshold": threshold},
    )
    from app.modules.m08_dashboard.services.notifications import notify_alert_raised

    notify_alert_raised(db, patient, alert)
    return alert, True
