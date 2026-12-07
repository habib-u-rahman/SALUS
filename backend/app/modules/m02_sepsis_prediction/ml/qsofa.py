"""Standard quick SOFA (qSOFA) clinical rule, used as the honest baseline
that the LSTM model's hours-of-early-warning is measured against.

Belongs to: Module 2 Sepsis Prediction.
"""


def compute_qsofa_score(respiratory_rate: float, systolic_bp: float, altered_mentation: bool) -> int:
    """TODO: 1 point each for RR >= 22, systolic BP <= 100, altered
    mentation. Score >= 2 flags the patient at risk."""
