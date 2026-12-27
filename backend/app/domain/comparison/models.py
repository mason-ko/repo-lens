"""Comparison domain model (docs/DATA_MODEL.md section 2, Phase 8-1).

Field-for-field correspondence with the design document: ``RepositoryRelation``
(DATA_MODEL :139-152 — ``id``, ``source_analysis_run_id``,
``target_analysis_run_id``, ``relation_type``, ``similarity_score``,
``explanation``, ``evidence_ids_json``, ``created_at``) materializing the
N---N relation at DATA_MODEL :174 (``AnalysisRun N --- N AnalysisRun
(RepositoryRelation)``). Product context: PRD FR-08 (:141-147 — tech-stack
and dependency comparison, directory-structure comparison, semantic purpose
similarity, evidence per comparison claim) and Flow C (PRD :51-55).
``docs/DATA_MODEL.md`` is not modified (no-contact path).

Coordinator rulings materialized here (R-81.2 — owner-review grade; recorded
in the P8-1 implementer report):

- **Ruling 1 — pair normalization (DATA_MODEL :152, optional)**: adopted.
  Comparison is an unordered symmetric relation; normalization is an
  **app-layer responsibility** (the P8-4 persistence pre-check canonical
  orders the pair by UUID string comparison so ``(A, B)`` and ``(B, A)``
  converge on one key). The schema UNIQUE below is the last-resort defense
  against same-order pair+type duplicates only — reversed pairs are
  prevented by app-layer normalization alone. Honest limitation: without
  CHECK/generated columns, order-agnostic uniqueness is inexpressible in
  the schema alone (generous-schema convention).
- **Ruling 2 — duplicate semantics**: re-comparing the same run pair with
  the same type raises IntegrityError; the persistence layer (P8-4)
  pre-checks before commit and raises a clear error citing the run ids
  (Recommendation 0..1 precedent — silent overwrite is forbidden).
  Re-analysis creates a new run id → a new pair key → existing rows are
  preserved (append-only inter-run history, :183 no-cascade philosophy).
- **Ruling 3 — observation (honest record)**: DATA_MODEL's "prevent
  duplicate results for the same repository pair" (:152) is NOT enforced
  at repository level by the schema — the schema keys on run pairs per the
  DATA_MODEL fields (:144-145); different runs of the same two repositories
  are different keys. A repository-level pre-check (latest runs on both
  sides) is recorded as a P8-4 app-layer candidate — not enforced in this
  wave.
- **Ruling 4 — self-pair guard**: ``source == target`` must raise
  ValueError at the app layer (a comparison needs two or more repositories
  — DEVELOPMENT_PLAN Phase 8 completion criterion). The schema cannot
  express this without a CHECK — handed to P8-2/P8-4 as service-layer
  discipline.
- **Ruling 5 — POSSIBLE_DUPLICATE language-only ban**: FR-08's "do not
  judge duplicate merely because the same language or framework is used"
  (:147) is a service-layer rule (P8-2/P8-4) — the schema only stores the
  type.
- **Ruling 6 — minimal index choice**: the source-side lookup index only;
  target/composite indexes are deferred until query patterns are known.

Design conventions carried over (P6-1 recommendation precedent):

- **Bare ``ForeignKey``** (no ``ondelete``) on both run columns:
  DATA_MODEL :183 forbids removing past AnalysisRun history unconditionally
  on deletion/re-analysis (analysis_runs/repositories FK precedent).
- **No ``relationship()``** — app-layer join convention (Evidence/
  AnalysisRun precedent). **No CHECK constraints** — generous-schema
  convention (PROJECT_CONTEXT 7.4 decision 6); the allowed relation types
  live below as an app-layer constant with a fast-fail validator.
- ``RELATION_TYPES`` is an **independent constant** (domain autonomy — no
  cross-domain import; P6-1 precedent).
- ``relation_type`` is ``String(32)`` — grades String(32) / confidence
  String(16) convention; the longest value ``TECH_STACK_SIMILARITY`` is 21
  chars, leaving generous fixed-length headroom.
- ``similarity_score`` is a nullable ``Integer`` (DATA_MODEL :147
  "(nullable)"; evaluation score convention — ``evaluation/models.py``).
  **NULL means unevaluated/deferred — never zero** (DATA_MODEL :102 score
  discipline; P7-6 UI convention). Range 0-100 validation is app-layer in
  a later wave.
- ``explanation`` is ``Text`` NOT NULL — DATA_MODEL does not mark it
  nullable (contrast ``similarity_score``). The row's existence *is* the
  fact that a comparison ran; insufficient information is an honest
  service-layer skip (no row recorded — P8-2/P8-4), not an empty
  explanation.
- ``evidence_ids_json`` is the schema foundation for FR-08's "evidence
  linked to every comparison claim" — Evidence-ID validation logic is a
  later wave.
- ``created_at`` uses the single project-wide clock helper ``utc_now_naive``
  (imported from the repositories domain — P3-1 cross-domain import
  precedent).
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.repositories.models import utc_now_naive
from app.infrastructure.database.base import Base

# DATA_MODEL :146 relation types (PRD FR-08) — exact spelling. Independent
# constant (domain autonomy — no cross-domain import; P6-1 precedent).
RELATION_TYPES: frozenset[str] = frozenset(
    {
        "TECH_STACK_SIMILARITY",
        "STRUCTURE_SIMILARITY",
        "PURPOSE_SIMILARITY",
        "POSSIBLE_DUPLICATE",
    }
)


def validate_relation_type(value: str) -> str:
    """Fast-fail on a value outside ``RELATION_TYPES`` (ValueError).

    Returns the validated value (P6-1 spec signature ``-> str``; the
    membership-check/ValueError shape mirrors ``validate_recommended_category``
    — the message quotes the received value, rule-2 message discipline).
    """
    if value not in RELATION_TYPES:
        raise ValueError(
            f"unknown relation type {value!r}; expected one of {sorted(RELATION_TYPES)}"
        )
    return value


class RepositoryRelation(Base):
    """One comparison result between two analysis runs (two repositories).

    The pair+type UNIQUE ``uq_repository_relations_pair_type_key`` is the
    last-resort defense against same-order duplicate comparisons (DATA_MODEL
    :152 normalized pair key — adoption and its app-layer-normalization
    limitation recorded in the module docstring, ruling 1); the source-side
    lookup index serves run-perspective comparison queries (ruling 6 —
    minimal choice). Both run columns are bare FKs (no cascade — :183);
    ``similarity_score`` NULL means unevaluated, never zero (:147, :102);
    ``explanation`` is NOT NULL — the row's existence is the fact that the
    comparison ran (insufficient information is a service-layer skip, not an
    empty explanation). No relationship (app-layer join convention); no
    CHECK constraints (generous schema — allowed types live in
    ``RELATION_TYPES``).
    """

    __tablename__ = "repository_relations"
    __table_args__ = (
        Index(
            "ix_repository_relations_source_analysis_run_id",
            "source_analysis_run_id",
        ),
        UniqueConstraint(
            "source_analysis_run_id",
            "target_analysis_run_id",
            "relation_type",
            name="uq_repository_relations_pair_type_key",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    source_analysis_run_id: Mapped[UUID] = mapped_column(ForeignKey("analysis_runs.id"))
    target_analysis_run_id: Mapped[UUID] = mapped_column(ForeignKey("analysis_runs.id"))
    relation_type: Mapped[str] = mapped_column(String(32))
    # NULL = unevaluated/deferred comparison, never zero (DATA_MODEL :147
    # nullable; :102 score discipline). Range 0-100 validation is app-layer
    # in a later wave.
    similarity_score: Mapped[int | None] = mapped_column(Integer)
    explanation: Mapped[str] = mapped_column(Text)
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
