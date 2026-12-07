"""Trains the medicine box/tablet image classifier on the NLM Pillbox
dataset (transfer learning on a CNN).

Belongs to: Module 3 Prescription & Medicine Recognition (training side;
mirrors backend/app/modules/m03_prescription_recognition/vision/pill_recognizer.py).
"""


def load_pillbox_dataset():
    """TODO: load and split the Pillbox images."""


def build_model():
    """TODO: CNN with transfer learning (e.g. a small ResNet backbone)."""


def train(model, train_data, val_data):
    """TODO: training loop."""


def export_weights(model, path):
    """TODO: save trained weights to path for copying into backend/models_store/."""


if __name__ == "__main__":
    pass
