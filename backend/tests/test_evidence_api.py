"""Evidence API tests (Phase 4-3).

Covers the P4-3 acceptance criteria against the fixed wire contract
(PROJECT_CONTEXT 7.5 decisions 4/7/10; DEVELOPMENT_PLAN Phase 4 tasks
7-8):

- **Lookup** (``GET /analysis-runs/{run_id}/evidence``): the envelope
  schema pinned (P1 ``{"items", "count"}`` mirror + the 12-field
  ``EvidenceOut``), run scoping (DATA_MODEL :127 — evidence never mixes
  across runs), 404 for unknown/malformed run ids (opaque passthrough —
  decision 4), the ``category``/``source_type`` filters, 422 for
  out-of-subset filters and out-of-bounds pagination (limit 0/negative/
  over-cap, negative offset — the P4-1 handover: request validation is
  the API layer's job, and SQLite's negative-LIMIT semantics are
  blocked here), the deterministic ``(collected_at, id)`` ordering with
  offset/limit pass-through, and ``count`` as the pre-pagination total.
- **Validate** (``POST /evidence/{evidence_id}/validate``): the decision
  7 lifecycle — FILE match stays VALID, modification -> STALE, missing
  -> UNAVAILABLE, restoration -> VALID; missing ``content_hash`` /
  ``source_path`` / unsafe path maintain the state with a reason (no
  fabricated verdict); GIT_HISTORY option (a) pinned to the actual
  implementation (read-only ``cat-file -e`` command contract + the real
  git end-to-end case); GITHUB_METADATA/STATIC_ANALYSIS maintain with
  the not-subject reason; 404 for unknown/malformed ids; unrestricted
  transitions (same-state re-set); Evidence content immutability;
  isolation across rows/runs; and the determinism rule — an unexpected
  error yields a deterministic maintained-state response, never a 500.

Task constraints (P4-3 spec): evidence is created directly with the P4-1
persistence helpers (``issue_evidence`` / direct model construction for
the ordering pin — the P4-1 test pattern); the parallel P4-2 issuers are
never consumed. No real network; the GIT_HISTORY tests use a fake runner
for the command contract plus one real local git repository (the P3-3/P3-4
convention: no network, no token, no repository code execution). The real
``repository_intelligence.db`` is never touched; workspaces stay inside
``tmp_path`` (never the repo-root ``./workspace``); synthetic token only.
"""

import hashlib
import uuid
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import get_args
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.schemas.evidence import (
    EvidenceCategoryLiteral,
    EvidenceSourceTypeLiteral,
    EvidenceValidityStatusLiteral,
)
from app.application.services import evidence_service
from app.application.services.evidence_persistence import issue_evidence
from app.application.services.evidence_service import (
    _REASON_COMMIT_EXISTS,
    _REASON_GIT_CHECK_FAILED,
    _REASON_HASH_MATCH,
    _REASON_HASH_MISMATCH,
    _REASON_NO_COMMIT_SHA,
    _REASON_NO_CONTENT_HASH,
    _REASON_NO_SOURCE_PATH,
    _REASON_NOT_SUBJECT,
    _REASON_REPO_UNAVAILABLE,
    _REASON_SOURCE_UNAVAILABLE,
    _REASON_UNEXPECTED,
    _REASON_UNSAFE_SOURCE_PATH,
    EVIDENCE_GIT_RECHECK_TIMEOUT_SECONDS,
)
from app.core.config import Settings
from app.domain.analysis.models import FACT_CATEGORIES, AnalysisRun
from app.domain.evidence.models import (
    EVIDENCE_SOURCE_TYPES,
    EVIDENCE_VALIDITY_STATUSES,
    Evidence,
)
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    get_session,
)
from app.infrastructure.git import GitNotFoundError, GitResult
from app.main import create_app
from tests.analysis_fixtures import git_commit, git_init, head_sha

# The 12 DATA_MODEL Evidence fields (:72-83) — the pinned EvidenceOut set.
_EVIDENCE_FIELDS = {
    "id",
    "analysis_run_id",
    "repository_id",
    "category",
    "source_type",
    "source_path",
    "locator_json",
    "observation",
    "excerpt",
    "content_hash",
    "collected_at",
    "validity_status",
}


# --- fixtures / helpers -------------------------------------------------------


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """Isolated SQLite engine with the declarative schema (P1-1 convention)."""
    url = f"sqlite:///{(tmp_path / 'evidence_api_test.db').as_posix()}"
    engine = build_engine(url)
    Base.metadata.create_all(engine)
    try:
        yield build_session_factory(engine)
    finally:
        engine.dispose()


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """A managed workspace root inside tmp_path (never the repo root)."""
    root = tmp_path / "workspace"
    root.mkdir(parents=True)
    return root


def _app_settings(workspace: Path) -> Settings:
    """Hermetic settings: in-memory db URL (``get_session`` is overridden),
    empty token, workspace inside tmp_path."""
    return Settings(
        database_url="sqlite://",
        github_token="",
        repository_workspace=str(workspace),
    )


def _build_app(
    session_factory: sessionmaker[Session], settings: Settings | None = None
) -> FastAPI:
    """``create_app`` with ``get_session`` overridden (P1-3 convention)."""
    application = create_app(settings or _app_settings(Path(".")))

    def override_get_session() -> Iterator[Session]:
        yield session_factory()

    application.dependency_overrides[get_session] = override_get_session
    return application


@pytest.fixture
def app(session_factory: sessionmaker[Session], workspace: Path) -> FastAPI:
    return _build_app(session_factory, _app_settings(workspace))


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


def _seed_repo_and_run(
    session_factory: sessionmaker[Session],
    *,
    local_path: str = "octocat/hello-world",
    external_id: str = "1",
) -> tuple[uuid.UUID, AnalysisRun]:
    """Seed one repository (with ``local_path``) + one analysis run.

    Returns ``(repository_id, detached AnalysisRun)`` — the run is
    refreshed while its session is open (the P4-1 fixture convention) so
    it stays usable for ``issue_evidence`` in a later session.
    """
    with session_factory() as session:
        repository = Repository(
            provider="GITHUB",
            external_id=external_id,
            full_name=local_path,
            name=local_path.split("/")[-1],
            visibility="PUBLIC",
            html_url=f"https://github.com/{local_path}",
            clone_url=f"https://github.com/{local_path}.git",
        )
        repository.local_path = local_path
        session.add(repository)
        session.commit()
        repository_id = repository.id
        run = AnalysisRun(
            repository_id=repository_id,
            status="SUCCEEDED",
            analyzer_version="1.0.0",
            evaluation_schema_version="1",
        )
        session.add(run)
        session.commit()
        session.refresh(run)
        return repository_id, run


def _issue(
    session: Session, run: AnalysisRun, repository_id: uuid.UUID, **overrides: object
):
    """Issue one evidence row through the P4-1 helper (test defaults)."""
    values: dict[str, object] = {
        "analysis_run": run,
        "repository_id": repository_id,
        "category": "structure",
        "source_type": "FILE",
        "observation": "file grounding",
    }
    values.update(overrides)
    return issue_evidence(session, **values)


def _write_repo_file(repo_dir: Path, rel_path: str, content: str | bytes) -> None:
    """Write one file with exact bytes (the analysis_fixtures convention —
    never text mode, whose Windows newline translation diverges)."""
    target = repo_dir / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(
        content if isinstance(content, bytes) else content.encode("utf-8")
    )


def _sha256(content: bytes) -> str:
    """Ground-truth hash computed independently of the implementation."""
    return hashlib.sha256(content).hexdigest()


class FakeGitRunner:
    """Fake git runner for the GIT_HISTORY contract tests: records calls,
    returns a scripted result or raises (no real subprocess)."""

    def __init__(
        self,
        result: GitResult | None = None,
        raises: Exception | None = None,
    ) -> None:
        self.calls: list[tuple[list[str], dict[str, object]]] = []
        self._result = result or GitResult(exit_code=0, stdout="", stderr="")
        self._raises = raises

    def __call__(self, args: list[str], **kwargs: object) -> GitResult:
        self.calls.append((list(args), kwargs))
        if self._raises is not None:
            raise self._raises
        return self._result


# --- schema drift pin ----------------------------------------------------------


def test_schema_literals_mirror_domain_constants() -> None:
    # The API schema Literals mirror the domain constants exactly (the
    # VisibilityLiteral pattern); this pins against drift.
    assert set(get_args(EvidenceSourceTypeLiteral)) == EVIDENCE_SOURCE_TYPES
    assert set(get_args(EvidenceValidityStatusLiteral)) == EVIDENCE_VALIDITY_STATUSES
    assert set(get_args(EvidenceCategoryLiteral)) == FACT_CATEGORIES


# --- lookup: envelope / scoping / 404 -----------------------------------------


def test_lookup_envelope_schema_pinned(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # The 200 body: {"items": [EvidenceOut], "count": int} (P1 mirror) and
    # the full 12-field EvidenceOut round-trip (opaque string ids —
    # decision 4; locator JSON; ISO 8601 timestamps; nulls as null).
    repository_id, run = _seed_repo_and_run(session_factory)
    with session_factory() as session:
        evidence = _issue(
            session,
            run,
            repository_id,
            source_path="src/app.py",
            locator={"line_start": 3, "line_end": 7},
            excerpt="def handler():",
            content_hash=_sha256(b"x"),
        )
        evidence_id = str(evidence.id)

    body = client.get(f"/analysis-runs/{run.id}/evidence").json()

    assert set(body) == {"items", "count"}
    assert body["count"] == 1
    assert len(body["items"]) == 1
    item = body["items"][0]
    assert set(item) == _EVIDENCE_FIELDS
    # Opaque string ids (uuid-form strings, decision 4).
    assert item["id"] == evidence_id
    UUID(item["id"])
    UUID(item["analysis_run_id"])
    UUID(item["repository_id"])
    assert item["analysis_run_id"] == str(run.id)
    assert item["repository_id"] == str(repository_id)
    assert item["category"] == "structure"
    assert item["source_type"] == "FILE"
    assert item["source_path"] == "src/app.py"
    assert item["locator_json"] == {"line_start": 3, "line_end": 7}
    assert item["observation"] == "file grounding"
    assert item["excerpt"] == "def handler():"
    assert item["content_hash"] == _sha256(b"x")
    assert isinstance(item["collected_at"], str)
    datetime.fromisoformat(item["collected_at"])
    assert item["validity_status"] == "VALID"


def test_lookup_null_fields_flow_as_null(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # A STATIC_ANALYSIS row without source_path/locator/excerpt/content_hash
    # serializes the nullable fields as null.
    repository_id, run = _seed_repo_and_run(session_factory)
    with session_factory() as session:
        _issue(
            session,
            run,
            repository_id,
            category="size",
            source_type="STATIC_ANALYSIS",
            observation="aggregate statistic",
        )

    item = client.get(f"/analysis-runs/{run.id}/evidence").json()["items"][0]
    assert item["source_path"] is None
    assert item["locator_json"] is None
    assert item["excerpt"] is None
    assert item["content_hash"] is None


def test_lookup_run_scoped_evidence_never_mixes(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # DATA_MODEL :127 / 7.5 decision 10: the run scope is the API-level
    # defense — run B's evidence never appears in run A's listing.
    repository_id, run_a = _seed_repo_and_run(session_factory, external_id="1")
    with session_factory() as session:
        run_b = AnalysisRun(
            repository_id=repository_id,
            status="SUCCEEDED",
            analyzer_version="1.0.0",
            evaluation_schema_version="1",
        )
        session.add(run_b)
        session.commit()
        run_b_id = run_b.id
        _issue(session, run_a, repository_id, observation="run a evidence")
        _issue(
            session,
            session.get(AnalysisRun, run_b_id),
            repository_id,
            observation="run b evidence",
        )

    body = client.get(f"/analysis-runs/{run_a.id}/evidence").json()
    assert body["count"] == 1
    assert [item["observation"] for item in body["items"]] == ["run a evidence"]
    assert all(item["analysis_run_id"] == str(run_a.id) for item in body["items"])


def test_lookup_unknown_run_returns_404(client: TestClient) -> None:
    response = client.get(f"/analysis-runs/{uuid.uuid4()}/evidence")
    assert response.status_code == 404
    assert response.json() == {"detail": "analysis run not found"}


def test_lookup_malformed_run_id_returns_404(client: TestClient) -> None:
    # Opaque passthrough (decision 4): a malformed run id is treated like
    # an unknown id — 404, not 422 (no format enforcement at the route).
    response = client.get("/analysis-runs/not-a-uuid/evidence")
    assert response.status_code == 404


# --- lookup: filters / pagination / ordering ----------------------------------


def test_lookup_category_and_source_type_filters(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    repository_id, run = _seed_repo_and_run(session_factory)
    with session_factory() as session:
        _issue(session, run, repository_id, category="manifest", source_type="MANIFEST")
        _issue(
            session,
            run,
            repository_id,
            category="git",
            source_type="GIT_HISTORY",
            observation="commit grounding",
        )
        _issue(
            session,
            run,
            repository_id,
            category="size",
            source_type="STATIC_ANALYSIS",
            observation="aggregate",
        )
        run_id = str(run.id)

    by_category = client.get(
        f"/analysis-runs/{run_id}/evidence", params={"category": "git"}
    )
    assert by_category.json()["count"] == 1
    assert [item["observation"] for item in by_category.json()["items"]] == [
        "commit grounding"
    ]

    by_source = client.get(
        f"/analysis-runs/{run_id}/evidence", params={"source_type": "STATIC_ANALYSIS"}
    )
    assert by_source.json()["count"] == 1
    assert [item["observation"] for item in by_source.json()["items"]] == ["aggregate"]

    combined = client.get(
        f"/analysis-runs/{run_id}/evidence",
        params={"category": "manifest", "source_type": "MANIFEST"},
    )
    assert combined.json()["count"] == 1
    # A filter matching nothing returns an empty page (count 0).
    empty = client.get(f"/analysis-runs/{run_id}/evidence", params={"category": "ci"})
    assert empty.json() == {"items": [], "count": 0}


def test_lookup_out_of_subset_filter_returns_422(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # Filters outside the domain constant subsets -> 422 (pydantic Literal;
    # the P4-1 helper is a deliberate pass-through).
    _, run = _seed_repo_and_run(session_factory)
    run_id = str(run.id)

    assert (
        client.get(
            f"/analysis-runs/{run_id}/evidence", params={"category": "bogus"}
        ).status_code
        == 422
    )
    assert (
        client.get(
            f"/analysis-runs/{run_id}/evidence", params={"source_type": "bogus"}
        ).status_code
        == 422
    )
    # A valid subset value is accepted (the subset check is membership).
    assert (
        client.get(
            f"/analysis-runs/{run_id}/evidence", params={"category": "structure"}
        ).status_code
        == 200
    )


def test_lookup_limit_bounds_return_422(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # limit 1..200 pinned (limit 0/negative/over-cap -> 422; the P4-1
    # handover: SQLite's negative-LIMIT semantics are blocked at request
    # validation).
    _, run = _seed_repo_and_run(session_factory)
    run_id = str(run.id)

    for bad_limit in (0, -1, -100, 201, 1000):
        response = client.get(
            f"/analysis-runs/{run_id}/evidence", params={"limit": bad_limit}
        )
        assert response.status_code == 422, f"limit={bad_limit}"
    # The boundary values are accepted.
    assert (
        client.get(f"/analysis-runs/{run_id}/evidence", params={"limit": 1}).status_code
        == 200
    )
    assert (
        client.get(
            f"/analysis-runs/{run_id}/evidence", params={"limit": 200}
        ).status_code
        == 200
    )


def test_lookup_negative_offset_returns_422(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    _, run = _seed_repo_and_run(session_factory)
    response = client.get(f"/analysis-runs/{run.id}/evidence", params={"offset": -1})
    assert response.status_code == 422


def test_lookup_deterministic_order_and_pagination(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # The helper's deterministic (collected_at, id) ordering passes through
    # the API (tie-break by id), offset/limit paginate it, and count is the
    # PRE-pagination total (worker decision 2). Rows are inserted directly
    # with explicit collected_at/id (the P4-1 ordering-test pattern).
    repository_id, run = _seed_repo_and_run(session_factory)
    run_id = run.id
    morning = datetime(2026, 12, 27, 9, 0, 0)
    late = datetime(2026, 12, 27, 10, 0, 0)
    tied = datetime(2026, 12, 27, 11, 0, 0)
    with session_factory() as session:
        session.add_all(
            [
                Evidence(
                    id=uuid.UUID(int=2),
                    analysis_run_id=run_id,
                    repository_id=repository_id,
                    category="git",
                    source_type="GIT_HISTORY",
                    observation="earliest",
                    collected_at=morning,
                ),
                Evidence(
                    id=uuid.UUID(int=1),
                    analysis_run_id=run_id,
                    repository_id=repository_id,
                    category="manifest",
                    source_type="MANIFEST",
                    observation="second",
                    collected_at=late,
                ),
                Evidence(
                    id=uuid.UUID(int=10),
                    analysis_run_id=run_id,
                    repository_id=repository_id,
                    category="size",
                    source_type="STATIC_ANALYSIS",
                    observation="tie low id",
                    collected_at=tied,
                ),
                Evidence(
                    id=uuid.UUID(int=20),
                    analysis_run_id=run_id,
                    repository_id=repository_id,
                    category="size",
                    source_type="STATIC_ANALYSIS",
                    observation="tie high id",
                    collected_at=tied,
                ),
            ]
        )
        session.commit()

    # Full listing: collected_at ascending, the tie broken by id (10 < 20).
    body = client.get(f"/analysis-runs/{run_id}/evidence").json()
    assert [item["observation"] for item in body["items"]] == [
        "earliest",
        "second",
        "tie low id",
        "tie high id",
    ]
    assert body["count"] == 4

    # limit=1: one item, but count stays the pre-pagination total.
    page = client.get(f"/analysis-runs/{run_id}/evidence", params={"limit": 1}).json()
    assert [item["observation"] for item in page["items"]] == ["earliest"]
    assert page["count"] == 4

    # offset=2 skips the first two (deterministic order preserved).
    tail = client.get(f"/analysis-runs/{run_id}/evidence", params={"offset": 2}).json()
    assert [item["observation"] for item in tail["items"]] == [
        "tie low id",
        "tie high id",
    ]
    assert tail["count"] == 4

    # offset beyond the end: empty page, total unchanged.
    beyond = client.get(
        f"/analysis-runs/{run_id}/evidence", params={"offset": 10}
    ).json()
    assert beyond == {"items": [], "count": 4}


# --- validate: FILE / MANIFEST lifecycle (decision 7) --------------------------


def _seed_file_evidence(
    session_factory: sessionmaker[Session],
    workspace: Path,
    *,
    rel_path: str = "src/app.py",
    content: bytes = b"print('hi')\n",
    source_type: str = "FILE",
    category: str = "structure",
    with_hash: bool = True,
    with_path: bool = True,
    **overrides: object,
) -> tuple[str, uuid.UUID]:
    """Seed repo+run+workspace file and issue FILE-like evidence for it.

    Returns ``(evidence_id_str, evidence_uuid)``.
    """
    repo_dir = workspace / "octocat" / "hello-world"
    _write_repo_file(repo_dir, rel_path, content)
    repository_id, run = _seed_repo_and_run(session_factory)
    with session_factory() as session:
        evidence = _issue(
            session,
            run,
            repository_id,
            category=category,
            source_type=source_type,
            source_path=rel_path if with_path else None,
            content_hash=_sha256(content) if with_hash else None,
            **overrides,
        )
        return str(evidence.id), evidence.id


def test_validate_file_match_stays_valid(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    evidence_id, evidence_uuid = _seed_file_evidence(session_factory, workspace)

    response = client.post(f"/evidence/{evidence_id}/validate")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"evidence_id", "validity_status", "reason"}
    assert body["evidence_id"] == evidence_id
    assert body["validity_status"] == "VALID"
    assert body["reason"] == _REASON_HASH_MATCH
    with session_factory() as session:
        assert session.get(Evidence, evidence_uuid).validity_status == "VALID"


def test_validate_file_modified_becomes_stale(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # Decision 7: content differs -> STALE. Evidence content is immutable
    # (decision 10): only validity_status changes.
    evidence_id, evidence_uuid = _seed_file_evidence(
        session_factory, workspace, excerpt="original excerpt"
    )
    repo_dir = workspace / "octocat" / "hello-world"
    _write_repo_file(repo_dir, "src/app.py", b"print('changed')\n")

    body = client.post(f"/evidence/{evidence_id}/validate").json()

    assert body["validity_status"] == "STALE"
    assert body["reason"] == _REASON_HASH_MISMATCH
    with session_factory() as session:
        row = session.get(Evidence, evidence_uuid)
        assert row.validity_status == "STALE"
        # Immutability: the issued content fields are untouched.
        assert row.observation == "file grounding"
        assert row.excerpt == "original excerpt"
        assert row.source_path == "src/app.py"
        assert row.content_hash == _sha256(b"print('hi')\n")


def test_validate_file_missing_becomes_unavailable(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    evidence_id, evidence_uuid = _seed_file_evidence(session_factory, workspace)
    (workspace / "octocat" / "hello-world" / "src" / "app.py").unlink()

    body = client.post(f"/evidence/{evidence_id}/validate").json()

    assert body["validity_status"] == "UNAVAILABLE"
    assert body["reason"] == _REASON_SOURCE_UNAVAILABLE
    with session_factory() as session:
        assert session.get(Evidence, evidence_uuid).validity_status == "UNAVAILABLE"


def test_validate_file_restored_becomes_valid(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # Decision 7: UNAVAILABLE is re-validatable — back to VALID on a match.
    evidence_id, _ = _seed_file_evidence(session_factory, workspace)
    repo_dir = workspace / "octocat" / "hello-world"
    (repo_dir / "src" / "app.py").unlink()
    assert client.post(f"/evidence/{evidence_id}/validate").json()[
        "validity_status"
    ] == ("UNAVAILABLE")
    _write_repo_file(repo_dir, "src/app.py", b"print('hi')\n")

    body = client.post(f"/evidence/{evidence_id}/validate").json()

    assert body["validity_status"] == "VALID"
    assert body["reason"] == _REASON_HASH_MATCH


def test_validate_manifest_uses_the_same_rule(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # MANIFEST shares the FILE/MANIFEST re-read + hash compare.
    evidence_id, _ = _seed_file_evidence(
        session_factory,
        workspace,
        rel_path="pyproject.toml",
        content=b"[project]\nname = 'x'\n",
        source_type="MANIFEST",
        category="manifest",
    )
    assert client.post(f"/evidence/{evidence_id}/validate").json()[
        "validity_status"
    ] == ("VALID")
    _write_repo_file(
        workspace / "octocat" / "hello-world", "pyproject.toml", b"[project]\n"
    )
    assert client.post(f"/evidence/{evidence_id}/validate").json()[
        "validity_status"
    ] == ("STALE")


def test_validate_file_without_content_hash_maintains(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # Hash absent at issuance -> state maintained + reason (no fabricated
    # verdict — AGENTS.md: missing data is not a negative fact).
    evidence_id, evidence_uuid = _seed_file_evidence(
        session_factory, workspace, with_hash=False
    )

    body = client.post(f"/evidence/{evidence_id}/validate").json()

    assert body["validity_status"] == "VALID"  # maintained (issuance default)
    assert body["reason"] == _REASON_NO_CONTENT_HASH
    with session_factory() as session:
        assert session.get(Evidence, evidence_uuid).validity_status == "VALID"


def test_validate_file_without_source_path_maintains(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    evidence_id, _ = _seed_file_evidence(session_factory, workspace, with_path=False)
    body = client.post(f"/evidence/{evidence_id}/validate").json()
    assert body["validity_status"] == "VALID"
    assert body["reason"] == _REASON_NO_SOURCE_PATH


def test_validate_file_unsafe_source_path_maintains(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # Worker decision 4: an unsafe stored path (traversal / absolute) is
    # rejected fail-closed — state maintained, no verdict, no read outside
    # the workspace (ARCHITECTURE section 10). The repo dir exists so the
    # flow reaches the path-safety check (not the repo-unavailable branch).
    (workspace / "octocat" / "hello-world").mkdir(parents=True, exist_ok=True)
    repository_id, run = _seed_repo_and_run(session_factory)
    for unsafe in (
        "../outside.py",
        "/etc/passwd",
        "src/../../outside.py",
        "C:/evil.py",
    ):
        with session_factory() as session:
            evidence = _issue(
                session,
                run,
                repository_id,
                source_path=unsafe,
                content_hash=_sha256(b"x"),
            )
            evidence_id = str(evidence.id)
        body = client.post(f"/evidence/{evidence_id}/validate").json()
        assert body["validity_status"] == "VALID", unsafe
        assert body["reason"] == _REASON_UNSAFE_SOURCE_PATH, unsafe


def test_validate_repo_workspace_unavailable_becomes_unavailable(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # Worker decision 3: the repository workspace is deterministically gone
    # (local_path recorded, directory missing) -> UNAVAILABLE for FILE.
    repository_id, run = _seed_repo_and_run(session_factory)
    with session_factory() as session:
        evidence = _issue(
            session,
            run,
            repository_id,
            source_path="src/app.py",
            content_hash=_sha256(b"x"),
        )
        evidence_id = str(evidence.id)
    # The workspace/octocat/hello-world directory was never created.

    body = client.post(f"/evidence/{evidence_id}/validate").json()

    assert body["validity_status"] == "UNAVAILABLE"
    assert body["reason"] == _REASON_REPO_UNAVAILABLE


# --- validate: GIT_HISTORY (option (a) pinned to the implementation) ------------


def _seed_git_evidence(
    session_factory: sessionmaker[Session],
    workspace: Path,
    *,
    sha: str | None = "a" * 40,
    create_repo_dir: bool = True,
) -> str:
    """Seed repo+run (+ optional repo dir) and issue GIT_HISTORY evidence."""
    if create_repo_dir:
        (workspace / "octocat" / "hello-world").mkdir(parents=True, exist_ok=True)
    repository_id, run = _seed_repo_and_run(session_factory)
    locator = {"commit_sha": sha} if sha is not None else None
    with session_factory() as session:
        evidence = _issue(
            session,
            run,
            repository_id,
            category="git",
            source_type="GIT_HISTORY",
            observation="commit grounding",
            locator=locator,
        )
        return str(evidence.id)


def test_validate_git_history_command_contract_and_valid(
    client: TestClient,
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Option (a) pinned to the actual implementation: the re-check issues
    # exactly the read-only `git cat-file -e <sha>` through the P2-1 runner
    # (argument array, cwd = the boundary-validated repo path, explicit
    # timeout); exit 0 -> VALID.
    evidence_id = _seed_git_evidence(session_factory, workspace)
    fake = FakeGitRunner()
    monkeypatch.setattr(evidence_service, "run_git", fake)

    body = client.post(f"/evidence/{evidence_id}/validate").json()

    assert body["validity_status"] == "VALID"
    assert body["reason"] == _REASON_COMMIT_EXISTS
    assert len(fake.calls) == 1
    args, kwargs = fake.calls[0]
    assert args == ["cat-file", "-e", "a" * 40]
    assert Path(kwargs["cwd"]) == workspace / "octocat" / "hello-world"
    assert kwargs["timeout"] == EVIDENCE_GIT_RECHECK_TIMEOUT_SECONDS


def test_validate_git_history_object_missing_becomes_unavailable(
    client: TestClient,
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A well-formed sha whose object is absent (non-zero exit) -> UNAVAILABLE.
    evidence_id = _seed_git_evidence(session_factory, workspace)
    monkeypatch.setattr(
        evidence_service,
        "run_git",
        FakeGitRunner(result=GitResult(exit_code=128, stdout="", stderr="fatal")),
    )

    body = client.post(f"/evidence/{evidence_id}/validate").json()

    assert body["validity_status"] == "UNAVAILABLE"


def test_validate_git_history_without_sha_maintains(
    client: TestClient,
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # No sha recorded (locator absent / key missing / not a string / not
    # 40-hex) -> state maintained + reason; git is never invoked. One repo
    # + run, five evidence rows (a fresh repo per row would violate the
    # (provider, external_id) unique constraint).
    fake = FakeGitRunner()
    monkeypatch.setattr(evidence_service, "run_git", fake)
    (workspace / "octocat" / "hello-world").mkdir(parents=True, exist_ok=True)
    repository_id, run = _seed_repo_and_run(session_factory)
    evidence_ids = []
    with session_factory() as session:
        for sha in (None, "not-a-sha", "A" * 40, "a" * 39, 12345):
            locator = {"commit_sha": sha} if sha is not None else None
            evidence = _issue(
                session,
                run,
                repository_id,
                category="git",
                source_type="GIT_HISTORY",
                observation="commit grounding",
                locator=locator,
            )
            evidence_ids.append(str(evidence.id))

    for evidence_id in evidence_ids:
        body = client.post(f"/evidence/{evidence_id}/validate").json()
        assert body["validity_status"] == "VALID"
        assert body["reason"] == _REASON_NO_COMMIT_SHA
    assert fake.calls == []  # zero git invocations


def test_validate_git_history_repo_unavailable_becomes_unavailable(
    client: TestClient,
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Worker decision 3: the git source is deterministically gone (repo
    # directory missing) -> UNAVAILABLE; git is never invoked.
    evidence_id = _seed_git_evidence(session_factory, workspace, create_repo_dir=False)
    fake = FakeGitRunner()
    monkeypatch.setattr(evidence_service, "run_git", fake)

    body = client.post(f"/evidence/{evidence_id}/validate").json()

    assert body["validity_status"] == "UNAVAILABLE"
    assert body["reason"] == _REASON_REPO_UNAVAILABLE
    assert fake.calls == []


def test_validate_git_history_runner_errors_maintain(
    client: TestClient,
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The check could not run at all (git binary missing / timeout) ->
    # state maintained + reason (an undetermined check is not a verdict).
    evidence_id = _seed_git_evidence(session_factory, workspace)

    monkeypatch.setattr(
        evidence_service, "run_git", FakeGitRunner(raises=GitNotFoundError("git"))
    )
    body = client.post(f"/evidence/{evidence_id}/validate").json()
    assert body["validity_status"] == "VALID"
    assert body["reason"] == _REASON_GIT_CHECK_FAILED

    monkeypatch.setattr(
        evidence_service,
        "run_git",
        FakeGitRunner(
            result=GitResult(exit_code=None, stdout="", stderr="", timed_out=True)
        ),
    )
    body = client.post(f"/evidence/{evidence_id}/validate").json()
    assert body["validity_status"] == "VALID"
    assert body["reason"] == _REASON_GIT_CHECK_FAILED


def test_validate_git_history_real_repository(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # End-to-end option (a) against a real local git repository (the P3-3/P3-4
    # convention: no network, no token, no repository code execution): the
    # head sha's object exists -> VALID; a random 40-hex sha -> UNAVAILABLE.
    repo_dir = workspace / "octocat" / "hello-world"
    _write_repo_file(repo_dir, "README.md", "# hi\n")
    git_init(repo_dir)
    git_commit(repo_dir, "initial commit")
    sha = head_sha(repo_dir)
    repository_id, run = _seed_repo_and_run(session_factory)
    with session_factory() as session:
        existing = _issue(
            session,
            run,
            repository_id,
            category="git",
            source_type="GIT_HISTORY",
            observation="commit grounding",
            locator={"commit_sha": sha},
        )
        missing = _issue(
            session,
            run,
            repository_id,
            category="git",
            source_type="GIT_HISTORY",
            observation="missing object grounding",
            locator={"commit_sha": "b" * 40},
        )
        existing_id, missing_id = str(existing.id), str(missing.id)

    assert client.post(f"/evidence/{existing_id}/validate").json()[
        "validity_status"
    ] == ("VALID")
    assert client.post(f"/evidence/{missing_id}/validate").json()[
        "validity_status"
    ] == ("UNAVAILABLE")


# --- validate: GITHUB_METADATA / STATIC_ANALYSIS --------------------------------


@pytest.mark.parametrize("source_type", ["GITHUB_METADATA", "STATIC_ANALYSIS"])
def test_validate_non_file_source_types_maintain(
    client: TestClient,
    session_factory: sessionmaker[Session],
    source_type: str,
) -> None:
    # No independent source file -> row existence re-confirmed, state
    # maintained, the response carries the not-subject reason.
    repository_id, run = _seed_repo_and_run(session_factory)
    with session_factory() as session:
        evidence = _issue(
            session,
            run,
            repository_id,
            category="size",
            source_type=source_type,
            observation="aggregate statistic",
        )
        evidence_id = str(evidence.id)

    body = client.post(f"/evidence/{evidence_id}/validate").json()

    assert body["validity_status"] == "VALID"
    assert body["reason"] == _REASON_NOT_SUBJECT


# --- validate: 404 / transitions / isolation / determinism ---------------------


def test_validate_unknown_id_returns_404(client: TestClient) -> None:
    response = client.post(f"/evidence/{uuid.uuid4()}/validate")
    assert response.status_code == 404
    assert response.json() == {"detail": "evidence not found"}


def test_validate_malformed_id_returns_404(client: TestClient) -> None:
    # Opaque passthrough (decision 4): a malformed id is treated like an
    # unknown id — 404, not 422.
    response = client.post("/evidence/not-a-uuid/validate")
    assert response.status_code == 404


def test_validate_same_state_reset_allowed(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # Decision 7 (P4-1 decision 6): transitions unrestricted — re-validating
    # a row that recomputes its current status (VALID->VALID, STALE->STALE)
    # succeeds without error.
    evidence_id, _ = _seed_file_evidence(session_factory, workspace)

    first = client.post(f"/evidence/{evidence_id}/validate")
    second = client.post(f"/evidence/{evidence_id}/validate")
    assert first.status_code == second.status_code == 200
    assert (
        first.json()["validity_status"] == second.json()["validity_status"] == "VALID"
    )

    # STALE -> STALE (the file stays modified).
    _write_repo_file(workspace / "octocat" / "hello-world", "src/app.py", b"changed\n")
    stale = client.post(f"/evidence/{evidence_id}/validate")
    restale = client.post(f"/evidence/{evidence_id}/validate")
    assert stale.status_code == restale.status_code == 200
    assert (
        stale.json()["validity_status"]
        == restale.json()["validity_status"]
        == ("STALE")
    )


def test_validate_isolation_other_evidence_and_run_unaffected(
    client: TestClient, session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # One Evidence's validate never touches another row or another run.
    repository_id, run_a = _seed_repo_and_run(session_factory, external_id="1")
    repo_dir = workspace / "octocat" / "hello-world"
    _write_repo_file(repo_dir, "src/one.py", b"one\n")
    _write_repo_file(repo_dir, "src/two.py", b"two\n")
    with session_factory() as session:
        run_b = AnalysisRun(
            repository_id=repository_id,
            status="SUCCEEDED",
            analyzer_version="1.0.0",
            evaluation_schema_version="1",
        )
        session.add(run_b)
        session.commit()
        session.refresh(run_b)
        # Capture while the session is open: the ``_issue`` commits below
        # expire run_b (it is in this session), so touching run_b.id after
        # the block would raise DetachedInstanceError.
        run_b_id = str(run_b.id)
        one = _issue(
            session,
            run_a,
            repository_id,
            source_path="src/one.py",
            content_hash=_sha256(b"one\n"),
        )
        two = _issue(
            session,
            run_a,
            repository_id,
            source_path="src/two.py",
            content_hash=_sha256(b"two\n"),
        )
        b_row = _issue(
            session,
            run_b,
            repository_id,
            source_path="src/one.py",
            content_hash=_sha256(b"one\n"),
        )
        one_id = str(one.id)
        one_uuid, two_uuid, b_uuid = one.id, two.id, b_row.id

    # Modify one.py only, then validate ONE evidence only.
    _write_repo_file(repo_dir, "src/one.py", b"CHANGED\n")
    body = client.post(f"/evidence/{one_id}/validate").json()
    assert body["validity_status"] == "STALE"

    with session_factory() as session:
        # The sibling row in run A and the row in run B are untouched.
        assert session.get(Evidence, two_uuid).validity_status == "VALID"
        assert session.get(Evidence, b_uuid).validity_status == "VALID"
        assert session.get(Evidence, one_uuid).validity_status == "STALE"
    # Run B's listing is unaffected by run A's validate.
    assert client.get(f"/analysis-runs/{run_b_id}/evidence").json()["count"] == 1


def test_validate_unexpected_error_not_500(
    client: TestClient,
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Determinism rule (task contract): an unexpected exception in the
    # re-check yields a deterministic maintained-state response, never a
    # 500 (P3-3 isolation-contract precedent).
    evidence_id = _seed_git_evidence(session_factory, workspace)
    monkeypatch.setattr(
        evidence_service, "run_git", FakeGitRunner(raises=RuntimeError("boom"))
    )

    response = client.post(f"/evidence/{evidence_id}/validate")

    assert response.status_code == 200
    body = response.json()
    assert body["validity_status"] == "VALID"  # maintained
    assert body["reason"] == _REASON_UNEXPECTED
    with session_factory() as session:
        assert session.get(Evidence, uuid.UUID(evidence_id)).validity_status == "VALID"
