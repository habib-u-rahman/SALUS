"""Simulator determinism and range safety (generator/simulator.py), and
scenario shape (generator/scenarios.py).

Belongs to: Module 1 Data Intake.
"""

import pytest

from app.modules.m01_data_intake.fhir import loinc_codes
from app.modules.m01_data_intake.generator.scenarios import SCENARIOS
from app.modules.m01_data_intake.generator.simulator import generate_series, generate_step_series


def test_generate_series_is_deterministic_for_a_seed():
    a = generate_series(
        seed=7, key="heart_rate", checkpoints=[(0, 90), (8, 110)], duration_hours=8,
        interval_minutes=15, noise_sd=2.0,
    )
    b = generate_series(
        seed=7, key="heart_rate", checkpoints=[(0, 90), (8, 110)], duration_hours=8,
        interval_minutes=15, noise_sd=2.0,
    )
    assert a == b


def test_generate_series_differs_for_a_different_seed():
    a = generate_series(
        seed=7, key="heart_rate", checkpoints=[(0, 90), (8, 110)], duration_hours=8,
        interval_minutes=15, noise_sd=2.0,
    )
    b = generate_series(
        seed=8, key="heart_rate", checkpoints=[(0, 90), (8, 110)], duration_hours=8,
        interval_minutes=15, noise_sd=2.0,
    )
    assert a != b


def test_generate_series_endpoints_match_checkpoints_without_noise():
    series = generate_series(
        seed=1, key="heart_rate", checkpoints=[(0, 90), (8, 110)], duration_hours=8,
        interval_minutes=60, noise_sd=0.0,
    )
    assert series[0].value == 90
    assert series[-1].value == 110


def test_generate_series_always_stays_within_the_impossible_range():
    # Noise large enough that, unclamped, some values would fall outside
    # heart_rate's impossible range (20-300).
    series = generate_series(
        seed=3, key="heart_rate", checkpoints=[(0, 25), (8, 295)], duration_hours=8,
        interval_minutes=5, noise_sd=20.0,
    )
    measurement = loinc_codes.get("heart_rate")
    assert all(measurement.impossible_min <= r.value <= measurement.impossible_max for r in series)


def test_generate_step_series_holds_value_until_next_step():
    series = generate_step_series(
        key="consciousness", steps=[(0, "alert"), (7, "confused")], duration_hours=8,
        interval_minutes=60,
    )
    by_hour = {r.offset_minutes / 60: r.value for r in series}
    assert by_hour[0] == "alert"
    assert by_hour[6] == "alert"
    assert by_hour[7] == "confused"
    assert by_hour[8] == "confused"


def test_ali_raza_scenario_ends_near_target_values():
    readings = SCENARIOS["ali_raza_sepsis"].generate(seed=42)
    by_key_last = {}
    for r in readings:
        by_key_last[r.key] = r  # readings are offset-ordered, so last write wins

    assert by_key_last["heart_rate"].value == pytest.approx(118, abs=3)
    assert by_key_last["systolic_bp"].value == pytest.approx(92, abs=4)
    assert by_key_last["diastolic_bp"].value == pytest.approx(58, abs=3)
    assert by_key_last["temperature"].value == pytest.approx(38.9, abs=0.3)
    assert by_key_last["respiratory_rate"].value == pytest.approx(26, abs=3)
    assert by_key_last["spo2"].value == pytest.approx(91, abs=2)
    assert by_key_last["consciousness"].value == "confused"


def test_ali_raza_scenario_egfr_falls_64_to_38():
    readings = [r for r in SCENARIOS["ali_raza_sepsis"].generate(seed=1) if r.key == "egfr"]
    readings.sort(key=lambda r: r.offset_minutes)
    assert readings[0].value == 64
    assert readings[-1].value == 38
    # Falls monotonically - no "random jump" back up.
    assert all(a.value >= b.value for a, b in zip(readings, readings[1:], strict=False))


def test_ali_raza_scenario_is_deterministic_for_a_seed():
    assert SCENARIOS["ali_raza_sepsis"].generate(seed=5) == SCENARIOS["ali_raza_sepsis"].generate(seed=5)


def test_stable_patient_scenario_stays_normal():
    readings = SCENARIOS["stable_patient"].generate(seed=1)
    for r in readings:
        if r.key == "consciousness":
            assert r.value == "alert"
            continue
        measurement = loinc_codes.get(r.key)
        if measurement.normal_min is not None and measurement.normal_max is not None:
            assert measurement.normal_min - 2 <= r.value <= measurement.normal_max + 2


def test_recovering_patient_scenario_improves():
    readings = [r for r in SCENARIOS["recovering_patient"].generate(seed=1) if r.key == "spo2"]
    readings.sort(key=lambda r: r.offset_minutes)
    assert readings[0].value < readings[-1].value


def test_physionet_replay_raises_a_clear_message_when_the_file_is_missing():
    from app.modules.m01_data_intake.generator.scenarios import physionet_replay_scenario

    scenario = physionet_replay_scenario("data/raw/does_not_exist.psv")
    with pytest.raises(FileNotFoundError, match="data/raw/ is git-ignored"):
        scenario.generate(0)
