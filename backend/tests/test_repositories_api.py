"""Repositories API tests (Phase 1-3).

Covers the P1-3 acceptance criteria against the fixed wire contract
(PROJECT_CONTEXT.md section 7.2 decisions 1-2, 6):

- ``GET /repositories`` empty-list shape and item field/type contract;
- ``POST /repositories/sync`` summary counts (created/updated/unchanged)
  through a fake connector;
- error mapping: auth -> 401 ``AUTH_FAILED`` (including the not-configured
  token message), rate limit -> 429 ``RATE_LIMITED`` (+ ``retry_after``),
  connection -> 502 ``GITHUB_UNREACHABLE``, and the Coordinator decision
  that item-level ``pydantic.ValidationError`` maps to the same 502 bucket
  (P1-2 report Risk #3);
- re-syncing identical data creates no duplicate record (the Phase 1
  completion criterion at the API level);
- the recorded ordering convention (``updated_at_remote`` DESC NULLS LAST,
  ``full_name`` ASC tie-break) and the DI wiring (``get_session`` from
  ``app.state``), CORS dev origins, and token non-exposure in responses.

Phase 2-3 additions (``POST /repositories/clone``, pinned contract mirrored
from the P2-2 frontend module — see the clone section below): exact contract
shape, 1-100/uuid request validation (422), per-item NOT_FOUND and
blank-token AUTH_FAILED pre-checks, and partial-failure counts.

Task constraints: no real GitHub API calls — every sync test injects a fake
client through the ``get_github_client_factory`` dependency override; the
empty-token case uses the fake with the connector's exact not-configured
message rather than a real ``GitHubClient`` (a real client with a non-empty
token would attempt HTTP; P1-2 pins the pre-check separately). Databases are
temporary/isolated (``tmp_path`` or in-memory) — the real
``repository_intelligence.db`` is never touched by a fixture, and test
settings never carry the real ``.env`` token into the app.
"""

from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.routes.repositories import get_github_client_factory
from app.application.services import repository_clone
from app.application.services.repository_upsert import upsert_repository
from app.core.config import Settings
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    get_session,
)
from app.infrastructure.git import GitResult
from app.infrastructure.github.client import (
    GitHubAuthError,
    GitHubConnectionError,
    GitHubRateLimitError,
    RepositoryData,
)
from app.main import create_app

# Contract field set for RepositoryOut (task spec / PROJECT_CONTEXT 7.2):
# DATA_MODEL fields minus ``local_path`` (internal, Phase 2).
_CONTRACT_FIELDS = {
    "id",
    "provider",
    "external_id",
    "full_name",
    "name",
    "description",
    "visibility",
    "html_url",
    "clone_url",
    "default_branch",
    "created_at_remote",
    "updated_at_remote",
    "last_commit_at_remote",
    "last_synced_at",
    "created_at",
    "updated_at",
}


class FakeGitHubClient:
    """Scripted stand-in for ``GitHubClient``: returns repos or raises.

    Implements the two methods ``run_sync`` consumes (``fetch_all_repos``,
    ``close``) so no HTTP is ever involved. ``close_count`` pins that the
    orchestration closes the client.
    """

    def __init__(
        self,
        repos: list[RepositoryData] | None = None,
        raises: Exception | None = None,
    ) -> None:
        self._repos = list(repos) if repos is not None else []
        self._raises = raises
        self.close_count = 0

    def fetch_all_repos(self) -> list[RepositoryData]:
        if self._raises is not None:
            raise self._raises
        return list(self._repos)

    def close(self) -> None:
        self.close_count += 1


def _repo(**overrides: object) -> RepositoryData:
    """Connector-level record from a GitHub-payload-shaped dict."""
    payload: dict[str, object] = {
        "id": 123456789,
        "full_name": "octocat/hello-world",
        "name": "hello-world",
        "description": "My first repository",
        "html_url": "https://github.com/octocat/hello-world",
        "clone_url": "https://github.com/octocat/hello-world.git",
        "default_branch": "main",
        "created_at": "2020-01-01T00:00:00Z",
        "updated_at": "2024-05-01T12:30:00Z",
        "pushed_at": "2024-04-30T23:00:00Z",
        "private": False,
    }
    payload.update(overrides)
    return RepositoryData.model_validate(payload)


def _seed_row(
    session: Session,
    external_id: str,
    full_name: str,
    updated_at_remote: str | None,
) -> None:
    """Persist one row directly through the upsert service (ordering test)."""
    upsert_repository(
        session,
        {
            "provider": "GITHUB",
            "external_id": external_id,
            "full_name": full_name,
            "name": full_name.split("/", 1)[-1],
            "description": None,
            "visibility": "PUBLIC",
            "html_url": f"https://github.com/{full_name}",
            "clone_url": f"https://github.com/{full_name}.git",
            "default_branch": "main",
            "created_at_remote": "2020-01-01T00:00:00Z",
            "updated_at_remote": updated_at_remote,
            "last_commit_at_remote": None,
        },
    )


def _hermetic_settings() -> Settings:
    """Settings that keep real ``.env`` values out of the app under test.

    ``database_url`` is in-memory SQLite (the engine is built lazily and
    never connected because ``get_session`` is overridden), and
    ``github_token`` is empty so no real token can reach a client factory.
    Init kwargs take precedence over the root ``.env`` (pydantic-settings).
    """
    return Settings(database_url="sqlite://", github_token="")


def _build_app(
    session_factory: sessionmaker[Session], settings: Settings | None = None
) -> FastAPI:
    """``create_app`` with ``get_session`` overridden onto ``session_factory``."""
    application = create_app(settings or _hermetic_settings())

    def override_get_session() -> Iterator[Session]:
        yield session_factory()

    application.dependency_overrides[get_session] = override_get_session
    return application


def _override_client_factory(application: FastAPI, client: FakeGitHubClient) -> None:
    """Point the client-factory dependency at ``client`` (no real GitHub).

    ``get_github_client_factory``'s resolved value is the zero-argument
    factory that ``run_sync`` consumes, so the override must itself return a
    factory: a callable returning a callable returning ``client``.
    """
    application.dependency_overrides[get_github_client_factory] = lambda: lambda: client


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """Isolated SQLite engine with the declarative schema (P1-1 convention)."""
    url = f"sqlite:///{(tmp_path / 'repositories_api_test.db').as_posix()}"
    engine = build_engine(url)
    Base.metadata.create_all(engine)
    try:
        yield build_session_factory(engine)
    finally:
        engine.dispose()


@pytest.fixture
def app(session_factory: sessionmaker[Session]) -> FastAPI:
    application = _build_app(session_factory)
    return application


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


def test_get_repositories_empty_list_shape(client: TestClient) -> None:
    response = client.get("/repositories")

    assert response.status_code == 200
    assert response.json() == {"items": [], "count": 0}


def test_sync_summary_counts_created_updated_unchanged(
    app: FastAPI, client: TestClient
) -> None:
    fake = FakeGitHubClient(repos=[_repo()])
    _override_client_factory(app, fake)

    assert client.post("/repositories/sync").json() == {
        "fetched": 1,
        "created": 1,
        "updated": 0,
        "unchanged": 0,
    }
    assert fake.close_count == 1

    # One compared field changed -> updated.
    _override_client_factory(
        app, FakeGitHubClient(repos=[_repo(description="updated description")])
    )
    assert client.post("/repositories/sync").json() == {
        "fetched": 1,
        "created": 0,
        "updated": 1,
        "unchanged": 0,
    }

    # Identical data again -> unchanged.
    assert client.post("/repositories/sync").json() == {
        "fetched": 1,
        "created": 0,
        "updated": 0,
        "unchanged": 1,
    }


def test_resync_same_data_creates_no_duplicate(
    app: FastAPI, client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    repos = [
        _repo(),
        _repo(id=987654321, full_name="octocat/second", name="second"),
    ]
    _override_client_factory(app, FakeGitHubClient(repos=repos))

    assert client.post("/repositories/sync").json() == {
        "fetched": 2,
        "created": 2,
        "updated": 0,
        "unchanged": 0,
    }
    # The same fixture data synced a second time: no new rows, same counts
    # class (the Phase 1 completion criterion at the API level).
    assert client.post("/repositories/sync").json() == {
        "fetched": 2,
        "created": 0,
        "updated": 0,
        "unchanged": 2,
    }

    with session_factory() as session:
        count = session.scalar(select(func.count()).select_from(Repository))
        ids = list(session.scalars(select(Repository.id)))
    assert count == 2
    assert len(ids) == 2
    assert client.get("/repositories").json()["count"] == 2


def test_sync_auth_error_maps_to_401(app: FastAPI, client: TestClient) -> None:
    _override_client_factory(
        app,
        FakeGitHubClient(
            raises=GitHubAuthError("GitHub authentication failed (HTTP 401)")
        ),
    )

    response = client.post("/repositories/sync")

    assert response.status_code == 401
    detail = response.json()["detail"]
    assert detail["code"] == "AUTH_FAILED"
    assert detail["message"] == "GitHub authentication failed (HTTP 401)"
    # retry_after is a rate-limit-only contract field.
    assert "retry_after" not in detail


def test_sync_missing_token_maps_to_401_not_configured(
    app: FastAPI, client: TestClient
) -> None:
    # PROJECT_CONTEXT 7.2 decision 6: empty GITHUB_TOKEN -> 401 with the
    # connector's not-configured message (the connector raises it before any
    # HTTP call; P1-2 pins that separately).
    _override_client_factory(
        app, FakeGitHubClient(raises=GitHubAuthError("GITHUB_TOKEN is not configured"))
    )

    response = client.post("/repositories/sync")

    assert response.status_code == 401
    detail = response.json()["detail"]
    assert detail["code"] == "AUTH_FAILED"
    assert detail["message"] == "GITHUB_TOKEN is not configured"


def test_sync_rate_limit_maps_to_429_with_retry_after(
    app: FastAPI, client: TestClient
) -> None:
    _override_client_factory(
        app,
        FakeGitHubClient(
            raises=GitHubRateLimitError(
                "GitHub rate limit exceeded (HTTP 429); retry after 30s",
                retry_after=30,
            )
        ),
    )

    response = client.post("/repositories/sync")

    assert response.status_code == 429
    detail = response.json()["detail"]
    assert detail["code"] == "RATE_LIMITED"
    assert detail["retry_after"] == 30


def test_sync_rate_limit_without_retry_after_maps_to_429_null(
    app: FastAPI, client: TestClient
) -> None:
    _override_client_factory(
        app,
        FakeGitHubClient(
            raises=GitHubRateLimitError("GitHub rate limit exceeded (HTTP 429)")
        ),
    )

    response = client.post("/repositories/sync")

    assert response.status_code == 429
    detail = response.json()["detail"]
    assert detail["code"] == "RATE_LIMITED"
    assert detail["retry_after"] is None


def test_sync_connection_error_maps_to_502(app: FastAPI, client: TestClient) -> None:
    _override_client_factory(
        app,
        FakeGitHubClient(
            raises=GitHubConnectionError("GitHub request failed: simulated transport")
        ),
    )

    response = client.post("/repositories/sync")

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert detail["code"] == "GITHUB_UNREACHABLE"
    assert detail["message"] == "GitHub request failed: simulated transport"


def test_sync_structurally_invalid_payload_maps_to_502(
    app: FastAPI, client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # Coordinator decision (P1-3 task spec, P1-2 report Risk #3): an item
    # that fails connector-level validation propagates as pydantic
    # ValidationError and maps to the 502 GITHUB_UNREACHABLE bucket.
    try:
        RepositoryData.model_validate(
            {"id": "not-an-int", "full_name": "x/y", "name": "y"}
        )
    except ValidationError as exc:
        invalid = exc
    else:
        pytest.fail("expected ValidationError for a structurally invalid payload")

    _override_client_factory(app, FakeGitHubClient(raises=invalid))

    response = client.post("/repositories/sync")

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert detail["code"] == "GITHUB_UNREACHABLE"
    assert isinstance(detail["message"], str) and detail["message"]
    # The raw pydantic error (which echoes untrusted payload items) is not
    # leaked into the response; validation happens during fetch, before any
    # persistence, so no partial rows exist.
    with session_factory() as session:
        count = session.scalar(select(func.count()).select_from(Repository))
    assert count == 0


def test_get_repositories_item_matches_contract(
    app: FastAPI, client: TestClient
) -> None:
    _override_client_factory(app, FakeGitHubClient(repos=[_repo()]))
    assert client.post("/repositories/sync").status_code == 200

    body = client.get("/repositories").json()

    assert set(body) == {"items", "count"}
    assert body["count"] == 1
    assert len(body["items"]) == 1
    item = body["items"][0]

    # Exact contract field set: no extra fields, ``local_path`` excluded.
    assert set(item) == _CONTRACT_FIELDS
    assert isinstance(item["id"], str)
    UUID(item["id"])  # uuid-form string
    assert item["provider"] == "GITHUB"
    assert isinstance(item["external_id"], int)
    assert item["external_id"] == 123456789
    assert item["full_name"] == "octocat/hello-world"
    assert item["name"] == "hello-world"
    assert item["description"] == "My first repository"
    assert item["visibility"] == "PUBLIC"
    assert item["html_url"] == "https://github.com/octocat/hello-world"
    assert item["clone_url"] == "https://github.com/octocat/hello-world.git"
    assert item["default_branch"] == "main"
    # Remote timestamps: ISO 8601 strings (naive UTC normalization, P1-1).
    assert item["created_at_remote"] == "2020-01-01T00:00:00"
    assert item["updated_at_remote"] == "2024-05-01T12:30:00"
    assert item["last_commit_at_remote"] == "2024-04-30T23:00:00"
    # Local service timestamps: ISO 8601 strings.
    for field in ("last_synced_at", "created_at", "updated_at"):
        assert isinstance(item[field], str)
        datetime.fromisoformat(item[field])


def test_get_repositories_nullable_fields_accept_null(
    app: FastAPI, client: TestClient
) -> None:
    # ``description`` null and ``pushed_at`` null (empty repository) flow
    # through the contract as null.
    _override_client_factory(
        app,
        FakeGitHubClient(
            repos=[
                _repo(
                    id=5,
                    full_name="octocat/empty",
                    name="empty",
                    description=None,
                    pushed_at=None,
                )
            ]
        ),
    )
    client.post("/repositories/sync")

    items = client.get("/repositories").json()["items"]
    assert len(items) == 1
    assert items[0]["description"] is None
    assert items[0]["last_commit_at_remote"] is None


def test_list_orders_by_updated_at_remote_desc_nulls_last(
    app: FastAPI, client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # Recorded convention: updated_at_remote DESC NULLS LAST, full_name ASC
    # tie-break. Rows seeded directly through the upsert service so a NULL
    # remote timestamp is representable (the connector always supplies one).
    with session_factory() as session:
        _seed_row(session, "1", "zeta/old", "2024-01-01T00:00:00Z")
        _seed_row(session, "2", "alpha/new", "2024-06-01T00:00:00Z")
        _seed_row(session, "3", "beta/new", "2024-06-01T00:00:00Z")
        _seed_row(session, "4", "gamma/none", None)

    items = client.get("/repositories").json()["items"]

    assert [item["full_name"] for item in items] == [
        "alpha/new",  # tie on updated_at_remote -> full_name asc
        "beta/new",
        "zeta/old",
        "gamma/none",  # NULLS LAST
    ]


def test_real_get_session_wiring_serves_requests(tmp_path: Path) -> None:
    # The DI path without overrides: create_app(settings) -> lifespan engine
    # -> app.state.session_factory -> get_session -> endpoint.
    url = f"sqlite:///{(tmp_path / 'repositories_api_wiring_test.db').as_posix()}"
    application = create_app(Settings(database_url=url, github_token=""))

    with TestClient(application) as client:
        Base.metadata.create_all(application.state.engine)
        response = client.get("/repositories")

    assert response.status_code == 200
    assert response.json() == {"items": [], "count": 0}


def test_token_never_appears_in_responses(
    session_factory: sessionmaker[Session],
) -> None:
    secret = "TEST-TOKEN-DO-NOT-LEAK-000000"
    application = _build_app(
        session_factory,
        Settings(database_url="sqlite://", github_token=secret),
    )
    _override_client_factory(
        application,
        FakeGitHubClient(
            raises=GitHubConnectionError("GitHub request failed: simulated")
        ),
    )

    with TestClient(application) as client:
        response = client.post("/repositories/sync")
        listing = client.get("/repositories")

    assert response.status_code == 502
    assert secret not in response.text
    assert "Bearer" not in response.text
    assert listing.status_code == 200
    assert secret not in listing.text


def test_cors_allows_dev_frontend_origins(client: TestClient) -> None:
    # PROJECT_CONTEXT 7.2 decision 4: dev origins only, no credentials.
    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        response = client.get("/repositories", headers={"Origin": origin})
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin


def test_cors_rejects_other_origins(client: TestClient) -> None:
    response = client.get("/repositories", headers={"Origin": "http://evil.example"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_cors_preflight_for_sync_post(client: TestClient) -> None:
    response = client.options(
        "/repositories/sync",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "POST" in response.headers["access-control-allow-methods"]


# --- POST /repositories/clone (Phase 2-3) ------------------------------------
#
# The clone contract is pinned identically in the P2-2 frontend module and the
# P2-3 backend spec (PROJECT_CONTEXT.md section 7.3): 1-100 ids per request,
# 200 + per-item results (partial failure is not a request error), per-item
# NOT_FOUND for unknown ids, 422 for request-level errors. These tests inject
# a fake git runner through the service module (no real git subprocess, no
# network); the pre-check paths additionally assert zero git calls. The
# workspace stays inside tmp_path (never the repo-root ``./workspace``).


class FakeGitRunner:
    """Fake git runner for clone API tests: records calls, returns success.

    Keeps the API-layer tests free of real git subprocesses; ``calls`` also
    proves the pre-check paths (unknown id, blank-token AUTH_FAILED) never
    reach git.
    """

    def __init__(self) -> None:
        self.calls: list[tuple[list[str], dict[str, object]]] = []

    def __call__(self, args: list[str], **kwargs: object) -> GitResult:
        self.calls.append((list(args), kwargs))
        return GitResult(exit_code=0, stdout="", stderr="")


def _seed_clone_row(
    session: Session,
    *,
    full_name: str = "octocat/hello-world",
    visibility: str = "PUBLIC",
    default_branch: str | None = "main",
    external_id: str = "900001",
) -> Repository:
    """Seed a repository row for clone API tests (direct model construction —
    the clone service persists ``local_path`` itself)."""
    row = Repository(
        provider="GITHUB",
        external_id=external_id,
        full_name=full_name,
        name=full_name.split("/")[-1],
        visibility=visibility,
        html_url=f"https://github.com/{full_name}",
        clone_url=f"https://github.com/{full_name}.git",
        default_branch=default_branch,
    )
    session.add(row)
    session.commit()
    return row


def _clone_settings(tmp_path: Path, *, github_token: str = "") -> Settings:
    """Hermetic settings for clone tests: the workspace stays inside tmp_path
    (never the repo-root ``./workspace``) and the token is synthetic."""
    return Settings(
        database_url="sqlite://",
        github_token=github_token,
        repository_workspace=str(tmp_path / "clone-workspace"),
    )


def test_clone_contract_shape_succeeded_item(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Pinned contract shape (P2-2/P2-3): exact field names, nesting, counts.
    with session_factory() as session:
        row = _seed_clone_row(session)
        repo_id = str(row.id)
    application = _build_app(session_factory, _clone_settings(tmp_path))
    fake = FakeGitRunner()
    monkeypatch.setattr(repository_clone, "run_git", fake)

    client = TestClient(application)
    response = client.post("/repositories/clone", json={"repository_ids": [repo_id]})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"results", "succeeded", "failed"}
    assert body["succeeded"] == 1
    assert body["failed"] == 0
    assert len(body["results"]) == 1
    item = body["results"][0]
    assert set(item) == {"repository_id", "status", "operation", "local_path", "error"}
    assert item["repository_id"] == repo_id
    assert item["status"] == "SUCCEEDED"
    assert item["operation"] == "clone"
    assert item["local_path"] == "octocat/hello-world"
    assert item["error"] is None


def test_clone_over_100_ids_returns_422(client: TestClient) -> None:
    # Section 7.3 decision 1: 1-100 ids per request — pydantic max_length.
    response = client.post(
        "/repositories/clone",
        json={"repository_ids": [str(uuid4()) for _ in range(101)]},
    )

    assert response.status_code == 422


def test_clone_empty_array_returns_422(client: TestClient) -> None:
    response = client.post("/repositories/clone", json={"repository_ids": []})

    assert response.status_code == 422


def test_clone_invalid_uuid_returns_422(client: TestClient) -> None:
    response = client.post(
        "/repositories/clone", json={"repository_ids": ["not-a-uuid"]}
    )

    assert response.status_code == 422


def test_clone_unknown_id_is_per_item_not_found(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Batch semantics: unknown ids are per-item FAILED/NOT_FOUND — no
    # request-level 404; the pre-check never reaches git.
    application = _build_app(session_factory, _clone_settings(tmp_path))
    fake = FakeGitRunner()
    monkeypatch.setattr(repository_clone, "run_git", fake)

    with TestClient(application) as client:
        response = client.post(
            "/repositories/clone", json={"repository_ids": [str(uuid4())]}
        )

    assert response.status_code == 200
    body = response.json()
    assert body["succeeded"] == 0
    assert body["failed"] == 1
    item = body["results"][0]
    assert item["status"] == "FAILED"
    assert item["operation"] == "clone"
    assert item["local_path"] is None
    assert item["error"]["code"] == "NOT_FOUND"
    assert item["error"]["retryable"] is False
    assert fake.calls == []  # zero subprocess calls


def test_clone_private_blank_token_is_per_item_auth_failed(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Section 7.3 decision 4: PRIVATE + blank token -> per-item AUTH_FAILED
    # pre-check without any subprocess (P1-2 not-configured message).
    with session_factory() as session:
        row = _seed_clone_row(session, visibility="PRIVATE")
        repo_id = str(row.id)
    application = _build_app(session_factory, _clone_settings(tmp_path))
    fake = FakeGitRunner()
    monkeypatch.setattr(repository_clone, "run_git", fake)

    with TestClient(application) as client:
        response = client.post(
            "/repositories/clone", json={"repository_ids": [repo_id]}
        )

    assert response.status_code == 200
    body = response.json()
    assert body["failed"] == 1
    item = body["results"][0]
    assert item["error"]["code"] == "AUTH_FAILED"
    assert item["error"]["message"] == "GITHUB_TOKEN is not configured"
    assert item["error"]["retryable"] is True
    assert fake.calls == []  # zero subprocess calls


def test_clone_partial_failure_mixed_counts(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Partial failure is 200: one repository clones (fake git success) and
    # one unknown id reports NOT_FOUND — counts 1/1, request order kept.
    with session_factory() as session:
        row = _seed_clone_row(session)
        repo_id = str(row.id)
    application = _build_app(session_factory, _clone_settings(tmp_path))
    fake = FakeGitRunner()
    monkeypatch.setattr(repository_clone, "run_git", fake)

    unknown = str(uuid4())
    with TestClient(application) as client:
        response = client.post(
            "/repositories/clone", json={"repository_ids": [repo_id, unknown]}
        )

    assert response.status_code == 200
    body = response.json()
    assert body["succeeded"] == 1
    assert body["failed"] == 1
    first, second = body["results"]
    assert first["status"] == "SUCCEEDED"
    assert first["operation"] == "clone"
    assert first["local_path"] == "octocat/hello-world"
    assert second["status"] == "FAILED"
    assert second["error"]["code"] == "NOT_FOUND"
