"""Comparison persistence helpers (Phase 8-4).

Thin application-layer helpers over the comparison domain model
(``app.domain.comparison.models``): ``save_comparison_results`` and
``list_comparison_relations``. The per-call commit convention mirrors P3-1
``analysis_persistence`` / P4-1 ``evidence_persistence`` / P5-5
``evaluation_persistence`` / P6-4 ``recommendation_persistence``: one
helper call is one committed transaction, so every comparison row of one
call lands atomically (the P8-4 atomicity ruling - everything stays
in memory until the single final commit; any failure before it leaves
zero rows).

Coordinator rulings materialized here (P8-1 docstring inheritance - do
not change without Coordinator approval):

- **Ruling 2 - duplicate semantics**: the pair+type UNIQUE
  ``uq_repository_relations_pair_type_key`` is the same-order last
  resort. ``save_comparison_results`` pre-checks the triple surface
  (normalized pair + relation types about to be written - the same
  surface as the UNIQUE) **before any write** (ruling 2 verbatim: "the
  persistence layer pre-checks before commit") and raises
  :class:`ComparisonConflictError` citing the run ids - silent overwrite
  is forbidden (the Recommendation 0..1 precedent). Re-analysis creates
  new run ids -> a new pair key -> existing rows are preserved
  (append-only inter-run history, DATA_MODEL :183 no-cascade
  philosophy).
- **Ruling 3 - repository-level dedup is NOT enforced**: the schema
  keys on run pairs; different runs of the same two repositories are
  different keys. Observation only (R-Y8.3 grade) - this wave enforces
  nothing at repository level.
- **Normalization contract (ruling 1 / R-84.2)**: the pair ids arrive
  in canonical UUID-string order - the orchestration layer normalizes
  after run resolution. This helper does **not** re-normalize: a direct
  reversed-order call converges on the honestly recorded reversed-pair
  limitation (the schema UNIQUE fires on same-order pairs only; the P8-1
  record stands).

Design decisions (smallest reasonable choices - recorded in the P8-4
implementer report):

- **IntegrityError backstop**: a narrow catch around the commit (the
  P7-3 W-4 discipline) - ``session.rollback()`` first (SQLAlchemy
  requires it after a failed commit; the caller's session stays usable -
  the R-S4.6/P5-5 precedent), then :class:`ComparisonConflictError`
  with the original chained as ``__cause__``. The backstop treats any
  commit-time IntegrityError as a duplicate/race (the R-S4.6
  vocabulary); a foreign-key misuse by a direct caller also lands here
  (caller bug - the chained cause carries the specifics).
- **Zero-row outcome**: an empty ``results`` sequence returns ``[]``
  without any DB touch - the honest "every dimension skipped" state has
  nothing to save atomically, and the helper never commits the
  caller's unrelated pending changes (caller owns the session).
- **Defensive re-validation** (R-S2.3 mirror): ``validate_relation_type``
  per row + a non-empty-after-strip ``explanation`` check + the FR-08
  grounding enforcement (non-empty ``evidence_ids`` - the R-S2.2 :169
  precedent) - fast-fail guards against callers outside the policy path.
  ``score`` passes
  through (the documented contract: P8-2 fast-fails the 0-100 range at
  construction and the P8-3 schema bounds it - the P5-5 "not
  re-validated here" precedent). A persisted row always carries an int
  score: a deferred/skipped dimension records **no row**, so NULL never
  occurs on this path (the column stays nullable per DATA_MODEL :147).
- **Single clock** (R-S2.4 mirror): one ``utc_now_naive()`` per call
  for every row's ``created_at``.
- ``evidence_ids_json`` is ``list(result.evidence_ids)`` - the P8-2
  sorted tuple becomes the persisted JSON list (FR-08 evidence links;
  the P8-1 JSON-column convention).
- ``sub_signals`` are **not persisted**: ``RepositoryRelation`` has 8
  fields (P8-1 measurement) and no sub-signal column - the deterministic
  sub-signal disclosure lives in the explanation text. Honest record.
- Foreign keys are enforced by the database, not by app-level existence
  checks (P3-1 convention). SQLite does not enable ``PRAGMA
  foreign_keys`` by default and ``build_engine`` does not set it - tests
  enable it per engine; production enforcement is a recorded limitation
  (the P3-1/P5-5 record stands).
- ``list_comparison_relations`` is pair-scoped and **order-agnostic**
  (both directions match - a read should not depend on write-order
  discipline), ``(created_at, id)`` ascending (the ``list_evaluations``
  precedent: one save per pair means one ``created_at``; the id
  tie-break keeps the order deterministic).
"""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.comparison import ComparisonDimensionResult
from app.domain.comparison.models import RepositoryRelation, validate_relation_type
from app.domain.repositories.models import utc_now_naive


class ComparisonConflictError(Exception):
    """Comparison results for the run pair already exist (409 grade).

    Raised by the save-layer triple pre-check (ruling 2 - no silent
    overwrite; the message cites the run ids and the existing types) and
    by the IntegrityError commit backstop (the original chained as
    ``__cause__``). Mirrors the ``ReevaluationError`` persistence-failure
    tier: the P8-5 API maps this single class to 409.
    """


def save_comparison_results(
    session: Session,
    *,
    source_analysis_run_id: UUID,
    target_analysis_run_id: UUID,
    results: Sequence[ComparisonDimensionResult],
) -> list[RepositoryRelation]:
    """Persist comparison dimension results as rows; one commit; return them.

    Maps every ``ComparisonDimensionResult`` to a ``RepositoryRelation``
    row: ``relation_type`` (defensively re-validated), ``score`` ->
    ``similarity_score`` (int - a persisted row never carries NULL; a
    skipped/deferred dimension records no row), ``explanation`` (defensive
    non-empty check), ``evidence_ids`` -> ``evidence_ids_json`` (list of
    the P8-2-sorted strings), and one shared ``created_at`` from
    ``utc_now_naive()`` (single clock). The pair ids are the caller's
    canonical (normalized) order - this helper does not re-normalize (the
    normalization contract above).

    Check order: row assembly (pure fast-fails, no DB touch) -> ruling 2
    triple pre-check (read) -> ``add_all`` + one commit. The IntegrityError
    backstop rolls the session back before re-raising wrapped, so the
    persisted state stays at zero rows and the caller's session remains
    usable.

    Raises:
        ValueError: a relation type is outside the domain vocabulary, an
            explanation is empty after strip, or the result carries no
            evidence ids (FR-08 grounding enforcement - defensive guards;
            the sanctioned policy/schema path cannot produce these).
        ComparisonConflictError: rows for the same (pair, type) triple
            already exist (pre-check), or the commit hit an integrity
            violation (backstop; the original is chained as ``__cause__``).
    """
    # 1. Zero-row outcome: no DB touch, no commit (documented above).
    if not results:
        return []

    # 2. Row assembly with defensive re-validation (R-S2.3 mirror) -
    # every fast-fail happens before any DB touch.
    now = utc_now_naive()
    rows: list[RepositoryRelation] = []
    for result in results:
        validate_relation_type(result.relation_type)
        if not result.explanation.strip():
            raise ValueError(
                "comparison result explanation must be non-empty "
                f"(relation_type={result.relation_type})"
            )
        if not result.evidence_ids:
            # FR-08 grounding enforcement (the R-S2.2 :169 precedent):
            # every comparison claim links evidence. The sanctioned paths
            # structurally guarantee >= 1 (the P8-2 citation check skips a
            # dimension with zero citable rows; the P8-3 schema requires
            # >= 1; the derivation union inherits the purpose citations) -
            # the guard fast-fails callers outside the policy.
            raise ValueError(
                f"comparison result carries no evidence ids "
                f"(relation_type={result.relation_type}); FR-08 requires "
                f"evidence linked to every comparison claim"
            )
        rows.append(
            RepositoryRelation(
                source_analysis_run_id=source_analysis_run_id,
                target_analysis_run_id=target_analysis_run_id,
                relation_type=result.relation_type,
                similarity_score=result.score,
                explanation=result.explanation,
                evidence_ids_json=list(result.evidence_ids),
                created_at=now,
            )
        )

    # 3. Ruling 2 pre-check - the triple surface (normalized pair + the
    # relation types about to be written), before any write. Silent
    # overwrite is forbidden; the message cites the run ids.
    types_about_to_write = sorted({row.relation_type for row in rows})
    existing = sorted(
        session.scalars(
            select(RepositoryRelation.relation_type).where(
                RepositoryRelation.source_analysis_run_id == source_analysis_run_id,
                RepositoryRelation.target_analysis_run_id == target_analysis_run_id,
                RepositoryRelation.relation_type.in_(types_about_to_write),
            )
        )
    )
    if existing:
        raise ComparisonConflictError(
            f"comparison results already exist for analysis run pair "
            f"({source_analysis_run_id}, {target_analysis_run_id}): "
            f"{existing}; silent overwrite is forbidden; re-analyze to "
            f"create a new run pair"
        )

    # 4. One commit per call (P3-1 convention); the narrow IntegrityError
    # backstop rolls back first so the session stays usable and the
    # persisted state stays at zero rows.
    session.add_all(rows)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ComparisonConflictError(
            f"comparison persistence failed for analysis run pair "
            f"({source_analysis_run_id}, {target_analysis_run_id}): "
            f"integrity violation (duplicate or race); silent overwrite "
            f"is forbidden"
        ) from exc
    return rows


def list_comparison_relations(
    session: Session,
    run_id_a: UUID,
    run_id_b: UUID,
) -> list[RepositoryRelation]:
    """One run pair's relation rows, order-agnostic, ``(created_at, id)`` asc.

    Both directions match (``(a, b)`` or ``(b, a)``): writes are stored in
    canonical normalized order, but a read should not depend on the
    caller's ordering discipline - the P8-5 relations route can pass the
    two run ids in whatever order its resolution produced. Rows of other
    pairs never mix in (pair-scoped query).
    """
    stmt = (
        select(RepositoryRelation)
        .where(
            or_(
                and_(
                    RepositoryRelation.source_analysis_run_id == run_id_a,
                    RepositoryRelation.target_analysis_run_id == run_id_b,
                ),
                and_(
                    RepositoryRelation.source_analysis_run_id == run_id_b,
                    RepositoryRelation.target_analysis_run_id == run_id_a,
                ),
            )
        )
        .order_by(RepositoryRelation.created_at, RepositoryRelation.id)
    )
    return list(session.scalars(stmt))
