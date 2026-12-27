"""Repository discovery orchestration (Phase 1-3).

Wires the two Phase 1 building blocks into the ARCHITECTURE.md section 5
pipeline stages "GitHub Repository Discovery -> Metadata Persistence":
``GitHubClient.fetch_all_repos()`` collects the account's repository list and
``upsert_repository`` persists each record. Execution is synchronous and
request-scoped (PROJECT_CONTEXT.md section 7.2 decision 3 — no queue at MVP
scale; section 8 background jobs arrive with Phase 2 clone operations).

Conventions recorded for the Coordinator (AGENTS.md rule 7):

- **Commit timing: per record.** ``upsert_repository`` commits each upsert
  as its own transaction (Phase 1-1 decision — a later failure in the sync
  loop cannot roll back earlier repositories). ``run_sync`` adds no outer
  transaction, so that convention is inherited unchanged; a mid-loop failure
  leaves earlier repositories persisted. All contract-mapped connector
  failures (auth/rate limit/connection) are raised by ``fetch_all_repos()``
  *before* any persistence starts, so they leave no partial state.
- **The client factory is injected** (``Callable[[], GitHubClient]``) so the
  orchestration is testable without HTTP and the route owns construction
  from settings. ``run_sync`` closes the client in a ``finally`` block; the
  fake/real client only needs ``fetch_all_repos()`` and ``close()``.
- **``settings`` is part of the task-specified signature** but currently has
  no consumer inside the body: client construction (and its token source)
  belongs to the factory. Kept for the specified contract and for later
  discovery-stage settings; no behavior depends on it today.
- ``RepositoryData`` (connector-level, pydantic-validated) is mapped to the
  upsert data mapping explicitly: ``external_id`` int -> ``str`` (database
  column is ``String(64)``, provider-agnostic), GitHub ``created_at``/
  ``updated_at`` -> ``*_remote`` columns (the model's local ``created_at``/
  ``updated_at`` are service-managed), ``visibility`` enum -> ``.value``.
  Remote timestamps are datetimes, which ``upsert_repository`` normalizes to
  naive UTC.
"""

from collections.abc import Callable

from sqlalchemy.orm import Session

from app.api.schemas.repositories import SyncSummary
from app.application.services.repository_upsert import upsert_repository
from app.core.config import Settings
from app.infrastructure.github.client import GitHubClient, RepositoryData

# Zero-argument client factory: each call yields a client exposing
# ``fetch_all_repos()`` and ``close()`` (``GitHubClient`` satisfies both).
ClientFactory = Callable[[], GitHubClient]

# MVP provider value (DATA_MODEL: provider GITHUB, extensible later).
PROVIDER = "GITHUB"


def _upsert_data(repo: RepositoryData) -> dict[str, object]:
    """Map a connector record to the ``upsert_repository`` data mapping."""
    return {
        "provider": PROVIDER,
        "external_id": str(repo.external_id),
        "full_name": repo.full_name,
        "name": repo.name,
        "description": repo.description,
        "visibility": repo.visibility.value,
        "html_url": repo.html_url,
        "clone_url": repo.clone_url,
        "default_branch": repo.default_branch,
        "created_at_remote": repo.created_at,
        "updated_at_remote": repo.updated_at,
        "last_commit_at_remote": repo.last_commit_at_remote,
    }


def run_sync(
    session: Session,
    client_factory: ClientFactory,
    settings: Settings,
) -> SyncSummary:
    """Run one discovery+persist cycle and return the outcome counts.

    Fetches every repository visible to the client, upserts each record
    (per-record commit convention, see module docstring), and aggregates
    ``fetched``/``created``/``updated``/``unchanged``. The client is closed
    before returning or raising. Connector errors propagate unchanged for
    the route layer to map onto the HTTP contract (PROJECT_CONTEXT.md
    section 7.2 decision 6).
    """
    client = client_factory()
    try:
        repos = client.fetch_all_repos()
    finally:
        client.close()

    counts = {"created": 0, "updated": 0, "unchanged": 0}
    for repo in repos:
        counts[upsert_repository(session, _upsert_data(repo))] += 1

    return SyncSummary(fetched=len(repos), **counts)
