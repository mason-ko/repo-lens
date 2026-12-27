"""Comparison API routes (Phase 8-5).

``POST /comparisons`` (synchronous trigger) and ``GET /comparisons``
(current-pair relation list) - the Flow C (PRD :51-55: two or more
repositories selected, the system compares, every similarity/difference
claim carries evidence, the user reviews) HTTP surface and the
``Comparison API`` of ARCHITECTURE. No ``/api`` prefix, consistent with
the existing routers (PROJECT_CONTEXT 7.2 decision 1). No authentication
(MVP local-first - the existing routers' convention).

**Synchronous execution** (the R-Y4 polling-rejection discipline + the
reevaluation R-D2 synchronous precedent - no background task, no
polling): the trigger runs the whole comparison and returns the result.
The route composes the P8-4 services without modifying them
(application layer is read-only consumption): ``compare_repositories``
returns the ``ComparisonOutcome`` (committed ``RepositoryRelation`` rows
+ honest ``ComparisonSkip`` deferrals) and ``list_comparison_relations``
serves the pair-scoped read. The LLM client is caller-injected: this
route is the SECOND production construction point of ``OpenAIClient`` in
``app/`` (the reevaluation trigger is the first); the constructor is
mirrored from ``infrastructure/llm/client.py`` (settings positional; the
context manager closes the owned ``httpx.Client``; the API key stays
private, section 10).

**R5 convergence gate** (ruling R-D2 mirror - verified BEFORE client
creation and any pipeline call):

- ``llm_enabled=False`` -> 409 + fixed message (the deterministic
  comparison dimensions stay LLM-independent inside the service; only
  this trigger requires evaluation - a deterministic-only comparison is
  a product decision held for the owner queue: it would need an
  orchestration signature change, out of scope).
- ``llm_enabled=True`` + ``llm_model=""`` -> 409 + fixed message
  (incomplete config - blocked before any LLM cost).

Wire contract (pinned for the P8-6 frontend client; the P7-1/P7-2/P7-3
contract blocks are the format precedent - do not drift):

```text
POST /comparisons
body: {"repository_a_id": "<uuid>", "repository_b_id": "<uuid>"}
200 -> {"relations": [ComparisonRelationOut], "skips": [ComparisonSkipOut]}
- ComparisonRelationOut: the 8 RepositoryRelation public fields
  (schemas/comparison.py). ComparisonSkipOut: relation_type + reason
  verbatim (pinned codes - no vocabulary invented at the route).
- Synchronous execution: the response is the completed comparison.
  Zero rows + non-empty skips is the honest deferral state (completion
  criterion 4 - "comparisons with insufficient analysis information are
  deferred"), NOT an error: the 200 payload visualizes the deferrals.
- Self pair (repository_a_id == repository_b_id) -> 422
  {"detail": <fixed message>} (ruling 1: the pure edge validation runs
  BEFORE the R5 gate; the service self-pair guard stays as
  defense-in-depth).
- Malformed body uuid -> FastAPI standard 422 (the body validation
  tier - deliberately asymmetric with the routers' opaque path ids).
- Gate refusals: 409 {"detail": <fixed message>} (x2 - before client
  creation and before the service call).
- Unknown repository (either side) -> 404
  {"detail": "repository not found"} (the analysis router constant
  reused read-only - the P7-2 W-1 / reevaluation precedent; the
  service raises AnalysisRepositoryNotFoundError before any write).
- Re-trigger of the same run pair -> 409 {"detail": <fixed message>}
  (the P8-4 conflict discipline passthrough: early pair-level pre-check
  or the save-layer backstop; the service message cites the run ids and
  is NEVER echoed - fixed message only, run ids reach the server log at
  most; re-analysis creates new run ids -> a new pair key -> no
  conflict).
- Semantic failure (ComparisonSemanticError - LLM call, schema parsing,
  Evidence validation) OR a service ValueError reached after the
  self-pair pre-check (the same-run defensive guard / the full-form
  attribution validation / the persistence defensive guards - all
  server-side anomalies) OR an unexpected IntegrityError (the save
  layer already wraps commit-time violations as
  ComparisonConflictError) -> 502 {"detail": "comparison did not
  complete"} (single fixed message; logger.error carries fixed text
  only - never repository content, explanations, evidence excerpts, or
  LLM output). Zero rows persist on every failure (the P8-4
  atomicity ruling); an unexpected exception outside the mapped types
  reaches FastAPI's generic 500 per the P1 convention (no code
  invented; the narrow catches keep the BLE001 discipline).

GET /comparisons?repository_a_id=<uuid>&repository_b_id=<uuid>
200 -> {"items": [ComparisonRelationOut], "count": <int>}
- Both query ids are required (the pair-scoped minimum); malformed ->
  FastAPI standard 422 (the query validation tier).
- Either repository missing -> 404 {"detail": "repository not found"}
  (the trigger mirror - existence checked BEFORE run resolution).
- Each side resolves to its CURRENT comparable run (the P8-4
  run-resolution ruling mirrored: latest terminal non-FAILED,
  {SUCCEEDED, PARTIALLY_SUCCEEDED}, (started_at, id) DESC) and the
  pair-scoped rows are listed, order-agnostic (a/b swap -> identical
  rows; (created_at, id) ascending passthrough).
- A side without a comparable run -> 200 {"items": [], "count": 0}
  (honest: no comparison data yet - no pair key, no rows are possible;
  NOT a 404/409).
- Historical rows: rows of older run pairs remain in the database
  (append-only, no deletion - DATA_MODEL :183); the latest-run
  resolution means this route surfaces the CURRENT comparison, so rows
  keyed to superseded run pairs naturally fall off this surface after a
  re-analysis (honest - re-triggering compares the new run pair).
```

Recorded conventions (AGENTS.md rule 7 - worker decisions in the
Phase 8-5 report):

- **Path shape**: ``/comparisons`` for both methods (Flow C vocabulary;
  POST = trigger, GET = list - resource-style, no path ids; the
  reevaluation route's ``/repositories/{id}/reevaluation`` shape is a
  repository-scoped action, comparison is a pair resource).
- **Response field naming**: the trigger envelope is ``relations`` +
  ``skips`` (mirrors ``ComparisonOutcome`` rows+skips); the list uses
  the P1 ``items``/``count`` envelope.
- **``_MSG_REPOSITORY_NOT_FOUND`` imported** from the no-contact
  analysis router (single source - the reevaluation.py precedent; the
  cross-router import is read-only constant reuse).
- **Run-resolution mirror**: the list route restates the P8-4 run
  ruling as a minimal query + a restated pinned status set (the
  P8-2/P8-4 restatement precedent - drift fails the domain tests);
  the orchestration module's private helper is NOT imported (private
  helpers are duplicated, never imported - the P4-3 decision 6
  lineage) and the application layer is read-only (no new public
  export). The ruling is behaviour-pinned by the API tests.
- **``relation_type`` Literal mirror** in the schemas module (the
  P7-1 W-4 convention; test-pinned against ``RELATION_TYPES`` drift -
  the API layer may import domain constants; domain autonomy
  constrains domain-layer imports only).
- **Live ORM serialization**: ``ComparisonOutcome.rows`` are committed
  live ORM objects (SQLAlchemy default commit expiry) - attribute
  access stays within the request session scope (``SessionDep``
  guarantees the open session); rows are never detached or cached
  beyond response construction (the P8-4 handoff record).
- **Fixed-message mapping with ``from None``** (the P7-2 W-7
  precedent): internal exception messages never reach the response or
  the exception chain; the 409/502 logs carry fixed text only - never
  repository content (run ids would be permissible per the P3-4
  convention but are not available at route level without duplicating
  the service's run resolution; the service logs the summary itself on
  success).
- **No self-pair edge pre-check on GET**: a same-repository query
  resolves one run on both sides; no rows can exist for a self pair
  (the trigger blocks it), so the honest 200 empty list is the correct
  answer - no extra validation invented.
"""

import logging
from typing import Annotated, Final
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.routes.analysis import _MSG_REPOSITORY_NOT_FOUND
from app.api.schemas.comparison import (
    ComparisonListResponse,
    ComparisonRelationOut,
    ComparisonSkipOut,
    ComparisonTriggerRequest,
    ComparisonTriggerResponse,
)
from app.application.comparison import ComparisonSemanticError, ComparisonSkip
from app.application.services.analysis_orchestration import (
    AnalysisRepositoryNotFoundError,
)
from app.application.services.comparison_orchestration import compare_repositories
from app.application.services.comparison_persistence import (
    ComparisonConflictError,
    list_comparison_relations,
)
from app.domain.analysis.models import AnalysisRun
from app.domain.comparison.models import RepositoryRelation
from app.domain.repositories.models import Repository
from app.infrastructure.database.session import get_session
from app.infrastructure.llm.client import OpenAIClient

logger = logging.getLogger(__name__)

router = APIRouter(tags=["comparison"])

SessionDep = Annotated[Session, Depends(get_session)]

# Fixed messages (opaque - no existence-revealing detail, no code
# vocabulary invented; the P7-2 fixed-message pattern). The gate
# vocabulary follows the reevaluation parallel ("reevaluation requires
# ..."); the worker finalized the comparison pair (recorded in the
# Phase 8-5 report).
_MSG_COMPARISON_SELF_PAIR = "comparison requires two distinct repositories"
_MSG_LLM_DISABLED = "comparison requires llm evaluation to be enabled"
_MSG_LLM_MODEL_UNSET = "comparison requires llm model to be configured"
_MSG_COMPARISON_CONFLICT = "comparison already exists for the selected repositories"
_MSG_COMPARISON_INCOMPLETE = "comparison did not complete"

# The comparable run statuses (the P8-4 run-resolution ruling, RESTATED
# pinned vocabulary - the P8-2/P8-4 restatement precedent; drift fails
# the domain tests and the API behaviour pins below). Terminal
# non-FAILED = {SUCCEEDED, PARTIALLY_SUCCEEDED}.
_COMPARABLE_RUN_STATUSES: Final[frozenset[str]] = frozenset(
    {"SUCCEEDED", "PARTIALLY_SUCCEEDED"}
)

# Query parameter alias (Annotated style - the evidence.py B008
# workaround convention: ``Query()`` calls in parameter defaults are
# flagged and no ``extend-immutable-calls`` config exists). Both ids
# are required UUIDs; a malformed value is FastAPI's standard 422 (the
# query validation tier - the body/query asymmetry with the routers'
# opaque path ids is the established convention, do not "unify").
RepositoryIdQuery = Annotated[UUID, Query()]


def _relation_to_out(row: RepositoryRelation) -> ComparisonRelationOut:
    """Map a relation row to the contract schema.

    Live ORM attribute access stays within the request session scope
    (the P8-4 handoff: committed rows expire on commit; ``SessionDep``
    keeps the session open for response construction). ``evidence_ids``
    is the ``evidence_ids_json`` column verbatim (FR-08 per-claim
    grounding; ids only - no excerpts, the P8-3 section 10 precedent).
    """
    return ComparisonRelationOut(
        id=row.id,
        source_analysis_run_id=row.source_analysis_run_id,
        target_analysis_run_id=row.target_analysis_run_id,
        relation_type=row.relation_type,
        similarity_score=row.similarity_score,
        explanation=row.explanation,
        evidence_ids=row.evidence_ids_json,
        created_at=row.created_at,
    )


def _skip_to_out(skip: ComparisonSkip) -> ComparisonSkipOut:
    """Map a comparison skip to the contract schema (``relation_type`` +
    ``reason`` verbatim - the pinned reason-code vocabulary is app-layer
    enforced; no code invented at the route)."""
    return ComparisonSkipOut(
        relation_type=skip.relation_type,
        reason=skip.reason,
    )


def _latest_comparable_run(session: Session, repository_id: UUID) -> AnalysisRun | None:
    """The repository's latest terminal non-FAILED run, or ``None``.

    Minimal mirror of the P8-4 orchestration run-resolution ruling
    (restated pinned status set above; ``(started_at, id)`` DESC - the
    P7-1 convention). The orchestration module's private helper is not
    imported (private helpers are duplicated, never imported - the
    P4-3 decision 6 lineage) and the application layer stays read-only;
    the ruling is behaviour-pinned by the API tests (FAILED excluded,
    latest started_at wins, PARTIALLY_SUCCEEDED comparable). ``None``
    means the side contributes no comparison data - the honest empty
    list (no pair key).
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


@router.post("/comparisons", response_model=ComparisonTriggerResponse)
def trigger_comparison(
    request: Request, session: SessionDep, payload: ComparisonTriggerRequest
) -> ComparisonTriggerResponse:
    """Synchronously compare two repositories; return rows + honest skips.

    Order: self-pair edge pre-check (422 - ruling 1: the pure edge
    validation runs BEFORE the gate; the service guard stays as
    defense-in-depth) -> R5 convergence gate (409 x2 - BEFORE client
    creation and any pipeline call; ruling R-D2 mirror) ->
    ``OpenAIClient`` construction (the second production point in
    ``app/``; the context manager closes the owned httpx client) ->
    ``compare_repositories`` (404 repository / 409 conflict / 502
    semantic + service-contract anomalies) -> serialization within the
    request session scope (live ORM). Zero rows + non-empty skips is
    the honest deferral state (completion criterion 4), not an error.
    Fixed-message refusals use ``from None`` (the P7-2 W-7 precedent);
    the 409/502 logs carry fixed text only - never content.
    """
    settings = request.app.state.settings
    repository_a_id = payload.repository_a_id
    repository_b_id = payload.repository_b_id
    # Ruling 1 edge pre-check - BEFORE the R5 gate (pure input
    # validation first; the service self-pair guard (:486) stays as
    # defense-in-depth and is unreachable from here).
    if repository_a_id == repository_b_id:
        raise HTTPException(status_code=422, detail=_MSG_COMPARISON_SELF_PAIR) from None
    # R5 convergence gate - client creation and pipeline call BEFORE
    # (ruling R-D2 mirror; the reevaluation route is the precedent).
    if not settings.llm_enabled:
        raise HTTPException(status_code=409, detail=_MSG_LLM_DISABLED)
    if not settings.llm_model:
        raise HTTPException(status_code=409, detail=_MSG_LLM_MODEL_UNSET)
    # The second production OpenAIClient construction point in ``app/``
    # (constructor mirrored from infrastructure/llm/client.py - settings
    # positional; the context manager closes the owned httpx.Client;
    # the API key stays private, section 10).
    with OpenAIClient(settings) as client:
        try:
            outcome = compare_repositories(
                session, repository_a_id, repository_b_id, client
            )
        except AnalysisRepositoryNotFoundError:
            # Raised by the service before any write (the single-source
            # class; the reevaluation ruling R-D2 mapping precedent -
            # no pre-lookup duplicates the service's check).
            raise HTTPException(
                status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND
            ) from None
        except ComparisonConflictError:
            # The P8-4 conflict discipline passthrough: the service
            # message cites the run ids and is NEVER echoed (P7-2 W-7 /
            # the P8-4 never-echo ruling) - fixed message only; the run
            # ids are not logged here either (not available at route
            # level without duplicating the run resolution; the
            # service's own success log carries them).
            logger.error(
                "comparison conflict: relation rows already exist for the run pair"
            )
            raise HTTPException(
                status_code=409, detail=_MSG_COMPARISON_CONFLICT
            ) from None
        except ComparisonSemanticError:
            # LLM call / schema parsing / Evidence validation failure
            # (the P8-3 wrapping; zero rows - the atomicity ruling).
            # The exception message can carry LLM output fragments
            # (schema parsing echoes input) - fixed text only, never
            # the chained content (section 10 + R-85.7).
            logger.error("comparison did not complete (semantic failure)")
            raise HTTPException(
                status_code=502, detail=_MSG_COMPARISON_INCOMPLETE
            ) from None
        except (ValueError, IntegrityError):
            # Server-side anomalies only (the self-pair pre-check fired
            # first): the same-run defensive guard, the full-form
            # attribution validation, the persistence defensive guards,
            # or an unexpected integrity violation (the save layer
            # already wraps commit-time ones as ComparisonConflictError).
            # The P7-3 precedent maps the unexpected service
            # ValueError/IntegrityError to the single 502.
            logger.error("comparison did not complete (service contract violation)")
            raise HTTPException(
                status_code=502, detail=_MSG_COMPARISON_INCOMPLETE
            ) from None
    # Serialization within the request session scope (live ORM - the
    # rows are committed but expired on commit; attribute access
    # refreshes through the open SessionDep session). The honest
    # deferral state flows through the same envelope (zero rows +
    # skips is a 200 state, not an error).
    return ComparisonTriggerResponse(
        relations=[_relation_to_out(row) for row in outcome.rows],
        skips=[_skip_to_out(skip) for skip in outcome.skips],
    )


@router.get("/comparisons", response_model=ComparisonListResponse)
def list_comparisons(
    repository_a_id: RepositoryIdQuery,
    repository_b_id: RepositoryIdQuery,
    session: SessionDep,
) -> ComparisonListResponse:
    """List the current comparison rows for one repository pair.

    Order: existence check (either repository missing -> 404, the
    trigger mirror - BEFORE run resolution) -> current comparable run
    per side (the P8-4 ruling mirror: latest terminal non-FAILED) ->
    pair-scoped ``list_comparison_relations`` (order-agnostic - an a/b
    swap yields identical rows; ``(created_at, id)`` ascending
    passthrough). A side without a comparable run -> the honest empty
    list (no pair key - no rows are possible; NOT a 404/409).

    Historical rows of superseded run pairs remain in the database
    (append-only, no deletion) but fall off this surface naturally:
    the latest-run resolution defines "the current comparison"; a
    re-analysis creates new run ids and a re-trigger compares the new
    pair (recorded in the module docstring).
    """
    # (i) Existence check BEFORE run resolution (the trigger mirror -
    # an unknown repository 404s regardless of run state).
    repository_a = session.get(Repository, repository_a_id)
    repository_b = session.get(Repository, repository_b_id)
    if repository_a is None or repository_b is None:
        raise HTTPException(status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND)
    # (ii) Current comparable run per side (the ruling mirror above).
    run_a = _latest_comparable_run(session, repository_a_id)
    run_b = _latest_comparable_run(session, repository_b_id)
    # (iv) No pair key (either side lacks a comparable run) -> the
    # honest empty list (no comparison data yet - not an error).
    if run_a is None or run_b is None:
        return ComparisonListResponse(items=[], count=0)
    # (iii) Pair-scoped rows, order-agnostic (both directions match -
    # a read must not depend on write-order discipline).
    rows = list_comparison_relations(session, run_a.id, run_b.id)
    return ComparisonListResponse(
        items=[_relation_to_out(row) for row in rows],
        count=len(rows),
    )
