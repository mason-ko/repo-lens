"""Comparison domain (docs/DATA_MODEL.md section 2, materialized by Phase 8-1)."""

from app.domain.comparison.models import (
    RELATION_TYPES,
    RepositoryRelation,
    validate_relation_type,
)

__all__ = [
    "RELATION_TYPES",
    "RepositoryRelation",
    "validate_relation_type",
]
