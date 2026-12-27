"""Deterministic comparison policy + LLM semantic comparison (Phase 8-2/8-3).

Phase 8-2 (wave tasks 1-3): the deterministic pure policy over two runs'
persisted Fact and Evidence rows (``policy.py`` - no LLM, no database, no
persistence, no logging). Phase 8-3 (wave tasks 4-5): the LLM semantic
layer for the ``PURPOSE_SIMILARITY`` dimension - the bounded context
(``context.py``), the fixed prompt templates + ``COMPARISON_PROMPT_VERSION``
(``prompts.py``), the strict single-dimension output schema
(``schemas.py``), the pair-aware Evidence-reference validation
(``validation.py``), and the execution orchestration with the grounding
precondition + skip vocabulary (``execution.py``). The package layout
mirrors the ``application/recommendation`` and ``application/evaluation``
precedents; persistence and orchestration are P8-4.
"""

from app.application.comparison.context import build_comparison_context
from app.application.comparison.execution import (
    PURPOSE_RELATION_TYPE,
    SKIP_DEFERRED_JUDGEMENT,
    ComparisonSemanticError,
    execute_purpose_comparison,
    is_deferred_judgement,
    purpose_grounding,
)
from app.application.comparison.policy import (
    SKIP_NO_CITABLE_EVIDENCE,
    SKIP_NO_PRESENT_FACTS,
    SKIP_NO_USABLE_SIGNALS,
    SKIP_UNPARSEABLE_VALUES,
    ComparisonDimensionResult,
    ComparisonSkip,
    SubSignalReport,
    compare_runs,
)
from app.application.comparison.prompts import (
    COMPARISON_PROMPT_VERSION,
    COMPARISON_SYSTEM_PROMPT,
    COMPARISON_USER_PROMPT_TEMPLATE,
    build_comparison_messages,
)
from app.application.comparison.schemas import PurposeSimilarityResult
from app.application.comparison.validation import (
    SIDE_A,
    SIDE_B,
    ComparisonEvidenceValidationError,
    validate_purpose_result,
)

__all__ = [
    "COMPARISON_PROMPT_VERSION",
    "COMPARISON_SYSTEM_PROMPT",
    "COMPARISON_USER_PROMPT_TEMPLATE",
    "PURPOSE_RELATION_TYPE",
    "SIDE_A",
    "SIDE_B",
    "SKIP_DEFERRED_JUDGEMENT",
    "SKIP_NO_CITABLE_EVIDENCE",
    "SKIP_NO_PRESENT_FACTS",
    "SKIP_NO_USABLE_SIGNALS",
    "SKIP_UNPARSEABLE_VALUES",
    "ComparisonDimensionResult",
    "ComparisonEvidenceValidationError",
    "ComparisonSemanticError",
    "ComparisonSkip",
    "PurposeSimilarityResult",
    "SubSignalReport",
    "build_comparison_context",
    "build_comparison_messages",
    "compare_runs",
    "execute_purpose_comparison",
    "is_deferred_judgement",
    "purpose_grounding",
    "validate_purpose_result",
]
