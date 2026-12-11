"""Demo medicine-photo recognizer: runs Tesseract OCR (if pytesseract and
the tesseract binary are both available) and matches the words it finds
against the Pakistani brand table (Module 4's services/pk_brands.py).
If Tesseract isn't installed, or OCR finds nothing that matches a known
brand, this returns [] - the caller (Module 7's scan upload endpoint)
then marks the scan needs_manual_entry instead of guessing.

This is intentionally simple: Module 3's real recognizer (a CNN trained
on Pillbox/handwriting) replaces this entirely later, behind the same
Recognizer interface - nothing calling get_recognizer() needs to change.

Belongs to: Module 3 Prescription & Medicine Recognition (minimum slice
for Module 7 Patient Portal).
"""

import logging
import re

from app.modules.m03_prescription_recognition.vision.recognizer import Candidate
from app.modules.m04_riskbridge.services import pk_brands

logger = logging.getLogger(__name__)

_WORD_RE = re.compile(r"[A-Za-z]{3,}")


class DemoRecognizer:
    def recognize(self, image_path: str, kind: str) -> list[Candidate]:  # noqa: ARG002 - kind unused by this simple matcher
        text = self._run_ocr(image_path)
        if not text:
            return []

        candidates: list[Candidate] = []
        seen_brands: set[str] = set()
        for word in _WORD_RE.findall(text):
            exact = pk_brands.get(word)
            if exact is not None:
                entry, confidence = exact, 0.9
            else:
                matches = pk_brands.search(word, limit=1)
                if not matches:
                    continue
                entry, confidence = matches[0], 0.55

            if entry.brand_name in seen_brands:
                continue
            seen_brands.add(entry.brand_name)
            candidates.append(
                Candidate(
                    brand=entry.brand_name, generic=entry.generic_name, strength=entry.strength,
                    form=entry.form, frequency=None, confidence=confidence,
                )
            )

        candidates.sort(key=lambda c: c.confidence, reverse=True)
        return candidates[:5]

    def _run_ocr(self, image_path: str) -> str:
        try:
            import pytesseract
            from PIL import Image
        except ImportError:
            logger.info("pytesseract/Pillow not available - demo recognizer returning no candidates")
            return ""

        try:
            with Image.open(image_path) as image:
                return pytesseract.image_to_string(image)
        except Exception:  # noqa: BLE001 - a bad image or missing tesseract binary must never 500 the upload
            logger.exception("OCR failed for %s", image_path)
            return ""
