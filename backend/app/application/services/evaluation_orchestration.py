"""Evaluation re-evaluation orchestration service (Phase 5-5).

DEVELOPMENT_PLAN Phase 5 task 10 (결과 저장 및 재평가 — result persistence
and re-evaluation), on top of the P5-4 execution module. ``reevaluate_repository``
re-runs the whole analysis+evaluation pipeline for one repository and
persists the validated result as ``Evaluation`` rows.

Design rationale (task design contract):

1. **Full pipeline re-run via ``run_analysis`` (P3-4 reuse, unmodified).**
   Evidence-reference validation (P5-3) only accepts evidence belonging to
   the same run, and FACT/EVIDENCE rows are keyed by run FK; ARCHITECTURE
   section 7 requires a *new* ``AnalysisRun`` when analysis code or the
   prompt changes (never overwriting earlier results). A new run + new
   facts/evidence is therefore the only consistent re-evaluation shape;
   this module assembles the P3-4 pipeline without modifying it. No clone
   is made ("clone first" is the caller's responsibility — the same
   premise as ``run_analysis``).
2. **The run status belongs to the analysis pipeline.** ``run_analysis``
   commits the terminal status first, and ``finish_analysis_run`` only
   transitions from ``RUNNING`` (P3-1). An evaluation failure never
   overwrites the run status: "no evaluation" is expressed honestly as
   zero evaluation rows + ``prompt_version`` NULL + ``model_identifier``
   NULL (missing data is not a negative fact — availability discipline).
3. **``model_identifier`` source**: ``getattr(llm_client, "model", None)``
   — the OpenAIClient's configured model (client.py). The response
   payload's model name is not exposed by ``execute_evaluation`` (recorded
   limitation); the ``getattr`` fallback also keeps ``MagicMock(spec=...)``
   test clients (which do not expose instance attributes) safe.
4. **``llm_enabled`` gating is the caller's policy**: the completion
   criterion "static analysis works without an LLM" is already satisfied
   by ``run_analysis`` (LLM-independent, P3-4). A Phase 7 trigger with
   ``llm_enabled=False`` simply does not call re-evaluate; this module
   invents no policy.

Failure conventions:

- ``EvaluationExecutionError`` (P5-4) propagates **unwrapped** — the run
  keeps its analysis-phase terminal status and the honest "no evaluation"
  shape above (zero rows + NULL version columns).
- ``ReevaluationError`` wraps only ``save_evaluation_result`` failures
  (integrity violations etc.), chaining the original as ``__cause__``;
  the session is rolled back first so the caller's session stays usable
  and the persisted state remains the honest "no evaluation" shape
  (worker decision — SQLAlchemy requires a rollback after a failed
  commit before further use).
- Logs carry run id / status / reason only — never repository content,
  tokens, or authorization headers (P3-4 convention; ARCHITECTURE
  section 10, AGENTS.md safety).
"""

import logging
from typing import Final
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.evaluation.execution import execute_evaluation
from app.application.services.analysis_orchestration import run_analysis
from app.application.services.evaluation_persistence import save_evaluation_result
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.llm.client import OpenAIClient

logger = logging.getLogger(__name__)

# --- fixed failure messages (no repository content, no token echoing;
# P3-4 convention: messages carry fixed text, details stay in the cause)
_MSG_PERSISTENCE_FAILED = "evaluation persistence failed"

# --- failure reason codes (logged on the skip paths; fixed vocabulary) ---
_REASON_ANALYSIS_FAILED: Final = "analysis_failed"
_REASON_NO_EVIDENCE: Final = "no_evidence"


class ReevaluationError(Exception):
    """Re-evaluation pipeline failure (the original is chained as ``__cause__``).

    Raised only when persisting a validated result fails (integrity
    violations etc.); execution failures propagate unwrapped as
    ``EvaluationExecutionError`` so the caller can tell the two apart.
    """


def _load_facts(session: Session, run_id: UUID) -> list[RepositoryFact]:
    """The new run's fact rows, deterministically ordered.

    ``(category, fact_key)`` ascending — the unique constraint
    ``(analysis_run_id, category, fact_key)`` makes this a stable total
    order (worker decision: the contract pins only the evidence order;
    facts get the same deterministic treatment).
    """
    stmt = (
        select(RepositoryFact)
        .where(RepositoryFact.analysis_run_id == run_id)
        .order_by(RepositoryFact.category, RepositoryFact.fact_key)
    )
    return list(session.scalars(stmt))


def _load_evidence(session: Session, run_id: UUID) -> list[Evidence]:
    """The new run's evidence rows, ``id`` ascending.

    The contract-pinned order: it keeps the P5-2 ``MAX_EVIDENCE_ITEMS``
    cap deterministic (the context builder caps the id-ascending list).
    """
    stmt = (
        select(Evidence).where(Evidence.analysis_run_id == run_id).order_by(Evidence.id)
    )
    return list(session.scalars(stmt))


def reevaluate_repository(
    session: Session,
    settings: Settings,
    repository_id: UUID,
    llm_client: OpenAIClient,
) -> AnalysisRun:
    """Re-run analysis + evaluation for one repository; return the new run.

    Flow: ``run_analysis`` (P3-4) creates a fresh run (append-only —
    existing runs and evaluations are never modified, ARCHITECTURE
    section 7) -> a ``FAILED`` run is returned without evaluation (no
    grounding exists; honesty: never attempt an evaluation on a failed
    analysis) -> the new run's facts/evidence are loaded from the DB
    (evidence id-ascending; an empty evidence list — an unexpected shape
    — skips the evaluation with a warning, run id only) ->
    ``execute_evaluation`` (P5-4; the repository row is re-queried by
    ``repository_id`` — its existence is guaranteed by the preceding
    ``run_analysis``, which raises ``AnalysisRepositoryNotFoundError``
    before run creation when the row is missing) ->
    ``save_evaluation_result`` commits the rows together with the
    in-memory ``prompt_version`` (set by ``execute_evaluation`` on
    success) and ``model_identifier`` -> the run is refreshed and
    returned (the ``run_analysis`` refresh precedent).

    Raises:
        EvaluationExecutionError: the evaluation execution failed (P5-4)
            — propagated unwrapped; the run keeps its analysis-phase
            terminal status and "no evaluation" is recorded as zero rows
            + NULL ``prompt_version`` / ``model_identifier``.
        ReevaluationError: persisting the validated result failed —
            the original is chained as ``__cause__``; the session is
            rolled back first.
        AnalysisRepositoryNotFoundError: the repository row does not
            exist (raised by ``run_analysis``, P3-4).
    """
    # 1. Fresh run through the P3-4 pipeline (append-only; §7).
    run = run_analysis(session, settings, repository_id)

    # 2. A FAILED run has no grounding: never attempt an evaluation.
    if run.status == "FAILED":
        logger.warning(
            "reevaluation skipped: run_id=%s status=%s reason=%s",
            run.id,
            run.status,
            _REASON_ANALYSIS_FAILED,
        )
        return run

    # 3. Load the new run's facts/evidence from the database.
    facts = _load_facts(session, run.id)
    evidence = _load_evidence(session, run.id)
    if not evidence:
        # Unexpected shape (a non-FAILED run without evidence): the
        # context builder rejects empty evidence, so skip honestly —
        # the run's analysis-phase state stands (zero evaluation rows).
        logger.warning(
            "reevaluation skipped: run_id=%s status=%s reason=%s",
            run.id,
            run.status,
            _REASON_NO_EVIDENCE,
        )
        return run

    # 4. Execute the evaluation (P5-4). Execution failures propagate
    # unwrapped (see the module docstring: the honest "no evaluation"
    # shape is zero rows + NULL version columns, never a status change).
    repository = session.scalar(
        select(Repository).where(Repository.id == repository_id)
    )
    result = execute_evaluation(repository, run, facts, evidence, llm_client)

    # 5. Persist: one commit — the evaluation rows, the in-memory
    # prompt_version (set by execute_evaluation on success), and the
    # model identifier (ARCHITECTURE section 7 provenance).
    try:
        save_evaluation_result(
            session,
            run,
            result,
            model_identifier=getattr(llm_client, "model", None),
        )
    except Exception as exc:
        # Keep the caller's session usable (SQLAlchemy requires a
        # rollback after a failed commit) and leave the persisted state
        # at the honest "no evaluation" shape (worker decision).
        session.rollback()
        raise ReevaluationError(_MSG_PERSISTENCE_FAILED) from exc

    logger.info(
        "reevaluation persisted: run_id=%s status=%s evaluations=%d",
        run.id,
        run.status,
        len(result.evaluations),
    )

    # 6. Return the completed run, re-fetched and refreshed (the
    # run_analysis refresh precedent) so the caller sees the committed
    # prompt_version / model_identifier.
    refreshed = session.get(AnalysisRun, run.id)
    session.refresh(refreshed)
    return refreshed
