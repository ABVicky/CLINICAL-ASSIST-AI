"""Optional Advanced Research Module: Confidence Calibration & Selective Prediction.

Implements:
- Temperature-scaled confidence calibration on held-out validation data
- Precision-versus-coverage curve
- Selective abstention when calibrated confidence < threshold

Note: Raw model self-reported confidence is never treated as a calibrated probability.
"""

from __future__ import annotations

import math
from typing import Any


def fit_temperature_scaler(logits_or_scores: list[float], labels: list[int]) -> float:
    """Fit a scalar temperature T > 0 using grid search on validation negative log-likelihood."""
    if not logits_or_scores or len(logits_or_scores) != len(labels):
        return 1.0

    best_t = 1.0
    best_nll = float("inf")
    for t_candidate in [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0]:
        nll = 0.0
        for score, y in zip(logits_or_scores, labels):
            # Convert confidence score in (0, 1) to logit, scale by T, map back via sigmoid
            clipped = min(max(score, 1e-4), 1.0 - 1e-4)
            logit = math.log(clipped / (1.0 - clipped))
            prob = 1.0 / (1.0 + math.exp(-logit / t_candidate))
            prob = min(max(prob, 1e-6), 1.0 - 1e-6)
            nll -= y * math.log(prob) + (1 - y) * math.log(1.0 - prob)
        if nll < best_nll:
            best_nll = nll
            best_t = t_candidate
    return best_t


def apply_temperature_calibration(raw_score: float, temperature: float) -> float:
    clipped = min(max(raw_score, 1e-4), 1.0 - 1e-4)
    logit = math.log(clipped / (1.0 - clipped))
    return round(1.0 / (1.0 + math.exp(-logit / max(temperature, 1e-3))), 4)


def precision_coverage_curve(
    calibrated_confidences: list[float],
    correctness: list[int],
    thresholds: list[float] | None = None,
) -> list[dict[str, Any]]:
    """Compute precision-vs-coverage points across confidence abstention thresholds."""
    if not calibrated_confidences or len(calibrated_confidences) != len(correctness):
        return []
    if thresholds is None:
        thresholds = [0.0, 0.3, 0.5, 0.6, 0.7, 0.8, 0.9]

    n = len(calibrated_confidences)
    curve: list[dict[str, Any]] = []
    for thr in thresholds:
        accepted = [(c, y) for c, y in zip(calibrated_confidences, correctness) if c >= thr]
        coverage = round(len(accepted) / n, 4) if n else 0.0
        precision = round(sum(y for _, y in accepted) / len(accepted), 4) if accepted else 1.0
        curve.append(
            {
                "threshold": thr,
                "coverage": coverage,
                "precision": precision,
                "accepted_count": len(accepted),
                "abstained_count": n - len(accepted),
            }
        )
    return curve
