"""User decision persistence helpers (Phase 6-5).

Thin application-layer helpers over the user decision domain model
(``app.domain.recommendation.models``): ``record_decision``,
``get_current_decision``, ``list_decision_history``. The per-call commit
convention mirrors P3-1 ``analysis_persistence`` / P4-1
``evidence_persistence`` / P5-5 ``evaluation_persistence`` / P6-4
``recommendation_persistence`` — one helper call is one committed
transaction, so a later failure cannot roll back earlier decisions.

Design decisions materialized here (P6-5 spec — recorded for the
Coordinator):

- **AI recommendation / user decision structural separation (R-D1,
  R-D5 — DEVELOPMENT_PLAN :163-164, completion criterion :171 "AI
  추천이 사용자 결정을 덮어쓰지 않음")**: this module writes
  ``user_decisions`` only; the AI-side modules
  (``recommendation_persistence`` / ``recommendation_orchestration`` /
  the P6-3 policy) have no write path to ``user_decisions``
  (grep-verified in this task — untouched). ``record_decision`` treats
  ``recommendation_id`` as a read-only reference and never modifies the
  recommendation row. Single file per ruling R-D1: no multi-stage
  synthesis (one user action = one record), so the P5-5
  persistence/orchestration split is not needed here.
- **User path accepts all six categories (R-D2.1)**:
  ``validate_recommended_category`` (P6-1 domain validator)
  fast-fails unknown values, but the user path allows the full
  ``RECOMMENDED_CATEGORIES`` vocabulary including ``DELETE_CANDIDATE``.
  The P6-3 policy's unreachable-by-design rule (R-P3 — the policy never
  produces ``DELETE_CANDIDATE``) applies to the AI output path only;
  the user decision is the path to ``DELETE_CANDIDATE`` (policy.py
  module docstring). Separation semantics: the AI stays conservative,
  the user holds final authority (DATA_MODEL :126-137, PRD FR-06/FR-10).
- **Append-only history (R-D2.2 — DATA_MODEL :137/:183)**: every call
  inserts a new row; no update/delete path exists in this module, and
  past decisions are never removed unconditionally. ``created_at`` uses
  ``utc_now_naive`` (single clock — the change time is stored, PRD
  FR-10 :165).
- **``recommendation_id`` optional, no pre-lookup (R-D2.3)**: ``None``
  is allowed (DATA_MODEL :131 — a decision made directly, without a
  recommendation). An existence pre-check query would be best-effort:
  SQLite does not enable ``PRAGMA foreign_keys`` by default and
  ``build_engine`` does not set it (P5-5 recorded limitation), so FK
  declarations are not runtime-enforced in that environment. Smallest
  implementation: rely on the FK declaration only; tests prove the
  valid case with in-memory rows. A stronger pre-lookup check is a
  recorded decision for a later infrastructure call.
- **``decision_reason`` nullable (R-D2.4 — DATA_MODEL :132)**: the
  schema follows the design document verbatim. Consistency with FR-10
  "변경 사유 저장": the schema is nullable and reason collection is a
  Phase 7 UI responsibility (the reason prompt on category change).
- **Current decision = most recent valid decision (R-D3 — DATA_MODEL
  :137)**: ``get_current_decision`` takes the first row of the
  ``(created_at, id)`` descending order (the reverse of the P5-5
  ``list_evaluations`` deterministic-order precedent; the id tie-break
  keeps the order deterministic within one timestamp). ``None`` when no
  history exists. Repository scoping is mandatory (DATA_MODEL
  :172-173 — Repository 1 --- N UserDecision).
- **History listing (R-D4 — FR-09 Decision History screen, Phase 7
  consumption)**: ``list_decision_history`` returns every row in
  ``(created_at, id)`` ascending order; repository scoping is mandatory.

Logging discipline (R-D6 — P6-4 R-S5 mirror): repository id and final
category only — never repository content, tokens, or authorization
headers (ARCHITECTURE section 10, AGENTS.md safety).
"""

import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.recommendation.models import (
    UserDecision,
    validate_recommended_category,
)
from app.domain.repositories.models import utc_now_naive

logger = logging.getLogger(__name__)


def record_decision(
    session: Session,
    repository_id: UUID,
    final_category: str,
    *,
    recommendation_id: UUID | None = None,
    decision_reason: str | None = None,
) -> UserDecision:
    """Record one user decision as a new append-only row; commit; return it.

    Check order (R-D2): vocabulary validation fast-fails **before any DB
    touch** (no commit, no side effects), then the row is assembled and
    committed (one commit per call — P3-1 convention).

    The user path accepts all six ``RECOMMENDED_CATEGORIES`` values
    including ``DELETE_CANDIDATE`` (R-D2.1): the P6-3 policy's
    unreachable-by-design rule applies to the AI output path only — the
    user decision is the path to ``DELETE_CANDIDATE`` (separation
    semantics: the AI stays conservative, the user holds final
    authority — :171). Append-only (R-D2.2): every call inserts a new
    row (no update/delete path — DATA_MODEL :137/:183); ``created_at``
    comes from ``utc_now_naive`` so the change time is stored (FR-10).

    ``recommendation_id`` is a read-only reference (DATA_MODEL :131 —
    ``None`` allowed for a decision made directly): the recommendation
    row is never modified here, and no existence pre-lookup is done —
    the FK declaration carries the constraint (R-D2.3; SQLite FK
    PRAGMA is off by default, so runtime enforcement is environment-
    dependent — recorded limitation). ``decision_reason`` is nullable
    (DATA_MODEL :132); reason collection is a Phase 7 UI responsibility
    (R-D2.4).

    Raises:
        ValueError: ``final_category`` is outside the domain vocabulary
            (the P6-1 validator — unknown, misspelled, lowercase, or
            empty values all fast-fail).
    """
    # 1. Vocabulary validation (R-D2.1) — fast-fail before any DB touch.
    # All six categories are valid here (including DELETE_CANDIDATE);
    # the P6-3 unreachable rule governs the AI path only.
    validate_recommended_category(final_category)

    # 2. Row assembly — append-only (R-D2.2): a new row per call,
    # single clock (the change time — FR-10).
    row = UserDecision(
        repository_id=repository_id,
        recommendation_id=recommendation_id,
        final_category=final_category,
        decision_reason=decision_reason,
        created_at=utc_now_naive(),
    )

    # 3. One commit per call (P3-1 convention); return the persisted row.
    session.add(row)
    session.commit()

    # 4. Logging discipline (R-D6): repository id and category only —
    # no repository content, no tokens (P6-4 R-S5 mirror). User actions
    # always record (no skip path), so this log always fires on success.
    logger.info(
        "user decision recorded: repository_id=%s category=%s",
        repository_id,
        final_category,
    )
    return row


def get_current_decision(session: Session, repository_id: UUID) -> UserDecision | None:
    """Return the repository's current decision, or ``None`` without history.

    DATA_MODEL :137 — "현재 결정은 가장 최근의 유효한 결정": the first
    row of the ``(created_at, id)`` **descending** order (the reverse of
    the P5-5 ``list_evaluations`` deterministic-order precedent; the id
    tie-break keeps the order deterministic within one timestamp).
    Repository scoping is mandatory (DATA_MODEL :172-173); the
    ``(repository_id)`` index serves the lookup.
    """
    stmt = (
        select(UserDecision)
        .where(UserDecision.repository_id == repository_id)
        .order_by(UserDecision.created_at.desc(), UserDecision.id.desc())
        .limit(1)
    )
    return session.scalars(stmt).first()


def list_decision_history(session: Session, repository_id: UUID) -> list[UserDecision]:
    """Return every decision row of one repository, ``(created_at, id)`` ascending.

    The full append-only history (DATA_MODEL :137/:183 — never removed
    unconditionally); the Decision History screen (FR-09, Phase 7) is
    the consumer. Rows of other repositories never mix in
    (repository-scoped query — DATA_MODEL :172-173). Ordering mirrors
    the P5-5 ``list_evaluations`` ``(created_at, id)`` precedent (id
    tie-break keeps the order deterministic within one timestamp).
    """
    stmt = (
        select(UserDecision)
        .where(UserDecision.repository_id == repository_id)
        .order_by(UserDecision.created_at, UserDecision.id)
    )
    return list(session.scalars(stmt))
