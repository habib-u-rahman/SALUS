"""Trains the gradient boosting baseline used for honest comparison against
the LSTM. The qSOFA rule needs no training (see evaluate.py).

Belongs to: Module 2 Sepsis Prediction (training side; mirrors
backend/app/modules/m02_sepsis_prediction/ml/baselines.py).
"""


def train_gradient_boosting(train_data):
    """TODO: scikit-learn gradient boosting classifier."""


def export_weights(model, path):
    """TODO: save trained model to path for copying into backend/models_store/."""


if __name__ == "__main__":
    pass
