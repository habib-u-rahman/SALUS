# ml/

Training code and notebooks for SALUS's two learned models. This code is
**not** imported by the backend at request time - training runs
separately (on Kaggle, see below), and only the resulting trained weight
files are copied into `backend/models_store/`, where
`app/modules/m02_sepsis_prediction/ml/sepsis_model.py` and
`app/modules/m03_prescription_recognition/vision/*` load them from.

## Layout

| Folder | Produces | Used by |
|---|---|---|
| `sepsis/` | LSTM sepsis risk model + gradient boosting / qSOFA baselines, trained on the PhysioNet 2019 Sepsis Challenge dataset | Module 2 Sepsis Prediction |
| `vision/` | Handwriting OCR CNN + Pillbox-trained pill/box classifier | Module 3 Prescription & Medicine Recognition |
| `notebooks/` | Exploration and experiments (not part of the trained pipeline) | - |

## Why training happens on Kaggle, not locally

Model training needs a GPU; the three team laptops don't have one, and
the deployed backend only needs to run inference on CPU. So:

1. Open the relevant script/notebook in a **Kaggle Notebook** (free GPU).
2. Train, evaluate, and export the weight file(s).
3. Download the weights and copy them into `backend/models_store/`
   (git-ignored - never commit trained weights or raw datasets).
4. The backend loads whatever is in `backend/models_store/` at startup;
   no retraining happens inside the running app.

## Setup

```
pip install -r requirements-ml.txt
```
