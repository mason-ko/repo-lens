"""Analysis read API tests (Phase 7-1).

Covers the P7-1 acceptance criteria against the fixed wire contract
(rulings R-A1..R-A5; DEVELOPMENT_PLAN Phase 7 "API 연동" — the dashboard-
first read surface, ARCHITECTURE section 9):

1. ``GET /repositories/{repository_id}``: the P1 ``RepositoryOut`` shape
   reused (``local_path`` stored on the row but excluded, §7.2); 404 for
   unknown/malformed ids (opaque fixed message — malformed == unknown,
   the P4-3 decision 1 pattern).
2. ``GET /repositories/{repository_id}/analysis-runs``: repository
   scoping (other repositories' runs never mix in), ``(started_at, id)``
   DESC ordering (direct-insertion determinism — the P6-5 tie
   convention), empty-list shape, repository 404 (same opaque message).
3. ``GET /analysis-runs/{run_id}``: full-field detail (``repository_id``
   included for the screen join), nullable fields as null, 404 for
   unknown/malformed ids (the evidence.py pattern verbatim).
4. ``GET /analysis-runs/{run_id}/facts``: ``(category, fact_key)`` ASC
   ordering, server-side value parsing (dict/list/scalar), availability
   passthrough (an ABSENT/UNKNOWN row's value is never transformed into
   a negative fact — §7.4 decision 3), ``source_type`` inclusion, run 404.
5. Corrupted ``value_json`` (direct invalid-JSON insertion) -> 500 +
   opaque fixed message (the value content never leaks into the response).
6. Run↔repository consistency: the run detail's ``repository_id`` matches
   the repository-scoped listing.
7. Contract-shape regression: the response key sets are pinned (the
   P7-4 frontend porting target) + the schema Literal mirrors pinned
   against the domain constants (the P4-3 drift-pin pattern).

Task constraints: no real network/GitHub; the real
``repository_intelligence.db`` is never touched (tmp_path SQLite); runs
and facts are seeded by direct model construction (the P4-1/P6-5
ordering-test pattern — explicit ids/timestamps for determinism, and the
corrupted-value case requires bypassing the persistence helpers anyway).
No repository code execution; the analysis engine itself is out of scope
(read-only API over already-collected rows).
"""

import json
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

from app.api.routes.analysis import (
    _MSG_FACT_VALUE_UNPARSEABLE,
    _MSG_REPOSITORY_NOT_FOUND,
    _MSG_RUN_NOT_FOUND,
)
from app.api.schemas.analysis import (
    FactAvailabilityLiteral,
    FactCategoryLiteral,
    FactSourceTypeLiteral,
    RunStatusLiteral,
)
from app.core.config import Settings
from app.domain.analysis.models import (
    FACT_AVAILABILITY,
    FACT_CATEGORIES,
    FACT_SOURCE_TYPES,
    RUN_STATUSES,
    AnalysisRun,
    RepositoryFact,
)
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    get_session,
)
from app.main import create_app

# The 11 AnalysisRun fields (domain/analysis/models.py :117-132) — the
# pinned AnalysisRunOut set (detail + list share it, ruling R-A3).
_RUN_FIELDS = {
    "id",
    "repository_id",
    "status",
    "commit_sha",
    "analyzer_version",
    "prompt_version",
    "evaluation_schema_version",
    "model_identifier",
    "started_at",
    "completed_at",
    "error_summary",
}

# The 6 fact read fields (ruling R-A2.4 item shape — ``value`` is the
# server-parsed value_json).
_FACT_FIELDS = {
    "category",
    "fact_key",
    "value",
    "availability",
    "source_type",
    "collected_at",
}

# The P1 RepositoryOut contract fields (mirrors test_repositories_api's
# _CONTRACT_FIELDS — DATA_MODEL fields minus local_path, §7.2).
_REPOSITORY_CONTRACT_FIELDS = {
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


# --- fixtures / helpers -------------------------------------------------------


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """Isolated SQLite engine with the declarative schema (P1-1 convention)."""
    url = f"sqlite:///{(tmp_path / 'analysis_api_test.db').as_posix()}"
    engine = build_engine(url)
    Base.metadata.create_all(engine)
    try:
        yield build_session_factory(engine)
    finally:
        engine.dispose()


def _hermetic_settings() -> Settings:
    """Settings that keep real ``.env`` values out of the app under test
    (the repositories API test pattern — in-memory db URL since
    ``get_session`` is overridden, empty token)."""
    return Settings(database_url="sqlite://", github_token="")


def _build_app(session_factory: sessionmaker[Session]) -> FastAPI:
    """``create_app`` with ``get_session`` overridden (P1-3 convention)."""
    application = create_app(_hermetic_settings())

    def override_get_session() -> Iterator[Session]:
        yield session_factory()

    application.dependency_overrides[get_session] = override_get_session
    return application


@pytest.fixture
def app(session_factory: sessionmaker[Session]) -> FastAPI:
    return _build_app(session_factory)


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


def _seed_repository(
    session_factory: sessionmaker[Session],
    *,
    external_id: str = "1",
    full_name: str = "octocat/hello-world",
    with_local_path: bool = True,
) -> uuid.UUID:
    """Seed one repository row; return its id (direct construction — the
    P4-3 ``_seed_repo_and_run`` pattern). ``local_path`` is set by
    default so the detail tests can prove it stays excluded."""
    with session_factory() as session:
        repository = Repository(
            provider="GITHUB",
            external_id=external_id,
            full_name=full_name,
            name=full_name.split("/")[-1],
            visibility="PUBLIC",
            html_url=f"https://github.com/{full_name}",
            clone_url=f"https://github.com/{full_name}.git",
        )
        if with_local_path:
            repository.local_path = full_name
        session.add(repository)
        session.commit()
        return repository.id


def _seed_run(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    *,
    run_id: uuid.UUID | None = None,
    started_at: datetime | None = None,
    status: str = "SUCCEEDED",
) -> uuid.UUID:
    """Seed one analysis run (direct model construction — the P4-3
    ``_seed_repo_and_run`` pattern); explicit ``run_id``/``started_at``
    give the ordering tests determinism (the P6-5 tie convention).
    Returns the run id (accessed while the session is open — the P4-1
    fixture convention)."""
    with session_factory() as session:
        run = AnalysisRun(
            repository_id=repository_id,
            status=status,
            analyzer_version="1.0.0",
            evaluation_schema_version="1",
        )
        if run_id is not None:
            run.id = run_id
        if started_at is not None:
            run.started_at = started_at
        session.add(run)
        session.commit()
        return run.id


def _seed_fact(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    *,
    category: str,
    fact_key: str,
    value: object = None,
    availability: str = "PRESENT",
    source_type: str = "STATIC_ANALYSIS",
    value_json: str | None = None,
) -> None:
    """Seed one fact row (direct model construction — the P4-1
    ordering-test pattern). ``value`` is JSON-serialized unless
    ``value_json`` is given raw (the corrupted-value case bypasses
    ``upsert_fact`` by design)."""
    with session_factory() as session:
        fact = RepositoryFact(
            analysis_run_id=run_id,
            category=category,
            fact_key=fact_key,
            value_json=value_json if value_json is not None else json.dumps(value),
            availability=availability,
            source_type=source_type,
        )
        session.add(fact)
        session.commit()


# --- schema drift pin ----------------------------------------------------------


def test_schema_literals_mirror_domain_constants() -> None:
    # The API schema Literals mirror the domain constants exactly (the
    # P4-3 EvidenceOut pattern); this pins against drift.
    assert set(get_args(RunStatusLiteral)) == RUN_STATUSES
    assert set(get_args(FactCategoryLiteral)) == FACT_CATEGORIES
    assert set(get_args(FactAvailabilityLiteral)) == FACT_AVAILABILITY
    assert set(get_args(FactSourceTypeLiteral)) == FACT_SOURCE_TYPES


# --- 1. GET /repositories/{repository_id} -------------------------------------


def test_get_repository_detail_reuses_p1_shape(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # 200 shape = RepositoryOut (the P1 contract reused — ruling R-A2.1);
    # ``local_path`` is stored on the row but excluded (§7.2).
    repository_id = _seed_repository(session_factory)

    response = client.get(f"/repositories/{repository_id}")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == _REPOSITORY_CONTRACT_FIELDS
    assert "local_path" not in body
    assert body["id"] == str(repository_id)
    UUID(body["id"])  # uuid-form string
    assert body["provider"] == "GITHUB"
    assert body["full_name"] == "octocat/hello-world"
    assert body["name"] == "hello-world"
    assert body["visibility"] == "PUBLIC"


def test_get_repository_unknown_id_returns_404(client: TestClient) -> None:
    response = client.get(f"/repositories/{uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}


def test_get_repository_malformed_id_returns_404(client: TestClient) -> None:
    # Opaque passthrough (the P4-3 decision 1 pattern): malformed ==
    # unknown — the identical fixed message (no existence disclosure,
    # no format enforcement — 404, not 422).
    response = client.get("/repositories/not-a-uuid")
    assert response.status_code == 404
    assert response.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}


# --- 2. GET /repositories/{repository_id}/analysis-runs -----------------------


def test_list_analysis_runs_scoped_and_ordered_desc(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # Repository scoping (other repositories' runs never mix in) +
    # (started_at, id) DESC — newest first (ruling R-A2.2; the P6-3
    # get_current_decision reverse-determinism precedent). The tie on
    # started_at is broken by id DESC. Direct insertion with explicit
    # ids/timestamps (determinism — the P6-5 tie convention).
    repo_a = _seed_repository(session_factory, external_id="1", full_name="octocat/a")
    repo_b = _seed_repository(session_factory, external_id="2", full_name="octocat/b")
    early = datetime(2026, 12, 27, 9, 0, 0)
    late = datetime(2026, 12, 27, 10, 0, 0)
    run_early = _seed_run(
        session_factory, repo_a, run_id=uuid.UUID(int=10), started_at=early
    )
    run_late_low_id = _seed_run(
        session_factory, repo_a, run_id=uuid.UUID(int=20), started_at=late
    )
    run_late_high_id = _seed_run(
        session_factory, repo_a, run_id=uuid.UUID(int=30), started_at=late
    )
    _seed_run(
        session_factory,
        repo_b,
        run_id=uuid.UUID(int=40),
        started_at=datetime(2026, 12, 27, 11, 0, 0),
    )

    body = client.get(f"/repositories/{repo_a}/analysis-runs").json()

    assert body["count"] == 3
    # (started_at, id) DESC: the 10:00 tie -> id 30 before id 20; 09:00 last.
    assert [item["id"] for item in body["items"]] == [
        str(run_late_high_id),
        str(run_late_low_id),
        str(run_early),
    ]
    # Repository scoping: repository B's run (the newest) never appears.
    assert all(item["repository_id"] == str(repo_a) for item in body["items"])


def test_list_analysis_runs_empty_shape(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # Empty list: {"items": [], "count": 0} (repositories envelope mirror).
    repository_id = _seed_repository(session_factory)

    response = client.get(f"/repositories/{repository_id}/analysis-runs")

    assert response.status_code == 200
    assert response.json() == {"items": [], "count": 0}


def test_list_analysis_runs_unknown_repository_returns_404(
    client: TestClient,
) -> None:
    # The repository itself 404s with the same opaque message (ruling
    # R-A2.2 — repository 404 identical to the detail endpoint).
    response = client.get(f"/repositories/{uuid.uuid4()}/analysis-runs")
    assert response.status_code == 404
    assert response.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}


def test_list_analysis_runs_malformed_repository_returns_404(
    client: TestClient,
) -> None:
    response = client.get("/repositories/not-a-uuid/analysis-runs")
    assert response.status_code == 404
    assert response.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}


# --- 3. GET /analysis-runs/{run_id} -------------------------------------------


def test_get_analysis_run_full_fields(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # 200: every field serializes (repository_id included for the screen
    # join — ruling R-A2.3); timestamps are ISO 8601 strings.
    repository_id = _seed_repository(session_factory)
    run_id = uuid.UUID(int=42)
    with session_factory() as session:
        run = AnalysisRun(
            id=run_id,
            repository_id=repository_id,
            status="PARTIALLY_SUCCEEDED",
            commit_sha="a" * 40,
            analyzer_version="1.0.0",
            prompt_version="eval-v2",
            evaluation_schema_version="1",
            model_identifier="test-model",
            started_at=datetime(2026, 12, 27, 9, 0, 0),
            completed_at=datetime(2026, 12, 27, 9, 5, 0),
            error_summary="one analyzer failed",
        )
        session.add(run)
        session.commit()

    response = client.get(f"/analysis-runs/{run_id}")
    body = response.json()

    assert response.status_code == 200
    assert set(body) == _RUN_FIELDS
    assert body["id"] == str(run_id)
    UUID(body["id"])  # uuid-form string (opaque discipline)
    assert body["repository_id"] == str(repository_id)
    assert body["status"] == "PARTIALLY_SUCCEEDED"
    assert body["commit_sha"] == "a" * 40
    assert body["analyzer_version"] == "1.0.0"
    assert body["prompt_version"] == "eval-v2"
    assert body["evaluation_schema_version"] == "1"
    assert body["model_identifier"] == "test-model"
    assert body["started_at"] == "2026-12-27T09:00:00"
    assert body["completed_at"] == "2026-12-27T09:05:00"
    assert body["error_summary"] == "one analyzer failed"


def test_get_analysis_run_nullable_fields_flow_as_null(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # A PENDING run without commit_sha/prompt_version/model_identifier/
    # completed_at/error_summary serializes the nullable fields as null
    # (missing data stays missing — never fabricated, AGENTS).
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id, status="PENDING")

    item = client.get(f"/analysis-runs/{run_id}").json()

    assert item["status"] == "PENDING"
    assert item["commit_sha"] is None
    assert item["prompt_version"] is None
    assert item["model_identifier"] is None
    assert item["completed_at"] is None
    assert item["error_summary"] is None


def test_get_analysis_run_unknown_id_returns_404(client: TestClient) -> None:
    response = client.get(f"/analysis-runs/{uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": _MSG_RUN_NOT_FOUND}


def test_get_analysis_run_malformed_id_returns_404(client: TestClient) -> None:
    # Opaque passthrough — the evidence.py pattern verbatim: malformed ==
    # unknown, 404 not 422, identical fixed message.
    response = client.get("/analysis-runs/not-a-uuid")
    assert response.status_code == 404
    assert response.json() == {"detail": _MSG_RUN_NOT_FOUND}


# --- 4. GET /analysis-runs/{run_id}/facts -------------------------------------


def test_list_run_facts_ordering_and_value_parsing(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # (category, fact_key) ASC — deterministic grouping (ruling R-A2.4);
    # value is server-parsed JSON: dict / list / scalar all round-trip;
    # source_type is part of the item shape.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    _seed_fact(session_factory, run_id, category="git", fact_key="zebra", value=1)
    _seed_fact(session_factory, run_id, category="git", fact_key="alpha", value=2)
    _seed_fact(session_factory, run_id, category="ci", fact_key="workflow", value=True)
    _seed_fact(
        session_factory,
        run_id,
        category="manifest",
        fact_key="pyproject",
        value={"name": "x"},
        source_type="MANIFEST",
    )
    _seed_fact(
        session_factory,
        run_id,
        category="structure",
        fact_key="entries",
        value=["src", "docs"],
        source_type="FILE",
    )
    _seed_fact(
        session_factory,
        run_id,
        category="documentation",
        fact_key="readme",
        value="present",
    )

    response = client.get(f"/analysis-runs/{run_id}/facts")
    body = response.json()

    assert response.status_code == 200
    assert set(body) == {"items", "count"}
    assert body["count"] == 6
    # Category ASC, then fact_key ASC within the category.
    assert [(item["category"], item["fact_key"]) for item in body["items"]] == [
        ("ci", "workflow"),
        ("documentation", "readme"),
        ("git", "alpha"),
        ("git", "zebra"),
        ("manifest", "pyproject"),
        ("structure", "entries"),
    ]
    by_key = {(item["category"], item["fact_key"]): item for item in body["items"]}
    # Value parsing: scalar / dict / list / string.
    assert by_key[("ci", "workflow")]["value"] is True
    assert by_key[("manifest", "pyproject")]["value"] == {"name": "x"}
    assert by_key[("structure", "entries")]["value"] == ["src", "docs"]
    assert by_key[("documentation", "readme")]["value"] == "present"
    # source_type inclusion + the pinned item key set.
    assert by_key[("structure", "entries")]["source_type"] == "FILE"
    assert by_key[("manifest", "pyproject")]["source_type"] == "MANIFEST"
    assert by_key[("ci", "workflow")]["source_type"] == "STATIC_ANALYSIS"
    assert set(by_key[("git", "alpha")]) == _FACT_FIELDS


def test_list_run_facts_availability_passthrough(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # §7.4 decision 3 discipline at the read surface (ruling R-A2.4):
    # ABSENT/UNKNOWN values pass through verbatim — never parsed away,
    # transformed, or turned into a negative fact.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    _seed_fact(
        session_factory,
        run_id,
        category="size",
        fact_key="total_lines",
        value=0,  # the scan completed and recorded a definitive 0
        availability="ABSENT",
    )
    _seed_fact(
        session_factory,
        run_id,
        category="manifest",
        fact_key="ecosystems",
        value=None,  # collection blocked — null is not a verdict
        availability="UNKNOWN",
        source_type="MANIFEST",
    )
    _seed_fact(
        session_factory,
        run_id,
        category="ci",
        fact_key="has_workflow",
        value=False,
        availability="NOT_APPLICABLE",
    )

    body = client.get(f"/analysis-runs/{run_id}/facts").json()

    assert body["count"] == 3
    by_key = {(item["category"], item["fact_key"]): item for item in body["items"]}
    absent = by_key[("size", "total_lines")]
    assert absent["availability"] == "ABSENT"
    assert absent["value"] == 0  # verbatim — not fabricated into a verdict
    unknown = by_key[("manifest", "ecosystems")]
    assert unknown["availability"] == "UNKNOWN"
    assert unknown["value"] is None  # verbatim — null stays null
    not_applicable = by_key[("ci", "has_workflow")]
    assert not_applicable["availability"] == "NOT_APPLICABLE"
    assert not_applicable["value"] is False


def test_list_run_facts_empty_shape(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # A run without facts: the same list envelope, empty.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)

    response = client.get(f"/analysis-runs/{run_id}/facts")

    assert response.status_code == 200
    assert response.json() == {"items": [], "count": 0}


def test_list_run_facts_unknown_run_returns_404(client: TestClient) -> None:
    response = client.get(f"/analysis-runs/{uuid.uuid4()}/facts")
    assert response.status_code == 404
    assert response.json() == {"detail": _MSG_RUN_NOT_FOUND}


def test_list_run_facts_malformed_run_returns_404(client: TestClient) -> None:
    response = client.get("/analysis-runs/not-a-uuid/facts")
    assert response.status_code == 404
    assert response.json() == {"detail": _MSG_RUN_NOT_FOUND}


# --- 5. corrupted value_json -> 500 opaque -------------------------------------


def test_list_run_facts_corrupted_value_returns_500_opaque(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # Direct invalid-JSON insertion (bypassing ``upsert_fact`` — the
    # analyzer always records valid JSON, so corruption is an edge the
    # route must contain): 500 + the opaque fixed message; the corrupted
    # content is never echoed to the UI (ruling R-A2.4). A healthy row
    # before the corrupted one does not mask the failure.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    _seed_fact(
        session_factory,
        run_id,
        category="git",
        fact_key="healthy",
        value=1,
    )
    _seed_fact(
        session_factory,
        run_id,
        category="size",
        fact_key="corrupt",
        value_json='{"marker": "CORRUPT-VALUE-DO-NOT-LEAK"',  # truncated -> invalid
    )

    response = client.get(f"/analysis-runs/{run_id}/facts")

    assert response.status_code == 500
    assert response.json() == {"detail": _MSG_FACT_VALUE_UNPARSEABLE}
    assert "CORRUPT-VALUE-DO-NOT-LEAK" not in response.text


# --- 6. run <-> repository consistency -----------------------------------------


def test_run_detail_repository_id_consistent_with_scoped_list(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # The run detail's repository_id (the screen join field) matches the
    # repository-scoped listing — same run, same repository id.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(
        session_factory, repository_id, started_at=datetime(2026, 12, 27, 9, 0, 0)
    )

    detail = client.get(f"/analysis-runs/{run_id}").json()
    listing = client.get(f"/repositories/{repository_id}/analysis-runs").json()

    assert detail["repository_id"] == str(repository_id)
    assert listing["count"] == 1
    assert listing["items"][0]["id"] == detail["id"] == str(run_id)
    assert listing["items"][0]["repository_id"] == detail["repository_id"]


# --- 7. contract shape regression (P7-4 porting target) ------------------------


def test_contract_key_sets_pinned(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # The response key sets are fixed (the P7-4 frontend client ports
    # this contract verbatim): repository detail (P1 16 fields,
    # local_path excluded), run detail/list item (11 fields), fact item
    # (6 fields), list envelopes ({"items", "count"}).
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    _seed_fact(session_factory, run_id, category="size", fact_key="files", value=3)

    repo_body = client.get(f"/repositories/{repository_id}").json()
    run_body = client.get(f"/analysis-runs/{run_id}").json()
    runs_body = client.get(f"/repositories/{repository_id}/analysis-runs").json()
    facts_body = client.get(f"/analysis-runs/{run_id}/facts").json()

    assert set(repo_body) == _REPOSITORY_CONTRACT_FIELDS
    assert set(run_body) == _RUN_FIELDS
    assert set(runs_body) == {"items", "count"}
    assert set(runs_body["items"][0]) == _RUN_FIELDS
    assert set(facts_body) == {"items", "count"}
    assert set(facts_body["items"][0]) == _FACT_FIELDS
