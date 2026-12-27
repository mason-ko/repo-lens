"""FactCandidate output contract and shared detector vocabulary (Phase 3-3).

The Static Analysis detectors (docs/DEVELOPMENT_PLAN.md Phase 3 tasks 4-9)
are pure collectors: each returns a list of :class:`FactCandidate` structures
that P3-4 assembles and persists (``upsert_fact`` stores ``value`` as
``value_json``). This module pins the contract shape and the shared error
vocabulary; the detectors own their fact keys and parsing.

Availability discipline (docs/PROJECT_CONTEXT.md section 7.4 decision 3):
``ABSENT`` means definitive non-existence after a completed scan; ``UNKNOWN``
means a collection failure, a limit, an unsupported ecosystem, or a truncated
scan — a failure is never mapped to ``ABSENT``. ``NOT_APPLICABLE`` means the
fact does not apply to this repository (e.g. git facts for an empty
repository).

Per-detector isolation (section 7.4 decision 6 discipline, detector-internal
defense owned by this task): an unexpected exception inside a detector is
reduced to that detector's facts as ``UNKNOWN`` plus a recorded error kind,
and never affects the other detectors. Detector functions therefore never
raise; orchestration, logging and persistence belong to P3-4.
"""

from dataclasses import dataclass
from typing import Final

from app.domain.analysis.models import (
    FACT_AVAILABILITY,
    FACT_CATEGORIES,
    FACT_SOURCE_TYPES,
    validate_availability,
    validate_category,
    validate_source_type,
)

# Availability literals mirroring FACT_AVAILABILITY (P3-1). Pinned by
# tests/test_detectors_isolation.py so the two never drift apart.
PRESENT: Final = "PRESENT"
ABSENT: Final = "ABSENT"
UNKNOWN: Final = "UNKNOWN"
NOT_APPLICABLE: Final = "NOT_APPLICABLE"

# Source-type literals mirroring FACT_SOURCE_TYPES (P3-1). Per-category
# mapping rule (worker decision, recorded in the P3-3 report):
# - manifest/dependencies facts -> MANIFEST
# - documentation/testing/ci facts -> FILE (tree paths)
# - git facts -> GIT_HISTORY
MANIFEST_SOURCE: Final = "MANIFEST"
FILE_SOURCE: Final = "FILE"
GIT_HISTORY_SOURCE: Final = "GIT_HISTORY"

# ``FactCandidate.value["errors"]`` entry kinds. A recorded error is a
# collection fact: it explains an UNKNOWN (or annotates a PRESENT fact) and
# is never a negative fact (PROJECT_CONTEXT 7.4 decision 3).
ERROR_PARSE_FAILED: Final = "parse_failed"
ERROR_TEXT_PARSE_FAILED: Final = "text_parse_failed"
ERROR_INSTALL_REQUIRES_NOT_FOUND: Final = "install_requires_not_found"
ERROR_NO_PROJECT_SECTION: Final = "no_project_section"
ERROR_ENCODING_FAILED: Final = "encoding_failed"
ERROR_CONTENT_UNAVAILABLE: Final = "content_unavailable"
ERROR_READ_FAILED: Final = "read_failed"
ERROR_UNSAFE_PATH: Final = "unsafe_path"
ERROR_SCAN_TRUNCATED: Final = "scan_truncated"
ERROR_UNEXPECTED: Final = "unexpected_error"
ERROR_MERGE_CONFLICT: Final = "manifest_merge_conflict"
ERROR_GIT_NOT_FOUND: Final = "git_not_found"
ERROR_GIT_TIMEOUT: Final = "git_timeout"
ERROR_GIT_COMMAND_FAILED: Final = "git_command_failed"
ERROR_GIT_NOT_A_REPOSITORY: Final = "not_a_repository"
ERROR_GIT_INVALID_HEAD_SHA: Final = "invalid_head_sha"
ERROR_GIT_MALFORMED_OUTPUT: Final = "malformed_git_output"


@dataclass(frozen=True, slots=True)
class FactCandidate:
    """One collected fact, validated against the P3-1 domain constants.

    Attributes:
        category: one of the nine ``FACT_CATEGORIES`` (P3-1).
        fact_key: deterministic module-constant string (e.g. ``"readme"``,
            ``"dependencies.package_json"``).
        value: JSON-serializable structure stored by ``upsert_fact`` as
            ``value_json``. May carry an ``"errors"`` list of
            ``{"kind": str, "detail": str?}`` entries and a ``"partial"``
            boolean when a truncated scan limited the collection.
        availability: one of ``FACT_AVAILABILITY`` — a collection failure is
            never ``ABSENT`` (PROJECT_CONTEXT 7.4 decision 3).
        source_type: one of ``FACT_SOURCE_TYPES``.

    Raises:
        ValueError: category/availability/source_type outside the P3-1
            constant sets (fast-fail, P1-1 upsert convention).
    """

    category: str
    fact_key: str
    value: dict
    availability: str
    source_type: str

    def __post_init__(self) -> None:
        validate_category(self.category)
        validate_availability(self.availability)
        validate_source_type(self.source_type)


def error_entry(kind: str, detail: str | None = None) -> dict:
    """Build one ``value["errors"]`` entry; ``detail`` is optional."""
    entry: dict = {"kind": kind}
    if detail is not None:
        entry["detail"] = detail
    return entry


def unknown_value(*errors: dict, partial: bool = False) -> dict:
    """Value shape for an ``UNKNOWN`` fact: recorded errors, optional partial."""
    value: dict = {"errors": list(errors)}
    if partial:
        value["partial"] = True
    return value


def presence_value(paths: list[str], *, partial: bool = False) -> dict:
    """Value shape for tree-matched presence facts: sorted relative POSIX paths."""
    value: dict = {"paths": sorted(paths)}
    if partial:
        value["partial"] = True
    return value


def truncated_scan_error() -> dict:
    """The recorded error for a determination limited by a truncated scan."""
    return error_entry(ERROR_SCAN_TRUNCATED)


__all__ = [
    "ABSENT",
    "ERROR_CONTENT_UNAVAILABLE",
    "ERROR_ENCODING_FAILED",
    "ERROR_GIT_COMMAND_FAILED",
    "ERROR_GIT_INVALID_HEAD_SHA",
    "ERROR_GIT_MALFORMED_OUTPUT",
    "ERROR_GIT_NOT_A_REPOSITORY",
    "ERROR_GIT_NOT_FOUND",
    "ERROR_GIT_TIMEOUT",
    "ERROR_INSTALL_REQUIRES_NOT_FOUND",
    "ERROR_MERGE_CONFLICT",
    "ERROR_NO_PROJECT_SECTION",
    "ERROR_PARSE_FAILED",
    "ERROR_READ_FAILED",
    "ERROR_SCAN_TRUNCATED",
    "ERROR_TEXT_PARSE_FAILED",
    "ERROR_UNEXPECTED",
    "ERROR_UNSAFE_PATH",
    "FACT_AVAILABILITY",
    "FACT_CATEGORIES",
    "FACT_SOURCE_TYPES",
    "FILE_SOURCE",
    "GIT_HISTORY_SOURCE",
    "MANIFEST_SOURCE",
    "NOT_APPLICABLE",
    "PRESENT",
    "UNKNOWN",
    "FactCandidate",
    "error_entry",
    "presence_value",
    "truncated_scan_error",
    "unknown_value",
]
