"""Recommendation classification policy and improvement spec generator (Phase 6-3/6-6).

DEVELOPMENT_PLAN Phase 6 tasks 1-3 and task 7 (:166): the deterministic
recommendation policy (``derive_recommendation``), its draft holder
(``RecommendationDraft``), and the improvement spec Markdown generator
(``generate_improvement_spec_markdown``). Pure policy — no database, no LLM, no
``Settings`` (R-P2); persistence and orchestration are P6-4.
"""

from app.application.recommendation.policy import (
    RecommendationDraft,
    derive_recommendation,
)
from app.application.recommendation.spec_markdown import (
    generate_improvement_spec_markdown,
)

__all__ = [
    "RecommendationDraft",
    "derive_recommendation",
    "generate_improvement_spec_markdown",
]
