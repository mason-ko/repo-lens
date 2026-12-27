"""Comparison API schemas (Phase 8-5).

Wire contract for the Flow C comparison surface (PRD :51-55 - two or more
repositories selected, the system compares, every similarity/difference
claim carries evidence, the user reviews) - the ``Comparison API`` of
ARCHITECTURE; do not drift; the full contract text (including the error
mapping table) lives in ``app/api/routes/comparison.py``:

```text
POST /comparisons
    body: {"repository_a_id": "<uuid>", "repository_b_id": "<uuid>"}
    -> {"relations": [ComparisonRelationOut], "skips": [ComparisonSkipOut]}
GET /comparisons?repository_a_id=<uuid>&repository_b_id=<uuid>
    -> {"items": [ComparisonRelationOut], "count": <int>}
```

Serialization decisions recorded in the Phase 8-5 implementer report
(the P7-1/P7-2 conventions carried over - those reports are the precedent):

- Ids are typed ``UUID`` (the P1 ``RepositoryOut`` convention - pydantic
  JSON-serializes them to the contract's string/uuid form; the later
  routers' opaque ``str`` typing is the same wire form, internal typing
  only). Request-body and query-parameter ids are ``UUID`` too: a
  malformed value is FastAPI's standard 422 (the body/query validation
  tier - deliberately asymmetric with the routers' opaque path-id 404s,
  the established convention; do not "unify").
- ``relation_type`` is a ``Literal`` mirror of the domain ``RELATION_TYPES``
  (``domain/comparison/models.py``) exactly as the P7-1 ``RunStatusLiteral``
  mirrors ``RUN_STATUSES`` - test-pinned against drift (the W-4
  convention). The API layer may import domain constants (domain autonomy
  constrains domain-layer imports only).
- ``similarity_score`` is ``int | None``: ``None`` means unevaluated/
  deferred, never zero (DATA_MODEL :147/:102 score discipline - a skipped
  dimension records NO row; a row always carries an int score on the
  sanctioned path). ``reason`` (skips) is a plain ``str``: the pinned
  reason-code vocabulary is app-layer enforced and passes through
  verbatim - no code invented at the API layer.
- ``evidence_ids`` is the ``evidence_ids_json`` column verbatim (FR-08 -
  evidence linked to every comparison claim). No evidence excerpt or
  content hash is exposed: a relation row carries ids only (the P8-3
  section 10 precedent - bounded context excludes excerpts).
- Timestamps are ``datetime`` serialized as ISO 8601 strings (the
  project-wide naive-UTC convention, Phase 1-1; the ``AnalysisRunOut``
  pattern).
- The trigger envelope is ``relations`` + ``skips`` (mirroring the
  service's ``ComparisonOutcome`` rows+skips): zero rows + non-empty
  skips is the honest "comparisons with insufficient analysis
  information are deferred" state (DEVELOPMENT_PLAN Phase 8 completion
  criterion 4) - a 200 state, not an error. The list endpoint uses the
  P1 ``{"items": [...], "count": <int>}`` envelope. Error states are NOT
  modeled here: the 404/409/422/502s are fixed-message refusals outside
  the 200 envelopes (the route docstring is the contract).
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

# RELATION_TYPES values (DATA_MODEL :146, PRD FR-08 - exact spelling;
# mirrors ``app.domain.comparison.models.RELATION_TYPES``, test-pinned;
# the P7-1 W-4 Literal-mirror convention).
RelationTypeLiteral = Literal[
    "TECH_STACK_SIMILARITY",
    "STRUCTURE_SIMILARITY",
    "PURPOSE_SIMILARITY",
    "POSSIBLE_DUPLICATE",
]


class ComparisonTriggerRequest(BaseModel):
    """``POST /comparisons`` request body: the two compared repositories.

    Both ids are typed ``UUID`` (FastAPI's standard 422 on a malformed
    value - the body validation tier). The pair is unordered at the wire
    level: the service canonicalizes the storage-key order (ruling 1),
    and the explanations' "run A"/"run B" vocabulary describes the
    caller's order (side A = ``repository_a_id``).
    """

    repository_a_id: UUID
    repository_b_id: UUID


class ComparisonRelationOut(BaseModel):
    """One ``RepositoryRelation`` row as exposed by both endpoints.

    The 8 public DATA_MODEL :139-152 fields (the domain row's full field
    set - ``sub_signals`` are not persisted, P8-1 measurement).
    ``similarity_score`` is ``None`` = unevaluated, never zero
    (DATA_MODEL :147/:102); ``explanation`` is the stored text verbatim
    (the row's existence is the fact that the comparison ran -
    insufficient information is a skip, not an empty explanation);
    ``evidence_ids`` is ``evidence_ids_json`` verbatim (FR-08 per-claim
    grounding; no excerpts/content hashes - ids only).
    """

    id: UUID
    source_analysis_run_id: UUID
    target_analysis_run_id: UUID
    relation_type: RelationTypeLiteral
    similarity_score: int | None
    explanation: str
    evidence_ids: list[str]
    created_at: datetime


class ComparisonSkipOut(BaseModel):
    """One honest deferral (``ComparisonSkip``) as exposed by the trigger.

    ``relation_type`` + ``reason`` pass through **verbatim** (the pinned
    reason-code vocabulary is app-layer enforced - no code invented at
    the API layer; R-82.2 decision 2 / R-83.7). A skip records no row:
    deferral is a state, never a zero score (DATA_MODEL :102/:147).
    """

    relation_type: RelationTypeLiteral
    reason: str


class ComparisonTriggerResponse(BaseModel):
    """``POST /comparisons`` 200 body: the synchronous trigger result.

    ``relations`` are the persisted comparison rows (empty when every
    dimension skipped); ``skips`` are the deferred dimensions. Zero
    rows + non-empty skips is the honest deferral state (completion
    criterion 4 - "comparisons with insufficient analysis information
    are deferred"), NOT an error. The field names mirror the service's
    ``ComparisonOutcome`` (rows + skips) - worker decision recorded in
    the Phase 8-5 report.
    """

    relations: list[ComparisonRelationOut]
    skips: list[ComparisonSkipOut]


class ComparisonListResponse(BaseModel):
    """``GET /comparisons`` 200 body: the current-pair relation list.

    Mirrors the P1 list envelope shape (``{"items": [...], "count":
    <int>}``); no pagination (MVP - the pair-scoped query volume is
    small and unjustified infrastructure is forbidden, AGENTS), so
    ``count`` is ``len(items)``. Order is the service's
    ``(created_at, id)`` ascending passthrough (no re-sorting at the
    route - the ``EvaluationListResponse`` precedent). A side without a
    comparable run yields the honest empty list (no pair key - no rows
    are possible), not a 404/409.
    """

    items: list[ComparisonRelationOut]
    count: int
