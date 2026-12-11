"""NEWS2 scoring (services/news2.py): every band, plus the Ali Raza
worked example (correct score is 14, not the Figma mock's "9").

Belongs to: Module 1 Data Intake.
"""

from app.modules.m01_data_intake.models.enums import Consciousness
from app.modules.m01_data_intake.services.news2 import compute_news2

NORMAL = {
    "respiratory_rate": 16, "spo2": 98, "supplemental_oxygen": False, "systolic_bp": 120,
    "heart_rate": 70, "consciousness": Consciousness.ALERT, "temperature": 36.5,
}


def _with(**overrides):
    return {**NORMAL, **overrides}


def test_all_normal_scores_zero_low_risk():
    result = compute_news2(**NORMAL)
    assert result.total == 0
    assert result.risk_band == "low"
    assert result.red_flags == []


def test_respiratory_rate_bands():
    assert compute_news2(**_with(respiratory_rate=8)).parts["respiratory_rate"] == 3
    assert compute_news2(**_with(respiratory_rate=10)).parts["respiratory_rate"] == 1
    assert compute_news2(**_with(respiratory_rate=20)).parts["respiratory_rate"] == 0
    assert compute_news2(**_with(respiratory_rate=23)).parts["respiratory_rate"] == 2
    assert compute_news2(**_with(respiratory_rate=30)).parts["respiratory_rate"] == 3


def test_spo2_bands():
    assert compute_news2(**_with(spo2=91)).parts["spo2"] == 3
    assert compute_news2(**_with(spo2=92)).parts["spo2"] == 2
    assert compute_news2(**_with(spo2=94)).parts["spo2"] == 1
    assert compute_news2(**_with(spo2=96)).parts["spo2"] == 0


def test_supplemental_oxygen_adds_two():
    assert compute_news2(**_with(supplemental_oxygen=True)).parts["supplemental_oxygen"] == 2


def test_systolic_bp_bands():
    assert compute_news2(**_with(systolic_bp=90)).parts["systolic_bp"] == 3
    assert compute_news2(**_with(systolic_bp=95)).parts["systolic_bp"] == 2
    assert compute_news2(**_with(systolic_bp=105)).parts["systolic_bp"] == 1
    assert compute_news2(**_with(systolic_bp=150)).parts["systolic_bp"] == 0
    assert compute_news2(**_with(systolic_bp=225)).parts["systolic_bp"] == 3


def test_heart_rate_bands():
    assert compute_news2(**_with(heart_rate=40)).parts["heart_rate"] == 3
    assert compute_news2(**_with(heart_rate=45)).parts["heart_rate"] == 1
    assert compute_news2(**_with(heart_rate=70)).parts["heart_rate"] == 0
    assert compute_news2(**_with(heart_rate=100)).parts["heart_rate"] == 1
    assert compute_news2(**_with(heart_rate=120)).parts["heart_rate"] == 2
    assert compute_news2(**_with(heart_rate=140)).parts["heart_rate"] == 3


def test_consciousness_bands():
    assert compute_news2(**_with(consciousness=Consciousness.ALERT)).parts["consciousness"] == 0
    for level in (Consciousness.CONFUSED, Consciousness.VOICE, Consciousness.PAIN, Consciousness.UNRESPONSIVE):
        assert compute_news2(**_with(consciousness=level)).parts["consciousness"] == 3


def test_temperature_bands():
    assert compute_news2(**_with(temperature=35.0)).parts["temperature"] == 3
    assert compute_news2(**_with(temperature=35.5)).parts["temperature"] == 1
    assert compute_news2(**_with(temperature=37.0)).parts["temperature"] == 0
    assert compute_news2(**_with(temperature=38.5)).parts["temperature"] == 1
    assert compute_news2(**_with(temperature=40.0)).parts["temperature"] == 2


def test_risk_bands_by_total():
    assert compute_news2(**NORMAL).risk_band == "low"
    # One parameter scoring 3 alone (and nothing else abnormal) -> low-medium.
    result = compute_news2(**_with(heart_rate=35))
    assert result.total == 3
    assert result.risk_band == "low-medium"
    # Medium: 5-6 without any single 3.
    result = compute_news2(**_with(respiratory_rate=23, heart_rate=100, systolic_bp=95))
    assert 5 <= result.total <= 6
    assert result.risk_band == "medium"
    # High: >= 7.
    result = compute_news2(**_with(heart_rate=35, respiratory_rate=8, spo2=91))
    assert result.total >= 7
    assert result.risk_band == "high"


def test_ali_raza_worked_example_scores_14_not_figma_9():
    """Figma's mock shows 'NEWS2: 9' for these exact values - the
    officially scored NEWS2 is 14 (see loinc_codes.py / services/news2.py
    module docstrings and the Module 1 report)."""
    result = compute_news2(
        respiratory_rate=26, spo2=91, supplemental_oxygen=False, systolic_bp=92,
        heart_rate=118, consciousness=Consciousness.CONFUSED, temperature=38.9,
    )
    assert result.total == 14
    assert result.parts == {
        "respiratory_rate": 3, "spo2": 3, "supplemental_oxygen": 0, "systolic_bp": 2,
        "heart_rate": 2, "consciousness": 3, "temperature": 1,
    }
    assert set(result.red_flags) == {"respiratory_rate", "spo2", "consciousness"}
    assert result.risk_band == "high"
