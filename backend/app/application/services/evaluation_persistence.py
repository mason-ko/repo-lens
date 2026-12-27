"""Evaluation persistence helpers (Phase 5-5).

Thin application-layer helpers over the evaluation domain model
(``app.domain.evaluation.models``): ``save_evaluation_result`` and
``list_evaluations``. The per-call commit convention mirrors P3-1
``analysis_persistence`` / P4-1 ``evidence_persistence`` — one helper
call is one committed transaction, so a later stage failure cannot roll
back earlier runs, facts, evidence, or evaluations.

Worker decisions recorded for the Coordinator (P5-5 report; smallest
reasonable choices on objection):

- ``save_evaluation_result`` does **not** re-validate the result's
  Evidence references: the ``EvaluationResult`` contract is that it has
  already passed ``validate_evaluation_result`` (P5-3 — existence plus
  Repository/AnalysisRun isolation). Re-running that validation here
  would duplicate the P5-4 execution step for no added safety.
- ``confidence_label`` is stored uppercased (``label.upper()``): the
  P5-3 schema vocabulary is lowercase (``high``/``medium``/``low``),
  DATA_MODEL :97 is uppercase (``HIGH``/``MEDIUM``/``LOW``). The
  app-layer constant ``EVALUATION_CONFIDENCE_LABELS`` is validated
  after the uppercasing (fast-fail guard; the Pydantic Literal makes a
  failure unreachable through the sanctioned path).
- ``grade`` is always written as ``None`` (ruling R4 — DATA_MODEL field
  preserved, MVP never produces a grade). ``score`` passes through
  including ``None`` (a deferred judgement is NULL, never zero —
  DATA_MODEL :102).
- An empty ``evaluations`` list is impossible per the P5-3 schema
  (``evaluations_not_empty``, >= 1) but is rejected defensively with a
  fast-fail ``ValueError`` before any DB touch.
- ``run.prompt_version`` needs no separate assignment: P5-4
  ``execute_evaluation`` sets it in memory on success and this helper's
  commit persists it together with the rows (single commit). When
  ``model_identifier`` is given it is recorded on the run in the same
  commit (ARCHITECTURE section 7 version provenance).
- ``list_evaluations`` orders by ``(created_at, id)`` ascending: the
  spec pins ``created_at`` ascending; the id tie-break keeps the order
  deterministic within one save call (all rows share one ``created_at``
  timestamp) — the P4-1 ``list_evidence`` ``(collected_at, id)``
  precedent.
- Foreign keys are enforced by the database, not by app-level existence
  checks (P3-1 convention). Note: SQLite does not enable
  ``PRAGMA foreign_keys`` by default and ``build_engine`` does not set
  it (P0-5 infrastructure, no-contact here) — tests enable it per-engine;
  production enforcement is a recorded limitation for a later
  infrastructure decision.
"""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.evaluation.schemas import EvaluationResult
from app.domain.analysis.models import AnalysisRun
from app.domain.evaluation.models import Evaluation, validate_confidence_label
from app.domain.repositories.models import utc_now_naive


def save_evaluation_result(
    session: Session,
    run: AnalysisRun,
    result: EvaluationResult,
    *,
    model_identifier: str | None = None,
) -> list[Evaluation]:
    """Persist a validated ``EvaluationResult`` as one row per item; commit.

    Maps each ``EvaluationCriterion`` to an ``Evaluation`` row:
    ``criterion``, ``score`` (``None`` = deferred judgement, not zero),
    ``grade=None`` (R4), ``reasoning``, ``confidence_label``
    (``label.upper()`` — P5-3 lowercase -> DATA_MODEL uppercase),
    ``evidence_ids_json``, ``limitations_json``, ``missing_information_json``
    (R3), and ``created_at`` (one ``utc_now_naive()`` for the whole call).
    ``run.prompt_version`` is whatever ``execute_evaluation`` (P5-4) set
    in memory on success — this commit persists it; when
    ``model_identifier`` is given it is also recorded on the run. The
    result is assumed to have passed ``validate_evaluation_result``
    (P5-3) — Evidence references are not re-validated here (documented
    contract). An empty ``evaluations`` list fast-fails (defensive —
    impossible per the P5-3 schema). Returns the persisted rows.
    """
    if not result.evaluations:
        raise ValueError(
            "evaluation result contains no evaluation items; the P5-3 "
            "schema requires at least one"
        )

    now = utc_now_naive()
    rows: list[Evaluation] = []
    for item in result.evaluations:
        confidence_label = item.confidence_label.upper()
        validate_confidence_label(confidence_label)
        rows.append(
            Evaluation(
                analysis_run_id=run.id,
                criterion=item.criterion,
                score=item.score,
                grade=None,  # R4: MVP never produces a grade.
                reasoning=item.reasoning,
                confidence_label=confidence_label,
                evidence_ids_json=list(item.evidence_ids),
                limitations_json=list(item.limitations),
                missing_information_json=list(item.missing_information),
                created_at=now,
            )
        )

    if model_identifier is not None:
        run.model_identifier = model_identifier

    session.add_all(rows)
    session.commit()
    return rows


def list_evaluations(session: Session, run_id: UUID) -> list[Evaluation]:
    """Return one run's evaluation rows, ``created_at`` ascending.

    The re-evaluation history listing: rows of other runs never mix in
    (run-scoped query). Ordering is ``(created_at, id)`` — the id
    tie-break keeps the order deterministic within one save call
    (worker decision above).
    """
    stmt = (
        select(Evaluation)
        .where(Evaluation.analysis_run_id == run_id)
        .order_by(Evaluation.created_at, Evaluation.id)
    )
    return list(session.scalars(stmt))
