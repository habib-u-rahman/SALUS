"""The interface every medicine-photo recognizer implements, so Module 7's
scan upload endpoint and Module 3's real recognizer (Alishba's CNN/OCR)
are decoupled - only settings.RECOGNIZER decides which one runs.

Belongs to: Module 3 Prescription & Medicine Recognition (minimum slice
for Module 7 Patient Portal).
"""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Candidate:
    """One candidate medicine read from a photo - never saved as a
    medicine on its own; Figma 12 "Check details" always needs the
    patient to confirm before POST /portal/medicines creates anything."""

    brand: str
    generic: str
    strength: str | None
    form: str | None
    frequency: str | None
    confidence: float  # 0.0-1.0


class Recognizer(Protocol):
    def recognize(self, image_path: str, kind: str) -> list[Candidate]:
        """kind is "box_or_strip" or "prescription" (ScanKind). Returns []
        when nothing could be read/matched - the caller then marks the
        scan needs_manual_entry rather than guessing."""
        ...


def get_recognizer() -> Recognizer:
    from app.core.config import settings

    if settings.RECOGNIZER == "demo":
        from app.modules.m03_prescription_recognition.vision.demo_recognizer import DemoRecognizer

        return DemoRecognizer()
    raise ValueError(f"Unknown RECOGNIZER setting: {settings.RECOGNIZER!r}")
