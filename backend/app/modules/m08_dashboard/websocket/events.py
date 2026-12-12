"""Event payloads pushed over the dashboard WebSocket. Every event has the
same envelope: {"type": ..., "patient_id": ..., "data": {...}} so the
frontend has one shape to switch on.

Belongs to: Module 8 Doctor & Nurse Dashboard.
"""

from app.modules.m08_dashboard.websocket.manager import manager


def _envelope(event_type: str, patient_id, data: dict) -> dict:
    return {"type": event_type, "patient_id": str(patient_id) if patient_id else None, "data": data}


def alert_pushed_event(alert, created: bool) -> dict:
    """A new alert was raised (created=True) or an open one was updated."""
    from app.modules.m08_dashboard.schemas.alert import alert_to_out

    return _envelope("alert.raised" if created else "alert.updated", alert.patient_id,
                     alert_to_out(alert).model_dump(mode="json"))


def alert_status_event(alert) -> dict:
    """An alert was acknowledged, escalated or resolved."""
    from app.modules.m08_dashboard.schemas.alert import alert_to_out

    return _envelope(f"alert.{alert.status.value}", alert.patient_id,
                     alert_to_out(alert).model_dump(mode="json"))


def new_reading_event(patient_id, names: list[str], source: str | None = None) -> dict:
    """Module 1 saved readings for this patient (names = measurement keys)."""
    return _envelope("observation.created", patient_id, {"names": names, "source": source})


def prediction_event(prediction) -> dict:
    return _envelope("prediction.created", prediction.patient_id, {
        "id": str(prediction.id),
        "risk_score": prediction.risk_score,
        "confidence": prediction.confidence,
        "model_name": prediction.model_name,
        "qsofa_score": prediction.qsofa_score,
        "news2_score": prediction.news2_score,
        "scored_at": prediction.scored_at.isoformat(),
    })


def publish_for_patient(patient, message: dict) -> None:
    manager.publish(message, ward_id=patient.ward_id, patient_id=patient.id)
