"""Recommendation generation orchestration service (Phase 6-4).

DEVELOPMENT_PLAN Phase 6 task 4 and completion criterion :169 (every
recommendation carries rationale and grounding), on top of the P6-3
policy (``derive_recommendation``) and the P6-4 persistence helpers.
``generate_recommendation`` synthesizes one run's recommendation from
its persisted evaluation rows (ARCHITECTURE section 5 — the
Recommendation Generation step between Evidence Reference Validation
and Human Review & Decision).

Design rationale (P6-4 spec — recorded for the Coordinator):

1. **Deterministic synthesis — no LLM, no ``Settings`` (R-S4.4).** The
   P6-3 policy is a pure function over the P5-5 persisted ``Evaluation``
   rows (R-P1/R-P2 — avoid unnecessary LLM calls, ARCHITECTURE section
   5); the signature is ``(session, run)`` only.
2. **Honest skip without grounding (R-S4.2).** A run with zero
   evaluation rows has nothing to synthesize: return ``None`` and log
   the skip with the fixed reason code ``no_evaluations`` (the P5-5
   ``no_evidence`` precedent). A FAILED run naturally falls into this
   path — a failed analysis leaves no evaluation rows behind; this
   module invents no status policy of its own.
3. **Idempotent re-call (R-S4.3).** When the run already has a
   recommendation, the existing row is returned as-is — re-call
   friendly. The persistence layer (``save_recommendation``) stays
   strict: the no-overwrite invariant lives there, this layer only
   declines to re-synthesize.
4. **Save failure: rollback + re-raise the original (R-S4.6).** No new
   exception class (smallest change): callers handle ``ValueError``
   (duplicate / defensive guards) and ``IntegrityError`` (a race
   between the pre-check and the commit). ``session.rollback()`` keeps
   the caller's session usable (SQLAlchemy requires a rollback after a
   failed commit — the P5-5 precedent).
5. **No re-evaluation hook (R-S4.7).** ``reevaluate_repository`` (P5-5)
   is untouched: composing recommendation synthesis into the
   re-evaluation trigger is a Phase 7 responsibility (smallest change +
   Phase 5 no-contact discipline).

Logging discipline (R-S5 — P5-5 mirror): run id, derived category, and
skip reason code only — never repository content, tokens, or
authorization headers (ARCHITECTURE section 10, AGENTS.md safety).
"""

import logging
from typing import Final

from sqlalchemy.orm import Session

from app.application.recommendation import derive_recommendation
from app.application.services.evaluation_persistence import list_evaluations
from app.application.services.recommendation_persistence import (
    get_recommendation,
    save_recommendation,
)
from app.domain.analysis.models import AnalysisRun
from app.domain.recommendation.models import Recommendation

logger = logging.getLogger(__name__)

# --- skip reason codes (logged on the skip paths; fixed vocabulary —
# the P5-5 ``_REASON_*`` convention) ---
_REASON_NO_EVALUATIONS: Final = "no_evaluations"


def generate_recommendation(
    session: Session,
    run: AnalysisRun,
) -> Recommendation | None:
    """Synthesize and persist one run's recommendation; ``None`` without grounding.

    Flow: ``list_evaluations`` (P5-5 — deterministic ``(created_at, id)``
    order) -> a run with zero evaluation rows is skipped honestly
    (warning: run id + reason ``no_evaluations``; a FAILED run naturally
    lands here) -> an existing recommendation is returned as-is
    (idempotent re-call — ``save_recommendation`` stays strict) ->
    ``derive_recommendation`` (P6-3 pure policy — no LLM calls) ->
    ``save_recommendation`` commits the row (one commit per call).

    An unexpected save failure rolls the session back and re-raises the
    original exception unwrapped (R-S4.6 — no new exception class).

    Returns:
        The persisted ``Recommendation``, or ``None`` when the run has
        no evaluation rows (no grounding — the honest skip).
    """
    # 1. The run's evaluation rows (deterministic order — P5-5).
    evaluations = list_evaluations(session, run.id)

    # 2. Honest skip: zero evaluation rows means no grounding to
    # synthesize from (a FAILED run naturally lands here — zero rows).
    if not evaluations:
        logger.warning(
            "recommendation skipped: run_id=%s reason=%s",
            run.id,
            _REASON_NO_EVALUATIONS,
        )
        return None

    # 3. Idempotent re-call: return the existing row as-is (the
    # persistence layer stays strict — the no-overwrite invariant).
    existing = get_recommendation(session, run.id)
    if existing is not None:
        return existing

    # 4. Deterministic synthesis (P6-3 pure policy — no LLM calls).
    draft = derive_recommendation(evaluations)

    # 5. Persist (one commit); an unexpected failure rolls back and
    # re-raises the original exception (R-S4.6 — no new exception class;
    # callers handle ValueError / IntegrityError).
    try:
        persisted = save_recommendation(session, run, draft)
    except Exception:
        session.rollback()
        raise

    logger.info(
        "recommendation generated: run_id=%s category=%s",
        run.id,
        persisted.recommended_category,
    )
    return persisted
