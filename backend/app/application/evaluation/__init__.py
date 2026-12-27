"""Evaluation context builder and prompt management (Phase 5-2).

DEVELOPMENT_PLAN Phase 5 tasks 4-5: the bounded structured JSON context the
LLM evaluates (``build_evaluation_context``) and the prompt templates plus
``PROMPT_VERSION`` recorded on ``AnalysisRun.prompt_version``
(``build_evaluation_messages``). The strict output schema (task 6) and
Evidence-ID reference validation (task 7) arrive in a later Phase 5 task.
"""

from app.application.evaluation.context import build_evaluation_context
from app.application.evaluation.limits import MAX_EVIDENCE_ITEMS, MAX_FACTS_PER_CATEGORY
from app.application.evaluation.prompts import (
    EVALUATION_SYSTEM_PROMPT,
    EVALUATION_USER_PROMPT_TEMPLATE,
    PROMPT_VERSION,
    build_evaluation_messages,
)

__all__ = [
    "EVALUATION_SYSTEM_PROMPT",
    "EVALUATION_USER_PROMPT_TEMPLATE",
    "MAX_EVIDENCE_ITEMS",
    "MAX_FACTS_PER_CATEGORY",
    "PROMPT_VERSION",
    "build_evaluation_context",
    "build_evaluation_messages",
]
