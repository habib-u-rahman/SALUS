"""Evaluates the LSTM against the gradient boosting and qSOFA baselines:
sensitivity, specificity, precision, recall, AUC, and hours of early
warning before qSOFA would have fired.

Belongs to: Module 2 Sepsis Prediction (training side).
"""


def evaluate_model(model, test_data):
    """TODO: compute sensitivity/specificity/precision/recall/AUC."""


def hours_of_early_warning(model_predictions, qsofa_predictions, labels):
    """TODO: the key clinical measure - how many hours earlier the model
    would have flagged a true sepsis case compared to qSOFA."""


if __name__ == "__main__":
    pass
