"""Evaluation domain model (docs/DATA_MODEL.md section 2, Phase 5-5).

Field-for-field correspondence with the design document: ``Evaluation``
(DATA_MODEL :87-101 — ``id``, ``analysis_run_id``, ``criterion``,
``score``, ``grade``, ``reasoning``, ``confidence_label``,
``evidence_ids_json``, ``limitations_json``, ``created_at``), with the
ruling-driven deviations recorded below. ``docs/DATA_MODEL.md`` is not
modified (no-contact path); the Coordinator records the deviations in
PROJECT_CONTEXT.

Coordinator rulings materialized here (P5-5):

- **R3 — ``missing_information_json``**: a field DATA_MODEL does not
  list, but the validated P5-3 output schema (``EvaluationResult``)
  includes and the Phase 6 NEEDS_REVIEW display needs — no information
  loss. Added as a **nullable** JSON column per the ruling; the
  sanctioned save path (``save_evaluation_result``) always writes a
  list (the P5-3 schema defaults ``missing_information`` to ``[]``),
  so NULL only appears if a future caller passes None explicitly.
- **R4 — ``grade``**: the DATA_MODEL field is preserved as a column but
  is always NULL in the MVP (score/grade generation logic is out of
  scope; the P5-3 schema produces ``score``, not ``grade``).

Design-contract points materialized here (Evidence/P4-1 conventions):

- ``score`` NULL means an unevaluable (deferred) judgement — never
  zero (DATA_MODEL :102; ARCHITECTURE section 6, AGENTS.md "missing
  data is not a negative fact").
- **Append-only per run**: no unique constraint (DATA_MODEL does not
  specify one — evaluation rows are never upserted).
- **Lookup index** ``(analysis_run_id)`` for the re-evaluation history
  listing (``list_evaluations``); the Evidence index precedent.
- Enum-like columns carry **no CHECK constraints** (P3-1 convention —
  generous schema); the allowed values live here as app-layer constants
  with fast-fail validators. ``confidence_label`` stores the DATA_MODEL
  uppercase vocabulary (``HIGH``/``MEDIUM``/``LOW`` — DATA_MODEL :97);
  the P5-3 schema's lowercase labels are uppercased by the save path.
- ``criterion`` uses a generous fixed length (String(64)) — the task
  did not pin a vocabulary; recorded as a worker decision.
- ``created_at`` uses the single project-wide clock helper
  ``utc_now_naive`` (imported from the repositories domain — P3-1
  cross-domain import precedent). **No relationships** (Evidence
  convention — foreign keys only).
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.repositories.models import utc_now_naive
from app.infrastructure.database.base import Base

# DATA_MODEL :97 Evaluation.confidence_label values (uppercase).
EVALUATION_CONFIDENCE_LABELS: frozenset[str] = frozenset({"HIGH", "MEDIUM", "LOW"})


def validate_confidence_label(label: str) -> None:
    """Fast-fail on a value outside ``EVALUATION_CONFIDENCE_LABELS`` (ValueError)."""
    if label not in EVALUATION_CONFIDENCE_LABELS:
        raise ValueError(
            f"unknown confidence label {label!r}; expected one of "
            f"{sorted(EVALUATION_CONFIDENCE_LABELS)}"
        )


class Evaluation(Base):
    """One per-criterion AI interpretation result for an analysis run.

    Rows are append-only within a run (no unique constraint — DATA_MODEL
    does not specify one). ``analysis_run_id`` is the only foreign key
    (no relationships — Evidence convention); the run's
    ``prompt_version``/``model_identifier`` columns carry the version
    provenance (ARCHITECTURE section 7) instead of per-row copies.
    """

    __tablename__ = "evaluations"
    __table_args__ = (Index("ix_evaluations_analysis_run_id", "analysis_run_id"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    analysis_run_id: Mapped[UUID] = mapped_column(ForeignKey("analysis_runs.id"))
    criterion: Mapped[str] = mapped_column(String(64))
    # NULL = deferred judgement (unevaluable), never zero (DATA_MODEL :102).
    score: Mapped[int | None] = mapped_column(Integer)
    # R4: DATA_MODEL field preserved; always NULL in the MVP.
    grade: Mapped[str | None] = mapped_column(String(32))
    reasoning: Mapped[str] = mapped_column(Text)
    confidence_label: Mapped[str] = mapped_column(String(16))
    evidence_ids_json: Mapped[list[str]] = mapped_column(JSON)
    limitations_json: Mapped[list[str]] = mapped_column(JSON)
    # R3: additional column (not in DATA_MODEL) — nullable JSON per ruling.
    missing_information_json: Mapped[list[str] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
