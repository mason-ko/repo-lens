"""Recommendation persistence helpers (Phase 6-4).

Thin application-layer helpers over the recommendation domain model
(``app.domain.recommendation.models``): ``save_recommendation`` and
``get_recommendation``. The per-call commit convention mirrors P3-1
``analysis_persistence`` / P4-1 ``evidence_persistence`` / P5-5
``evaluation_persistence`` — one helper call is one committed
transaction, so a later failure cannot roll back earlier runs, facts,
evidence, evaluations, or recommendations.

Design decisions materialized here (P6-4 spec — recorded for the
Coordinator):

- **Duplicate pre-check (R-S2.1)**: the UNIQUE ``analysis_run_id`` on
  ``recommendations`` encodes the 0..1 relation (DATA_MODEL :172); a
  second insert would raise IntegrityError. The P6-1 promise is "the
  save layer (P6-4) pre-checks and raises a clear error — silent
  overwrite is forbidden": this helper queries the existing row first
  and raises ``ValueError`` (message cites the run id) **before any DB
  touch** — no commit, no side effects. Overwrite is never offered:
  re-analysis creates a new run (ARCHITECTURE section 7), and the
  idempotent re-call path lives in the P6-4 orchestration layer.
- **:169 grounding enforcement (R-S2.2)**: empty ``draft.evidence_ids``
  fast-fails with ``ValueError``. The P5-3 schema (``evidence_ids_not_empty``,
  >= 1 per criterion) makes an empty union structurally unreachable
  through the P6-3 policy path, but a directly-inserted legacy row with
  an empty evidence list would empty the policy union — the defensive
  guard keeps the Phase 6 completion criterion ("every recommendation
  carries rationale and grounding") enforced at the persistence level.
- **Defensive re-validation (R-S2.3)**: ``validate_recommended_category``
  + ``validate_recommendation_confidence`` (P6-1 domain validators) and
  a non-empty-after-strip ``summary``/``rationale`` check — fast-fail
  guards against callers outside the policy (the P5-5
  ``validate_confidence_label`` precedent).
- **Single clock (R-S2.4)**: ``created_at`` uses ``utc_now_naive`` — the
  single project-wide clock helper (cross-domain import from the
  repositories domain — P3-1 precedent). Fields map 1:1 from the draft
  (``evidence_ids_json`` / ``limitations_json`` as lists).
- ``get_recommendation`` is a 0..1 scalar select: the UNIQUE constraint
  guarantees at most one row per run, so no ``.limit(1)`` or ordering is
  needed; no schema change (the unique index serves the lookup).
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.recommendation import RecommendationDraft
from app.domain.analysis.models import AnalysisRun
from app.domain.recommendation.models import (
    Recommendation,
    validate_recommendation_confidence,
    validate_recommended_category,
)
from app.domain.repositories.models import utc_now_naive


def save_recommendation(
    session: Session,
    run: AnalysisRun,
    draft: RecommendationDraft,
) -> Recommendation:
    """Persist one ``RecommendationDraft`` as a single row; commit; return it.

    Maps the draft 1:1 to a ``Recommendation`` row: ``analysis_run_id``
    from the run, ``recommended_category`` / ``summary`` / ``rationale`` /
    ``overall_confidence`` from the draft, ``evidence_ids_json`` /
    ``limitations_json`` as lists, ``created_at`` from ``utc_now_naive()``
    (single clock — R-S2.4). Check order (R-S2): duplicate pre-check,
    :169 grounding enforcement, defensive re-validation — every guard
    fast-fails **before any DB touch** (no commit, no side effects).

    Raises:
        ValueError: a recommendation already exists for ``run.id`` (the
            P6-1 no-overwrite promise — silent overwrite is forbidden),
            the draft carries no evidence ids (:169 grounding), the
            category or confidence is outside the domain vocabulary, or
            ``summary``/``rationale`` is empty after strip.
    """
    # 1. Duplicate pre-check (R-S2.1) — before any DB touch.
    existing = get_recommendation(session, run.id)
    if existing is not None:
        raise ValueError(
            f"a recommendation already exists for analysis run {run.id}; "
            "silent overwrite is forbidden"
        )

    # 2. :169 grounding enforcement (R-S2.2) — defensive (unreachable
    # through the P6-3 policy; legacy rows could empty the union).
    if not draft.evidence_ids:
        raise ValueError(
            "recommendation draft carries no evidence ids; every "
            "recommendation must cite grounding"
        )

    # 3. Defensive re-validation (R-S2.3) — guards against callers
    # outside the policy (fast-fail, no DB touch).
    validate_recommended_category(draft.recommended_category)
    validate_recommendation_confidence(draft.overall_confidence)
    if not draft.summary.strip() or not draft.rationale.strip():
        raise ValueError("recommendation draft summary and rationale must be non-empty")

    # 4. Row assembly (R-S2.4) — 1:1 from the draft, single clock.
    row = Recommendation(
        analysis_run_id=run.id,
        recommended_category=draft.recommended_category,
        summary=draft.summary,
        rationale=draft.rationale,
        overall_confidence=draft.overall_confidence,
        evidence_ids_json=list(draft.evidence_ids),
        limitations_json=list(draft.limitations),
        created_at=utc_now_naive(),
    )

    # 5. One commit per call (P3-1 convention); return the persisted row.
    session.add(row)
    session.commit()
    return row


def get_recommendation(session: Session, run_id: UUID) -> Recommendation | None:
    """Return the run's recommendation (0..1), or ``None`` when absent.

    Scalar select on the UNIQUE ``analysis_run_id``: at most one row per
    run exists (P6-1 schema), so no limit or ordering is needed. The
    unique index serves the lookup (no separate schema change).
    """
    stmt = select(Recommendation).where(Recommendation.analysis_run_id == run_id)
    return session.scalar(stmt)
