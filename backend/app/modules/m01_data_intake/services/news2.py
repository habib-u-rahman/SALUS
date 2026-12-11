"""NEWS2 (National Early Warning Score 2, Royal College of Physicians 2017),
SpO2 scale 1 (room air unless supplemental_oxygen=True).

Figma screen 20 shows "NEWS2: 9" for HR 118, BP 92/58, 38.9 C, RR 26,
SpO2 91, confused (new) - the officially scored NEWS2 for those values is
14 (3 RR + 3 SpO2 + 0 oxygen + 2 SBP + 2 HR + 3 consciousness + 1 Temp).
Use this module's result, not the Figma mock, and see the Module 1 report
for the full worked example.

Belongs to: Module 1 Data Intake.
"""

from dataclasses import dataclass, field

from app.modules.m01_data_intake.models.enums import Consciousness


@dataclass(frozen=True)
class News2Result:
    total: int
    parts: dict[str, int]
    red_flags: list[str] = field(default_factory=list)  # parameters that alone scored 3
    risk_band: str = "low"  # low | low-medium | medium | high


def _score_respiratory_rate(rr: float) -> int:
    if rr <= 8:
        return 3
    if rr <= 11:
        return 1
    if rr <= 20:
        return 0
    if rr <= 24:
        return 2
    return 3


def _score_spo2(spo2: float) -> int:
    if spo2 <= 91:
        return 3
    if spo2 <= 93:
        return 2
    if spo2 <= 95:
        return 1
    return 0


def _score_systolic_bp(sbp: float) -> int:
    if sbp <= 90:
        return 3
    if sbp <= 100:
        return 2
    if sbp <= 110:
        return 1
    if sbp <= 219:
        return 0
    return 3


def _score_heart_rate(hr: float) -> int:
    if hr <= 40:
        return 3
    if hr <= 50:
        return 1
    if hr <= 90:
        return 0
    if hr <= 110:
        return 1
    if hr <= 130:
        return 2
    return 3


def _score_consciousness(level: Consciousness | str) -> int:
    level = Consciousness(level) if not isinstance(level, Consciousness) else level
    return 0 if level == Consciousness.ALERT else 3


def _score_temperature(temp: float) -> int:
    if temp <= 35.0:
        return 3
    if temp <= 36.0:
        return 1
    if temp <= 38.0:
        return 0
    if temp <= 39.0:
        return 1
    return 2


def _risk_band(total: int, any_param_scored_3: bool) -> str:
    if total >= 7:
        return "high"
    if total >= 5:
        return "medium"
    if any_param_scored_3:
        return "low-medium"
    return "low"


def compute_news2(
    *,
    respiratory_rate: float,
    spo2: float,
    supplemental_oxygen: bool,
    systolic_bp: float,
    heart_rate: float,
    consciousness: Consciousness | str,
    temperature: float,
) -> News2Result:
    """All seven parameters are required - a partial panel (e.g. a labs-only
    save) simply doesn't call this; see services/readings.py."""
    parts = {
        "respiratory_rate": _score_respiratory_rate(respiratory_rate),
        "spo2": _score_spo2(spo2),
        "supplemental_oxygen": 2 if supplemental_oxygen else 0,
        "systolic_bp": _score_systolic_bp(systolic_bp),
        "heart_rate": _score_heart_rate(heart_rate),
        "consciousness": _score_consciousness(consciousness),
        "temperature": _score_temperature(temperature),
    }
    total = sum(parts.values())
    # "any single parameter scoring 3" excludes supplemental_oxygen, whose
    # own scale tops out at 2 and can never trigger this on its own.
    red_flags = [k for k, v in parts.items() if v == 3]
    return News2Result(
        total=total,
        parts=parts,
        red_flags=red_flags,
        risk_band=_risk_band(total, bool(red_flags)),
    )
