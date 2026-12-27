"""Evidence persistence helpers (Phase 4-1).

Thin application-layer helpers over the evidence domain model
(``app.domain.evidence.models``): ``issue_evidence``,
``set_validity_status``, ``get_evidence``, and ``list_evidence``. The
per-call commit convention mirrors P3-1 ``analysis_persistence`` — one
helper call is one committed transaction, so evidence issued earlier in
the pipeline survives a later stage failure (PROJECT_CONTEXT 7.5
decision 5: issuance runs inside ``run_analysis`` after fact persistence;
per-fact isolation carries over).

Worker decisions recorded for the Coordinator (P4-1 report; smallest
reasonable choices on objection):

- ``issue_evidence`` takes the ``AnalysisRun`` object (not just its id)
  because the consistency guard (DATA_MODEL :85 — ``analysis_run_id`` and
  ``repository_id`` must refer to the same repository, 7.5 decision 2)
  compares ``analysis_run.repository_id`` against the passed
  ``repository_id`` and fast-fails before any DB touch (P3-1 convention).
- Evidence IDs are server-side UUID4 (7.5 decision 4 — DATA_MODEL :181):
  the helper offers no ``id`` parameter, so the model's ``default=uuid4``
  is the only issuance path and clients cannot forge or supply IDs.
- ``observation`` must be a non-empty string (whitespace-only counts as
  empty): the model-field contract ("필수, 빈 문자열 거부"). The task's
  persistence validation list omitted it, but the field contract requires
  enforcement and ``issue_evidence`` is the only issuance path.
- ``set_validity_status`` accepts any of the three statuses as target
  (no transition restriction beyond the subset — 7.5 decision 7:
  STALE/UNAVAILABLE are re-validatable, back to VALID on a content
  match) and raises ``ValueError`` for an unknown ``evidence_id``: the
  signature returns ``Evidence`` (never ``None``), and the P4-3 validate
  API maps the failure to 404 (7.5 decisions 4/10).
- ``list_evidence`` defaults ``analysis_run_id`` to ``None`` and raises
  ``ValueError`` when it is missing: the task pins ``ValueError`` (not
  Python's ``TypeError`` for an omitted keyword) for the run-scope guard
  (DATA_MODEL :127 — evidence never mixes across analysis runs).
  ``category``/``source_type`` filters are pass-through — a value outside
  the constants simply matches nothing; request-input validation belongs
  to the P4-3 API layer. ``offset``/``limit`` pass through as well.
- ``source_path`` and ``content_hash`` are pass-through: the path
  discipline (repository-root-relative POSIX, workspace boundary —
  7.5 decision 6) and the sha256 computation belong to the P4-2 issuers
  that produce the values (P3-1 ``commit_sha`` pass-through precedent).
- Foreign keys are enforced by the database, not by app-level existence
  checks (P3-1 convention). Note: SQLite does not enable
  ``PRAGMA foreign_keys`` by default and ``build_engine`` does not set it
  (P0-5 infrastructure, no-contact here) — tests enable it per-engine;
  production enforcement is a recorded limitation for a later
  infrastructure decision.
"""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.analysis.models import AnalysisRun, validate_category
from app.domain.evidence.models import (
    Evidence,
    validate_excerpt,
    validate_locator,
    validate_source_type,
    validate_validity_status,
)


def issue_evidence(
    session: Session,
    *,
    analysis_run: AnalysisRun,
    repository_id: UUID,
    category: str,
    source_type: str,
    observation: str,
    source_path: str | None = None,
    locator: dict[str, Any] | None = None,
    excerpt: str | None = None,
    content_hash: str | None = None,
) -> Evidence:
    """Issue and commit one ``Evidence`` row; return the issued entity.

    Validation order (all fast-fail ``ValueError`` before any DB touch):
    the consistency guard (DATA_MODEL :85), then the app-layer constants
    (``category`` via the reused ``FACT_CATEGORIES`` validator,
    ``source_type``, non-empty ``observation``, the ``excerpt`` byte cap
    and the ``locator`` shape — 7.5 decision 8). The ID is server-side
    UUID4 (model default); ``collected_at`` defaults to naive now and
    ``validity_status`` to ``VALID``. ``source_path``/``content_hash``
    pass through (issuer contract, 7.5 decisions 6/7). The transaction
    is committed before returning.
    """
    if analysis_run.repository_id != repository_id:
        raise ValueError(
            "evidence repository_id mismatch: analysis_run "
            f"{analysis_run.id!r} belongs to repository "
            f"{analysis_run.repository_id!r}, got {repository_id!r} "
            "(DATA_MODEL :85 consistency rule)"
        )

    validate_category(category)
    validate_source_type(source_type)
    if not observation or not observation.strip():
        raise ValueError("observation is required; empty string rejected")
    validate_excerpt(excerpt)
    validate_locator(locator)

    evidence = Evidence(
        analysis_run_id=analysis_run.id,
        repository_id=repository_id,
        category=category,
        source_type=source_type,
        source_path=source_path,
        locator_json=locator,
        observation=observation,
        excerpt=excerpt,
        content_hash=content_hash,
    )
    session.add(evidence)
    session.commit()
    return evidence


def set_validity_status(session: Session, evidence_id: UUID, status: str) -> Evidence:
    """Set ``validity_status`` on one evidence row and commit (decision 7).

    ``status`` must be one of ``EVIDENCE_VALIDITY_STATUSES`` (fast-fail
    ``ValueError``); transitions between the three statuses are
    unrestricted — the P4-3 validate API re-checks the source and may
    move a row back to VALID on a content match. An unknown
    ``evidence_id`` raises ``ValueError``. The transaction is committed
    before returning.
    """
    validate_validity_status(status)
    evidence = session.get(Evidence, evidence_id)
    if evidence is None:
        raise ValueError(f"evidence {evidence_id} not found")
    evidence.validity_status = status
    session.commit()
    return evidence


def get_evidence(session: Session, evidence_id: UUID) -> Evidence | None:
    """Return the evidence row with ``evidence_id``, or None when absent."""
    return session.get(Evidence, evidence_id)


def list_evidence(
    session: Session,
    *,
    analysis_run_id: UUID | None = None,
    category: str | None = None,
    source_type: str | None = None,
    offset: int = 0,
    limit: int = 100,
) -> list[Evidence]:
    """List evidence rows scoped to one analysis run (7.5 decision 10).

    ``analysis_run_id`` is mandatory at the persistence level — evidence
    never mixes across analysis runs (DATA_MODEL :127); a missing value
    raises ``ValueError``. ``category``/``source_type`` are optional
    pass-through filters; ordering is the deterministic
    ``(collected_at, id)`` so pagination is stable; ``offset``/``limit``
    pass through to the query.
    """
    if analysis_run_id is None:
        raise ValueError(
            "list_evidence requires analysis_run_id — evidence never mixes "
            "across analysis runs (DATA_MODEL :127)"
        )
    stmt = select(Evidence).where(Evidence.analysis_run_id == analysis_run_id)
    if category is not None:
        stmt = stmt.where(Evidence.category == category)
    if source_type is not None:
        stmt = stmt.where(Evidence.source_type == source_type)
    stmt = stmt.order_by(Evidence.collected_at, Evidence.id)
    stmt = stmt.offset(offset).limit(limit)
    return list(session.scalars(stmt))
