"""DemoRecognizer: no candidates when OCR is unavailable (this venv has
no Tesseract installed), and brand matching against OCR text otherwise.

Belongs to: Module 3 Prescription & Medicine Recognition (minimum slice
for Module 7 Patient Portal).
"""

from app.modules.m03_prescription_recognition.vision.demo_recognizer import DemoRecognizer


def test_recognize_returns_empty_without_tesseract(tmp_path):
    """Tesseract is not installed in this environment, so the real
    _run_ocr() path returns "" and recognize() must degrade to []
    rather than raising - this is exactly the needs_manual_entry path
    Module 7's scan upload relies on."""
    image_path = tmp_path / "box.png"
    image_path.write_bytes(b"not a real image")

    assert DemoRecognizer().recognize(str(image_path), "box_or_strip") == []


def test_recognize_matches_known_brand_from_ocr_text(monkeypatch):
    recognizer = DemoRecognizer()
    monkeypatch.setattr(recognizer, "_run_ocr", lambda image_path: "PANADOL 500mg tablet")

    candidates = recognizer.recognize("irrelevant.png", "box_or_strip")

    assert len(candidates) == 1
    assert candidates[0].brand == "Panadol"
    assert candidates[0].confidence == 0.9


def test_recognize_fuzzy_matches_a_typo(monkeypatch):
    recognizer = DemoRecognizer()
    monkeypatch.setattr(recognizer, "_run_ocr", lambda image_path: "PANADOLL caplets")

    candidates = recognizer.recognize("irrelevant.png", "box_or_strip")

    assert any(c.brand == "Panadol" for c in candidates)
    assert all(c.confidence < 0.9 for c in candidates if c.brand == "Panadol")


def test_recognize_ignores_unmatched_words(monkeypatch):
    recognizer = DemoRecognizer()
    monkeypatch.setattr(recognizer, "_run_ocr", lambda image_path: "xyzxyz qqqqqq")

    assert recognizer.recognize("irrelevant.png", "box_or_strip") == []


def test_recognize_deduplicates_and_caps_at_five(monkeypatch):
    recognizer = DemoRecognizer()
    monkeypatch.setattr(
        recognizer, "_run_ocr",
        lambda image_path: "panadol panadol brufen disprin glucophage risek concor norvasc augmentin",
    )

    candidates = recognizer.recognize("irrelevant.png", "box_or_strip")

    brands = [c.brand for c in candidates]
    assert len(candidates) <= 5
    assert len(brands) == len(set(brands))
