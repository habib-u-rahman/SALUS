"""Trains the CNN that supports Tesseract OCR on doctors' handwriting,
using the IAM Handwriting Database.

Belongs to: Module 3 Prescription & Medicine Recognition (training side;
mirrors backend/app/modules/m03_prescription_recognition/vision/prescription_ocr.py).
"""


def load_iam_dataset():
    """TODO: load the IAM Handwriting Database."""


def build_model():
    """TODO: CNN architecture for handwriting feature extraction."""


def train(model, train_data, val_data):
    """TODO: training loop."""


def export_weights(model, path):
    """TODO: save trained weights to path for copying into backend/models_store/."""


if __name__ == "__main__":
    pass
