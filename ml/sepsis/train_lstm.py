"""Trains the LSTM sepsis risk model on the PhysioNet 2019 Sepsis
Challenge dataset. Run on Kaggle (GPU); exports weights for
backend/models_store/.

Belongs to: Module 2 Sepsis Prediction (training side; mirrors
backend/app/modules/m02_sepsis_prediction/ml/sepsis_model.py, which loads
the resulting weights for inference).
"""


def load_dataset():
    """TODO: load PhysioNet 2019 Sepsis Challenge data, keep time order."""


def build_model():
    """TODO: PyTorch LSTM architecture."""


def train(model, train_data, val_data):
    """TODO: training loop with class-imbalance handling (weighted loss or resampling)."""


def export_weights(model, path):
    """TODO: save trained weights to path for copying into backend/models_store/."""


if __name__ == "__main__":
    pass
