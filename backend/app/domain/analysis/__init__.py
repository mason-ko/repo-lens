"""Analysis domain (docs/DATA_MODEL.md section 2, materialized by Phase 3-1)."""

from app.domain.analysis.models import (
    ANALYZER_VERSION,
    EVALUATION_SCHEMA_VERSION,
    FACT_AVAILABILITY,
    FACT_CATEGORIES,
    FACT_SOURCE_TYPES,
    RUN_STATUSES,
    TERMINAL_RUN_STATUSES,
    AnalysisRun,
    RepositoryFact,
    validate_availability,
    validate_category,
    validate_source_type,
)

__all__ = [
    "ANALYZER_VERSION",
    "EVALUATION_SCHEMA_VERSION",
    "FACT_AVAILABILITY",
    "FACT_CATEGORIES",
    "FACT_SOURCE_TYPES",
    "RUN_STATUSES",
    "TERMINAL_RUN_STATUSES",
    "AnalysisRun",
    "RepositoryFact",
    "validate_availability",
    "validate_category",
    "validate_source_type",
]
