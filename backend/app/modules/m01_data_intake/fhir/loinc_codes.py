"""The measurement catalogue: one entry per vital sign/lab SALUS accepts,
used to build/validate FHIR Observations, label readings for the nurse
(Figma 20), and map stored data onto Module 2's PhysioNet 2019 training
columns.

LOINC correction: the scaffold's placeholder for consciousness (ACVPU)
was "67775-7", which is not a consciousness-related LOINC concept. The
correct code is 80288-4 "Level of consciousness" - the one digital NEWS2
implementations use for the ACVPU component. Verified from training
knowledge only (no live LOINC terminology service in this environment);
worth a final check against the official LOINC database before this is
used for real external interoperability. See the Module 1 report for the
full list of codes checked.

Belongs to: Module 1 Data Intake.
"""

from dataclasses import dataclass

from app.modules.m01_data_intake.models.enums import ObservationCategory


@dataclass(frozen=True)
class Measurement:
    key: str
    loinc: str
    display: str
    unit: str  # canonical UCUM unit - callers must convert to this before storing
    category: ObservationCategory
    physionet_column: str | None  # PhysioNet 2019 Sepsis Challenge column name
    # Impossible range: outside this, the reading is REJECTED outright.
    impossible_min: float | None = None
    impossible_max: float | None = None
    # Normal range: used only for the Figma-style accepted/flagged label -
    # a value outside this but inside the impossible range is accepted
    # and flagged (never rejected).
    normal_min: float | None = None
    normal_max: float | None = None
    # Suffix for the Figma-style label, WITHOUT the severity word - e.g.
    # "normal is 60 to 100" becomes "High · normal is 60 to 100". Falls
    # back to an auto-generated "normal is X to Y" when not given.
    normal_text: str | None = None
    # Systolic BP's low-side Figma wording ("Low · top number under 100")
    # has no sensible high-side equivalent, so it overrides normal_text
    # for the low case only instead of being reused both ways.
    low_text: str | None = None
    high_word: str = "High"
    low_word: str = "Low"


_VITALS = [
    Measurement(
        "heart_rate", "8867-4", "Heart rate", "/min", ObservationCategory.VITAL_SIGNS,
        "HR", impossible_min=20, impossible_max=300, normal_min=60, normal_max=100,
    ),
    Measurement(
        "respiratory_rate", "9279-1", "Respiratory rate", "/min", ObservationCategory.VITAL_SIGNS,
        "Resp", impossible_min=2, impossible_max=80, normal_min=12, normal_max=20,
    ),
    Measurement(
        "systolic_bp", "8480-6", "Systolic blood pressure", "mm[Hg]", ObservationCategory.VITAL_SIGNS,
        "SBP", impossible_min=40, impossible_max=300, normal_min=100, normal_max=None,
        low_text="top number under 100",
    ),
    Measurement(
        "diastolic_bp", "8462-4", "Diastolic blood pressure", "mm[Hg]", ObservationCategory.VITAL_SIGNS,
        "DBP", impossible_min=15, impossible_max=200, normal_min=60, normal_max=90,
    ),
    Measurement(
        "mean_bp", "8478-0", "Mean blood pressure", "mm[Hg]", ObservationCategory.VITAL_SIGNS,
        "MAP", impossible_min=20, impossible_max=250, normal_min=70, normal_max=100,
    ),
    Measurement(
        "temperature", "8310-5", "Body temperature", "Cel", ObservationCategory.VITAL_SIGNS,
        "Temp", impossible_min=25, impossible_max=45, normal_min=36.1, normal_max=37.5,
        normal_text="normal is 36.1 to 37.5", high_word="Fever",
    ),
    Measurement(
        "spo2", "59408-5", "Oxygen saturation (SpO2)", "%", ObservationCategory.VITAL_SIGNS,
        "O2Sat", impossible_min=40, impossible_max=100, normal_min=95, normal_max=100,
    ),
    Measurement(
        "consciousness", "80288-4", "Level of consciousness (ACVPU)", "", ObservationCategory.ASSESSMENT,
        None,
    ),
    Measurement(
        "fio2", "3150-0", "Inhaled oxygen concentration", "%", ObservationCategory.VITAL_SIGNS,
        "FiO2", impossible_min=21, impossible_max=100, normal_min=21, normal_max=21,
    ),
]

_LABS = [
    Measurement(
        "lactate", "2524-7", "Lactate", "mmol/L", ObservationCategory.LABORATORY,
        "Lactate", impossible_min=0, impossible_max=30, normal_min=0.5, normal_max=2.2,
    ),
    Measurement(
        "creatinine", "2160-0", "Creatinine", "mg/dL", ObservationCategory.LABORATORY,
        "Creatinine", impossible_min=0.1, impossible_max=25, normal_min=0.6, normal_max=1.3,
    ),
    Measurement(
        "egfr", "98979-8", "eGFR (CKD-EPI, race-neutral)", "mL/min/{1.73_m2}",
        ObservationCategory.LABORATORY, "EGFR", impossible_min=1, impossible_max=200,
        normal_min=90, normal_max=130,
    ),
    Measurement(
        "wbc", "6690-2", "White blood cell count", "10*3/uL", ObservationCategory.LABORATORY,
        "WBC", impossible_min=0, impossible_max=300, normal_min=4, normal_max=11,
    ),
    Measurement(
        "platelets", "777-3", "Platelet count", "10*3/uL", ObservationCategory.LABORATORY,
        "Platelets", impossible_min=1, impossible_max=2000, normal_min=150, normal_max=450,
    ),
    Measurement(
        "bilirubin_total", "1975-2", "Total bilirubin", "mg/dL", ObservationCategory.LABORATORY,
        "Bilirubin_total", impossible_min=0.1, impossible_max=50, normal_min=0.1, normal_max=1.2,
    ),
    Measurement(
        "glucose", "2345-7", "Glucose", "mg/dL", ObservationCategory.LABORATORY,
        "Glucose", impossible_min=10, impossible_max=1000, normal_min=70, normal_max=140,
    ),
    Measurement(
        "bun", "3094-0", "Blood urea nitrogen", "mg/dL", ObservationCategory.LABORATORY,
        "BUN", impossible_min=1, impossible_max=200, normal_min=7, normal_max=20,
    ),
    Measurement(
        "potassium", "2823-3", "Potassium", "mmol/L", ObservationCategory.LABORATORY,
        "Potassium", impossible_min=1.5, impossible_max=9.0, normal_min=3.5, normal_max=5.1,
    ),
    Measurement(
        "sodium", "2951-2", "Sodium", "mmol/L", ObservationCategory.LABORATORY,
        "Sodium", impossible_min=100, impossible_max=180, normal_min=135, normal_max=145,
    ),
    Measurement(
        "hemoglobin", "718-7", "Hemoglobin", "g/dL", ObservationCategory.LABORATORY,
        "Hgb", impossible_min=2, impossible_max=25, normal_min=12, normal_max=17,
    ),
    Measurement(
        "ast", "1920-8", "AST", "U/L", ObservationCategory.LABORATORY,
        "AST", impossible_min=1, impossible_max=10000, normal_min=10, normal_max=40,
    ),
    Measurement(
        "alt", "1742-6", "ALT", "U/L", ObservationCategory.LABORATORY,
        "ALT", impossible_min=1, impossible_max=10000, normal_min=7, normal_max=56,
    ),
    Measurement(
        "ph", "2744-1", "Blood pH", "pH", ObservationCategory.LABORATORY,
        "pH", impossible_min=6.5, impossible_max=7.8, normal_min=7.35, normal_max=7.45,
    ),
    Measurement(
        "pco2", "2019-8", "PaCO2", "mm[Hg]", ObservationCategory.LABORATORY,
        "PaCO2", impossible_min=10, impossible_max=150, normal_min=35, normal_max=45,
    ),
    Measurement(
        "hco3", "1959-6", "Bicarbonate (HCO3)", "mmol/L", ObservationCategory.LABORATORY,
        "HCO3", impossible_min=2, impossible_max=60, normal_min=22, normal_max=28,
    ),
]

CATALOGUE: dict[str, Measurement] = {m.key: m for m in (*_VITALS, *_LABS)}
# Kept for anything that still wants a plain {key: loinc} map (e.g. quick lookups/tests).
LOINC_CODES: dict[str, str] = {m.key: m.loinc for m in CATALOGUE.values()}

_BY_CODE: dict[str, Measurement] = {m.loinc: m for m in CATALOGUE.values()}
_BY_PHYSIONET_COLUMN: dict[str, Measurement] = {
    m.physionet_column: m for m in CATALOGUE.values() if m.physionet_column
}


def get(key: str) -> Measurement | None:
    return CATALOGUE.get(key)


def by_code(loinc: str) -> Measurement | None:
    return _BY_CODE.get(loinc)


def by_physionet_column(column: str) -> Measurement | None:
    return _BY_PHYSIONET_COLUMN.get(column)


# --- Unit conversion on input: callers always store the catalogue's
# canonical unit; these convert a handful of common alternate input units.
def convert_to_canonical(key: str, value: float, unit: str) -> tuple[float, str]:
    """Returns (value_in_canonical_unit, canonical_unit). Raises ValueError
    for a unit this measurement doesn't know how to convert."""
    measurement = CATALOGUE.get(key)
    if measurement is None:
        raise ValueError(f"unknown measurement key: {key}")

    canonical = measurement.unit
    normalized_unit = (unit or "").strip()
    if normalized_unit == canonical or not canonical:
        return value, canonical

    fahrenheit_spellings = {"[degF]", "degF", "F", "°F"}
    micromol_spellings = {"umol/L", "µmol/L", "mcmol/L"}
    conversions: dict[tuple[str, str], tuple[str, object]] = {
        **{("temperature", u): ("Cel", lambda v: (v - 32) * 5 / 9) for u in fahrenheit_spellings},
        **{("creatinine", u): ("mg/dL", lambda v: v / 88.4) for u in micromol_spellings},
        ("lactate", "mg/dL"): ("mmol/L", lambda v: v / 9.0),
        ("glucose", "mmol/L"): ("mg/dL", lambda v: v * 18),
    }
    conversion = conversions.get((key, normalized_unit))
    if conversion is None:
        raise ValueError(f"cannot convert {key} from unit {unit!r} to {canonical!r}")
    target_unit, fn = conversion
    return fn(value), target_unit
