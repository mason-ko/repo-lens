"""Evidence domain model (docs/DATA_MODEL.md section 2, Phase 4-1).

Field-for-field correspondence with the design document: ``Evidence``
(DATA_MODEL :72-83 — ``id``, ``analysis_run_id``, ``repository_id``,
``category``, ``source_type``, ``source_path``, ``locator_json``,
``observation``, ``excerpt``, ``content_hash``, ``collected_at``,
``validity_status``). The field list enumerated at :72-83 (and mirrored by
PROJECT_CONTEXT 7.5 decision 2) contains 12 fields; the P4-1 task text
says "13" — the discrepancy is recorded in the P4-1 implementer report
(the :71-83 range spans 13 lines including the ``필드:`` header at :71,
the likely origin of the miscount). ``docs/DATA_MODEL.md`` is not modified
(no-contact path).

Design-contract points materialized here:

- **Consistency rule** (DATA_MODEL :85 — ``analysis_run_id`` and
  ``repository_id`` must refer to the same repository): the model carries
  only the two foreign keys; the runtime consistency guard lives in the
  persistence helper ``issue_evidence`` (7.5 decision 2 — "FKs plus a
  persistence-side guard").
- **Append-only per run**: no unique constraint (DATA_MODEL does not
  specify one — Evidence rows are never upserted).
- **Lookup index** ``(analysis_run_id, category)`` for the 7.5 decision
  10 lookup filters (the fact↔evidence category-level join, decision 3).
- Enum-like columns carry **no CHECK constraints** (P3-1 convention —
  generous schema); the allowed values live here as app-layer constants
  with fast-fail validators.
- ``category`` reuses the analysis domain's ``FACT_CATEGORIES`` validator
  (imported, not copied — the fact↔evidence category vocabulary is one
  set, 7.5 decision 3); ``collected_at`` uses the single project-wide
  clock helper ``utc_now_naive`` (P3-1 cross-domain import precedent).
"""

import json
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.analysis.models import validate_category  # noqa: F401 — re-exported
from app.domain.repositories.models import utc_now_naive
from app.infrastructure.database.base import Base

# DATA_MODEL :76 Evidence.source_type values (PROJECT_CONTEXT 7.5 decision 2).
EVIDENCE_SOURCE_TYPES: frozenset[str] = frozenset(
    {
        "GITHUB_METADATA",
        "GIT_HISTORY",
        "FILE",
        "MANIFEST",
        "STATIC_ANALYSIS",
    }
)

# DATA_MODEL :83 Evidence.validity_status values (7.5 decision 2).
EVIDENCE_VALIDITY_STATUSES: frozenset[str] = frozenset(
    {"VALID", "STALE", "UNAVAILABLE"}
)

# 7.5 decision 8 — excerpt cap: 2 KiB of UTF-8 bytes (DATA_MODEL :80
# "길이 제한"). Oversized input fast-fails; silent truncation is forbidden.
EVIDENCE_EXCERPT_MAX_BYTES = 2048


def validate_source_type(source_type: str) -> None:
    """Fast-fail on a value outside ``EVIDENCE_SOURCE_TYPES`` (ValueError)."""
    if source_type not in EVIDENCE_SOURCE_TYPES:
        raise ValueError(
            f"unknown evidence source type {source_type!r}; expected one of "
            f"{sorted(EVIDENCE_SOURCE_TYPES)}"
        )


def validate_validity_status(status: str) -> None:
    """Fast-fail on a value outside ``EVIDENCE_VALIDITY_STATUSES`` (ValueError)."""
    if status not in EVIDENCE_VALIDITY_STATUSES:
        raise ValueError(
            f"unknown validity status {status!r}; expected one of "
            f"{sorted(EVIDENCE_VALIDITY_STATUSES)}"
        )


def validate_excerpt(excerpt: str | None) -> None:
    """Fast-fail when ``excerpt`` exceeds ``EVIDENCE_EXCERPT_MAX_BYTES`` bytes.

    The cap counts UTF-8 **bytes**, not characters (7.5 decision 8 — 2 KiB);
    a multi-byte character string can exceed the cap while staying under
    it in characters. Like every other enum/cap discipline in this project,
    the check lives at the app layer — the schema itself stays generous.
    """
    if excerpt is not None:
        size = len(excerpt.encode("utf-8"))
        if size > EVIDENCE_EXCERPT_MAX_BYTES:
            raise ValueError(
                f"excerpt exceeds the {EVIDENCE_EXCERPT_MAX_BYTES}-byte cap "
                f"(7.5 decision 8): {size} bytes; oversized excerpts must "
                f"not be silently truncated"
            )


def validate_locator(locator: dict[str, Any] | None) -> None:
    """Fast-fail on a locator that violates the 7.5 decision 8 contract.

    Accepted shapes: ``None`` (nullable) or a JSON-serializable ``dict``.
    A dict carrying ``line_start``/``line_end`` keys must form a valid
    1-based inclusive line range — both keys present, both integers (bool
    rejected), both ``>= 1``, and ``line_start <= line_end``; a partial
    range is an invalid line range and is rejected. A dict without
    line-range keys is accepted as a generic JSON structure (DATA_MODEL
    :78 — "line range, JSON path 등"): decision 8's ordering rule targets
    line-range locators specifically. Non-dict values are rejected — the
    documented locator shapes are JSON objects, and only JSON-serializable
    structures pass the serializability gate. Line numbers are never
    invented (AGENTS.md — source locations come only from analyzer
    evidence), so issuance-side derivation owns the values; this helper
    only rejects invalid shapes.
    """
    if locator is None:
        return
    if not isinstance(locator, dict):
        raise ValueError(  # noqa: TRY004 — P4-1 spec pins ValueError fast-fail
            f"locator must be a JSON object (dict) or None, got {type(locator).__name__}"
        )
    try:
        json.dumps(locator, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"locator must be JSON-serializable: {exc}") from exc

    start = locator.get("line_start")
    end = locator.get("line_end")
    if start is None and end is None:
        return  # generic JSON structure (no line-range keys)
    if start is None or end is None:
        raise ValueError("locator line range requires both line_start and line_end")
    for name, value in (("line_start", start), ("line_end", end)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(  # noqa: TRY004 — P4-1 spec pins ValueError fast-fail
                f"locator {name} must be an integer, got {value!r}"
            )
        if value < 1:
            raise ValueError(f"locator {name} must be 1-based (>= 1), got {value!r}")
    if start > end:
        raise ValueError(f"locator line_start ({start}) must be <= line_end ({end})")


class Evidence(Base):
    """A verifiable grounding row: one claim's source, append-only per run.

    ``analysis_run_id`` and ``repository_id`` must refer to the same
    repository (DATA_MODEL :85) — the runtime consistency guard lives in
    ``issue_evidence`` (persistence side), not here; the model carries
    only the two foreign keys. Evidence IDs are server-side UUID4 (7.5
    decision 4 — DATA_MODEL :181: clients cannot forge or supply them);
    the helper exposes no ``id`` parameter.
    """

    __tablename__ = "evidence"
    __table_args__ = (
        Index(
            "ix_evidence_analysis_run_id_category",
            "analysis_run_id",
            "category",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    analysis_run_id: Mapped[UUID] = mapped_column(ForeignKey("analysis_runs.id"))
    repository_id: Mapped[UUID] = mapped_column(ForeignKey("repositories.id"))
    category: Mapped[str] = mapped_column(String(32))
    source_type: Mapped[str] = mapped_column(String(32))
    source_path: Mapped[str | None] = mapped_column(String(512))
    locator_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    observation: Mapped[str] = mapped_column(Text)
    excerpt: Mapped[str | None] = mapped_column(String(2048))
    content_hash: Mapped[str | None] = mapped_column(String(64))
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
    validity_status: Mapped[str] = mapped_column(String(16), default="VALID")
