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

from pydantic import BaseModel

# Contract visibility values (DATA_MODEL: PUBLIC / PRIVATE). ``Literal`` keeps
# the API schema independent of the connector enum (no api -> infrastructure
# import; ARCHITECTURE.md section 4).
VisibilityLiteral = Literal["PUBLIC", "PRIVATE"]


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
