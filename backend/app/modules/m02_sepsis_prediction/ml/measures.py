"""Names, display units and the consciousness scale the risk model uses
for each Module 1 measurement key (see m01_data_intake/fhir/loinc_codes.py
for the codes, canonical units and ranges).

Consciousness is recorded by Module 1 on the ACVPU scale as text; the
model encodes it as a number so it can sit in the same series as the
other readings: 0 = alert, 1 = new confusion, 2 = responds to voice,
3 = responds to pain, 4 = unresponsive.

Belongs to: Module 2 Sepsis Prediction.
"""

CONSCIOUSNESS_LEVELS = ["alert", "confused", "voice", "pain", "unresponsive"]

LABELS: dict[str, str] = {
    "heart_rate": "Heart rate",
    "respiratory_rate": "Respiratory rate",
    "systolic_bp": "Systolic BP",
    "diastolic_bp": "Diastolic BP",
    "temperature": "Temperature",
    "spo2": "Oxygen saturation",
    "consciousness": "Consciousness",
    "lactate": "Lactate",
    "wbc": "White cell count",
    "creatinine": "Creatinine",
    "platelets": "Platelets",
    "bilirubin_total": "Bilirubin",
}

UNITS: dict[str, str] = {
    "heart_rate": "/min",
    "respiratory_rate": "/min",
    "systolic_bp": "mmHg",
    "diastolic_bp": "mmHg",
    "temperature": "°C",
    "spo2": "%",
    "consciousness": "",
    "lactate": "mmol/L",
    "wbc": "×10³/µL",
    "creatinine": "mg/dL",
    "platelets": "×10³/µL",
    "bilirubin_total": "mg/dL",
}

# Every measurement the model reads; anything else Module 1 stores (eGFR,
# glucose, ...) is ignored by the risk score.
MODEL_KINDS = set(LABELS)


def consciousness_value(text: str | None) -> float | None:
    if text is None:
        return None
    try:
        return float(CONSCIOUSNESS_LEVELS.index(text.strip().lower()))
    except ValueError:
        return None


def fmt(kind: str, value: float) -> str:
    """A reading as staff would write it, e.g. "38.6 °C", "confused"."""
    if kind == "consciousness":
        return CONSCIOUSNESS_LEVELS[int(value)] if 0 <= int(value) < len(CONSCIOUSNESS_LEVELS) else "unknown"
    decimals = 1 if kind in ("temperature", "lactate", "creatinine", "bilirubin_total", "wbc") else 0
    return f"{value:.{decimals}f} {UNITS.get(kind, '')}".strip()
