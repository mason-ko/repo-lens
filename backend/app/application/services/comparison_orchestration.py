"""Comparison orchestration service (Phase 8-4).

DEVELOPMENT_PLAN Phase 8 task 6 (relation result persistence; completion
criteria :218-221), on top of the P8-2
deterministic policy and the P8-3 LLM semantic layer. ``compare_repositories``
assembles Flow C (PRD :51-55 - two or more repositories selected, the system
compares tech stack, dependencies, structure, and project purpose, every
similarity/difference claim carries evidence) for one repository pair:

``compare_repositories(session, repository_a_id, repository_b_id, llm_client)``

1. guards (self-pair, same-run) ->
2. repository rows (``AnalysisRepositoryNotFoundError`` reused - single
   source, the P7-2 W-1 cross-module import precedent) ->
3. run resolution (latest comparable run per repository) ->
4. pair normalization (ruling 1) + early pair-level pre-check (ruling 2) ->
5. facts/evidence load (``_load_facts``/``_load_evidence`` mirror) + the
   full-form run-to-repository validation ->
6. deterministic dimensions (P8-2 ``compare_runs`` - TECH_STACK then
   STRUCTURE, results + skips) ->
7. purpose precondition (P8-3 ``purpose_grounding`` both sides non-empty) ->
8. LLM purpose execution (injected client) + deferred detection ->
9. POSSIBLE_DUPLICATE derivation (FR-08 :147 - ruling 5, this wave's rule) ->
10. persistence (single commit - the atomicity ruling).

Return shape (P8-5 consumes both parts): :class:`ComparisonOutcome` -
``rows`` (the persisted ``RepositoryRelation`` rows) + ``skips`` (the
honest deferrals, ``ComparisonSkip`` with the pinned reason-code
vocabulary). A frozen dataclass rather than the P8-2 bare tuple: the
outcome crosses the API boundary in P8-5 and named fields document
themselves (worker decision).

Coordinator rulings materialized here (owner-review grade; recorded in
the P8-4 implementer report - do not change without Coordinator approval):

- **Run resolution ruling**: per repository, the latest **terminal
  non-FAILED** run - ``{SUCCEEDED, PARTIALLY_SUCCEEDED}`` (the
  ``TERMINAL_RUN_STATUSES`` minus FAILED set; ``analysis/models.py``
  :66/:69-71 measured), ``(started_at, id)`` DESC (the P7-1
  ``list_repository_analysis_runs`` convention). Rationale: both statuses
  carry persisted status facts + evidence; a ``FAILED`` run has no
  grounding guarantee (the reevaluate "never attempt an evaluation on a
  failed analysis" grade); ``PARTIALLY_SUCCEEDED`` truncation is honestly
  disclosed downstream (the P8-2 ruling - the explanation's truncation
  line); non-terminal (PENDING/RUNNING) runs are excluded - an in-flight
  analysis has no stable fact set. A side without a comparable run
  contributes **no facts/evidence** -> every dimension skips honestly
  through the pinned policy/grounding codes (completion criterion 4 -
  "comparisons with insufficient analysis information are deferred").
  Comparability is monotonic (run status transitions are forward-only
  from RUNNING, P3-1), so a side resolving to None now resolved to None
  for any earlier comparison of the same repository either.
- **Atomicity ruling**: everything stays in memory until the single
  final persistence commit. Every failure - ``ComparisonSemanticError``,
  an unwrapped ``ValueError`` (input-contract / the full-form validation),
  an ``IntegrityError`` (wrapped by the save-layer backstop) - propagates
  with **zero rows** persisted (PROJECT_CONTEXT 7.6 decision 11 + the
  P8-3 handoff "zero-row error mapping"). A skip is **not** an error: an
  honest skip records no row for its dimension while the other
  dimensions' rows save normally. The API error mapping (404/409/502) is
  P8-5 scope (the reevaluation trigger precedent).
- **Guards (P8-1 ruling 4)**: ``repository_a_id == repository_b_id`` ->
  ValueError (a comparison needs two or more repositories); both sides
  resolving to the same run -> ValueError (defensive - distinct
  repository rows cannot share a run through the foreign key; the guard
  is pinned with a faked resolver). Messages quote the received ids
  (rule-2 discipline).
- **Pair normalization (ruling 1 / R-84.2)**: after run resolution the
  pair is canonical-ordered by UUID **string** comparison -> the
  ``source_analysis_run_id`` / ``target_analysis_run_id`` storage keys.
  ``(A, B)`` and ``(B, A)`` converge on one key. Recorded distinction:
  the explanations' "run A"/"run B" tokens describe the **call-side**
  order (the P8-2 policy vocabulary - side A is the caller's first
  repository), while the storage keys are canonical; the two vocabularies
  are deliberately distinct.

Pre-check layers (ruling 2 - three strata, each faithful to its spec
sentence):

1. **Early pair-level check** (this module, step 4 - the R-84.3 flow
   position, before facts load and before any LLM cost): any existing
   row for the canonical pair -> :class:`ComparisonConflictError` citing
   the run ids. Pair-level (not triple) because the relation types are
   not known before computation and ruling 2's "same-run re-comparison
   -> conflict error" is unconditional; it subsumes the triple surface.
   The save-layer triple pre-check (stratum 2) protects direct ``save``
   callers. A partial-history pair (an earlier comparison saved only some
   dimensions) re-comparing the same runs is a conflict under the
   append-only philosophy - re-analyze to create new run ids -> a new
   pair key (ruling 2 verbatim).
2. **Save-layer triple pre-check** (``comparison_persistence`` - ruling 2
   verbatim "the persistence layer pre-checks before commit").
3. **IntegrityError backstop** (narrow catch, same module - the P7-3
   W-4 discipline).

Normalization also makes stratum 1 effective for **reversed** re-
comparisons: ``(B, A)`` canonicalizes to the stored key, so the
app-layer check catches what the same-order UNIQUE cannot (the P8-1
honest limitation stands for direct schema-level writes only).

Full-form run-to-repository validation (P8-2/P8-3 handoff candidate -
worker decision, owner-review grade): this module holds the
``AnalysisRun`` rows, so the handed-off check is materialized here -
every loaded Evidence row must carry ``repository_id`` == the side's
repository (DATA_MODEL :85 via the run row: the run's ``repository_id``
is authoritative; the load query keys runs by repository). A mismatch is
a data-integrity anomaly the write-side ``issue_evidence`` guard should
prevent -> **unwrapped ValueError** citing the run/repository ids (the
"surface, do not conceal" discipline - P8-3 context decision 10
precedent; contradictory data is not an honest skip, and the atomicity
ruling lists unwrapped ValueError among the zero-row failures). Facts
carry no ``repository_id`` column and are run-scoped by the load query -
structurally consistent. Scope note: the validation covers the loaded
evidence rows of both sides; it does not re-verify Evidence references
inside results (the P8-2 policy attribution + the P8-3 validation own
those layers).

POSSIBLE_DUPLICATE derivation (ruling 5 - FR-08 :147 verbatim: "do not
judge duplicate merely because the same language or framework is used";
the rule is a **proposal**, owner-review grade):

- **Inputs**: the PURPOSE dimension row + the TECH_STACK row's
  ``dependencies`` sub-signal ``shared_members`` (the P8-2/P8-3 handoff
  surfaces). Languages are **never** a derivation input - not even as
  exact match (constraint i: the P8-2 ``languages`` shared_members feed
  the TECH_STACK explanation only).
- **Rule** (all three must hold): (1) the PURPOSE row exists - a purpose
  skip/deferral (``no_citable_evidence``/``deferred_judgement``) forbids
  derivation (constraint ii - no row = honest); (2) purpose score >=
  ``_DUPLICATE_MIN_PURPOSE_SCORE`` (70 - the proposed threshold);
  (3) the dependencies sub-signal exists with >= 1 shared normalized
  package name (corroboration beyond language/framework identity - the
  spec's candidate-2 combination).
- **Score**: the purpose score **passes through** (constraint iv - no
  score invention; the derived claim's strength is exactly the purpose
  judgement itself, and the passthrough keeps the score's meaning
  consistent across the pair's rows).
- **Evidence** (constraint iii - FR-08 evidence per claim): the sorted
  union of the PURPOSE row's citations (schema-guaranteed >= 1) and the
  TECH_STACK row's citations - the union grounds both the semantic claim
  and the package-corroboration claim. Re-deriving per-category citations
  here would duplicate the policy's citation discipline (priority/cap/
  attribution) - recorded limitation.
- **Explanation**: a deterministic ASCII template with data tokens
  (scores, the shared-package count - the P8-2 dependencies line carries
  counts, not names; the template discipline inherits). ``sub_signals=()``
  (no column - schema identity with the PURPOSE row).
- **Timing**: within the same call, after the PURPOSE row is decided (the
  wave plan's "derivation"); on-demand re-derivation is out of scope
  (P8-5/future). A derivation that does not fire is **not a skip** - the
  rule did not meet its bar; the absence is honest and no reason-code
  vocabulary exists for it.

Session lifecycle: the **caller owns** the session (the ``reevaluate_
repository`` precedent). The commit boundary is
``comparison_persistence.save_comparison_results`` alone (all rows, one
transaction); rollback happens only in the save-layer IntegrityError
backstop. Every step before persistence is read-only.

Logging discipline (P3-4/P5-5 mirror): run ids, counts, and pinned
reason codes only - never repository content, tokens, or authorization
headers (ARCHITECTURE section 10, AGENTS.md safety). The LLM client is
**parameter-injected** (no construction here); the ``llm_enabled``/
``llm_model`` API gate is P8-5 scope. The prompt-version recording gap is
inherited from P8-3 (``RepositoryRelation`` has no ``prompt_version``
column - rows carry no version; honest record, owner queue). Domain files
are read-only (no-contact - R-84.1).
"""

import logging
from dataclasses import dataclass
from typing import Final
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.comparison import (
    PURPOSE_RELATION_TYPE,
    SKIP_DEFERRED_JUDGEMENT,
    SKIP_NO_CITABLE_EVIDENCE,
    ComparisonDimensionResult,
    ComparisonSkip,
    compare_runs,
    execute_purpose_comparison,
    is_deferred_judgement,
    purpose_grounding,
)
from app.application.services.analysis_orchestration import (
    AnalysisRepositoryNotFoundError,
)
from app.application.services.comparison_persistence import (
    ComparisonConflictError,
    save_comparison_results,
)
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.comparison.models import RepositoryRelation, validate_relation_type
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.llm.client import OpenAIClient

logger = logging.getLogger(__name__)

# The comparable run statuses (run-resolution ruling): terminal
# non-FAILED = ``TERMINAL_RUN_STATUSES`` - {FAILED} (analysis/models.py
# :69-72). Restated pinned vocabulary (the P8-2 restatement precedent -
# drift fails the domain tests).
_COMPARABLE_RUN_STATUSES: Final[frozenset[str]] = frozenset(
    {"SUCCEEDED", "PARTIALLY_SUCCEEDED"}
)

# Derivation constants (ruling 5 - the proposal; owner-review grade).
_TECH_STACK_RELATION_TYPE: Final[str] = validate_relation_type("TECH_STACK_SIMILARITY")
_POSSIBLE_DUPLICATE_RELATION_TYPE: Final[str] = validate_relation_type(
    "POSSIBLE_DUPLICATE"
)
_DEPENDENCIES_SUB_SIGNAL: Final = "dependencies"
# The proposed duplicate threshold: a purpose similarity of 70/100 or
# more ("high similarity" band - above the midpoint, conservative for a
# strong claim). Owner-review grade; the report records the proposal +
# the alternative candidate.
_DUPLICATE_MIN_PURPOSE_SCORE: Final = 70

# Fixed opaque not-found message - mirrors the analysis_orchestration
# convention (the exception class is imported single-source; the fixed
# message string carries no repository content).
_MSG_REPOSITORY_NOT_FOUND = "repository not found"


@dataclass(frozen=True, slots=True)
class ComparisonOutcome:
    """One comparison call's result: the persisted rows + the honest skips.

    ``rows`` are the committed ``RepositoryRelation`` rows (empty when
    every dimension skipped - the zero-row outcome performs no DB touch);
    ``skips`` are the deferred dimensions (``ComparisonSkip`` - pinned
    relation type + reason code; a skip records no row). Both parts are
    consumed by P8-5 (the relations route + the honest-disclosure
    surface). Attribute access on the rows requires an open session
    (SQLAlchemy default commit expiry - the session is caller-owned).
    """

    rows: list[RepositoryRelation]
    skips: list[ComparisonSkip]


# --- load / resolution helpers (evaluation_orchestration mirror) --------------


def _get_repository(session: Session, repository_id: UUID) -> Repository:
    """The repository row; ``AnalysisRepositoryNotFoundError`` when absent.

    The single-source error class (imported from ``analysis_orchestration``
    - the P7-2 W-1 cross-module import precedent); the P8-5 API maps it
    to 404.
    """
    row = session.scalar(select(Repository).where(Repository.id == repository_id))
    if row is None:
        raise AnalysisRepositoryNotFoundError(_MSG_REPOSITORY_NOT_FOUND)
    return row


def _latest_comparable_run(session: Session, repository_id: UUID) -> AnalysisRun | None:
    """The repository's latest terminal non-FAILED run, or ``None``.

    The run-resolution ruling: ``{SUCCEEDED, PARTIALLY_SUCCEEDED}``
    ordered ``(started_at, id)`` DESC (the P7-1 convention). ``None``
    means the side contributes no facts/evidence - every dimension skips
    honestly through the pinned codes.
    """
    stmt = (
        select(AnalysisRun)
        .where(
            AnalysisRun.repository_id == repository_id,
            AnalysisRun.status.in_(_COMPARABLE_RUN_STATUSES),
        )
        .order_by(AnalysisRun.started_at.desc(), AnalysisRun.id.desc())
        .limit(1)
    )
    return session.scalar(stmt)


def _load_facts(session: Session, run_id: UUID) -> list[RepositoryFact]:
    """The run's fact rows, deterministically ordered.

    ``(category, fact_key)`` ascending - the unique constraint
    ``(analysis_run_id, category, fact_key)`` makes this a stable total
    order (the evaluation_orchestration ``_load_facts`` mirror).
    """
    stmt = (
        select(RepositoryFact)
        .where(RepositoryFact.analysis_run_id == run_id)
        .order_by(RepositoryFact.category, RepositoryFact.fact_key)
    )
    return list(session.scalars(stmt))


def _load_evidence(session: Session, run_id: UUID) -> list[Evidence]:
    """The run's evidence rows, ``id`` ascending (the mirror - the
    deterministic order keeps the P8-3 per-side grounding cap stable)."""
    stmt = (
        select(Evidence).where(Evidence.analysis_run_id == run_id).order_by(Evidence.id)
    )
    return list(session.scalars(stmt))


def _validate_evidence_attribution(
    evidence: list[Evidence], run: AnalysisRun, repository_id: UUID
) -> None:
    """The full-form run-to-repository validation (DATA_MODEL :85).

    Every loaded Evidence row must point at the side's repository (the
    run's ``repository_id`` is authoritative - the load query keys runs
    by repository). A mismatch is a data-integrity anomaly the
    write-side ``issue_evidence`` guard should prevent -> unwrapped
    ValueError citing the run/repository ids (the surface-don't-conceal
    discipline; contradictory data is not an honest skip). An empty list
    (a side without a comparable run) passes trivially.
    """
    mismatched = {
        row.repository_id for row in evidence if row.repository_id != repository_id
    }
    if mismatched:
        raise ValueError(
            f"evidence rows for analysis run {run.id} point at "
            f"{sorted(str(item) for item in mismatched)} instead of the "
            f"run's repository {repository_id} (DATA_MODEL :85 consistency)"
        )


def _canonical_pair(run_a_id: UUID, run_b_id: UUID) -> tuple[UUID, UUID]:
    """The canonical storage-key order (ruling 1 - UUID string comparison).

    ``(A, B)`` and ``(B, A)`` converge on one key. The policy is
    order-independent (set operations), so this is storage-key
    discipline only - the explanations' "run A"/"run B" tokens keep
    describing the call-side order (the module docstring record).
    """
    if str(run_a_id) <= str(run_b_id):
        return run_a_id, run_b_id
    return run_b_id, run_a_id


def _precheck_pair_conflict(
    session: Session, source_run_id: UUID, target_run_id: UUID
) -> None:
    """The early pair-level pre-check (stratum 1 - before load/LLM cost).

    Any existing row for the canonical pair -> ``ComparisonConflictError``
    citing the run ids and the existing types (ruling 2 - same-run
    re-comparison is a conflict; silent overwrite is forbidden). The
    types are not known before computation, hence pair-level; the
    save-layer triple pre-check (stratum 2) covers ruling 2's verbatim
    surface for direct callers.
    """
    existing = sorted(
        session.scalars(
            select(RepositoryRelation.relation_type).where(
                RepositoryRelation.source_analysis_run_id == source_run_id,
                RepositoryRelation.target_analysis_run_id == target_run_id,
            )
        )
    )
    if existing:
        raise ComparisonConflictError(
            f"comparison results already exist for analysis run pair "
            f"({source_run_id}, {target_run_id}): {existing}; silent "
            f"overwrite is forbidden; re-analyze to create a new run pair"
        )


# --- POSSIBLE_DUPLICATE derivation (ruling 5 - FR-08 :147) ---------------------


def _derive_possible_duplicate(
    purpose: ComparisonDimensionResult,
    deterministic: list[ComparisonDimensionResult],
) -> ComparisonDimensionResult | None:
    """The derived POSSIBLE_DUPLICATE row, or ``None`` when the rule's bar
    is not met (the proposal - owner-review grade; the module docstring
    records the full rule).

    The bar (all three): the PURPOSE row exists (the caller only invokes
    this with a decided row - a skip/deferral never reaches here); the
    purpose score >= ``_DUPLICATE_MIN_PURPOSE_SCORE``; the TECH_STACK
    dependencies sub-signal carries >= 1 shared normalized package name
    (corroboration beyond language/framework identity - languages are
    never a derivation input, FR-08 :147). The score passes through (no
    invention); the evidence ids are the sorted union of the purpose and
    TECH_STACK citations (FR-08 per-claim grounding); ``sub_signals=()``
    (no column - schema identity with the PURPOSE row).
    """
    tech = next(
        (
            row
            for row in deterministic
            if row.relation_type == _TECH_STACK_RELATION_TYPE
        ),
        None,
    )
    if tech is None:
        return None
    dependencies = next(
        (
            signal
            for signal in tech.sub_signals
            if signal.name == _DEPENDENCIES_SUB_SIGNAL
        ),
        None,
    )
    if dependencies is None or not dependencies.shared_members:
        return None
    if purpose.score < _DUPLICATE_MIN_PURPOSE_SCORE:
        return None
    explanation = (
        f"Derived possible-duplicate judgement: purpose similarity "
        f"{purpose.score}/100 (threshold {_DUPLICATE_MIN_PURPOSE_SCORE}); "
        f"shared dependency packages: {len(dependencies.shared_members)}; "
        f"language or framework identity alone never derives this "
        f"judgement."
    )
    return ComparisonDimensionResult(
        relation_type=_POSSIBLE_DUPLICATE_RELATION_TYPE,
        # Passthrough (constraint iv): the derived claim's strength is the
        # purpose judgement itself - no score invention.
        score=purpose.score,
        explanation=explanation,
        evidence_ids=tuple(sorted({*purpose.evidence_ids, *tech.evidence_ids})),
        sub_signals=(),
    )


# --- public entry point --------------------------------------------------------


def compare_repositories(
    session: Session,
    repository_a_id: UUID,
    repository_b_id: UUID,
    llm_client: OpenAIClient,
) -> ComparisonOutcome:
    """Compare two repositories end to end; persist the rows; return both parts.

    Flow (the module docstring records every ruling): guards -> repository
    rows -> run resolution -> normalization + early pair-level pre-check ->
    facts/evidence load + full-form validation -> deterministic dimensions
    (P8-2) -> purpose precondition + LLM execution (P8-3, injected client)
    + deferred detection -> POSSIBLE_DUPLICATE derivation (FR-08 :147) ->
    single-commit persistence. Everything stays in memory until the final
    commit: any failure propagates with zero rows persisted (the
    atomicity ruling); honest skips record no row while other dimensions
    save normally.

    Args:
        session: the caller-owned session (the commit boundary is
            ``save_comparison_results`` alone; rollback happens only in
            the save-layer backstop).
        repository_a_id / repository_b_id: the two compared repositories
            (distinct - a self-pair is a ValueError; side A is the
            caller's first repository, which the explanations' "run A"
            vocabulary describes).
        llm_client: the injected OpenAI-compatible client for the purpose
            dimension (parameter injection - no construction here; the
            ``llm_enabled``/``llm_model`` gate is P8-5 scope).

    Returns:
        :class:`ComparisonOutcome` - the persisted ``RepositoryRelation``
        rows (empty for the zero-row outcome) + the honest ``skips``
        (pinned reason codes; both consumed by P8-5).

    Raises:
        ValueError: the self-pair guard, the same-run guard (defensive),
            or the full-form run-to-repository validation (a data-
            integrity anomaly - unwrapped, zero rows).
        AnalysisRepositoryNotFoundError: a repository row is missing
            (the single-source class; P8-5 maps it to 404).
        ComparisonConflictError: the run pair already has comparison rows
            (early pair-level pre-check or the save-layer backstop; the
            message cites the run ids; P8-5 maps it to 409).
        ComparisonSemanticError: the purpose execution failed (P8-3 -
            LLM call, schema parsing, validation; P8-5 maps it to 502;
            zero rows).
    """
    # 1. Self-pair guard (ruling 4 - a comparison needs two repositories;
    # the DEVELOPMENT_PLAN Phase 8 completion criterion).
    if repository_a_id == repository_b_id:
        raise ValueError(f"cannot compare a repository with itself: {repository_a_id}")

    # 2. Repository rows (both must exist - the single-source error class).
    repository_a = _get_repository(session, repository_a_id)
    repository_b = _get_repository(session, repository_b_id)

    # 3. Run resolution (latest terminal non-FAILED run per repository).
    run_a = _latest_comparable_run(session, repository_a_id)
    run_b = _latest_comparable_run(session, repository_b_id)

    # 4. Same-run guard (defensive - distinct repository rows cannot share
    # a run through the FK; pinned with a faked resolver).
    if run_a is not None and run_b is not None and run_a.id == run_b.id:
        raise ValueError(f"both sides resolved to the same analysis run: {run_a.id}")

    # 5. Pair normalization (ruling 1) + early pair-level pre-check
    # (stratum 1 - before facts load and before any LLM cost). A side
    # without a comparable run has no run id: no pair key, no rows are
    # possible (a result requires both sides' data), and no conflict can
    # exist (comparability is monotonic).
    source_run_id: UUID | None = None
    target_run_id: UUID | None = None
    if run_a is not None and run_b is not None:
        source_run_id, target_run_id = _canonical_pair(run_a.id, run_b.id)
        _precheck_pair_conflict(session, source_run_id, target_run_id)

    # 6. Facts/evidence load (the evaluation_orchestration mirror). A
    # side without a run contributes empty lists - the pinned skip codes
    # stay honest (no facts -> no_present_facts / no_usable_signals; no
    # evidence -> the grounding precondition skip). The full-form
    # validation runs per side (DATA_MODEL :85).
    facts_a: list[RepositoryFact] = []
    evidence_a: list[Evidence] = []
    if run_a is not None:
        facts_a = _load_facts(session, run_a.id)
        evidence_a = _load_evidence(session, run_a.id)
        _validate_evidence_attribution(evidence_a, run_a, repository_a.id)
    facts_b: list[RepositoryFact] = []
    evidence_b: list[Evidence] = []
    if run_b is not None:
        facts_b = _load_facts(session, run_b.id)
        evidence_b = _load_evidence(session, run_b.id)
        _validate_evidence_attribution(evidence_b, run_b, repository_b.id)

    # 7. Deterministic dimensions (P8-2 pure policy - order-independent
    # set operations; the pinned TECH_STACK -> STRUCTURE order).
    det_results, det_skips = compare_runs(facts_a, facts_b, evidence_a, evidence_b)
    results: list[ComparisonDimensionResult] = list(det_results)
    skips: list[ComparisonSkip] = list(det_skips)

    # 8. Purpose precondition (P8-3 handoff: ``purpose_grounding`` both
    # sides non-empty; either empty -> SKIP_NO_CITABLE_EVIDENCE, no row,
    # no LLM call).
    grounding_a = purpose_grounding(evidence_a)
    grounding_b = purpose_grounding(evidence_b)
    if not grounding_a or not grounding_b:
        skips.append(
            ComparisonSkip(
                relation_type=PURPOSE_RELATION_TYPE,
                reason=SKIP_NO_CITABLE_EVIDENCE,
            )
        )
    else:
        # 9. LLM purpose execution (injected client). ComparisonSemanticError
        # / unwrapped ValueError propagate - zero rows (atomicity ruling;
        # nothing has been written yet).
        purpose_result = execute_purpose_comparison(
            repository_a,
            repository_b,
            facts_a,
            facts_b,
            evidence_a,
            evidence_b,
            llm_client,
        )
        # 10. Deferred detection -> SKIP_DEFERRED_JUDGEMENT (no row);
        # else map to the dimension struct (the P8-3 handoff verbatim
        # mapping: score/explanation passthrough, sorted evidence ids,
        # sub_signals=()).
        if is_deferred_judgement(purpose_result):
            skips.append(
                ComparisonSkip(
                    relation_type=PURPOSE_RELATION_TYPE,
                    reason=SKIP_DEFERRED_JUDGEMENT,
                )
            )
        else:
            purpose_row = ComparisonDimensionResult(
                relation_type=PURPOSE_RELATION_TYPE,
                # Not None: the deferred branch above took the skip path.
                score=purpose_result.score,
                explanation=purpose_result.explanation,
                evidence_ids=tuple(sorted(purpose_result.evidence_ids)),
                sub_signals=(),
            )
            results.append(purpose_row)
            # 11. POSSIBLE_DUPLICATE derivation (FR-08 :147 - ruling 5;
            # same call, after the PURPOSE row is decided).
            derived = _derive_possible_duplicate(purpose_row, det_results)
            if derived is not None:
                results.append(derived)

    # 12. Persist (single commit - the atomicity ruling). A zero-row
    # outcome performs no DB touch (the save helper's documented
    # contract); the defensive guard below is unreachable (a result
    # requires both sides' data, which requires both runs).
    rows: list[RepositoryRelation] = []
    if results:
        if source_run_id is None or target_run_id is None:
            raise ValueError(
                "comparison produced results without both sides' runs "
                "(internal contract violation)"
            )
        rows = save_comparison_results(
            session,
            source_analysis_run_id=source_run_id,
            target_analysis_run_id=target_run_id,
            results=results,
        )

    # 13. Summary log (run ids/counts/reason codes only - never
    # repository content; the P3-4/P5-5 discipline).
    logger.info(
        "comparison computed: source_run_id=%s target_run_id=%s rows=%d "
        "skips=%d reasons=%s",
        source_run_id,
        target_run_id,
        len(rows),
        len(skips),
        [f"{skip.relation_type}:{skip.reason}" for skip in skips],
    )
    return ComparisonOutcome(rows=rows, skips=skips)
