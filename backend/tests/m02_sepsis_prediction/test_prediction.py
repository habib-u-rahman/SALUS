"""Tests for the sepsis risk model, its baselines (qSOFA, NEWS2), and the
scoring that runs whenever Module 1 records readings.

Belongs to: Module 2 Sepsis Prediction.
"""

from datetime import UTC, datetime, timedelta

from app.modules.m01_data_intake.generator.scenarios import SCENARIOS
from app.modules.m02_sepsis_prediction.ml.baselines import compute_news2, news2_points
from app.modules.m02_sepsis_prediction.ml.features import (
    Reading,
    build_sliding_windows,
    group_readings,
    personal_baseline,
)
from app.modules.m02_sepsis_prediction.ml.measures import MODEL_KINDS, consciousness_value
from app.modules.m02_sepsis_prediction.ml.qsofa import compute_qsofa_score, evaluate_qsofa
from app.modules.m02_sepsis_prediction.ml.sepsis_model import score_window
from app.modules.m02_sepsis_prediction.models.prediction import Prediction
from tests.m01_data_intake.conftest import headers

T0 = datetime(2026, 12, 1, tzinfo=UTC)


def test_qsofa_rule():
    assert compute_qsofa_score(18, 120, False) == 0
    assert compute_qsofa_score(22, 100, False) == 2
    assert compute_qsofa_score(30, 85, True) == 3
    assert compute_qsofa_score(None, None, None) == 0
    assert evaluate_qsofa(24, 95, consciousness_value("confused")).score == 3
    assert not evaluate_qsofa(24, 120, consciousness_value("alert")).positive


def test_news2_bands():
    assert news2_points("respiratory_rate", 26) == 3
    assert news2_points("heart_rate", 95) == 1
    assert news2_points("systolic_bp", 95) == 2
    assert news2_points("temperature", 39.2) == 2
    assert news2_points("consciousness", consciousness_value("voice")) == 3
    total, _ = compute_news2({"respiratory_rate": 16, "spo2": 98, "systolic_bp": 125,
                              "heart_rate": 72, "temperature": 36.8, "consciousness": 0})
    assert total == 0


def _course(scenario_key: str):
    """Score a Module 1 demo scenario hour by hour, without a database."""
    groups: dict = {}
    for r in SCENARIOS[scenario_key].generate(1):
        groups.setdefault(r.offset_minutes, []).append(r)
    readings, results = [], []
    for offset in sorted(groups):
        at = T0 + timedelta(minutes=offset)
        for r in groups[offset]:
            if r.key in MODEL_KINDS:
                value = consciousness_value(r.value) if r.key == "consciousness" else r.value
                readings.append(Reading(r.key, float(value), at))
        window = group_readings(readings, start=at - timedelta(hours=6), end=at)
        results.append((offset / 60, score_window(window)))
    return results


def test_stable_patient_stays_below_threshold():
    assert max(r.risk_score for _, r in _course("stable_patient")) < 0.1


def test_septic_patient_crosses_threshold_with_reasons():
    final = _course("ali_raza_sepsis")[-1][1]
    assert final.risk_score > 0.9
    assert final.factors, "a high score must come with explaining factors"
    assert all("reason" in f for f in final.factors)
    assert final.qsofa_score >= 2


def test_recovering_patient_risk_falls():
    results = _course("recovering_patient")
    assert results[0][1].risk_score > 0.9 > results[-1][1].risk_score
    assert results[-1][1].risk_score < 0.1


def test_model_warns_no_later_than_qsofa():
    results = _course("ali_raza_sepsis")
    model_at = next(h for h, r in results if r.risk_score >= 0.75)
    qsofa_at = next(h for h, r in results if r.qsofa_score >= 2)
    assert model_at <= qsofa_at


def test_sliding_window_grid_fills_gaps():
    readings = [Reading("heart_rate", 80, T0), Reading("heart_rate", 90, T0 + timedelta(hours=2))]
    window = group_readings(readings, T0 - timedelta(hours=3), T0 + timedelta(hours=3))
    grid = build_sliding_windows(window, 6)
    assert grid.shape == (6, 11)
    assert not (grid != grid).any()  # no NaN left


def test_personal_baseline_needs_history():
    readings = [Reading("heart_rate", 70 + i, T0 + timedelta(minutes=15 * i)) for i in range(20)]
    window = group_readings(readings, T0, T0 + timedelta(minutes=15 * 19))
    assert personal_baseline(window, "heart_rate") == 73
    short = group_readings(readings[:4], T0, T0 + timedelta(minutes=45))
    assert personal_baseline(short, "heart_rate") is None


def test_long_stay_baseline_anchors_to_admission_not_the_rolling_window(db_session, make_patient):
    """load_window()'s 24h lookback is for *current* features; a patient's
    personal_baseline() must still reflect their admission vitals even
    days into the stay, not whatever the rolling window's earliest
    reading happens to be (see scoring.load_window's admitted_at
    handling)."""
    import uuid as uuid_module

    from app.modules.m01_data_intake.services.readings import save_generator_value
    from app.modules.m02_sepsis_prediction.services.scoring import load_window

    admitted_at = T0 - timedelta(days=5)
    patient = make_patient(is_simulated=True)
    patient.admitted_at = admitted_at
    db_session.flush()

    for i in range(4):  # admission-time baseline: a healthy ~71 bpm
        save_generator_value(
            db_session, patient=patient, generator_run_id=None, key="heart_rate", value=70 + i,
            effective_at=admitted_at + timedelta(minutes=20 * i), panel_id=uuid_module.uuid4(),
        )
    as_of = admitted_at + timedelta(days=5)
    for i in range(6):  # days later, drifting up toward 100 bpm over the last 20h
        save_generator_value(
            db_session, patient=patient, generator_run_id=None, key="heart_rate", value=95 + i,
            effective_at=as_of - timedelta(hours=20 - 4 * i), panel_id=uuid_module.uuid4(),
        )
    db_session.flush()

    window = load_window(db_session, patient.id, as_of, admitted_at=patient.admitted_at)
    baseline = personal_baseline(window, "heart_rate")
    assert baseline is not None and baseline < 75, (
        "baseline must reflect admission vitals, not the drifted last-24h window"
    )


def test_saving_readings_scores_the_patient(client, db_session, live_scoring, admitted_patient, nurse_user):
    response = client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", headers=headers(nurse_user),
        json={"heart_rate": 84, "systolic_bp": 122, "diastolic_bp": 78, "temperature": 37.0,
              "respiratory_rate": 16, "spo2": 98, "consciousness": "alert"},
    )
    assert response.status_code == 200, response.text
    prediction = db_session.query(Prediction).filter(Prediction.patient_id == admitted_patient.id).one()
    assert prediction.risk_score < 0.1
    assert prediction.news2_score == 0


def test_rescore_endpoint_and_model_info(client, live_scoring, admitted_patient, doctor_user):
    client.post(
        f"/api/v1/patients/{admitted_patient.id}/readings", headers=headers(doctor_user),
        json={"heart_rate": 80, "respiratory_rate": 16},
    )
    rescored = client.post(f"/api/v1/predictions/patients/{admitted_patient.id}/rescore", headers=headers(doctor_user))
    assert rescored.status_code == 200, rescored.text
    assert "factors" in rescored.json()["contributions"]

    info = client.get("/api/v1/predictions/model", headers=headers(doctor_user)).json()
    assert info["name"] in ("salus_ews", "lstm")
    assert 0 < info["threshold"] < 1
