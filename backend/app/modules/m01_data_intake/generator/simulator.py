"""Pure, seedable functions that turn a few checkpoints ("hour 0: HR 92,
hour 6: HR 111, hour 8: HR 118") into a smooth, noisy reading stream - no
database code here, so a scenario's shape can be unit-tested without a
running app. Every value is clamped to its catalogue impossible range, so
noise alone can never produce a reading the validators would reject.

Belongs to: Module 1 Data Intake.
"""

import random
from dataclasses import dataclass

from app.modules.m01_data_intake.fhir import loinc_codes

Checkpoint = tuple[float, float]  # (hour, value)


@dataclass(frozen=True)
class TimedReading:
    offset_minutes: float
    key: str
    value: float | str
    unit: str


def _interpolate(checkpoints: list[Checkpoint], hour: float) -> float:
    """Piecewise-linear interpolation between sorted (hour, value) points;
    clamps to the first/last value outside the given range."""
    if hour <= checkpoints[0][0]:
        return checkpoints[0][1]
    if hour >= checkpoints[-1][0]:
        return checkpoints[-1][1]
    for (h0, v0), (h1, v1) in zip(checkpoints, checkpoints[1:], strict=False):
        if h0 <= hour <= h1:
            frac = (hour - h0) / (h1 - h0) if h1 != h0 else 0.0
            return v0 + (v1 - v0) * frac
    return checkpoints[-1][1]


def _clamp(key: str, value: float) -> float:
    measurement = loinc_codes.get(key)
    if measurement is None:
        return value
    if measurement.impossible_min is not None:
        value = max(value, measurement.impossible_min)
    if measurement.impossible_max is not None:
        value = min(value, measurement.impossible_max)
    return value


def generate_series(
    *,
    seed: int,
    key: str,
    checkpoints: list[Checkpoint],
    duration_hours: float,
    interval_minutes: float,
    noise_sd: float = 0.0,
) -> list[TimedReading]:
    """One vital's full reading stream for the scenario's duration -
    deterministic for a given seed (same seed -> byte-identical values)."""
    rng = random.Random(f"{seed}:{key}")
    measurement = loinc_codes.get(key)
    unit = measurement.unit if measurement else ""
    steps = int(duration_hours * 60 / interval_minutes) + 1

    readings = []
    for i in range(steps):
        offset_minutes = i * interval_minutes
        hour = offset_minutes / 60
        base = _interpolate(checkpoints, hour)
        value = base + (rng.gauss(0, noise_sd) if noise_sd else 0.0)
        readings.append(TimedReading(offset_minutes, key, round(_clamp(key, value), 2), unit))
    return readings


def generate_step_series(
    *,
    key: str,
    steps: list[tuple[float, str]],  # (hour_from, value) - value held until the next step
    duration_hours: float,
    interval_minutes: float,
) -> list[TimedReading]:
    """For a non-numeric field (consciousness): holds each value from its
    hour onward, e.g. [(0, "alert"), (7, "confused")]."""
    total_steps = int(duration_hours * 60 / interval_minutes) + 1
    readings = []
    for i in range(total_steps):
        offset_minutes = i * interval_minutes
        hour = offset_minutes / 60
        current = steps[0][1]
        for step_hour, value in steps:
            if hour >= step_hour:
                current = value
        readings.append(TimedReading(offset_minutes, key, current, ""))
    return readings
