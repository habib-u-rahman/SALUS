"""Builds what the doctor and nurse dashboards show for each patient:
latest vitals (from Module 1's observations), latest sepsis risk with its
1-hour change (Module 2), open alert, attending doctor and nurse, any demo
generator run feeding them - plus the patient timeline and the
early-warning comparison against qSOFA and NEWS2.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

from datetime import UTC, date, datetime, timedelta

from sqlalchemy.orm import Session

from app.modules.m01_data_intake.models.enums import (
    GeneratorRunStatus,
    ObservationSource,
    ObservationStatus,
)
from app.modules.m01_data_intake.models.generator_run import GeneratorRun
from app.modules.m01_data_intake.models.observation import Observation
from app.modules.m02_sepsis_prediction.ml.measures import LABELS, UNITS
from app.modules.m02_sepsis_prediction.models.prediction import Prediction
from app.modules.m02_sepsis_prediction.services.scoring import latest_prediction
from app.modules.m08_dashboard.models.alert import Alert
from app.modules.m08_dashboard.models.assignment import Assignment
from app.modules.m08_dashboard.models.patient import Patient
from app.modules.m08_dashboard.schemas.dashboard import (
    GeneratorRef,
    LatestReading,
    OpenAlertRef,
    PatientDetail,
    PatientSummary,
    RiskSummary,
    StaffRef,
    TimelineEvent,
)
from app.modules.m08_dashboard.services.alerts import open_alert_for
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m10_admin.services.settings_service import get_sepsis_alert_threshold

SUMMARY_KINDS = (
    "heart_rate", "respiratory_rate", "systolic_bp", "diastolic_bp", "temperature", "spo2",
    "consciousness", "lactate", "wbc", "creatinine",
)


def age_years(dob: date) -> int:
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def current_nurse(db: Session, patient_id) -> User | None:
    return (
        db.query(User)
        .join(Assignment, Assignment.user_id == User.id)
        .filter(
            Assignment.patient_id == patient_id,
            Assignment.role_in_case == "nurse",
            Assignment.unassigned_at.is_(None),
        )
        .order_by(Assignment.assigned_at.desc())
        .first()
    )


def latest_vitals(db: Session, patient_id) -> dict[str, LatestReading]:
    rows = (
        db.query(Observation)
        .filter(
            Observation.patient_id == patient_id,
            Observation.status == ObservationStatus.FINAL,
            Observation.name.in_(SUMMARY_KINDS),
        )
        .distinct(Observation.name)
        .order_by(Observation.name, Observation.effective_at.desc())
        .all()
    )
    return {
        o.name: LatestReading(
            value=o.value_num, text=o.value_text, unit=UNITS.get(o.name, o.unit or ""),
            flags=o.flags or [], recorded_at=o.effective_at,
        )
        for o in rows
    }


def risk_summary(db: Session, patient_id) -> RiskSummary | None:
    p = latest_prediction(db, patient_id)
    if p is None:
        return None
    hour_ago = (
        db.query(Prediction.risk_score)
        .filter(Prediction.patient_id == patient_id, Prediction.scored_at <= p.scored_at - timedelta(hours=1))
        .order_by(Prediction.scored_at.desc())
        .first()
    )
    return RiskSummary(
        risk_score=p.risk_score, confidence=p.confidence, model_name=p.model_name,
        qsofa_score=p.qsofa_score, news2_score=p.news2_score, scored_at=p.scored_at,
        change_1h=round(p.risk_score - hour_ago[0], 4) if hour_ago else None,
    )


def running_generator(db: Session, patient_id) -> GeneratorRef | None:
    run = (
        db.query(GeneratorRun)
        .filter(GeneratorRun.patient_id == patient_id, GeneratorRun.status == GeneratorRunStatus.RUNNING)
        .order_by(GeneratorRun.started_at.desc())
        .first()
    )
    if run is None:
        return None
    return GeneratorRef(id=run.id, scenario=run.scenario, speed_factor=run.speed_factor,
                        readings_sent=run.readings_sent, started_at=run.started_at)


def summarize(db: Session, patient: Patient, *, me: User | None = None, detail: bool = False):
    nurse = current_nurse(db, patient.id)
    alert = open_alert_for(db, patient.id)
    doctor = patient.attending_doctor
    data = dict(
        id=patient.id,
        mrn=patient.mrn,
        full_name=patient.full_name,
        age=age_years(patient.date_of_birth),
        sex=patient.sex.value,
        ward=patient.ward.name if patient.ward else None,
        ward_id=patient.ward_id,
        bed=patient.bed.label if patient.bed else None,
        status=patient.status.value,
        admitted_at=patient.admitted_at,
        admission_reason=patient.admission_reason,
        is_simulated=patient.is_simulated,
        attending_doctor=StaffRef(id=doctor.id, full_name=doctor.full_name) if doctor else None,
        nurse=StaffRef(id=nurse.id, full_name=nurse.full_name) if nurse else None,
        assigned_to_me=bool(me and nurse and nurse.id == me.id),
        latest_risk=risk_summary(db, patient.id),
        latest_vitals=latest_vitals(db, patient.id),
        open_alert=OpenAlertRef(
            id=alert.id, severity=alert.severity.value, status=alert.status.value,
            risk_score=alert.risk_score, raised_at=alert.raised_at,
        ) if alert else None,
        generator_run=running_generator(db, patient.id),
    )
    if detail:
        return PatientDetail(
            **data, date_of_birth=patient.date_of_birth, weight_kg=patient.weight_kg,
            has_portal_account=patient.user_id is not None,
        )
    return PatientSummary(**data)


def prediction_series(db: Session, patient_id, hours: int) -> list[Prediction]:
    latest = latest_prediction(db, patient_id)
    end = latest.scored_at if latest else datetime.now(UTC)
    return (
        db.query(Prediction)
        .filter(Prediction.patient_id == patient_id, Prediction.scored_at >= end - timedelta(hours=hours))
        .order_by(Prediction.scored_at)
        .all()
    )


def early_warning(db: Session, patient_id) -> dict:
    """First time the model crossed the threshold vs. first positive qSOFA
    (>= 2) and first high NEWS2 (>= 7), on this patient's own readings."""
    threshold = get_sepsis_alert_threshold(db)
    preds = db.query(Prediction).filter(Prediction.patient_id == patient_id).order_by(Prediction.scored_at).all()
    model_at = next((p.scored_at for p in preds if p.risk_score >= threshold), None)
    qsofa_at = next((p.scored_at for p in preds if p.qsofa_score >= 2), None)
    news_at = next((p.scored_at for p in preds if p.news2_score >= 7), None)

    def lead(other):
        if model_at is None or other is None:
            return None
        return round((other - model_at).total_seconds() / 3600, 2)

    return {
        "threshold": threshold,
        "model_first_alert_at": model_at,
        "qsofa_first_positive_at": qsofa_at,
        "news2_first_high_at": news_at,
        "lead_over_qsofa_hours": lead(qsofa_at),
        "lead_over_news2_hours": lead(news_at),
    }


def timeline(db: Session, patient: Patient, limit: int = 200) -> list[TimelineEvent]:
    events: list[TimelineEvent] = [
        TimelineEvent(at=patient.admitted_at, type="admission", title="Admitted",
                      detail=patient.admission_reason or None)
    ]
    users: dict = {}

    def name(uid):
        if uid is None:
            return None
        if uid not in users:
            users[uid] = db.get(User, uid)
        return users[uid].full_name if users[uid] else None

    for a in db.query(Alert).filter(Alert.patient_id == patient.id).all():
        events.append(TimelineEvent(at=a.raised_at, type="alert", title=a.title, detail=a.summary,
                                    severity=a.severity.value, ref_id=a.id))
        if a.acknowledged_at:
            events.append(TimelineEvent(at=a.acknowledged_at, type="alert_acknowledged",
                                        title=f"Alert acknowledged by {name(a.acknowledged_by)}", ref_id=a.id))
        if a.escalated_at:
            events.append(TimelineEvent(at=a.escalated_at, type="alert_escalated",
                                        title=f"Alert escalated by {name(a.escalated_by)}",
                                        detail=a.escalation_note, ref_id=a.id))
        if a.resolved_at:
            events.append(TimelineEvent(at=a.resolved_at, type="alert_resolved",
                                        title=f"Alert resolved by {name(a.resolved_by)}",
                                        detail=a.resolution_note, ref_id=a.id))

    # Risk milestones: each time the score rises past 25/50/75%.
    crossed: set[float] = set()
    for p in db.query(Prediction).filter(Prediction.patient_id == patient.id).order_by(Prediction.scored_at):
        for level in (0.25, 0.5, 0.75):
            if p.risk_score >= level and level not in crossed:
                crossed.add(level)
                events.append(TimelineEvent(
                    at=p.scored_at, type="risk", title=f"Sepsis risk passed {level:.0%}",
                    detail=f"Risk {p.risk_score:.0%}, qSOFA {p.qsofa_score}/3, NEWS2 {p.news2_score}",
                    ref_id=p.id))
            elif p.risk_score < level - 0.1 and level in crossed:
                crossed.discard(level)

    # Readings entered by staff, one entry per save (panel); monitor and
    # generator readings are on the charts instead.
    manual = (
        db.query(Observation)
        .filter(Observation.patient_id == patient.id, Observation.source == ObservationSource.MANUAL)
        .order_by(Observation.effective_at.desc())
        .limit(200)
        .all()
    )
    panels: dict = {}
    for o in manual:
        panels.setdefault(o.panel_id, []).append(o)
    for obs in panels.values():
        parts = [
            f"{LABELS.get(o.name, o.name)} {o.value_text if o.value_num is None else f'{o.value_num:g}'}"
            for o in obs
        ]
        events.append(TimelineEvent(
            at=obs[0].effective_at, type="manual_reading",
            title=f"Readings entered by {name(obs[0].entered_by_user_id) or 'staff'}",
            detail=", ".join(parts)))

    events.sort(key=lambda e: e.at, reverse=True)
    return events[:limit]
