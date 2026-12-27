"""Evaluation domain (docs/DATA_MODEL.md section 2, materialized by Phase 5-5)."""

from app.domain.evaluation.models import (
    EVALUATION_CONFIDENCE_LABELS,
    Evaluation,
    validate_confidence_label,
)

__all__ = [
    "EVALUATION_CONFIDENCE_LABELS",
    "Evaluation",
    "validate_confidence_label",
]
