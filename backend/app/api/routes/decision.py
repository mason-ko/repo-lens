"""User decision API routes (Phase 7-3).

``POST /repositories/{repository_id}/decisions`` (final classification
record), ``GET /repositories/{repository_id}/decisions/current``
(current decision), ``GET /repositories/{repository_id}/decisions/
history`` (append-only history) — no ``/api`` prefix, consistent with
the existing routers (PROJECT_CONTEXT 7.2 decision 1). The decision
surface backs the Decision History screen (DEVELOPMENT_PLAN Phase 7
:185), the "최종 분류 변경" task (:194), and the completion criterion
"사용자가 최종 분류를 변경 가능" (:200; PRD FR-06/FR-10). No
authentication (MVP local-first — the existing routers' convention;
R-E4/R-A5 lineage).

**Separation discipline** (ruling R-D1/R-D5 — DEVELOPMENT_PLAN :171
"AI 추천이 사용자 결정을 덮어쓰지 않음"): this router NEVER writes
recommendations — ``record_decision`` (P6-5) treats ``recommendation_id``
as a read-only reference and the service layer guarantees the
separation (proven response-side + row-comparison in the Phase 7-3
tests). **Append-only**: no update/delete route exists (DATA_MODEL
:137/:183 — history is never removed unconditionally; ruling R-D1).

Wire contract (P7-3 ruling R-D1 — pinned for the P7-4 frontend client;
the P7-1/P7-2 contract blocks are the format precedent — do not drift):

```text
POST /repositories/{repository_id}/decisions
body: {"final_category": str, "recommendation_id": str|null,
       "decision_reason": str|null}
200 -> DecisionOut
DecisionOut: id(string/uuid, opaque), repository_id(string/uuid, opaque),
  recommendation_id(string/uuid|null — None=직접 결정),
  final_category("PIN_CANDIDATE"|"KEEP"|"IMPROVE"|"ARCHIVE_CANDIDATE"|
  "DELETE_CANDIDATE"|"NEEDS_REVIEW"), decision_reason(string|null),
  created_at(string ISO8601)
- 기록: append-only 신규 row (record_decision — 1 commit은 서비스
  책임). 사용자 경로는 6개 카테고리 전부 유효 (R-D2.1 —
  DELETE_CANDIDATE는 사용자 결정 경로; P6-3 도달불가 규율은 AI
  출력 경로에만 적용).
- repository 결손 -> 404 opaque (라우터 사전 조회 — FK 미강제 한계
  방어, P7-2 W-6 선례; 서비스 예외가 아님 — record_decision은
  repository 확인이 없다).
- 잘못된 category -> 422 {"detail": "invalid final_category"}
  (fixed message — 서비스 validator ValueError 매핑; 입력 값은
  절대 미반영, opaque).
- recommendation_id: 존재 사전 조회 없음 (R-D2.3 계승 — FK 선언이
  제약을 운반; 문서화된 한계: SQLite FK PRAGMA는 기본 off).
  malformed uuid-form 문자열 -> FastAPI 표준 request validation
  422 (pydantic — P4-1/P4-3 request-input 관행).

GET /repositories/{repository_id}/decisions/current
200 -> {"decision": DecisionOut | null}
- 이력 없음은 오류가 아니라 상태: 200 + null (P7-2 recommendation
  미러 — "결측은 부정 사실 아님"). 404 아님.
- 현재 결정 = 가장 최근의 유효한 결정 (get_current_decision —
  (created_at, id) 내림차순 첫 행; DATA_MODEL :137).
- repository 결손 -> 404 opaque (사전 조회; 동일 메시지).

GET /repositories/{repository_id}/decisions/history
200 -> {"items": [DecisionOut], "count": <int>}
- 순서: 서비스 passthrough — list_decision_history의 (created_at, id)
  오름차순 그대로 (정렬 재발명 금지 — ruling R-D1; id tie-break는
  P6-5 선례).
- 빈 목록: {"items": [], "count": 0} (P1/P7-1/P7-2 envelope shape).
- repository 스코프: 다른 repository의 결정은 섞이지 않는다.
- repository 결손 -> 404 opaque (사전 조회; 동일 메시지).

(세 엔드포인트 모두: unknown 또는 malformed repository_id -> 404
{"detail": "repository not found"} — opaque; malformed == unknown,
P4-3 decision 1 패턴; analysis 라우터 상수 읽기 전용 재사용 —
P7-2 W-1 선례.)
```

Recorded conventions (AGENTS.md rule 7 — worker decisions in the
Phase 7-3 report):

- **Opaque id passthrough**: ``repository_id`` is a plain ``str`` — a
  malformed id is treated exactly like an unknown id (404 — the fixed
  404 messages are the defense, no code vocabulary invented — P1
  convention).
- **``_MSG_REPOSITORY_NOT_FOUND`` reused** from the no-contact analysis
  router (the P7-2 W-1 precedent: constant reuse across routers is
  permitted — read-only; analysis.py is not modified). ``_parse_uuid``
  is **duplicated** from the no-contact analysis router (the P4-3
  decision 6 lineage: private helpers of no-contact modules are
  duplicated, never imported).
- **Literal mirror** of ``RECOMMENDED_CATEGORIES`` lives in the schemas
  module (the P7-1/P7-2 W-4 convention; test-pinned against drift).
- **Check order**: the repository pre-lookup (404 opaque) precedes the
  service call, whose category validator fast-fails before any DB touch
  (ValueError -> 422 fixed message) — the address is validated before
  the payload.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.routes.analysis import _MSG_REPOSITORY_NOT_FOUND
from app.api.schemas.decision import (
    DecisionHistoryResponse,
    DecisionOut,
    DecisionRequest,
    DecisionResponse,
)
from app.application.services.decision_persistence import (
    get_current_decision,
    list_decision_history,
    record_decision,
)
from app.domain.recommendation.models import UserDecision
from app.domain.repositories.models import Repository
from app.infrastructure.database.session import get_session

router = APIRouter(tags=["decision"])

SessionDep = Annotated[Session, Depends(get_session)]

# Fixed 422 message (opaque — the service validator's ValueError message
# carries the submitted value; it is NEVER reflected — ruling R-D1).
_MSG_INVALID_CATEGORY = "invalid final_category"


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


def _decision_to_out(row: UserDecision) -> DecisionOut:
    """Map a decision row to the contract schema (opaque string ids —
    the P4-3 EvidenceOut discipline; the route converts). Nullable
    fields (``recommendation_id``/``decision_reason``) pass through
    verbatim — a ``None`` is the stored NULL, never fabricated."""
    return DecisionOut(
        id=str(row.id),
        repository_id=str(row.repository_id),
        recommendation_id=(
            str(row.recommendation_id) if row.recommendation_id is not None else None
        ),
        final_category=row.final_category,
        decision_reason=row.decision_reason,
        created_at=row.created_at,
    )


@router.post("/repositories/{repository_id}/decisions", response_model=DecisionOut)
def record_repository_decision(
    repository_id: str, payload: DecisionRequest, session: SessionDep
) -> DecisionOut:
    """Record one user decision (append-only; the service owns the single
    commit — ``record_decision``, P6-5).

    Check order: the repository pre-lookup (404 opaque — the FK
    non-enforcement defense, P7-2 W-6 precedent; ``record_decision`` has
    no repository check of its own) precedes the service call, whose
    category validator fast-fails before any DB touch (ValueError ->
    422 fixed message — the submitted value is never reflected).
    ``recommendation_id`` is a read-only reference with NO existence
    pre-lookup (R-D2.3 lineage — the FK declaration carries the
    constraint; documented limitation). Unknown or malformed
    ``repository_id`` -> 404 (the analysis router's opaque repository
    message, reused read-only).
    """
    parsed = _parse_uuid(repository_id)
    if parsed is None:
        raise HTTPException(status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND)
    if session.get(Repository, parsed) is None:
        raise HTTPException(status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND)
    try:
        row = record_decision(
            session,
            parsed,
            payload.final_category,
            recommendation_id=payload.recommendation_id,
            decision_reason=payload.decision_reason,
        )
    except ValueError:
        # The validator's message carries the submitted value; never
        # reflected (ruling R-D1). ``from None`` keeps it out of any
        # exception-chain logging (the P7-2 W-7 precedent).
        raise HTTPException(status_code=422, detail=_MSG_INVALID_CATEGORY) from None
    return _decision_to_out(row)


@router.get(
    "/repositories/{repository_id}/decisions/current",
    response_model=DecisionResponse,
)
def get_repository_decision(
    repository_id: str, session: SessionDep
) -> DecisionResponse:
    """The repository's current decision — ``{"decision": null}`` when no
    history exists (a state, not an error; ``get_current_decision`` takes
    the ``(created_at, id)`` descending first — DATA_MODEL :137). Unknown
    or malformed ``repository_id`` -> 404 (the pre-lookup; the same
    opaque message).
    """
    parsed = _parse_uuid(repository_id)
    if parsed is None:
        raise HTTPException(status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND)
    if session.get(Repository, parsed) is None:
        raise HTTPException(status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND)
    decision = get_current_decision(session, parsed)
    if decision is None:
        return DecisionResponse(decision=None)
    return DecisionResponse(decision=_decision_to_out(decision))


@router.get(
    "/repositories/{repository_id}/decisions/history",
    response_model=DecisionHistoryResponse,
)
def list_repository_decision_history(
    repository_id: str, session: SessionDep
) -> DecisionHistoryResponse:
    """The append-only decision history — the service ``(created_at, id)``
    ascending order passes through (``list_decision_history``; no
    re-sorting at the route — ruling R-D1). ``count`` is ``len(items)``;
    the empty list is ``{"items": [], "count": 0}``. Unknown or malformed
    ``repository_id`` -> 404 (the pre-lookup; the same opaque message).
    """
    parsed = _parse_uuid(repository_id)
    if parsed is None:
        raise HTTPException(status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND)
    if session.get(Repository, parsed) is None:
        raise HTTPException(status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND)
    rows = list_decision_history(session, parsed)
    return DecisionHistoryResponse(
        items=[_decision_to_out(row) for row in rows],
        count=len(rows),
    )
