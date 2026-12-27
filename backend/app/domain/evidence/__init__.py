"""Evidence domain (docs/DATA_MODEL.md section 2, materialized by Phase 4-1)."""

from app.domain.evidence.models import (
    EVIDENCE_EXCERPT_MAX_BYTES,
    EVIDENCE_SOURCE_TYPES,
    EVIDENCE_VALIDITY_STATUSES,
    Evidence,
    validate_category,
    validate_excerpt,
    validate_locator,
    validate_source_type,
    validate_validity_status,
)

__all__ = [
    "EVIDENCE_EXCERPT_MAX_BYTES",
    "EVIDENCE_SOURCE_TYPES",
    "EVIDENCE_VALIDITY_STATUSES",
    "Evidence",
    "validate_category",
    "validate_excerpt",
    "validate_locator",
    "validate_source_type",
    "validate_validity_status",
]
