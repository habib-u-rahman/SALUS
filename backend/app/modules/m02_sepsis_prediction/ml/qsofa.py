"""Standard quick SOFA (qSOFA) clinical rule, used as the honest baseline
that the main model's hours-of-early-warning is measured against.

qSOFA (Singer et al., JAMA 2016): one point each for
  - respiratory rate >= 22 /min
  - systolic blood pressure <= 100 mmHg
  - altered mentation (anything other than "alert" on the ACVPU scale)
A score of 2 or more flags the patient as at risk of a poor outcome.

Belongs to: Module 2 Sepsis Prediction.
"""

from dataclasses import dataclass

QSOFA_POSITIVE = 2


@dataclass
class QsofaResult:
    score: int
    criteria: list[dict]

    @property
    def positive(self) -> bool:
        return self.score >= QSOFA_POSITIVE


def compute_qsofa_score(
    respiratory_rate: float | None, systolic_bp: float | None, altered_mentation: bool | None
) -> int:
    """1 point each for RR >= 22, systolic BP <= 100, altered mentation.
    A missing value scores 0 for that criterion."""
    score = 0
    if respiratory_rate is not None and respiratory_rate >= 22:
        score += 1
    if systolic_bp is not None and systolic_bp <= 100:
        score += 1
    if altered_mentation:
        score += 1
    return score


def evaluate_qsofa(
    respiratory_rate: float | None, systolic_bp: float | None, consciousness: float | None
) -> QsofaResult:
    """qSOFA with each criterion spelled out, for the reasoning trace.
    `consciousness` is the ACVPU level as a number (0 = alert, see
    measures.py)."""
    altered = consciousness is not None and consciousness > 0
    criteria = [
        {"label": "Respiratory rate ≥ 22 /min", "value": respiratory_rate,
         "met": respiratory_rate is not None and respiratory_rate >= 22},
        {"label": "Systolic BP ≤ 100 mmHg", "value": systolic_bp,
         "met": systolic_bp is not None and systolic_bp <= 100},
        {"label": "Altered mentation (not fully alert)", "value": consciousness, "met": altered},
    ]
    return QsofaResult(
        score=compute_qsofa_score(respiratory_rate, systolic_bp, altered), criteria=criteria
    )
