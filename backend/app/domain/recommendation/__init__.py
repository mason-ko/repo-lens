"""Recommendation domain (docs/DATA_MODEL.md section 2, materialized by Phase 6-1)."""

from app.domain.recommendation.models import (
    RECOMMENDATION_CONFIDENCE_LABELS,
    RECOMMENDED_CATEGORIES,
    Recommendation,
    UserDecision,
    validate_recommendation_confidence,
    validate_recommended_category,
)

__all__ = [
    "RECOMMENDATION_CONFIDENCE_LABELS",
    "RECOMMENDED_CATEGORIES",
    "Recommendation",
    "UserDecision",
    "validate_recommendation_confidence",
    "validate_recommended_category",
]
