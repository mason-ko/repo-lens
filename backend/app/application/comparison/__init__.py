"""Deterministic comparison policy (Phase 8-2, wave tasks 1-3).

Pure deterministic comparison over two runs' persisted Fact and Evidence
rows (R-82.1): no LLM, no database, no persistence, no logging. The
dimension algorithms, the honest-skip taxonomy, and the evidence-citation
rules are materialized in ``policy.py``; the package layout mirrors the
``application/recommendation`` precedent (P6-3). Persistence and
orchestration are P8-4; the LLM semantic dimension is P8-3.
"""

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

__all__ = [
    "SKIP_NO_CITABLE_EVIDENCE",
    "SKIP_NO_PRESENT_FACTS",
    "SKIP_NO_USABLE_SIGNALS",
    "SKIP_UNPARSEABLE_VALUES",
    "ComparisonDimensionResult",
    "ComparisonSkip",
    "SubSignalReport",
    "compare_runs",
]
