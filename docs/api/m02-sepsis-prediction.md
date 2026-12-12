# Module 2: Sepsis Prediction Engine

| Method | Path | Roles | Purpose |
|---|---|---|---|
| GET | `/predictions/model` | any signed-in user | Active model (`lstm` or `salus_ews`), version, window, current alert threshold |
| GET | `/predictions/patients/{id}/latest` | doctor, nurse | Latest score with its contributions (factors, trends, qSOFA criteria, missing data) |
| POST | `/predictions/patients/{id}/rescore` | doctor | Score again from stored readings (e.g. after a threshold change) |
| GET | `/dashboard/patients/{id}/risk-history?hours=12` | doctor, nurse | Scores over time (chart) |
| GET | `/dashboard/patients/{id}/early-warning` | doctor, nurse | First time the model crossed the threshold vs first positive qSOFA (≥ 2) and first high NEWS2 (≥ 7), with the lead in hours |

## Scorers

Both produce a risk in 0-1 with a confidence and an explanation; every
score is stored in `predictions` together with the qSOFA and NEWS2
baselines computed on the same readings.

- **LSTM** (main model): trained by `ml/sepsis/train_lstm.py` on PhysioNet
  2019, loaded from `backend/models_store/sepsis_lstm.pt` when present.
  Input: 6 hourly steps × 11 features (HR, O2Sat, Temp, SBP, DBP, Resp,
  Lactate, WBC, Creatinine, Platelets, Bilirubin), forward-filled and
  normalised exactly as in training.
- **SALUS Early Warning Score** (used until the LSTM weights are present):
  logistic score over NEWS2, qSOFA, SIRS (≥ 2 criteria), Sepsis-3 / SOFA
  lab thresholds, 2-hour trends, and drift from the patient's own baseline.
  Weights are set by hand from these published criteria, not learned.
- **Baselines**: qSOFA and NEWS2 on every score; gradient boosting from
  `ml/sepsis/train_baselines.py` (`sepsis_gb.joblib`).

Confidence = data completeness (6 key vitals fresh within 2 h, 3 key labs
within 12 h) × how decisive the score is.

## Evaluation (`ml/sepsis/evaluate.py`)

On held-out patients: AUROC, sensitivity, specificity, precision, alerts
per 100 patient-hours, and hours of early warning over qSOFA for septic
patients. Results are written to `models_store/evaluation.json`.
