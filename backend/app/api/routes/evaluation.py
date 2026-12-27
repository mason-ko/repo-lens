"""Evaluation/recommendation/improvement-spec API routes (Phase 7-2).

``GET /analysis-runs/{run_id}/evaluations`` (평가 목록),
``GET /analysis-runs/{run_id}/recommendation`` (추천 0..1),
``POST /analysis-runs/{run_id}/improvement-spec`` (개선 명세서 생성,
Flow D) — no ``/api`` prefix, consistent with the existing routers
(PROJECT_CONTEXT 7.2 decision 1). The Evaluation Review screen's data
base (DEVELOPMENT_PLAN Phase 7 "API 연동" :180/:184/:197; Flow D docs/
PRD.md :57-62). No authentication (MVP local-first — the existing
routers' convention; R-E4/R-A5 lineage). No LLM calls and no side
effects here: the endpoints read stored rows and render the pure
``generate_improvement_spec_markdown`` — ``generate_recommendation`` is
**never** called on these paths (ruling R-E2 — 추천 산출은 orchestration
책임; 멱등 side effect를 문서 생성 경로에 발명 금지).

Wire contract (P7-2 ruling R-E2 — pinned for the P7-4 frontend client;
the P7-1 contract block is the format precedent — do not drift):

```text
GET /analysis-runs/{run_id}/evaluations
200 -> {"items": [EvaluationOut], "count": <int>}
EvaluationOut: id(string/uuid, opaque), criterion(string),
  score(int|null — None=보류, 0 치환 금지),
  confidence_label("HIGH"|"MEDIUM"|"LOW"), reasoning(string),
  evidence_ids(list[string]), limitations(list[string]),
  missing_information(list[string]|null), created_at(string ISO8601)
- 순서: 서비스 passthrough — list_evaluations의 (created_at, id)
  오름차순 그대로 (정렬 재발명 금지; 화면은 flat 서비스 순서 렌더
  ruling — W-12: criterion 그룹핑은 고려했으나 MVP에서 불필요;
  run당 criterion 유일성은 데이터 계층 미강제 — 관측, 오너 큐).
- 빈 목록: {"items": [], "count": 0} (P1/P7-1 envelope shape 동일).
- unknown 또는 malformed run_id -> 404
  {"detail": "analysis run not found"} (analysis.py 상수 재사용).

GET /analysis-runs/{run_id}/recommendation
200 -> {"recommendation": RecommendationOut | null}
RecommendationOut: id(string/uuid, opaque), analysis_run_id(string/uuid,
  opaque), recommended_category("PIN_CANDIDATE"|"KEEP"|"IMPROVE"|
  "ARCHIVE_CANDIDATE"|"DELETE_CANDIDATE"|"NEEDS_REVIEW"),
  summary(string), rationale(string),
  overall_confidence("HIGH"|"MEDIUM"|"LOW"),
  evidence_ids(list[string]), limitations(list[string]),
  created_at(string ISO8601)
- 추천 부재는 오류가 아니라 상태: 200 + {"recommendation": null}
  (get_recommendation 0..1; availability 철학 미러 — "결측은 부정
  사실 아님"). 404 아님.
- unknown 또는 malformed run_id -> 404 (run 존재 확인용 — 추천의
  유무와 무관하게 동일; 위와 동일한 opaque message).

POST /analysis-runs/{run_id}/improvement-spec
200 -> {"markdown": <str>}
- 조립: run -> repository (FK full_name) + recommendation
  (get_recommendation) + evaluations (list_evaluations) ->
  generate_improvement_spec_markdown (순수 함수; 파일 쓰기 없음 —
  Flow D 복사 경계는 Phase 7 UI).
- 생성 경고 문구(Flow D 경계)는 생성기 출법에 포함 — 그대로 전달.
- 거부 (recommendation 없음 / IMPROVE 아님 / evaluations 비어있음 /
  target 없음 = 생성기 ValueError 계열 전부):
  409 {"detail": "improvement spec cannot be generated for this run"}
  (단일 fixed message — 내부 메시지 미반영; 원인은 recommendation
  엔드포인트로 진단).
- unknown 또는 malformed run_id -> 404 (위와 동일한 opaque message —
  run 존재 확인).
```

Recorded conventions (AGENTS.md rule 7 — worker decisions in the
Phase 7-2 report):

- **Opaque id passthrough**: id path parameters are plain ``str`` — a
  malformed id is treated exactly like an unknown id (404 — the P4-3
  decision 1 pattern; the fixed 404 messages are the defense, no code
  vocabulary invented — P1 convention).
- **``_MSG_RUN_NOT_FOUND`` reused** from the no-contact analysis router
  (the P7-2 spec permits the reuse; it is read-only — analysis.py is
  not modified). ``_parse_uuid``/``_get_run`` are **duplicated** from
  the no-contact analysis router instead of imported (the W-1/W-2
  precedent: private helpers of no-contact modules are duplicated —
  P4-3 decision 6 lineage).
- **Literal mirrors** of the domain constants live in the schemas
  module (the P7-1 W-4 convention; test-pinned against drift).
- **The spec POST is generate-only**: it reads rows and renders the
  pure generator; it never calls ``generate_recommendation`` and never
  writes files (Flow D copy boundary — Phase 7 UI).
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.routes.analysis import _MSG_RUN_NOT_FOUND
from app.api.schemas.evaluation import (
    EvaluationListResponse,
    EvaluationOut,
    ImprovementSpecResponse,
    RecommendationOut,
    RecommendationResponse,
)
from app.application.recommendation import generate_improvement_spec_markdown
from app.application.services.evaluation_persistence import list_evaluations
from app.application.services.recommendation_persistence import get_recommendation
from app.domain.analysis.models import AnalysisRun
from app.domain.evaluation.models import Evaluation
from app.domain.recommendation.models import Recommendation
from app.domain.repositories.models import Repository
from app.infrastructure.database.session import get_session

router = APIRouter(tags=["evaluation"])

SessionDep = Annotated[Session, Depends(get_session)]

# Fixed 409 message (opaque — no existence-revealing detail, no code
# vocabulary invented; the generator's internal ValueError messages are
# never reflected — the cause is diagnosed via the recommendation
# endpoint, ruling R-E2).
_MSG_SPEC_NOT_GENERATABLE = "improvement spec cannot be generated for this run"


def _parse_uuid(value: str) -> UUID | None:
    """Parse an opaque id string; ``None`` when it is not a UUID.

    Duplicated from the no-contact analysis router (the W-1/W-2
    precedent — P4-3 decision 6 lineage): a malformed value is treated
    exactly like an unknown id and the caller maps it to 404 (opaque
    passthrough — malformed == unknown).
    """
    try:
        return UUID(value)
    except (ValueError, TypeError):
        return None


def _get_run(session: Session, run_id: str) -> AnalysisRun | None:
    """The analysis run addressed by an opaque id string, or ``None``.

    Duplicated from the no-contact analysis router (the W-1/W-2
    precedent — private helpers of no-contact modules are duplicated
    rather than imported).
    """
    parsed = _parse_uuid(run_id)
    if parsed is None:
        return None
    return session.get(AnalysisRun, parsed)


def _evaluation_to_out(row: Evaluation) -> EvaluationOut:
    """Map an evaluation row to the contract schema (opaque string ids —
    the P4-3 EvidenceOut discipline; the route converts).

    ``score``/``missing_information`` pass through verbatim — a ``None``
    score is a deferred (보류) judgement, never zero; a ``None``
    missing_information is the R3 column's null, not fabricated.
    ``reasoning`` is exposed (the review surface — ruling R-E3).
    """
    return EvaluationOut(
        id=str(row.id),
        criterion=row.criterion,
        score=row.score,
        confidence_label=row.confidence_label,
        reasoning=row.reasoning,
        evidence_ids=row.evidence_ids_json,
        limitations=row.limitations_json,
        missing_information=row.missing_information_json,
        created_at=row.created_at,
    )


def _recommendation_to_out(row: Recommendation) -> RecommendationOut:
    """Map a recommendation row to the contract schema (opaque string
    ids — the same discipline)."""
    return RecommendationOut(
        id=str(row.id),
        analysis_run_id=str(row.analysis_run_id),
        recommended_category=row.recommended_category,
        summary=row.summary,
        rationale=row.rationale,
        overall_confidence=row.overall_confidence,
        evidence_ids=row.evidence_ids_json,
        limitations=row.limitations_json,
        created_at=row.created_at,
    )


@router.get(
    "/analysis-runs/{run_id}/evaluations",
    response_model=EvaluationListResponse,
)
def list_run_evaluations(run_id: str, session: SessionDep) -> EvaluationListResponse:
    """Run-scoped evaluation list — the service order passes through
    (``list_evaluations``' ``(created_at, id)`` ascending; no re-sorting
    at the route — ruling R-E2; the screen renders flat in service order
    per the W-12 ruling — criterion grouping was considered and ruled
    out for the MVP; per-run criterion uniqueness is not enforced by
    the data layer (an observation for the owner queue)).

    ``count`` is ``len(items)``; the empty list is
    ``{"items": [], "count": 0}`` (the P1/P7-1 envelope shape). Unknown
    or malformed ``run_id`` -> 404 (the analysis router's opaque run
    message, reused read-only).
    """
    run = _get_run(session, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=_MSG_RUN_NOT_FOUND)
    rows = list_evaluations(session, run.id)
    return EvaluationListResponse(
        items=[_evaluation_to_out(row) for row in rows],
        count=len(rows),
    )


@router.get(
    "/analysis-runs/{run_id}/recommendation",
    response_model=RecommendationResponse,
)
def get_run_recommendation(run_id: str, session: SessionDep) -> RecommendationResponse:
    """The run's recommendation (0..1) — ``{"recommendation": null}``
    when absent (a state, not an error — ruling R-E2; the availability
    philosophy mirror, "결측은 부정 사실 아님"; never a 404).

    Unknown or malformed ``run_id`` -> 404 (the run-existence check —
    independent of the recommendation's presence; the same opaque run
    message).
    """
    run = _get_run(session, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=_MSG_RUN_NOT_FOUND)
    recommendation = get_recommendation(session, run.id)
    if recommendation is None:
        return RecommendationResponse(recommendation=None)
    return RecommendationResponse(recommendation=_recommendation_to_out(recommendation))


@router.post(
    "/analysis-runs/{run_id}/improvement-spec",
    response_model=ImprovementSpecResponse,
)
def create_improvement_spec(
    run_id: str, session: SessionDep
) -> ImprovementSpecResponse:
    """Generate the FR-11 improvement-spec Markdown for an IMPROVE run
    (Flow D — the user copies the text to an external coding Agent; no
    file writing in this wave, the Phase 7 UI boundary).

    Assembly: run -> repository (FK ``full_name``) + recommendation
    (``get_recommendation``) + evaluations (``list_evaluations``) ->
    ``generate_improvement_spec_markdown`` (pure function — no LLM, no
    side effect; ``generate_recommendation`` is **never** called here —
    ruling R-E2). Every refusal besides the run 404 is a 409 with the
    single fixed message (the generator's internal ValueError messages
    are never reflected — the cause is diagnosed via the recommendation
    endpoint): missing recommendation, non-IMPROVE category, empty
    evaluations, or no improvement targets. A missing repository row
    (unreachable through the FK) is refused the same way (worker
    decision). Unknown or malformed ``run_id`` -> 404 (the same opaque
    run message).
    """
    run = _get_run(session, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=_MSG_RUN_NOT_FOUND)
    repository = session.get(Repository, run.repository_id)
    if repository is None:
        raise HTTPException(status_code=409, detail=_MSG_SPEC_NOT_GENERATABLE)
    recommendation = get_recommendation(session, run.id)
    if recommendation is None:
        raise HTTPException(status_code=409, detail=_MSG_SPEC_NOT_GENERATABLE)
    evaluations = list_evaluations(session, run.id)
    try:
        markdown = generate_improvement_spec_markdown(
            repository_full_name=repository.full_name,
            recommendation=recommendation,
            evaluations=evaluations,
        )
    except ValueError:
        # The internal message is never reflected (ruling R-E2);
        # ``from None`` keeps it out of any exception-chain logging.
        raise HTTPException(status_code=409, detail=_MSG_SPEC_NOT_GENERATABLE) from None
    return ImprovementSpecResponse(markdown=markdown)
