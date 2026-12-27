"""Recommendation domain model (docs/DATA_MODEL.md section 2, Phase 6-1).

Field-for-field correspondence with the design document: ``Recommendation``
(DATA_MODEL :104-124 — ``id``, ``analysis_run_id``, ``recommended_category``,
``summary``, ``rationale``, ``overall_confidence``, ``evidence_ids_json``,
``limitations_json``, ``created_at``) and ``UserDecision`` (DATA_MODEL
:126-137 — ``id``, ``repository_id``, ``recommendation_id``,
``final_category``, ``decision_reason``, ``created_at``). ``docs/DATA_MODEL.md``
is not modified (no-contact path).

Design decisions materialized here (P6-1 spec; recorded for the Coordinator):

- **UNIQUE ``analysis_run_id``** on ``recommendations`` is the schema encoding
  of the 0..1 relation at DATA_MODEL :172 (AnalysisRun 1 --- 0..1
  Recommendation); same style as the facts recommended unique
  (``uq_repository_facts_run_category_key``, P3-1). A duplicate insert raises
  IntegrityError; the save layer (P6-4) pre-checks and raises a clear error —
  silent overwrite is forbidden.
- **No cascade** — bare ``ForeignKey`` (no ``ondelete``): DATA_MODEL :183
  forbids removing past AnalysisRun and user decision history unconditionally
  on deletion/re-analysis (matches the analysis_runs/repositories FK precedent).
- **No ``relationship()``** — Evidence/AnalysisRun convention (app-layer join).
- **No CHECK constraints** — PROJECT_CONTEXT 7.4 decision 6 (generous schema);
  allowed values live here as app-layer constants with fast-fail validators.
  ``overall_confidence`` carries the same values as the Evaluation
  ``confidence_label`` (HIGH/MEDIUM/LOW — DATA_MODEL :97) but as an
  **independent constant** (``RECOMMENDATION_CONFIDENCE_LABELS``) — domain
  autonomy, no domain/evaluation cross-import.
- ``final_category`` shares the six-value recommendation vocabulary (DATA_MODEL
  :118-124; PRD FR-06) — AI recommendations and user-confirmed classifications
  are stored separately (FR-06).
- **UserDecision is append-only**: no unique constraint (multiple decision
  history rows — DATA_MODEL :137); "current decision = most recent valid
  decision" (:137) is an app-layer query rule (P6-5) with deterministic
  ``(created_at, id)`` descending order (P5-5 ``list_evaluations`` precedent),
  not schema-enforced. The lookup index ``(repository_id)`` serves the
  decision-history listing.
- ``created_at`` uses the single project-wide clock helper ``utc_now_naive``
  (imported from the repositories domain — P3-1 cross-domain import precedent).
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.repositories.models import utc_now_naive
from app.infrastructure.database.base import Base

# DATA_MODEL :118-124 recommended categories (PRD FR-06) — exact spelling.
RECOMMENDED_CATEGORIES: frozenset[str] = frozenset(
    {
        "PIN_CANDIDATE",
        "KEEP",
        "IMPROVE",
        "ARCHIVE_CANDIDATE",
        "DELETE_CANDIDATE",
        "NEEDS_REVIEW",
    }
)

# DATA_MODEL :113 overall_confidence values. Same vocabulary as the Evaluation
# confidence_label (DATA_MODEL :97) but an independent constant — domain
# autonomy (no domain/evaluation cross-import).
RECOMMENDATION_CONFIDENCE_LABELS: frozenset[str] = frozenset({"HIGH", "MEDIUM", "LOW"})


def validate_recommended_category(value: str) -> str:
    """Fast-fail on a value outside ``RECOMMENDED_CATEGORIES`` (ValueError).

    Returns the validated value (P6-1 spec signature ``-> str``; the
    membership-check/ValueError shape mirrors ``validate_confidence_label``).
    """
    if value not in RECOMMENDED_CATEGORIES:
        raise ValueError(
            f"unknown recommended category {value!r}; expected one of "
            f"{sorted(RECOMMENDED_CATEGORIES)}"
        )
    return value


def validate_recommendation_confidence(value: str) -> str:
    """Fast-fail on a value outside ``RECOMMENDATION_CONFIDENCE_LABELS`` (ValueError).

    Returns the validated value (same pattern as ``validate_recommended_category``).
    """
    if value not in RECOMMENDATION_CONFIDENCE_LABELS:
        raise ValueError(
            f"unknown recommendation confidence {value!r}; expected one of "
            f"{sorted(RECOMMENDATION_CONFIDENCE_LABELS)}"
        )
    return value


class Recommendation(Base):
    """One comprehensive recommendation per analysis run (0..1 per run).

    The unique ``analysis_run_id`` encodes the 0..1 relation (DATA_MODEL :172);
    the row carries the AI interpretation — user decisions are stored
    separately (``UserDecision``, FR-06). Bare FK, no relationship (Evidence
    convention); ``rationale``/``evidence_ids_json`` are NOT NULL so every
    recommendation carries its reasoning and grounding (Phase 6 completion
    criterion — the P6-4 save layer enforces non-emptiness on top).
    """

    __tablename__ = "recommendations"
    __table_args__ = (
        UniqueConstraint(
            "analysis_run_id",
            name="uq_recommendations_analysis_run_id",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    analysis_run_id: Mapped[UUID] = mapped_column(ForeignKey("analysis_runs.id"))
    recommended_category: Mapped[str] = mapped_column(String(32))
    summary: Mapped[str] = mapped_column(Text)
    rationale: Mapped[str] = mapped_column(Text)
    overall_confidence: Mapped[str] = mapped_column(String(16))
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON)
    limitations_json: Mapped[list[str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)


class UserDecision(Base):
    """A user's final classification decision — append-only history.

    ``recommendation_id`` is nullable (DATA_MODEL :131 — a decision made
    directly without a recommendation); ``decision_reason`` is nullable
    (:132). Multiple rows per repository are allowed (no unique constraint —
    :137); the current decision is the most recent valid one — an app-layer
    query rule (P6-5), not schema-enforced. Bare FKs, no relationship
    (DATA_MODEL :183 — history is never removed unconditionally).
    """

    __tablename__ = "user_decisions"
    __table_args__ = (Index("ix_user_decisions_repository_id", "repository_id"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    repository_id: Mapped[UUID] = mapped_column(ForeignKey("repositories.id"))
    # NULL: decided directly, without a recommendation (DATA_MODEL :131).
    recommendation_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("recommendations.id")
    )
    final_category: Mapped[str] = mapped_column(String(32))
    # NULL: no reason recorded (DATA_MODEL :132).
    decision_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
