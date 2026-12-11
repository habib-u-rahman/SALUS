"""Named demo scenarios: 8-hour patient stories told as per-vital
checkpoints, turned into a reading stream by generator/simulator.py.

Belongs to: Module 1 Data Intake.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from app.modules.m01_data_intake.generator.simulator import (
    TimedReading,
    generate_series,
    generate_step_series,
)


@dataclass(frozen=True)
class PatientTemplate:
    full_name: str
    age_years: int
    sex: str
    admission_reason: str
    allergy: str | None = None


@dataclass(frozen=True)
class Scenario:
    key: str
    description: str
    duration_hours: float
    patient_template: PatientTemplate | None
    generate: Callable[[int], list[TimedReading]]


VITALS_INTERVAL_MINUTES = 15
LABS_INTERVAL_HOURS = 2


def _vitals_and_labs(
    *,
    seed: int,
    duration_hours: float,
    vitals_checkpoints: dict[str, list[tuple[float, float]]],
    vitals_noise: dict[str, float],
    labs_checkpoints: dict[str, list[tuple[float, float]]],
    consciousness_steps: list[tuple[float, str]],
) -> list[TimedReading]:
    readings: list[TimedReading] = []
    for key, checkpoints in vitals_checkpoints.items():
        readings += generate_series(
            seed=seed, key=key, checkpoints=checkpoints, duration_hours=duration_hours,
            interval_minutes=VITALS_INTERVAL_MINUTES, noise_sd=vitals_noise.get(key, 0.0),
        )
    readings += generate_step_series(
        key="consciousness", steps=consciousness_steps, duration_hours=duration_hours,
        interval_minutes=VITALS_INTERVAL_MINUTES,
    )
    for key, checkpoints in labs_checkpoints.items():
        readings += generate_series(
            seed=seed, key=key, checkpoints=checkpoints, duration_hours=duration_hours * 60 / 60,
            interval_minutes=LABS_INTERVAL_HOURS * 60, noise_sd=0.0,
        )
    return sorted(readings, key=lambda r: r.offset_minutes)


def _ali_raza_sepsis(seed: int) -> list[TimedReading]:
    return _vitals_and_labs(
        seed=seed,
        duration_hours=8,
        vitals_checkpoints={
            "heart_rate": [(0, 92), (6, 111), (8, 118)],
            "systolic_bp": [(0, 118), (6, 96), (8, 92)],
            "diastolic_bp": [(0, 74), (6, 62), (8, 58)],
            "temperature": [(0, 37.6), (6, 38.6), (8, 38.9)],
            "respiratory_rate": [(0, 18), (6, 22), (8, 26)],
            "spo2": [(0, 96), (6, 93), (8, 91)],
        },
        vitals_noise={
            "heart_rate": 1.5, "systolic_bp": 2.0, "diastolic_bp": 1.5,
            "temperature": 0.1, "respiratory_rate": 1.0, "spo2": 0.5,
        },
        labs_checkpoints={
            "lactate": [(0, 1.4), (8, 2.6)],
            "creatinine": [(0, 1.0), (8, 2.3)],
            "egfr": [(0, 64), (8, 38)],
            "wbc": [(0, 11), (8, 16)],
        },
        consciousness_steps=[(0, "alert"), (7, "confused")],
    )


def _stable_patient(seed: int) -> list[TimedReading]:
    return _vitals_and_labs(
        seed=seed,
        duration_hours=8,
        vitals_checkpoints={
            "heart_rate": [(0, 76), (8, 78)],
            "systolic_bp": [(0, 118), (8, 116)],
            "diastolic_bp": [(0, 76), (8, 75)],
            "temperature": [(0, 36.8), (8, 36.9)],
            "respiratory_rate": [(0, 15), (8, 15)],
            "spo2": [(0, 98), (8, 98)],
        },
        vitals_noise={
            "heart_rate": 1.0, "systolic_bp": 1.5, "diastolic_bp": 1.0,
            "temperature": 0.05, "respiratory_rate": 0.5, "spo2": 0.3,
        },
        labs_checkpoints={
            "lactate": [(0, 1.0), (8, 1.0)],
            "creatinine": [(0, 0.9), (8, 0.9)],
            "egfr": [(0, 95), (8, 95)],
            "wbc": [(0, 7), (8, 7)],
        },
        consciousness_steps=[(0, "alert")],
    )


def _recovering_patient(seed: int) -> list[TimedReading]:
    return _vitals_and_labs(
        seed=seed,
        duration_hours=8,
        vitals_checkpoints={
            "heart_rate": [(0, 122), (4, 100), (8, 82)],
            "systolic_bp": [(0, 88), (4, 102), (8, 114)],
            "diastolic_bp": [(0, 54), (4, 64), (8, 74)],
            "temperature": [(0, 38.7), (4, 37.8), (8, 37.0)],
            "respiratory_rate": [(0, 24), (4, 19), (8, 15)],
            "spo2": [(0, 92), (4, 95), (8, 98)],
        },
        vitals_noise={
            "heart_rate": 1.5, "systolic_bp": 2.0, "diastolic_bp": 1.5,
            "temperature": 0.1, "respiratory_rate": 1.0, "spo2": 0.5,
        },
        labs_checkpoints={
            "lactate": [(0, 2.8), (8, 1.3)],
            "creatinine": [(0, 1.8), (8, 1.1)],
            "egfr": [(0, 50), (8, 80)],
            "wbc": [(0, 14), (8, 9)],
        },
        consciousness_steps=[(0, "confused"), (2, "alert")],
    )


def _physionet_replay(seed: int, *, path: str) -> list[TimedReading]:  # noqa: ARG001 - seed unused, replay is deterministic from the file
    """Replays one PhysioNet 2019 .psv file. data/raw/ is git-ignored, so
    this raises a clear, catchable error when the file isn't present
    rather than failing with a confusing stack trace."""
    import pandas as pd

    from app.modules.m01_data_intake.fhir import loinc_codes

    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(
            f"PhysioNet file not found: {path}. data/raw/ is git-ignored - download the "
            "PhysioNet 2019 Sepsis Challenge .psv files there before using this scenario."
        )

    frame = pd.read_csv(file_path, sep="|")
    readings: list[TimedReading] = []
    for row_index, row in frame.iterrows():
        for column in frame.columns:
            measurement = loinc_codes.by_physionet_column(column)
            if measurement is None:
                continue
            value = row[column]
            if pd.isna(value):
                continue
            readings.append(
                TimedReading(float(row_index) * 60, measurement.key, float(value), measurement.unit)
            )
    return readings


SCENARIOS: dict[str, Scenario] = {
    "ali_raza_sepsis": Scenario(
        key="ali_raza_sepsis",
        description=(
            "Ali Raza, 67, male, pneumonia -> sepsis: starts alert (HR 92, BP 118/74, "
            "37.6C, RR 18, SpO2 96) and deteriorates over 8 hours to confused (HR 118, "
            "BP 92/58, 38.9C, RR 26, SpO2 91), lactate 1.4->2.6, eGFR 64->38, WBC 11->16."
        ),
        duration_hours=8,
        patient_template=PatientTemplate(
            full_name="Ali Raza", age_years=67, sex="male",
            admission_reason="Community-acquired pneumonia", allergy="penicillin",
        ),
        generate=_ali_raza_sepsis,
    ),
    "stable_patient": Scenario(
        key="stable_patient",
        description="Normal vitals and labs with small noise for 8 hours - nothing escalates.",
        duration_hours=8,
        patient_template=PatientTemplate(
            full_name="Demo Stable Patient", age_years=45, sex="female",
            admission_reason="Observation",
        ),
        generate=_stable_patient,
    ),
    "recovering_patient": Scenario(
        key="recovering_patient",
        description="Starts abnormal (HR 122, SpO2 92, confused) and improves to normal over 8 hours.",
        duration_hours=8,
        patient_template=PatientTemplate(
            full_name="Demo Recovering Patient", age_years=52, sex="male",
            admission_reason="Post-op recovery",
        ),
        generate=_recovering_patient,
    ),
}


def get(key: str) -> Scenario | None:
    return SCENARIOS.get(key)


def physionet_replay_scenario(path: str) -> Scenario:
    """physionet_replay isn't in SCENARIOS (it needs a file path, unlike
    the fixed scenarios above) - build one on demand."""
    return Scenario(
        key="physionet_replay",
        description=f"Replays {path} (PhysioNet 2019 Sepsis Challenge format).",
        duration_hours=0,  # unknown until the file is read
        patient_template=None,
        generate=lambda seed: _physionet_replay(seed, path=path),
    )
