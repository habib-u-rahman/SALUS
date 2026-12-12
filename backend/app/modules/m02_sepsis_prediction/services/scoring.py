"""Scores a patient from the readings Module 1 stored, saves the result as
a Prediction (risk, confidence, qSOFA/NEWS2 baselines, per-factor
contributions), raises or updates an alert (Module 8), and pushes the new
score and alert to the live dashboards.

Hooked onto Module 1 through the shared event bus: every time Module 1
saves readings (nurse entry, labs, FHIR API or the demo generator) it
publishes "observations.recorded" after its commit, and
on_observations_recorded() below scores that patient. Module 1 never
imports Module 2.

Belongs to: Module 2 Sepsis Prediction.
"""

import logging
import uuid
from collections.abc import Callable
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core import events
from app.core.config import settings
from app.db.session import SessionLocal
from app.modules.m01_data_intake.models.enums import ObservationStatus
from app.modules.m01_data_intake.models.observation import Observation
from app.modules.m02_sepsis_prediction.ml.features import Reading, group_readings
from app.modules.m02_sepsis_prediction.ml.measures import MODEL_KINDS, consciousness_value
from app.modules.m02_sepsis_prediction.ml.sepsis_model import RiskResult, predict_risk
from app.modules.m02_sepsis_prediction.models.prediction import Prediction
from app.modules.m08_dashboard.models.patient import Patient, PatientStatus
from app.modules.m10_admin.services import metrics

logger = logging.getLogger(__name__)

# Where the event handler gets its database session. Tests point this at
# their own transaction-wrapped session.
session_factory: Callable[[], Session] = SessionLocal


def _reading(o: Observation) -> Reading | None:
    if o.name == "consciousness":
        value = consciousness_value(o.value_text)
    else:
        value = o.value_num
    if value is None:
        return None
    return Reading(kind=o.name, value=float(value), recorded_at=o.effective_at, observation_id=str(o.id))


def load_window(db: Session, patient_id, as_of: datetime, admitted_at: datetime | None = None):
    start = as_of - timedelta(hours=settings.SCORING_WINDOW_HOURS)
    # Look back 24 h: labs are drawn less often, and the patient's own
    # baseline (their earliest readings) is compared with the current ones.
    lookback_start = as_of - timedelta(hours=24)
    rows = (
        db.query(Observation)
        .filter(
            Observation.patient_id == patient_id,
            Observation.status == ObservationStatus.FINAL,
            Observation.name.in_(MODEL_KINDS),
            Observation.effective_at <= as_of,
            Observation.effective_at >= lookback_start,
        )
        .order_by(Observation.effective_at)
        .all()
    )
    readings = [r for r in (_reading(o) for o in rows) if r is not None]
    if admitted_at is not None and admitted_at < lookback_start:
        # Long stay: the rolling 24h lookback no longer reaches admission,
        # so personal_baseline() (which uses each kind's *earliest* reading
        # in the window) would anchor to "~24h ago" instead of the
        # patient's true admission baseline. Fetch their first 90 minutes
        # of readings separately so the baseline stays anchored to
        # admission regardless of stay length.
        baseline_rows = (
            db.query(Observation)
            .filter(
                Observation.patient_id == patient_id,
                Observation.status == ObservationStatus.FINAL,
                Observation.name.in_(MODEL_KINDS),
                Observation.effective_at >= admitted_at,
                Observation.effective_at <= admitted_at + timedelta(minutes=90),
            )
            .order_by(Observation.effective_at)
            .all()
        )
        readings += [r for r in (_reading(o) for o in baseline_rows) if r is not None]
    return group_readings(readings, start=start, end=as_of)


def latest_reading_time(db: Session, patient_id) -> datetime | None:
    return (
        db.query(func.max(Observation.effective_at))
        .filter(
            Observation.patient_id == patient_id,
            Observation.status == ObservationStatus.FINAL,
            Observation.name.in_(MODEL_KINDS),
        )
        .scalar()
    )


def score_patient(
    db: Session, patient: Patient, as_of: datetime | None = None
) -> tuple[Prediction, RiskResult] | None:
    """Score the patient as of `as_of` (default: their latest reading) and
    save the Prediction (flushed, not committed). None if nothing to score."""
    as_of = as_of or latest_reading_time(db, patient.id)
    if as_of is None:
        return None
    window = load_window(db, patient.id, as_of, admitted_at=patient.admitted_at)
    if window.count == 0:
        return None
    result = predict_risk(window)
    metrics.record_model_runtime(result.runtime_ms)

    prediction = Prediction(
        patient_id=patient.id,
        risk_score=result.risk_score,
        confidence=result.confidence,
        model_name=result.model_name,
        model_version=result.model_version,
        qsofa_score=result.qsofa_score,
        news2_score=result.news2_score,
        contributions=result.contributions(),
        scored_at=as_of,
        window_start=window.start,
        observation_count=result.observation_count,
        runtime_ms=result.runtime_ms,
    )
    db.add(prediction)
    db.flush()
    return prediction, result


def score_and_alert(db: Session, patient_id, *, commit: bool = True):
    """Score one patient, raise/update their alert, commit, then push the
    new score and alert to dashboards. Returns (prediction, alert,
    alert_created) or None when the patient has nothing to score."""
    from app.modules.m08_dashboard.services.alerts import evaluate_prediction
    from app.modules.m08_dashboard.websocket.events import (
        alert_pushed_event,
        prediction_event,
        publish_for_patient,
    )

    patient = db.get(Patient, uuid.UUID(str(patient_id)))
    if patient is None or patient.status != PatientStatus.ADMITTED:
        return None
    scored = score_patient(db, patient)
    if scored is None:
        return None
    prediction, result = scored
    alert, created = evaluate_prediction(db, patient, prediction, result)
    if commit:
        db.commit()
    else:
        db.flush()
    publish_for_patient(patient, prediction_event(prediction))
    if alert is not None:
        publish_for_patient(patient, alert_pushed_event(alert, created))
    return prediction, alert, created


def stale_patient_ids(db: Session) -> list[uuid.UUID]:
    """Admitted patients whose newest reading is newer than their newest score."""
    latest_obs = (
        db.query(Observation.patient_id, func.max(Observation.effective_at).label("t"))
        .filter(Observation.status == ObservationStatus.FINAL, Observation.name.in_(MODEL_KINDS))
        .group_by(Observation.patient_id)
        .subquery()
    )
    latest_pred = (
        db.query(Prediction.patient_id, func.max(Prediction.scored_at).label("t"))
        .group_by(Prediction.patient_id)
        .subquery()
    )
    rows = (
        db.query(Patient.id)
        .join(latest_obs, latest_obs.c.patient_id == Patient.id)
        .outerjoin(latest_pred, latest_pred.c.patient_id == Patient.id)
        .filter(Patient.status == PatientStatus.ADMITTED)
        .filter((latest_pred.c.t.is_(None)) | (latest_pred.c.t < latest_obs.c.t))
        .all()
    )
    return [r[0] for r in rows]


def latest_prediction(db: Session, patient_id) -> Prediction | None:
    return (
        db.query(Prediction)
        .filter(Prediction.patient_id == patient_id)
        .order_by(Prediction.scored_at.desc(), Prediction.created_at.desc())
        .first()
    )


@contextmanager
def _session():
    db = session_factory()
    try:
        yield db
    finally:
        if session_factory is SessionLocal:
            db.close()


def on_observations_recorded(payload: dict) -> None:
    """Event handler for Module 1's "observations.recorded": push the new
    readings to dashboards, then score the patient."""
    from app.modules.m08_dashboard.websocket.events import new_reading_event
    from app.modules.m08_dashboard.websocket.manager import manager

    with _session() as db:
        patient = db.get(Patient, uuid.UUID(str(payload["patient_id"])))
        if patient is None:
            return
        metrics.record_readings(len(payload.get("names", [])))
        manager.publish(
            new_reading_event(patient.id, payload.get("names", []), payload.get("source")),
            ward_id=patient.ward_id, patient_id=patient.id,
        )
        score_and_alert(db, patient.id, commit=session_factory is SessionLocal)


def register_event_handlers() -> None:
    """Subscribe to Module 1's events (idempotent)."""
    if on_observations_recorded not in events._subscribers.get("observations.recorded", []):
        events.subscribe("observations.recorded", on_observations_recorded)


def now_utc() -> datetime:
    return datetime.now(UTC)
