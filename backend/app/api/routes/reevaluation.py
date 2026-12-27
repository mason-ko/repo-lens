"""Re-evaluation trigger API route (Phase 7-3).

``POST /repositories/{repository_id}/reevaluation`` — the synchronous
re-evaluation trigger (DEVELOPMENT_PLAN Phase 7 task "분석 진행 상태"
:191; §7.6 decision 1 carryover: the trigger API lands in Phase 7) — no
``/api`` prefix, consistent with the existing routers (PROJECT_CONTEXT
7.2 decision 1). No authentication (MVP local-first — the existing
routers' convention; R-E4/R-A5 lineage).

**Synchronous execution** (P3-4 convention — the trigger is a user
action; a RUNNING intermediate state is observable through the run-list
fallback endpoint ``GET /repositories/{repository_id}/analysis-runs``).
The route composes the existing services without modifying them:
``reevaluate_repository`` (P5-5 — fresh run + evaluation) then
``generate_recommendation`` (P6-4 — idempotent synthesis for the NEW
run; ruling R-S4.7 "Phase 7 트리거가 합성"). The LLM client is
caller-injected: this route is the FIRST production construction point
of ``OpenAIClient`` in ``app/`` — the constructor is mirrored from
``infrastructure/llm/client.py`` (settings positional; the context
manager closes the owned ``httpx.Client``; the API key stays private,
section 10).

**R5 수렴 게이트** (ruling R-D2 — §7.6 decision 12 "caller policy"의
실행 지점; §7.6 decision 11 R5 경계 수렴): 검증은 client 생성과 어떤
파이프라인 호출보다도 이전 —

- ``llm_enabled=False`` -> 409 + fixed message (완료 조건 "정적 분석은
  LLM 없이 동작"은 불변: ``run_analysis``는 LLM 독립 유지 — 이 트리거만
  평가를 요구한다).
- ``llm_enabled=True`` + ``llm_model=""`` -> 409 + fixed message
  (config 불완전 — 빈 ``model_identifier``가 run에 기록되기 전에 차단).

Wire contract (P7-3 ruling R-D2 — pinned for the P7-4 frontend client;
the P7-1/P7-2 contract blocks are the format precedent — do not drift):

```text
POST /repositories/{repository_id}/reevaluation
200 -> {"run": AnalysisRunOut, "evaluations_count": <int>,
        "recommendation": RecommendationOut | null}
- AnalysisRunOut/RecommendationOut: P7-1/P7-2 shape 재사용 (공유
  schemas 위치 — schemas/analysis, schemas/evaluation).
- 동기 실행: 응답은 완료된 트리거 결과. FAILED run (분석 실패)은
  오류가 아니다: 200 + run.status="FAILED" + evaluations_count=0 +
  recommendation=null (정직 상태 — P5-5 skip 계약; grounding 없는
  합성은 정직 skip).
- recommendation null은 grounding 부재일 때 (상태, 오류 아님 —
  availability 철학 미러 "결측은 부정 사실 아님").
- 게이트 거부: 409 {"detail": <fixed message>} (위 R5 수렴 게이트 —
  client 생성도 호출도 안 함).
- unknown 또는 malformed repository_id -> 404
  {"detail": "repository not found"} (analysis 라우터 상수 읽기 전용
  재사용 — P7-2 W-1 선례; malformed == unknown).
- repository row 결손 (valid uuid) -> 404 동일 opaque 메시지 (서비스
  ``AnalysisRepositoryNotFoundError`` 매핑 — ``run_analysis``가 run
  생성 전에 raise).
- 파이프라인 실패 (``EvaluationExecutionError`` unwrapped /
  ``ReevaluationError`` persist wrap) 또는 합성 실패
  (``generate_recommendation`` — save rollback + 원본 재상승;
  멱등이라 재시도 안전) -> 502
  {"detail": "reevaluation did not complete"} (단일 fixed message —
  logger.error는 run id 가능, 내용 절대 금지). run/평가 row는
  커밋된 상태 유지 (정직 상태 — run 목록 엔드포인트로 관측 가능;
  응답만 실패 보고).
- 합성 실패의 catch 표면: 서비스 계약이 호출자 처리 타입을
  ``ValueError`` (중복/방어 가드) + ``IntegrityError`` (pre-check/
  commit race)로 한정 (P6-4 R-S4.6) — 그 둘만 502로 매핑. 그 외
  예기치 못한 예외는 P1 관행대로 FastAPI generic 500 (코드 발명
  없음; BLE001 규율).
```

Recorded conventions (AGENTS.md rule 7 — worker decisions in the
Phase 7-3 report):

- **Opaque id passthrough**: ``repository_id`` is a plain ``str`` — a
  malformed id is treated exactly like an unknown id (404 — the fixed
  messages are the defense, no code vocabulary invented).
- **``_MSG_REPOSITORY_NOT_FOUND`` reused** from the no-contact analysis
  router (the P7-2 W-1 precedent — read-only constant reuse).
  ``_parse_uuid``/``_run_to_out``/``_recommendation_to_out`` are
  **duplicated** from the no-contact analysis/evaluation routers (the
  P4-3 decision 6 lineage: private helpers of no-contact modules are
  duplicated, never imported; the key sets are pinned by the P7-1/P7-2
  contract-shape regression tests).
- **No repository pre-lookup here** (unlike the decision router): the
  service contract already raises ``AnalysisRepositoryNotFoundError``
  before run creation — ruling R-D2 maps that exception to the 404
  (the task's error-mapping section; the pre-lookup would duplicate the
  service's check).
- **Fixed-message mapping with ``from None``** (the P7-2 W-7
  precedent): internal exception messages never reach the response or
  the exception chain; the 502 logs carry run id (when available) or
  fixed text only — never repository content (P3-4 convention).
"""

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.routes.analysis import _MSG_REPOSITORY_NOT_FOUND
from app.api.schemas.analysis import AnalysisRunOut
from app.api.schemas.evaluation import RecommendationOut
from app.api.schemas.reevaluation import ReevaluationResponse
from app.application.evaluation.execution import EvaluationExecutionError
from app.application.services.analysis_orchestration import (
    AnalysisRepositoryNotFoundError,
)
from app.application.services.evaluation_orchestration import (
    ReevaluationError,
    reevaluate_repository,
)
from app.application.services.evaluation_persistence import list_evaluations
from app.application.services.recommendation_orchestration import (
    generate_recommendation,
)
from app.domain.analysis.models import AnalysisRun
from app.domain.recommendation.models import Recommendation
from app.infrastructure.database.session import get_session
from app.infrastructure.llm.client import OpenAIClient

logger = logging.getLogger(__name__)

router = APIRouter(tags=["reevaluation"])

SessionDep = Annotated[Session, Depends(get_session)]

# Fixed messages (opaque — no existence-revealing detail, no code
# vocabulary invented; the P7-2 fixed-message pattern). The gate
# vocabulary follows the task's example sentence; the worker finalized
# the parallel pair (recorded in the Phase 7-3 report).
_MSG_LLM_DISABLED = "reevaluation requires llm evaluation to be enabled"
_MSG_LLM_MODEL_UNSET = "reevaluation requires llm model to be configured"
_MSG_REEVALUATION_INCOMPLETE = "reevaluation did not complete"


def _parse_uuid(value: str) -> UUID | None:
    """Parse an opaque id string; ``None`` when it is not a UUID.

    Duplicated from the no-contact analysis router (the P4-3 decision 6
    precedent — W-2 lineage): a malformed value is treated exactly like
    an unknown id and the caller maps it to 404 (opaque passthrough —
    malformed == unknown).
    """
    try:
        return UUID(value)
    except (ValueError, TypeError):
        return None


def _run_to_out(row: AnalysisRun) -> AnalysisRunOut:
    """Map a run row to the P7-1 contract schema (opaque string ids —
    the P4-3 EvidenceOut discipline; the route converts).

    Duplicated from the no-contact analysis router (the P4-3 decision 6
    precedent — private helpers of no-contact modules are duplicated
    rather than imported); the P7-1 ``_run_to_out`` contract is
    identical and the key set is pinned by the P7-1 contract-shape
    regression test.
    """
    return AnalysisRunOut(
        id=str(row.id),
        repository_id=str(row.repository_id),
        status=row.status,
        commit_sha=row.commit_sha,
        analyzer_version=row.analyzer_version,
        prompt_version=row.prompt_version,
        evaluation_schema_version=row.evaluation_schema_version,
        model_identifier=row.model_identifier,
        started_at=row.started_at,
        completed_at=row.completed_at,
        error_summary=row.error_summary,
    )


def _recommendation_to_out(row: Recommendation) -> RecommendationOut:
    """Map a recommendation row to the P7-2 contract schema (opaque
    string ids — the same discipline).

    Duplicated from the no-contact evaluation router (the P4-3 decision
    6 precedent); the P7-2 ``_recommendation_to_out`` contract is
    identical and the key set is pinned by the P7-2 contract-shape
    regression test.
    """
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


@router.post(
    "/repositories/{repository_id}/reevaluation",
    response_model=ReevaluationResponse,
)
def trigger_reevaluation(
    repository_id: str, request: Request, session: SessionDep
) -> ReevaluationResponse:
    """Synchronously re-run analysis + evaluation + recommendation
    synthesis for one repository; return the trigger result envelope.

    Order: opaque id parse (404) -> R5 수렴 게이트 (409 x2 — BEFORE
    client creation and any pipeline call; ruling R-D2) -> ``OpenAIClient``
    construction (the first production point in ``app/``; the context
    manager closes the owned httpx client) -> ``reevaluate_repository``
    (P5-5; ``AnalysisRepositoryNotFoundError`` -> 404, pipeline failure
    -> 502) -> ``generate_recommendation`` (P6-4 — idempotent synthesis
    for the NEW run, ruling R-S4.7; save failure rolls back + re-raises
    the original, mapped to the same 502 — a trigger retry is safe) ->
    ``list_evaluations`` count passthrough. A FAILED run is NOT an
    error: the honest 200 state (run.status FAILED + count 0 +
    recommendation null) flows through the same envelope. Fixed-message
    refusals use ``from None`` (the P7-2 W-7 precedent); the 502 logs
    carry run id when available, never content.
    """
    settings = request.app.state.settings
    parsed = _parse_uuid(repository_id)
    if parsed is None:
        raise HTTPException(status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND)
    # R5 수렴 게이트 — client 생성과 파이프라인 호출 이전 (ruling R-D2;
    # §7.6 decision 12 caller-policy 실행 지점 + decision 11 R5 경계
    # 수렴: 빈 model_identifier가 run에 기록되기 전에 차단).
    if not settings.llm_enabled:
        raise HTTPException(status_code=409, detail=_MSG_LLM_DISABLED)
    if not settings.llm_model:
        raise HTTPException(status_code=409, detail=_MSG_LLM_MODEL_UNSET)
    # The first production OpenAIClient construction point in ``app/``
    # (constructor mirrored from infrastructure/llm/client.py — settings
    # positional; the context manager closes the owned httpx.Client;
    # the API key stays private, section 10).
    with OpenAIClient(settings) as client:
        try:
            run = reevaluate_repository(session, settings, parsed, client)
        except AnalysisRepositoryNotFoundError:
            # Raised by run_analysis BEFORE run creation (the service
            # contract — ruling R-D2 maps it to the repository 404; no
            # pre-lookup duplicates the service's check).
            raise HTTPException(
                status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND
            ) from None
        except (EvaluationExecutionError, ReevaluationError):
            # The run/evaluation rows stay committed (honest state —
            # observable through the run-list endpoint); only the
            # response reports failure. The exceptions carry no run id
            # (the service logged run id/reason); fixed text only —
            # never repository content (P3-4 convention).
            logger.error("reevaluation did not complete (pipeline failure)")
            raise HTTPException(
                status_code=502, detail=_MSG_REEVALUATION_INCOMPLETE
            ) from None
    # Synthesis (ruling R-S4.7 — "Phase 7 트리거가 합성"): the
    # idempotent generate_recommendation for the NEW run (a FAILED run
    # honestly skips -> None; a re-call is safe). A save failure rolls
    # back + re-raises the original (R-S4.6) — the run/evaluation rows
    # stay committed and a trigger retry is safe (idempotent; recorded
    # in the Phase 7-3 report).
    #
    # Catch surface (worker decision, P7-3 report): the service's own
    # contract scopes the caller-handled types to ``ValueError``
    # (duplicate/defensive guards) and ``IntegrityError`` (the
    # pre-check/commit race) — the documented save-failure types, both
    # mapped to the single 502. Any OTHER unexpected exception reaches
    # FastAPI's generic 500 per the P1 convention (no code invented),
    # and the narrow catch keeps the BLE001 blind-except discipline.
    try:
        recommendation = generate_recommendation(session, run)
    except (ValueError, IntegrityError):
        logger.error("reevaluation synthesis failed: run_id=%s", run.id)
        raise HTTPException(
            status_code=502, detail=_MSG_REEVALUATION_INCOMPLETE
        ) from None
    evaluations = list_evaluations(session, run.id)
    return ReevaluationResponse(
        run=_run_to_out(run),
        evaluations_count=len(evaluations),
        recommendation=(
            _recommendation_to_out(recommendation)
            if recommendation is not None
            else None
        ),
    )
