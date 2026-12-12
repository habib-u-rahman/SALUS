"""Sepsis risk endpoints: which model is active, a patient's latest score
with its full explanation, and an on-demand rescore.

Belongs to: Module 2 Sepsis Prediction.
"""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user, get_db
from app.core.errors import AppError
from app.modules.m02_sepsis_prediction.ml.sepsis_model import load_model
from app.modules.m02_sepsis_prediction.schemas.prediction import (
    ModelInfo,
    PredictionDetail,
    prediction_to_out,
)
from app.modules.m02_sepsis_prediction.services.scoring import latest_prediction, score_and_alert
from app.modules.m08_dashboard.services.access import get_visible_patient
from app.modules.m09_auth_rbac.models.enums import UserRole
from app.modules.m09_auth_rbac.models.user import User
from app.modules.m09_auth_rbac.permissions import require_role
from app.modules.m10_admin.services.settings_service import get_sepsis_alert_threshold

router = APIRouter(prefix="/predictions", tags=["predictions"])

_staff = require_role(UserRole.DOCTOR, UserRole.NURSE)


@router.get("/model", response_model=ModelInfo)
def model_info(db: Session = Depends(get_db), _user: User = Depends(get_current_active_user)) -> ModelInfo:
    return ModelInfo(**load_model(), threshold=get_sepsis_alert_threshold(db))


@router.get("/patients/{patient_id}/latest", response_model=PredictionDetail)
def latest(patient_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(_staff)) -> PredictionDetail:
    patient = get_visible_patient(db, user, patient_id)
    p = latest_prediction(db, patient.id)
    if p is None:
        raise AppError("no_prediction", "No readings have been scored for this patient yet.", 404)
    return prediction_to_out(p, detail=True)


@router.post("/patients/{patient_id}/rescore", response_model=PredictionDetail)
def rescore(
    patient_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(require_role(UserRole.DOCTOR))
) -> PredictionDetail:
    """Score again from the stored readings (e.g. after the threshold changed)."""
    patient = get_visible_patient(db, user, patient_id)
    outcome = score_and_alert(db, patient.id)
    if outcome is None:
        raise AppError("no_readings", "This patient has no readings to score.", 404)
    return prediction_to_out(outcome[0], detail=True)
