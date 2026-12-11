# data/

Small reference tables the backend reads at runtime. This is **not**
where training datasets or patient data live.

| File | Purpose | Used by |
|---|---|---|
| `pk_brand_map.csv` | Pakistani brand name -> generic ingredient / RxNorm mapping, built by the team (~40 common brands, demo list - verify against DRAP before real use) | Module 4 RiskBridge (`services/pk_brands.py`) |
| `interactions_demo.csv` | ~12 hand-curated oral drug-drug interaction pairs with plain-language explanations and DailyMed links. RxNav's interaction API was discontinued 2 Jan 2024, so this is the interim source behind `InteractionProvider` until Module 4 wires in real DDInter data | Module 4 RiskBridge (`services/interactions.py`), Module 7 Patient Portal (`recheck_patient_medicines`) |

## What does NOT go here

- Raw training datasets (PhysioNet 2019, Pillbox, IAM Handwriting) - these
  are downloaded directly inside the Kaggle notebooks under `ml/`, not
  committed to this repo (`data/raw/` is git-ignored if you stage
  anything there locally).
- Trained model weights - those go in `backend/models_store/` (also
  git-ignored).
- Any real patient data - SALUS only ever uses simulated/demo data (see
  `backend/app/modules/m01_data_intake/generator/`).
