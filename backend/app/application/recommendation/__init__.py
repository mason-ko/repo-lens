"""Recommendation classification policy (Phase 6-3).

DEVELOPMENT_PLAN Phase 6 tasks 1-3: the deterministic recommendation
policy (``derive_recommendation``) and its draft holder
(``RecommendationDraft``). Pure policy — no database, no LLM, no
``Settings`` (R-P2); persistence and orchestration are P6-4.
"""

from app.application.recommendation.policy import (
    RecommendationDraft,
    derive_recommendation,
)

__all__ = [
    "RecommendationDraft",
    "derive_recommendation",
]
