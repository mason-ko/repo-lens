"""Repositories API routes (Phase 1-3).

``GET /repositories`` and ``POST /repositories/sync`` — no ``/api`` prefix,
consistent with the existing ``/health`` router (PROJECT_CONTEXT.md section
7.2 decision 1). The wire contract (response shapes, error detail codes) is
pinned identically in the P1-3 and P1-4 task specs; see
``app/api/schemas/repositories.py`` for the schema-level record.

Error mapping (PROJECT_CONTEXT.md section 7.2 decision 6 + the Coordinator's
P1-3 addition): connector typed errors map to the contract codes —
``GitHubAuthError`` -> 401 ``AUTH_FAILED`` (includes the empty-token
pre-check message), ``GitHubRateLimitError`` -> 429 ``RATE_LIMITED`` (with
``retry_after``), ``GitHubConnectionError`` -> 502 ``GITHUB_UNREACHABLE``.
Item-level ``pydantic.ValidationError`` propagated by ``fetch_all_repos()``
(a structurally invalid upstream payload — P1-2 report Risk #3) maps to the
same 502 ``GITHUB_UNREACHABLE`` bucket per the Coordinator decision recorded
in the P1-3 task spec. Token values never appear in responses (section 7.2
decision 6; connector exception messages are token-free by P1-2 tests).

Phase 2-3 addition: ``POST /repositories/clone`` — synchronous batch
clone/update of the selected repositories (PROJECT_CONTEXT.md section 7.3
decision 1). The route adds no error mapping of its own: every failure mode
is a per-item contract code produced by ``run_clone_batch`` (partial failure
is 200 + per-item FAILED; request-level errors are 422 via the pydantic
``CloneRequest`` schema). See the service module docstring for the recorded
decisions (classification order, retryable table, per-item isolation).

Conventions recorded for the Coordinator (AGENTS.md rule 7):

- **List ordering:** ``updated_at_remote`` DESC with NULLS LAST (the task's
  example convention — most recently updated on GitHub first, rows without
  a remote timestamp last), tie-broken by ``full_name`` ASC for a stable,
  deterministic list.
- **Client factory DI seam:** ``get_github_client_factory`` builds the
  zero-argument ``GitHubClient`` factory from ``app.state.settings``; tests
  override this dependency to inject fakes (no real GitHub calls).
- **Unmapped connector outcomes propagate:** ``httpx.HTTPStatusError`` (an
  unmapped 4xx, deliberately propagated by P1-2) and any unexpected error
  reach FastAPI's generic 500 — the contract defines no code for them, and
  inventing one would be scope expansion. Recorded in the P1-3 report.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas.repositories import (
    CloneRequest,
    CloneResult,
    RepositoryListResponse,
    RepositoryOut,
    SyncSummary,
)
from app.application.services.repository_clone import run_clone_batch
from app.application.services.repository_discovery import ClientFactory, run_sync
from app.domain.repositories.models import Repository
from app.infrastructure.database.session import get_session
from app.infrastructure.github.client import (
    GitHubAuthError,
    GitHubClient,
    GitHubConnectionError,
    GitHubRateLimitError,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["repositories"])

# Contract detail codes (PROJECT_CONTEXT.md section 7.2 decision 6).
_AUTH_FAILED = "AUTH_FAILED"
_RATE_LIMITED = "RATE_LIMITED"
_GITHUB_UNREACHABLE = "GITHUB_UNREACHABLE"

# Fixed message for the ValidationError bucket: the raw pydantic error echoes
# (untrusted) upstream payload items and is far too large for a response;
# its item count is logged instead.
_INVALID_PAYLOAD_MESSAGE = "GitHub returned a structurally invalid repository payload"


def get_github_client_factory(request: Request) -> ClientFactory:
    """Build the zero-argument ``GitHubClient`` factory from app settings.

    The token is read from ``app.state.settings`` (set by ``create_app``) and
    captured by the factory closure; it is never logged or embedded in
    responses (ARCHITECTURE.md section 10). Tests override this dependency
    instead of exercising it.
    """
    token: str = request.app.state.settings.github_token
    return lambda: GitHubClient(token)


SessionDep = Annotated[Session, Depends(get_session)]
ClientFactoryDep = Annotated[ClientFactory, Depends(get_github_client_factory)]


def _repository_to_out(row: Repository) -> RepositoryOut:
    """Map a domain row to the contract schema.

    ``external_id`` converts ``String(64)`` -> ``int`` per the fixed contract
    (the column is provider-agnostic by Phase 1-1 decision; GITHUB ids are
    always numeric, so the conversion is total for MVP data).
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


@router.get("/repositories", response_model=RepositoryListResponse)
def list_repositories(session: SessionDep) -> RepositoryListResponse:
    """List stored repositories, most recently updated first (see module
    docstring for the ordering convention)."""
    rows = session.scalars(
        select(Repository).order_by(
            Repository.updated_at_remote.desc().nulls_last(),
            Repository.full_name.asc(),
        )
    ).all()
    return RepositoryListResponse(
        items=[_repository_to_out(row) for row in rows],
        count=len(rows),
    )


@router.post("/repositories/sync", response_model=SyncSummary)
def sync_repositories(
    request: Request,
    session: SessionDep,
    client_factory: ClientFactoryDep,
) -> SyncSummary:
    """Run one discovery+persist cycle synchronously (section 7.2 decision
    3) and map connector failures onto the contract error codes."""
    settings = request.app.state.settings
    try:
        return run_sync(session, client_factory, settings)
    except GitHubRateLimitError as exc:
        raise HTTPException(
            status_code=429,
            detail={
                "code": _RATE_LIMITED,
                "message": str(exc),
                "retry_after": exc.retry_after,
            },
        ) from exc
    except GitHubAuthError as exc:
        raise HTTPException(
            status_code=401,
            detail={"code": _AUTH_FAILED, "message": str(exc)},
        ) from exc
    except GitHubConnectionError as exc:
        raise HTTPException(
            status_code=502,
            detail={"code": _GITHUB_UNREACHABLE, "message": str(exc)},
        ) from exc
    except ValidationError as exc:
        # Coordinator decision (P1-3 task spec): item-level schema violations
        # are structurally invalid upstream responses -> 502 bucket (P1-2
        # report Risk #3). The raw error is not echoed (payload is untrusted
        # and verbose); the item count is logged.
        logger.warning(
            "github sync: structurally invalid repository payload (%s item error(s))",
            exc.error_count,
        )
        raise HTTPException(
            status_code=502,
            detail={"code": _GITHUB_UNREACHABLE, "message": _INVALID_PAYLOAD_MESSAGE},
        ) from exc


@router.post("/repositories/clone", response_model=CloneResult)
def clone_repositories(
    request: Request,
    session: SessionDep,
    payload: CloneRequest,
) -> CloneResult:
    """Clone or update the selected repositories synchronously and return
    per-item results (section 7.3 decision 1: request-scoped batch, no queue).

    Partial failure is 200 with per-item ``FAILED`` entries; unknown ids are
    per-item ``NOT_FOUND`` (no request-level 404). Request-level errors
    (empty array, more than 100 ids, malformed uuid) are 422 via the pydantic
    ``CloneRequest`` schema. The git work runs through the P2-1 primitives
    (token-safe env injection, output scrubbing, explicit timeouts); every
    failure mode is a per-item contract code — see the service module for the
    recorded decisions.
    """
    settings = request.app.state.settings
    return run_clone_batch(session, settings, payload.repository_ids)
