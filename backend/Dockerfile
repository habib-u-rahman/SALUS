# Container image for the backend API: installs Tesseract (for prescription
# OCR) and the Python dependencies, then runs uvicorn.
# Belongs to: shared infrastructure (backend deployment).

FROM python:3.13-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements/ requirements/
# base.txt runs everything built so far. Add requirements/ai.txt once the
# trained LSTM (PyTorch) and the agent/assistant modules are in use.
RUN pip install --no-cache-dir -r requirements/base.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
