"""Analysis read API routes (Phase 7-1).

``GET /repositories/{repository_id}`` (repository detail),
``GET /repositories/{repository_id}/analysis-runs`` (run 목록),
``GET /analysis-runs/{run_id}`` (run 상세),
``GET /analysis-runs/{run_id}/facts`` (facts 목록) — no ``/api`` prefix,
consistent with the existing routers (PROJECT_CONTEXT 7.2 decision 1).
Dashboard-first read surface (ARCHITECTURE section 9). No authentication
(MVP local-first — the existing routers' convention; §10 boundary intact:
GitHub token/secret exposure path 없음, 이 wave의 데이터는 로컬 DB뿐).

Wire contract (P7-1 ruling R-A4 — pinned for the P7-4 frontend client;
``repositories.ts``가 이 방식으로 P1 contract를 미러한다 — do not drift):

```text
GET /repositories/{repository_id}
200 -> RepositoryOut (P1 shape 그대로 재사용 — local_path 제외, §7.2)
오류: unknown 또는 malformed repository_id -> 404
  {"detail": "repository not found"}
  (opaque — 존재 노출 금지; malformed == unknown, P4-3 decision 1 패턴)

GET /repositories/{repository_id}/analysis-runs
200 -> {"items": [AnalysisRunOut], "count": <int>}
AnalysisRunOut: id(string/uuid, opaque), repository_id(string/uuid, opaque),
  status("PENDING"|"RUNNING"|"SUCCEEDED"|"PARTIALLY_SUCCEEDED"|"FAILED"),
  commit_sha(string|null), analyzer_version(string),
  prompt_version(string|null), evaluation_schema_version(string),
  model_identifier(string|null), started_at(string ISO8601),
  completed_at(string ISO8601|null), error_summary(string|null)
- 정렬: (started_at, id) 내림차순 — 최신 먼저 (UI 관행; P6-3
  get_current_decision 역순 결정성 선례). tie는 id 내림차순.
- 페이지네이션 없음 (MVP — 재평가 트리거는 사용자 액션이라 run 볼륨이
  작다; 근거 없는 인프라 금지, AGENTS).
- repository 스코프: 다른 repository의 run은 섞이지 않는다.
- 빈 목록: {"items": [], "count": 0} (repositories 목록 shape 미러).
- unknown 또는 malformed repository_id -> 404 (위와 동일한 opaque message).

GET /analysis-runs/{run_id}
200 -> AnalysisRunOut (전 필드 — repository_id 포함, 화면 조인용)
오류: unknown 또는 malformed run_id -> 404
  {"detail": "analysis run not found"}
  (opaque passthrough — evidence.py 패턴 문자 그대로; malformed == unknown)

GET /analysis-runs/{run_id}/facts
200 -> {"items": [RunFactOut], "count": <int>}
RunFactOut: category(string — 9개 fact category 중 하나), fact_key(string),
  value(파싱된 JSON — 서버측 value_json 파싱; dict/list/scalar),
  availability("PRESENT"|"ABSENT"|"UNKNOWN"|"NOT_APPLICABLE"),
  source_type("FILE"|"MANIFEST"|"GIT_HISTORY"|"STATIC_ANALYSIS"),
  collected_at(string ISO8601)
- 정렬: (category, fact_key) 오름차순 — 결정론적 그룹핑.
- value_json 손상 -> 500 {"detail": "fact value could not be parsed"}
  (opaque — 손상 데이터를 UI에 새지 않게; logger.error는 값 내용 미포함).
- availability 규율 passthrough: ABSENT/UNKNOWN 값은 절대 파싱·변형·
  부정 사실화 금지 (§7.4 decision 3).
- unknown 또는 malformed run_id -> 404 (GET /analysis-runs/{run_id}와 동일).
```

Recorded conventions (AGENTS.md rule 7 — worker decisions in the
Phase 7-1 report):

- **Opaque id passthrough**: id path parameters are plain ``str`` — no
  format enforcement; a malformed id is treated exactly like an unknown
  id (404 — the P4-3 decision 1 pattern; the fixed 404 messages are the
  defense, no code vocabulary invented — P1 convention).
- **``_repository_to_out`` duplicated** from the no-contact repositories
  router instead of imported (the P4-3 decision 6 precedent: private
  helpers of no-contact modules are duplicated — P3-4 decision 7
  lineage); the key set is pinned by the contract-shape regression test.
- **``_parse_uuid`` duplicated** from the no-contact evidence service
  (same precedent; 4 lines).
- **Literal mirrors** of the domain constants live in the schemas module
  (the EvidenceOut pattern; test-pinned against drift).
- **Log discipline**: the unparseable-fact error log carries run id /
  category / fact_key only — never the value content (P6-4 R-S5 mirror,
  AGENTS.md safety).
"""

import json
import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas.analysis import (
    AnalysisRunListResponse,
    AnalysisRunOut,
    RunFactListResponse,
    RunFactOut,
)
from app.api.schemas.repositories import RepositoryOut
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.repositories.models import Repository
from app.infrastructure.database.session import get_session

logger = logging.getLogger(__name__)

router = APIRouter(tags=["analysis"])

SessionDep = Annotated[Session, Depends(get_session)]

# Fixed 404/500 messages (opaque — no existence-revealing detail, no code
# vocabulary invented; the evidence.py fixed-message pattern verbatim).
_MSG_REPOSITORY_NOT_FOUND = "repository not found"
_MSG_RUN_NOT_FOUND = "analysis run not found"
_MSG_FACT_VALUE_UNPARSEABLE = "fact value could not be parsed"


def _parse_uuid(value: str) -> UUID | None:
    """Parse an opaque id string; ``None`` when it is not a UUID.

    Duplicated from the no-contact evidence service (the P4-3 decision 6
    precedent): a malformed value is treated exactly like an unknown id
    and the caller maps it to 404 (opaque passthrough — decision 4).
    """
    try:
        return UUID(value)
    except (ValueError, TypeError):
        return None


def _get_repository(session: Session, repository_id: str) -> Repository | None:
    """The repository addressed by an opaque id string, or ``None``."""
    parsed = _parse_uuid(repository_id)
    if parsed is None:
        return None
    return session.get(Repository, parsed)


def _get_run(session: Session, run_id: str) -> AnalysisRun | None:
    """The analysis run addressed by an opaque id string, or ``None``."""
    parsed = _parse_uuid(run_id)
    if parsed is None:
        return None
    return session.get(AnalysisRun, parsed)


def _repository_to_out(row: Repository) -> RepositoryOut:
    """Map a domain row to the P1 contract schema.

    Duplicated from the no-contact repositories router (the P4-3 decision
    6 precedent — private helpers of no-contact modules are duplicated
    rather than imported); the P1 ``_repository_to_out`` contract is
    identical: ``external_id`` converts ``String(64)`` -> ``int``,
    ``local_path`` stays excluded (§7.2). The key set is pinned by the
    Phase 7-1 contract-shape regression test.
    """
    return RepositoryOut(
        id=row.id,
        provider=row.provider,
        external_id=int(row.external_id),
        full_name=row.full_name,
        name=row.name,
        description=row.description,
        visibility=row.visibility,
        html_url=row.html_url,
        clone_url=row.clone_url,
        default_branch=row.default_branch,
        created_at_remote=row.created_at_remote,
        updated_at_remote=row.updated_at_remote,
        last_commit_at_remote=row.last_commit_at_remote,
        last_synced_at=row.last_synced_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _run_to_out(row: AnalysisRun) -> AnalysisRunOut:
    """Map a domain row to the contract schema (opaque string ids —
    the P4-3 EvidenceOut discipline; the route converts)."""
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


def _fact_to_out(row: RepositoryFact) -> RunFactOut:
    """Map a fact row to the contract schema (server-side ``value_json``
    parse — ruling R-A2.4).

    A corrupted ``value_json`` is a 500 with an opaque fixed message:
    the raw value is never echoed to the UI (손상 데이터를 UI에 새지
    않게) and never logged (run id / category / fact_key only — the
    P6-4 R-S5 mirror). Availability discipline (§7.4 decision 3):
    ``ABSENT``/``UNKNOWN`` rows pass through verbatim — the parse never
    transforms a value into a negative fact.
    """
    try:
        value = json.loads(row.value_json)
    except json.JSONDecodeError as exc:
        logger.error(
            "fact value_json unparseable: run_id=%s category=%s fact_key=%s",
            row.analysis_run_id,
            row.category,
            row.fact_key,
        )
        raise HTTPException(
            status_code=500, detail=_MSG_FACT_VALUE_UNPARSEABLE
        ) from exc
    return RunFactOut(
        category=row.category,
        fact_key=row.fact_key,
        value=value,
        availability=row.availability,
        source_type=row.source_type,
        collected_at=row.collected_at,
    )


@router.get("/repositories/{repository_id}", response_model=RepositoryOut)
def get_repository(repository_id: str, session: SessionDep) -> RepositoryOut:
    """Single repository detail — the P1 ``RepositoryOut`` shape reused
    (``local_path`` excluded, §7.2).

    Unknown or malformed ``repository_id`` -> 404 (opaque passthrough —
    malformed == unknown; no existence disclosure).
    """
    row = _get_repository(session, repository_id)
    if row is None:
        raise HTTPException(status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND)
    return _repository_to_out(row)


@router.get(
    "/repositories/{repository_id}/analysis-runs",
    response_model=AnalysisRunListResponse,
)
def list_repository_analysis_runs(
    repository_id: str, session: SessionDep
) -> AnalysisRunListResponse:
    """Repository-scoped run list, ``(started_at, id)`` DESC (newest
    first — the UI convention; the P6-3 ``get_current_decision``
    reverse-determinism precedent).

    No pagination (MVP — ruling R-A2.2); ``count`` is ``len(items)``;
    the empty list is ``{"items": [], "count": 0}`` (repositories
    envelope mirror). Unknown or malformed ``repository_id`` -> 404
    (the same opaque repository message).
    """
    repository = _get_repository(session, repository_id)
    if repository is None:
        raise HTTPException(status_code=404, detail=_MSG_REPOSITORY_NOT_FOUND)
    rows = session.scalars(
        select(AnalysisRun)
        .where(AnalysisRun.repository_id == repository.id)
        .order_by(AnalysisRun.started_at.desc(), AnalysisRun.id.desc())
    ).all()
    return AnalysisRunListResponse(
        items=[_run_to_out(row) for row in rows],
        count=len(rows),
    )


@router.get("/analysis-runs/{run_id}", response_model=AnalysisRunOut)
def get_analysis_run(run_id: str, session: SessionDep) -> AnalysisRunOut:
    """Run detail — every field (``repository_id`` included, for the
    screen join).

    Unknown or malformed ``run_id`` -> 404 (opaque passthrough — the
    evidence.py pattern verbatim; malformed == unknown).
    """
    row = _get_run(session, run_id)
    if row is None:
        raise HTTPException(status_code=404, detail=_MSG_RUN_NOT_FOUND)
    return _run_to_out(row)


@router.get(
    "/analysis-runs/{run_id}/facts",
    response_model=RunFactListResponse,
)
def list_run_facts(run_id: str, session: SessionDep) -> RunFactListResponse:
    """Fact list — ``(category, fact_key)`` ascending (deterministic
    grouping). ``value`` is the server-parsed ``value_json``; a corrupted
    value is a 500 with an opaque fixed message (the value content never
    reaches the UI). Availability passes through verbatim (§7.4 decision
    3). Unknown or malformed ``run_id`` -> 404 (the run-detail message).
    """
    row = _get_run(session, run_id)
    if row is None:
        raise HTTPException(status_code=404, detail=_MSG_RUN_NOT_FOUND)
    facts = session.scalars(
        select(RepositoryFact)
        .where(RepositoryFact.analysis_run_id == row.id)
        .order_by(RepositoryFact.category.asc(), RepositoryFact.fact_key.asc())
    ).all()
    return RunFactListResponse(
        items=[_fact_to_out(fact) for fact in facts],
        count=len(facts),
    )
