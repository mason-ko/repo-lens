"""User decision API schemas (Phase 7-3).

Wire contract for the decision surface (P7-3 ruling R-D1; DEVELOPMENT_PLAN
Phase 7 screen "Decision History" :185, task "최종 분류 변경" :194,
completion criterion "사용자가 최종 분류를 변경 가능" :200 — PRD FR-06/
FR-10) — do not drift; the full contract text (Korean body — the P7-4
frontend porting target) lives in ``app/api/routes/decision.py``:

```text
POST /repositories/{repository_id}/decisions -> DecisionOut
GET /repositories/{repository_id}/decisions/current
    -> {"decision": DecisionOut | null}
GET /repositories/{repository_id}/decisions/history
    -> {"items": [DecisionOut], "count": <int>}
```

Serialization decisions recorded in the Phase 7-3 implementer report
(P7-1/P7-2 conventions carried over):

- Response ids (``id``/``repository_id``/``recommendation_id``) are typed
  ``str``: the opaque-string discipline of the P4-3 ``EvidenceOut`` /
  P7-1 ``AnalysisRunOut`` / P7-2 ``RecommendationOut`` (server-issued
  UUID4s clients treat as opaque). The REQUEST body's
  ``recommendation_id`` is ``UUID | None`` — pydantic parses the
  uuid-form string; a malformed value is FastAPI's standard request
  validation 422 (the P4-1/P4-3 "request-input validation lives here"
  convention — distinct from the path-id opaque 404 discipline).
- ``final_category`` is a ``Literal`` mirror of ``RECOMMENDED_CATEGORIES``
  on the response side (the P7-1/P7-2 W-4 convention, test-pinned
  against drift). The request side stays a plain ``str`` so the service
  validator's ``ValueError`` maps to the route's fixed 422 message
  (``"invalid final_category"`` — the submitted value is never reflected;
  ruling R-D1). All six categories are valid on the user path including
  ``DELETE_CANDIDATE`` (R-D2.1 — the P6-3 unreachable-by-design rule
  governs the AI output path only; the user holds final authority).
- ``decision_reason``/``recommendation_id`` are nullable passthroughs
  (DATA_MODEL :131/:132 — a decision made directly without a
  recommendation, or without a recorded reason; reason collection is the
  Phase 7 UI responsibility, R-D2.4).
- A missing current decision is a **200 + null**, not a 404: the
  no-history state is a state, not an error (the availability philosophy
  mirror — "결측은 부정 사실 아님"; the P7-2 ``RecommendationResponse``
  envelope mirror).
- Append-only: no update/delete schema exists (DATA_MODEL :137/:183 —
  history is never removed unconditionally; ruling R-D1 scope — the
  decision router exposes record + reads only).
- Timestamps are ``datetime`` serialized as ISO 8601 strings (the
  project-wide naive-UTC convention, Phase 1-1).
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

# RECOMMENDED_CATEGORIES values (DATA_MODEL :118-124 — mirrors
# ``app.domain.recommendation.models.RECOMMENDED_CATEGORIES``, test-pinned;
# the P7-1/P7-2 W-4 Literal-mirror convention). The user decision path
# accepts all six (R-D2.1 — DELETE_CANDIDATE is reachable by the user;
# the P6-3 policy's unreachable rule governs the AI path only).
FinalCategoryLiteral = Literal[
    "PIN_CANDIDATE",
    "KEEP",
    "IMPROVE",
    "ARCHIVE_CANDIDATE",
    "DELETE_CANDIDATE",
    "NEEDS_REVIEW",
]


class DecisionOut(BaseModel):
    """One UserDecision row as exposed by the decision endpoints.

    The 6 DATA_MODEL :126-137 fields verbatim (no grade-family field —
    ``grade`` belongs to the Evaluation row, R4, and is not part of the
    decision surface). ``recommendation_id``/``decision_reason`` are
    nullable passthroughs (``None`` is the stored NULL, never
    fabricated); ``final_category`` is the Literal mirror. Ids are opaque
    strings (the P4-3 EvidenceOut / P7-1 AnalysisRunOut discipline).
    """

    id: str
    repository_id: str
    recommendation_id: str | None
    final_category: FinalCategoryLiteral
    decision_reason: str | None
    created_at: datetime


class DecisionRequest(BaseModel):
    """``POST /repositories/{repository_id}/decisions`` request body.

    ``final_category`` is a plain ``str`` (the service validator's
    ``ValueError`` maps to the route's fixed 422 message — the submitted
    value is never reflected; ruling R-D1). ``recommendation_id`` is an
    optional uuid-form string reference (DATA_MODEL :131 — ``None``/
    omitted for a decision made directly; NO existence pre-lookup, R-D2.3
    lineage — the FK declaration carries the constraint, documented
    limitation). ``decision_reason`` is optional (DATA_MODEL :132).
    """

    final_category: str
    recommendation_id: UUID | None = None
    decision_reason: str | None = None


class DecisionResponse(BaseModel):
    """``GET /repositories/{repository_id}/decisions/current`` 200 body.

    ``decision`` is ``null`` when the repository has no decision history
    — a state, not an error (the availability philosophy mirror, "결측은
    부정 사실 아님"; the P7-2 ``RecommendationResponse`` mirror). The
    repository itself 404s (opaque) regardless of the decision's
    presence.
    """

    decision: DecisionOut | None


class DecisionHistoryResponse(BaseModel):
    """``GET /repositories/{repository_id}/decisions/history`` 200 body.

    Mirrors the P1/P7-1/P7-2 list envelope shape (``{"items": [...],
    "count": <int>}``); no pagination (MVP — the decision volume is small
    and 근거 없는 인프라 금지, AGENTS), so ``count`` is ``len(items)``.
    Order is the service's ``(created_at, id)`` ascending passthrough
    (ruling R-D1 — no re-sorting at the route; the order of
    ``list_decision_history`` IS the contract, the P6-5 precedent).
    """

    items: list[DecisionOut]
    count: int
