"""Evidence API routes (Phase 4-3).

``GET /analysis-runs/{run_id}/evidence`` (lookup) and
``POST /evidence/{evidence_id}/validate`` (validity re-check) — no
``/api`` prefix, consistent with the existing routers (PROJECT_CONTEXT
7.2 decision 1; 7.5 decision 10 pins the shapes; the analysis trigger
API stays deferred to Phase 7 — 7.4 decision 1 carryover).

Recorded conventions (AGENTS.md rule 7 — see the Phase 4-3 report):

- **Opaque id passthrough**: ``run_id``/``evidence_id`` are plain ``str``
  path parameters — no format enforcement (7.5 decision 4: ids are
  server-issued and opaque to clients). A malformed id is treated
  exactly like an unknown id: the service returns ``None`` and this route
  maps it to a 404 with a fixed message (the 404 is the defense; no code
  vocabulary is invented — contract codes exist only where pinned, P1
  convention).
- **Request-input validation lives here (pydantic)**: the P4-1
  ``list_evidence`` helper is a deliberate pass-through (out-of-subset
  filters simply match nothing; ``offset``/``limit`` pass through — the
  P4-1 handover note assigns request validation to this API layer).
  ``category``/``source_type`` are typed with the domain-constant
  ``Literal`` mirrors (out-of-subset -> FastAPI's standard 422);
  ``offset >= 0`` and ``limit`` 1..200 are pydantic ``Query`` bounds
  (out-of-bounds -> 422 — this is also where SQLite's negative-LIMIT
  semantics are blocked, the P4-1 handover note). The default page limit
  is 100, mirroring the persistence helper's default.
- **Settings for workspace resolution**: the validate route reads
  ``request.app.state.settings`` (P1 convention) and passes it to the
  service; the service resolves the repository workspace boundary (P2
  ``resolve_repo_path``) before touching any file or running any git
  command.
- **Unexpected errors never become 500s from the re-check**: the service
  maps every re-check failure mode to a deterministic outcome (state
  maintained + reason — see the service docstring). The lookup path is a
  plain read: an unexpected DB error propagates to FastAPI's generic 500
  (P1 convention — no code invented).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.api.schemas.evidence import (
    EvidenceCategoryLiteral,
    EvidenceListResponse,
    EvidenceOut,
    EvidenceSourceTypeLiteral,
    EvidenceValidateResponse,
)
from app.application.services.evidence_service import (
    lookup_run_evidence,
    validate_evidence,
)
from app.domain.evidence.models import Evidence
from app.infrastructure.database.session import get_session

router = APIRouter(tags=["evidence"])

SessionDep = Annotated[Session, Depends(get_session)]

# Pagination bounds (task contract): limit 1..200 (SQLite's negative-LIMIT
# semantics blocked here — P4-1 handover note), offset >= 0. The default
# page limit 100 mirrors the P4-1 persistence helper's default.
_DEFAULT_PAGE_LIMIT = 100
_MAX_PAGE_LIMIT = 200

# Query parameter aliases (Annotated style — the B008-clean way to express
# pydantic-validated query params; the default ruff rule set flags
# ``Query()`` calls in parameter defaults and no ``extend-immutable-calls``
# config exists, pyproject.toml being outside this task's owned paths).
# Mirrors the ``SessionDep`` alias convention of the repositories router.
# FastAPI 0.168 requires the default value via ``=`` in the signature (not
# inside ``Query()`` when it sits in ``Annotated``), so the aliases carry
# only the validation constraints here and the defaults live in the route.
CategoryQuery = Annotated[EvidenceCategoryLiteral | None, Query()]
SourceTypeQuery = Annotated[EvidenceSourceTypeLiteral | None, Query()]
OffsetQuery = Annotated[int, Query(ge=0)]
LimitQuery = Annotated[int, Query(ge=1, le=_MAX_PAGE_LIMIT)]

# Fixed 404 messages (no existence-revealing detail; no code vocabulary
# invented — worker decision 5 in the service module).
_MSG_RUN_NOT_FOUND = "analysis run not found"
_MSG_EVIDENCE_NOT_FOUND = "evidence not found"


def _to_out(row: Evidence) -> EvidenceOut:
    """Map a domain row to the contract schema (opaque string ids —
    7.5 decision 4; the route converts, mirroring the P1
    ``_repository_to_out`` pattern)."""
    return EvidenceOut(
        id=str(row.id),
        analysis_run_id=str(row.analysis_run_id),
        repository_id=str(row.repository_id),
        category=row.category,
        source_type=row.source_type,
        source_path=row.source_path,
        locator_json=row.locator_json,
        observation=row.observation,
        excerpt=row.excerpt,
        content_hash=row.content_hash,
        collected_at=row.collected_at,
        validity_status=row.validity_status,
    )


@router.get("/analysis-runs/{run_id}/evidence", response_model=EvidenceListResponse)
def list_run_evidence_route(
    run_id: str,
    session: SessionDep,
    category: CategoryQuery = None,
    source_type: SourceTypeQuery = None,
    offset: OffsetQuery = 0,
    limit: LimitQuery = _DEFAULT_PAGE_LIMIT,
) -> EvidenceListResponse:
    """Run-scoped evidence lookup (7.5 decision 10; DATA_MODEL :127).

    Unknown or malformed ``run_id`` -> 404 (opaque passthrough — the
    service resolves the run; evidence never mixes across runs). Filters
    and pagination are validated here (pydantic 422) and passed through
    to the service; ``count`` is the pre-pagination match total.
    """
    result = lookup_run_evidence(
        session,
        run_id=run_id,
        category=category,
        source_type=source_type,
        offset=offset,
        limit=limit,
    )
    if result is None:
        raise HTTPException(status_code=404, detail=_MSG_RUN_NOT_FOUND)
    return EvidenceListResponse(
        items=[_to_out(row) for row in result.items],
        count=result.count,
    )


@router.post(
    "/evidence/{evidence_id}/validate", response_model=EvidenceValidateResponse
)
def validate_evidence_route(
    request: Request,
    evidence_id: str,
    session: SessionDep,
) -> EvidenceValidateResponse:
    """Validity re-check for one evidence row (7.5 decision 7 lifecycle;
    decision 10 — the only write is the ``validity_status`` transition).

    Unknown or malformed ``evidence_id`` -> 404 (the P4-1 handover: the
    persistence helper's unknown-id failure surfaces as ``None`` from the
    service, mapped here). The re-check logic and its deterministic
    failure mapping live in ``evidence_service`` (never a 500 from the
    re-check path).
    """
    result = validate_evidence(session, request.app.state.settings, evidence_id)
    if result is None:
        raise HTTPException(status_code=404, detail=_MSG_EVIDENCE_NOT_FOUND)
    return EvidenceValidateResponse(
        evidence_id=result.evidence_id,
        validity_status=result.validity_status,
        reason=result.reason,
    )
