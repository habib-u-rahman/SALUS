"""Python enums backing the Postgres enum columns in m01_data_intake - kept
separate so schemas/services can import just the enum (mirrors
m09_auth_rbac/models/enums.py).

Belongs to: Module 1 Data Intake.
"""

from enum import StrEnum


class ObservationCategory(StrEnum):
    VITAL_SIGNS = "vital_signs"
    LABORATORY = "laboratory"
    ASSESSMENT = "assessment"


class ObservationSource(StrEnum):
    MANUAL = "manual"
    DEVICE = "device"
    GENERATOR = "generator"
    FHIR_API = "fhir_api"
    PHYSIONET_REPLAY = "physionet_replay"


class ObservationStatus(StrEnum):
    FINAL = "final"
    ENTERED_IN_ERROR = "entered_in_error"


class AllergySeverity(StrEnum):
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"


class AllergyStatus(StrEnum):
    ACTIVE = "active"
    RESOLVED = "resolved"


class GeneratorRunStatus(StrEnum):
    RUNNING = "running"
    FINISHED = "finished"
    STOPPED = "stopped"
    FAILED = "failed"


class Consciousness(StrEnum):
    """ACVPU scale (Figma "Alert and awake?" select)."""

    ALERT = "alert"
    CONFUSED = "confused"
    VOICE = "voice"
    PAIN = "pain"
    UNRESPONSIVE = "unresponsive"
