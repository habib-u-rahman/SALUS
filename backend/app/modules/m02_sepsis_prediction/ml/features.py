"""Feature engineering shared between training (ml/sepsis/*.py) and live
inference: turning irregular, gappy readings into a regular hourly grid
(sliding window), filling gaps sensibly, and adding rate-of-change
features.

The feature order in FEATURE_COLUMNS matches the PhysioNet 2019 Sepsis
Challenge column names used for training, so a model trained offline can
be fed live readings without any re-mapping.

Belongs to: Module 2 Sepsis Prediction.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np

# Our kind -> PhysioNet 2019 column name.
PHYSIONET_COLUMNS: dict[str, str] = {
    "heart_rate": "HR",
    "spo2": "O2Sat",
    "temperature": "Temp",
    "systolic_bp": "SBP",
    "diastolic_bp": "DBP",
    "respiratory_rate": "Resp",
    "lactate": "Lactate",
    "wbc": "WBC",
    "creatinine": "Creatinine",
    "platelets": "Platelets",
    "bilirubin_total": "Bilirubin_total",
}
FEATURE_KINDS: list[str] = list(PHYSIONET_COLUMNS)
FEATURE_COLUMNS: list[str] = [PHYSIONET_COLUMNS[k] for k in FEATURE_KINDS]

# Population medians used when a value has never been measured for a
# patient (only for the model input - the explanation says it was missing).
POPULATION_DEFAULTS: dict[str, float] = {
    "heart_rate": 84.0,
    "spo2": 97.5,
    "temperature": 36.9,
    "systolic_bp": 121.0,
    "diastolic_bp": 62.0,
    "respiratory_rate": 18.0,
    "lactate": 1.4,
    "wbc": 10.0,
    "creatinine": 0.9,
    "platelets": 200.0,
    "bilirubin_total": 0.8,
}


@dataclass
class Reading:
    kind: str
    value: float
    recorded_at: datetime
    observation_id: str | None = None


@dataclass
class PatientWindow:
    """Readings for one patient over the scoring window, grouped by kind,
    each list sorted oldest-first."""

    start: datetime
    end: datetime
    series: dict[str, list[Reading]] = field(default_factory=dict)

    @property
    def count(self) -> int:
        """Readings inside the scoring window (older history excluded)."""
        return sum(1 for v in self.series.values() for r in v if r.recorded_at >= self.start)

    def latest(self, kind: str) -> Reading | None:
        values = self.series.get(kind)
        return values[-1] if values else None

    def value_at_or_before(self, kind: str, when: datetime) -> Reading | None:
        best = None
        for r in self.series.get(kind, []):
            if r.recorded_at <= when:
                best = r
            else:
                break
        return best


def personal_baseline(window: PatientWindow, kind: str, min_history_hours: float = 3.0) -> float | None:
    """The patient's own usual value: the median of their first 90 minutes
    of readings, provided at least `min_history_hours` have passed since.
    None when there is not enough history to know what is normal for them."""
    values = window.series.get(kind)
    if not values:
        return None
    first = values[0].recorded_at
    if (window.end - first).total_seconds() < min_history_hours * 3600:
        return None
    early = sorted(r.value for r in values if (r.recorded_at - first).total_seconds() <= 90 * 60)
    return early[len(early) // 2]


def group_readings(readings: list[Reading], start: datetime, end: datetime) -> PatientWindow:
    window = PatientWindow(start=start, end=end)
    for r in sorted(readings, key=lambda x: x.recorded_at):
        window.series.setdefault(r.kind, []).append(r)
    return window


def handle_missing_values(grid: np.ndarray) -> np.ndarray:
    """Forward-fill each column, then fill anything still missing (never
    measured) with the population default for that feature."""
    out = grid.copy()
    for col in range(out.shape[1]):
        last = np.nan
        for row in range(out.shape[0]):
            if np.isnan(out[row, col]):
                out[row, col] = last
            else:
                last = out[row, col]
        default = POPULATION_DEFAULTS[FEATURE_KINDS[col]]
        out[np.isnan(out[:, col]), col] = default
    return out


def build_sliding_windows(window: PatientWindow, hours: int) -> np.ndarray:
    """Resample the window onto an hourly grid of `hours` rows ending at
    window.end: each cell is the last value recorded in that hour (or
    carried forward). Returns shape (hours, len(FEATURE_KINDS))."""
    grid = np.full((hours, len(FEATURE_KINDS)), np.nan, dtype=np.float32)
    for row in range(hours):
        slot_end = window.end - timedelta(hours=hours - 1 - row)
        for col, kind in enumerate(FEATURE_KINDS):
            r = window.value_at_or_before(kind, slot_end)
            if r is not None and r.recorded_at > slot_end - timedelta(hours=1):
                grid[row, col] = r.value
    return handle_missing_values(grid)


def rate_of_change(window: PatientWindow, kind: str, hours: float = 2.0) -> float | None:
    """Change in value over the last `hours` (latest minus the reading at
    or before latest-hours), or None if there is not enough history."""
    latest = window.latest(kind)
    if latest is None:
        return None
    earlier = window.value_at_or_before(kind, latest.recorded_at - timedelta(hours=hours))
    if earlier is None:
        return None
    return latest.value - earlier.value
