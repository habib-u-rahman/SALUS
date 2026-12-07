# ml/sepsis

LSTM sepsis risk model, trained on the PhysioNet 2019 Sepsis Challenge
dataset, plus the gradient boosting and qSOFA baselines it's compared
against (Module 2 Sepsis Prediction).

| File | Purpose |
|---|---|
| `train_lstm.py` | Trains the main LSTM model |
| `train_baselines.py` | Trains the gradient boosting baseline |
| `evaluate.py` | Sensitivity/specificity/AUC + hours-of-early-warning vs. qSOFA |

Run on Kaggle (GPU). See `../README.md` for why, and where the trained
weights go.
