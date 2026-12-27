"""Evaluation/recommendation/improvement-spec read API schemas (Phase 7-2).

Wire contract for the evaluation review surface (P7-2 ruling R-E2/R-E3;
DEVELOPMENT_PLAN Phase 7 "API 연동" — the Evaluation Review screen's
평가 항목과 Evidence 연결 표시 :184, the recommendation 근거 확인
:197, and the Flow D improvement-spec markdown). Do not drift; the full
contract text (Korean body — the P7-4 frontend porting target) lives in
``app/api/routes/evaluation.py``:

```text
GET /analysis-runs/{run_id}/evaluations
    -> {"items": [EvaluationOut], "count": <int>}
GET /analysis-runs/{run_id}/recommendation
    -> {"recommendation": RecommendationOut | null}
POST /analysis-runs/{run_id}/improvement-spec
    -> {"markdown": <str>}
```

Serialization decisions recorded in the Phase 7-2 implementer report
(P7-1 conventions carried over — the Phase 7-1 report is the precedent):

- ``id``/``analysis_run_id`` are typed ``str``: the opaque-string
  discipline of the P4-3 ``EvidenceOut`` and the P7-1 ``AnalysisRunOut``
  (ids are server-issued UUID4s clients treat as opaque; a malformed id
  is indistinguishable from an unknown one at the route). Pydantic emits
  them as uuid-form strings — the difference is internal typing only.
- ``score`` is a **nullable passthrough**: ``None`` is a deferred
  (보류) judgement, never substituted with zero (DATA_MODEL :102;
  AGENTS "missing data is not a negative fact"). ``missing_information``
  is likewise nullable (the P5-5 R3 column — NULL only outside the
  sanctioned save path; both pass through verbatim).
- ``recommended_category``/``overall_confidence``/``confidence_label``
  are ``Literal`` mirrors of the domain constants (``RECOMMENDED_CATEGORIES``,
  ``RECOMMENDATION_CONFIDENCE_LABELS``, ``EVALUATION_CONFIDENCE_LABELS``)
  exactly as the P7-1 ``AnalysisRunOut`` Literals mirror theirs —
  test-pinned against drift (the W-4 convention). The two confidence
  constants stay **separate mirrors** even though their values coincide
  (HIGH/MEDIUM/LOW): the recommendation domain keeps them independent by
  design (``domain/recommendation/models.py`` — no cross-import, domain
  autonomy), and the API contract honors that separation. ``criterion``
  stays a plain ``str`` — its vocabulary (``PROFILE_CRITERION_IDS``) is
  app-layer enforced and the ruling scoped the Literal mirrors to the
  category + confidence constants only.
- ``reasoning`` is exposed: the Evaluation Review is a **human review
  surface** (ruling R-E3). This is unrelated to the spec generator's
  discipline of never citing ``reasoning`` (R-M6) — that rule governs the
  improvement-spec markdown output only; this API exposes the stored
  review data as-is.
- A missing recommendation is a **200 + null**, not a 404: recommendation
  absence is a state, not an error (``get_recommendation`` is 0..1 — the
  availability philosophy mirror, "결측은 부정 사실 아님").
- Timestamps are ``datetime`` serialized as ISO 8601 strings (the
  project-wide naive-UTC convention, Phase 1-1).
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

# RECOMMENDED_CATEGORIES values (DATA_MODEL :118-124, PRD FR-06 — mirrors
# ``app.domain.recommendation.models.RECOMMENDED_CATEGORIES``, test-pinned;
# the P7-1 W-4 Literal-mirror convention).
RecommendedCategoryLiteral = Literal[
    "PIN_CANDIDATE",
    "KEEP",
    "IMPROVE",
    "ARCHIVE_CANDIDATE",
    "DELETE_CANDIDATE",
    "NEEDS_REVIEW",
]

# EVALUATION_CONFIDENCE_LABELS values (DATA_MODEL :97 — mirrors
# ``app.domain.evaluation.models.EVALUATION_CONFIDENCE_LABELS``,
# test-pinned). Independent mirror from the recommendation confidence
# literal below (domain autonomy — the two domain constants are separate
# by design even though their values coincide).
EvaluationConfidenceLiteral = Literal["HIGH", "MEDIUM", "LOW"]

# RECOMMENDATION_CONFIDENCE_LABELS values (DATA_MODEL :113 — mirrors
# ``app.domain.recommendation.models.RECOMMENDATION_CONFIDENCE_LABELS``,
# test-pinned; the independent recommendation-domain constant).
RecommendationConfidenceLiteral = Literal["HIGH", "MEDIUM", "LOW"]


class EvaluationOut(BaseModel):
    """One Evaluation row as exposed by ``GET /analysis-runs/{run_id}/evaluations``.

    The 9 review fields (DATA_MODEL :87-101 + the P5-5 R3
    ``missing_information`` column; ``grade`` stays out — R4, always NULL
    in the MVP and not part of the review surface). ``score`` is a
    nullable passthrough (``None`` = 보류, never zero); ``reasoning`` is
    included because the Evaluation Review is a human review surface
    (ruling R-E3 — unrelated to the spec generator's no-reasoning rule,
    which governs the markdown output only). ``missing_information`` is
    nullable (the R3 column). Ids are opaque strings (the P4-3
    EvidenceOut / P7-1 AnalysisRunOut discipline).
    """

    id: str
    criterion: str
    score: int | None
    confidence_label: EvaluationConfidenceLiteral
    reasoning: str
    evidence_ids: list[str]
    limitations: list[str]
    missing_information: list[str] | None
    created_at: datetime


class RecommendationOut(BaseModel):
    """One Recommendation row as exposed by
    ``GET /analysis-runs/{run_id}/recommendation``.

    The 9 DATA_MODEL :104-124 fields (``grade`` is not a recommendation
    field; the 0..1 row per run carries the AI interpretation — user
    decisions are stored separately, FR-06, and are a P7-3 surface).
    ``rationale``/``evidence_ids`` are non-null so every recommendation
    carries its reasoning and grounding (Phase 6 completion criterion).
    Ids are opaque strings (the same discipline).
    """

    id: str
    analysis_run_id: str
    recommended_category: RecommendedCategoryLiteral
    summary: str
    rationale: str
    overall_confidence: RecommendationConfidenceLiteral
    evidence_ids: list[str]
    limitations: list[str]
    created_at: datetime


class EvaluationListResponse(BaseModel):
    """``GET /analysis-runs/{run_id}/evaluations`` 200 body.

    Mirrors the P1/P7-1 list envelope shape (``{"items": [...], "count":
    <int>}``); no pagination (MVP — the re-evaluation volume is small and
    근거 없는 인프라 금지, AGENTS), so ``count`` is ``len(items)``. Order
    is the service's ``(created_at, id)`` ascending passthrough (ruling
    R-E2 — no re-sorting at the route; the screen's criterion grouping is
    the P7-6 client's responsibility).
    """

    items: list[EvaluationOut]
    count: int


class RecommendationResponse(BaseModel):
    """``GET /analysis-runs/{run_id}/recommendation`` 200 body.

    ``recommendation`` is ``null`` when the run has no recommendation —
    a 0..1 relation state, not an error (ruling R-E2; the availability
    philosophy mirror, "결측은 부정 사실 아님"). The run itself 404s
    (opaque) regardless of the recommendation's presence.
    """

    recommendation: RecommendationOut | None


class ImprovementSpecResponse(BaseModel):
    """``POST /analysis-runs/{run_id}/improvement-spec`` 200 body.

    ``markdown`` is the FR-11 improvement-spec text (Korean body) the
    user copies to an external coding Agent (Flow D — RepoLens itself
    does not modify code; no file writing in this wave, Phase 7 UI
    boundary). The generator's generation-warning line is part of the
    output and passes through verbatim.
    """

    markdown: str
