"""Repository API schemas (Phase 1-3).

Wire contract pinned identically in the P1-3 backend and P1-4 frontend task
specs (docs/PROJECT_CONTEXT.md section 7.2 decisions 1-2) — do not drift:

```text
GET /repositories
200 -> {"items": [RepositoryOut], "count": <int>}
RepositoryOut: id(string/uuid), provider("GITHUB"), external_id(int),
full_name(string), name(string), description(string|null),
visibility("PUBLIC"|"PRIVATE"), html_url(string), clone_url(string),
default_branch(string|null), created_at_remote(string ISO8601|null),
updated_at_remote(string|null), last_commit_at_remote(string|null),
last_synced_at(string|null), created_at(string), updated_at(string)
- local_path excluded (internal field, Phase 2)
empty list: {"items": [], "count": 0}

POST /repositories/sync
200 -> {"fetched": <int>, "created": <int>, "updated": <int>, "unchanged": <int>}

POST /repositories/clone  (Phase 2-3 — contract pinned identically in the
P2-2 frontend and P2-3 backend specs; PROJECT_CONTEXT.md section 7.3)
body: {"repository_ids": ["<uuid>", ...]}  — 1-100 ids per request
200 -> {"results": [CloneItemResult], "succeeded": <int>, "failed": <int>}
CloneItemResult: repository_id(string/uuid), status("SUCCEEDED"|"FAILED"),
operation("clone"|"update"), local_path(string|null),
error(null | {"code": CloneErrorCode, "message": string, "retryable": bool})
CloneErrorCode: NOT_FOUND | AUTH_FAILED | GIT_NOT_FOUND | TIMEOUT | NETWORK |
PATH_CONFLICT | DIRECTORY_NOT_EMPTY | MERGE_DIVERGED | INVALID_NAME | UNKNOWN
- Partial failure is 200 + per-item FAILED (no request-level 404); request
  errors (empty array, >100 ids, invalid uuid) are 422 via pydantic.
- local_path is the workspace-relative POSIX "owner/name" and is set on
  success only; failed items always carry null.
```

Serialization decisions recorded in the Phase 1-3 implementer report:
``id`` is typed ``UUID`` (pydantic JSON-serializes it to the contract's
string/uuid form); timestamps are typed ``datetime``/``datetime | None`` and
serialize as ISO 8601 strings in the project-wide naive-UTC convention
(Phase 1-1 decision); ``external_id`` is typed ``int`` per the contract even
though the database column is ``String(64)`` (provider-agnostic, Phase 1-1
decision) — the route converts.
"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

# Contract visibility values (DATA_MODEL: PUBLIC / PRIVATE). ``Literal`` keeps
# the API schema independent of the connector enum (no api -> infrastructure
# import; ARCHITECTURE.md section 4).
VisibilityLiteral = Literal["PUBLIC", "PRIVATE"]

# Clone contract literals (PROJECT_CONTEXT.md section 7.3 error enum — pinned
# identically in the P2-2 frontend module and the P2-3 backend spec).
CloneErrorCodeLiteral = Literal[
    "NOT_FOUND",
    "AUTH_FAILED",
    "GIT_NOT_FOUND",
    "TIMEOUT",
    "NETWORK",
    "PATH_CONFLICT",
    "DIRECTORY_NOT_EMPTY",
    "MERGE_DIVERGED",
    "INVALID_NAME",
    "UNKNOWN",
]
CloneOperationLiteral = Literal["clone", "update"]
CloneStatusLiteral = Literal["SUCCEEDED", "FAILED"]

# Request-level batch bounds (section 7.3 decision 1: 1-100 ids per request).
# Enforced by pydantic so violations surface as FastAPI's standard 422.
_CLONE_MIN_IDS = 1
_CLONE_MAX_IDS = 100


class RepositoryOut(BaseModel):
    """One repository as exposed by ``GET /repositories``.

    DATA_MODEL ``Repository`` fields minus ``local_path`` (internal, Phase
    2). ``provider`` is typed ``str`` rather than ``Literal["GITHUB"]``:
    DATA_MODEL marks the provider as extensible, and the contract value is
    the literal "GITHUB" for every current row.
    """

    id: UUID
    provider: str
    external_id: int
    full_name: str
    name: str
    description: str | None
    visibility: VisibilityLiteral
    html_url: str
    clone_url: str
    default_branch: str | None
    created_at_remote: datetime | None
    updated_at_remote: datetime | None
    last_commit_at_remote: datetime | None
    last_synced_at: datetime | None
    created_at: datetime
    updated_at: datetime


class RepositoryListResponse(BaseModel):
    """``GET /repositories`` 200 body: items plus their count."""

    items: list[RepositoryOut]
    count: int


class SyncSummary(BaseModel):
    """``POST /repositories/sync`` 200 body: discovery outcome counts."""

    fetched: int
    created: int
    updated: int
    unchanged: int


class CloneRequest(BaseModel):
    """``POST /repositories/clone`` request body: 1-100 repository ids.

    ``repository_ids`` are typed ``UUID`` and length-constrained (pydantic
    ``min_length``/``max_length``), so an empty array, more than 100 ids, or a
    malformed uuid all fail with FastAPI's standard 422 before the service
    runs (section 7.3 decision 1; the task-pinned "pydantic max_length"
    behavior).
    """

    repository_ids: list[UUID] = Field(
        min_length=_CLONE_MIN_IDS, max_length=_CLONE_MAX_IDS
    )


class CloneItemError(BaseModel):
    """Per-item clone error (section 7.3 decisions 1 and 8).

    ``retryable`` drives the row-level retry badge: ``true`` for
    ``NETWORK``/``TIMEOUT``/``AUTH_FAILED``, ``false`` for the rest of the
    enum. ``message`` is a summary of the runner-scrubbed git output (or a
    fixed guidance message) — never the full raw output, never a token.
    """

    code: CloneErrorCodeLiteral
    message: str
    retryable: bool


class CloneItemResult(BaseModel):
    """One clone/update outcome per requested repository id.

    ``local_path`` is the workspace-relative POSIX ``owner/name`` (section 7.3
    decision 6) and is set on success only; failed items always carry ``null``
    regardless of any previously stored value. ``operation`` is the operation
    the item was routed to (``clone`` or ``update``); items that failed before
    routing could be decided carry ``"clone"``, the default intent.
    """

    repository_id: UUID
    status: CloneStatusLiteral
    operation: CloneOperationLiteral
    local_path: str | None
    error: CloneItemError | None


class CloneResult(BaseModel):
    """``POST /repositories/clone`` 200 body: per-item results plus counts.

    Partial failure is 200 with per-item ``FAILED`` entries — the request
    succeeded even when individual repositories did not (section 7.3
    decision 1; batch semantics pinned in PROJECT_CONTEXT.md section 7.3).
    """

    results: list[CloneItemResult]
    succeeded: int
    failed: int
