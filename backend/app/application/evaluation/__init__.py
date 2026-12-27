"""Evaluation context builder, prompt management, output validation, execution.

DEVELOPMENT_PLAN Phase 5 tasks 4-10: the bounded structured JSON context the
LLM evaluates (``build_evaluation_context``) and the prompt templates plus
``PROMPT_VERSION`` recorded on ``AnalysisRun.prompt_version``
(``build_evaluation_messages``) from Phase 5-2, the strict Pydantic output
schema (``EvaluationCriterion``/``EvaluationResult``, task 6) and the
Evidence-ID reference validation (``validate_evidence_references``/
``validate_evaluation_result``, task 7) from Phase 5-3, plus the evaluation
execution orchestration (``execute_evaluation`` and the deferred-judgement /
limitations helpers, tasks 8-10) from Phase 5-4.
"""

from app.application.evaluation.context import build_evaluation_context
from app.application.evaluation.execution import (
    EvaluationExecutionError,
    execute_evaluation,
    get_limitations_summary,
    get_missing_information_summary,
    has_deferred_judgement,
)
from app.application.evaluation.limits import MAX_EVIDENCE_ITEMS, MAX_FACTS_PER_CATEGORY
from app.application.evaluation.prompts import (
    EVALUATION_SYSTEM_PROMPT,
    EVALUATION_USER_PROMPT_TEMPLATE,
    PROMPT_VERSION,
    build_evaluation_messages,
)
from app.application.evaluation.schemas import EvaluationCriterion, EvaluationResult
from app.application.evaluation.validation import (
    EvidenceValidationError,
    validate_evaluation_result,
    validate_evidence_references,
)

__all__ = [
    "EVALUATION_SYSTEM_PROMPT",
    "EVALUATION_USER_PROMPT_TEMPLATE",
    "MAX_EVIDENCE_ITEMS",
    "MAX_FACTS_PER_CATEGORY",
    "PROMPT_VERSION",
    "EvaluationCriterion",
    "EvaluationExecutionError",
    "EvaluationResult",
    "EvidenceValidationError",
    "build_evaluation_context",
    "build_evaluation_messages",
    "execute_evaluation",
    "get_limitations_summary",
    "get_missing_information_summary",
    "has_deferred_judgement",
    "validate_evaluation_result",
    "validate_evidence_references",
]
