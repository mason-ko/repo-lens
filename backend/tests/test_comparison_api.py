"""Comparison API tests (Phase 8-5).

Covers the P8-5 acceptance criteria against the fixed wire contract
(Flow C - PRD :51-55; DEVELOPMENT_PLAN Phase 8 completion criteria
:218-221):

1. Gate order (ruling 1 + R-D2 mirror): self pair -> 422 BEFORE the
   gate (llm_enabled=False still 422, the factory never invoked);
   ``llm_enabled=False`` -> 409 + fixed message (client never created: no
   factory call, zero MockTransport handler calls); ``llm_model=""``
   -> 409 + fixed message.
2. Error mapping (ruling 3 table): unknown repository -> 404 fixed
   (the analysis router constant); re-trigger of the same run pair ->
   409 fixed verbatim + the never-echo pin (the service message cites
   the run ids; the response carries none); semantic failure -> 502
   single fixed (the internal LLM message is never reflected); the
   service ValueError (full-form attribution anomaly - reachable only
   server-side) -> 502 single fixed. Every failure persists zero rows
   (the P8-4 atomicity ruling, observed through GET /comparisons).
3. Happy path: two repositories + comparable runs + the MockTransport
   LLM stub -> 200 with the full field serialization of every row
   (the 8 public fields, canonical pair keys, ISO timestamps) + the
   skips payload verbatim (STRUCTURE ``no_usable_signals`` - side B
   carries no structure facts) + the passthrough scores (purpose 85,
   derived 85).
4. Honest zero-row state: comparable runs without facts/evidence ->
   200 with empty relations + the three pinned skips verbatim (no LLM
   call - the grounding precondition fails first).
5. The list route: empty (no runs) -> ``{"items": [], "count": 0}``;
   after trigger -> the pair rows; a/b swap -> identical rows
   (order-agnostic); unknown repository -> 404; malformed query uuid
   -> 422; the run-resolution ruling mirror pins (a newer FAILED run
   is excluded, a newer SUCCEEDED run wins - the old pair's rows fall
   off the surface naturally while staying in the database, and a
   latest PARTIALLY_SUCCEEDED run is comparable).
6. Vocabulary pin: ``RelationTypeLiteral`` == the domain
   ``RELATION_TYPES`` (the P7-1 W-4 drift convention); the route
   surface count (20 OpenAPI operations - 18 + 2).

Task constraints: no real network/GitHub (every HTTP goes through
``httpx.MockTransport`` with a ``.invalid`` base URL - the P5-1
convention; synthetic API key only); the real
``repository_intelligence.db`` is never touched (tmp_path SQLite); the
LLM is stubbed through the route module's ``OpenAIClient`` factory seam
(the P5-5/P7-3 module-attribute seam precedent) - no real endpoint
call. Repository content is untrusted data (AGENTS.md): the seeded
facts/evidence are synthetic and nothing executes repository code.
"""

import json
import uuid
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from typing import get_args

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.routes import comparison as comparison_routes
from app.api.routes.analysis import _MSG_REPOSITORY_NOT_FOUND
from app.api.routes.comparison import (
    _MSG_COMPARISON_CONFLICT,
    _MSG_COMPARISON_INCOMPLETE,
    _MSG_COMPARISON_SELF_PAIR,
    _MSG_LLM_DISABLED,
    _MSG_LLM_MODEL_UNSET,
)
from app.api.schemas.comparison import RelationTypeLiteral
from app.core.config import Settings
from app.domain.analysis.models import (
    ANALYZER_VERSION,
    EVALUATION_SCHEMA_VERSION,
    AnalysisRun,
    RepositoryFact,
)
from app.domain.comparison.models import RELATION_TYPES, RepositoryRelation
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    get_session,
)
from app.infrastructure.llm.client import OpenAIClient
from app.main import create_app

# Synthetic values only - never a real key (ARCHITECTURE section 10;
# the P5-1 test convention).
FAKE_API_KEY = "sk-fake-comparison-test-key-0123456789abcdef"
# .invalid TLD: MockTransport never resolves it; no real endpoint exists.
BASE_URL = "http://llm.test.invalid/v1"
MODEL = "comparison-test-model"

# Fixed synthetic ids (the P8-2/P8-3/P8-4 policy-test convention).
REPO_A = uuid.UUID(int=10)
REPO_B = uuid.UUID(int=11)
RUN_A = uuid.UUID(int=1)
RUN_B = uuid.UUID(int=2)

# Evidence ids per side: languages=+1, dependencies=+2, structure=+3,
# documentation readme=+4, documentation license=+5 (base 100/200 -
# the P8-4 orchestration-test convention).
EVIDENCE_README_A = uuid.UUID(int=104)
EVIDENCE_README_B = uuid.UUID(int=204)

# The 8 ComparisonRelationOut fields (DATA_MODEL :139-152 - the P8-5 pin).
_RELATION_FIELDS = {
    "id",
    "source_analysis_run_id",
    "target_analysis_run_id",
    "relation_type",
    "similarity_score",
    "explanation",
    "evidence_ids",
    "created_at",
}

T_JAN = datetime(2026, 1, 1, 12, 0, 0)
T_FEB = datetime(2026, 2, 1, 12, 0, 0)
T_MAR = datetime(2026, 3, 1, 12, 0, 0)


# --- fixtures ----------------------------------------------------------------


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Engine:
    """Isolated SQLite engine with FK enforcement and the declarative schema.

    The FK listener is the comparison-family convention (the P8-4
    orchestration/persistence tests): the API tests seed deep
    cross-table chains (repository -> run -> fact/evidence -> relation),
    so enforcement catches seeding mistakes.
    """
    url = f"sqlite:///{(tmp_path / 'comparison_api_test.db').as_posix()}"
    engine = build_engine(url)
    event.listen(engine, "connect", _enable_sqlite_fks)
    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> sessionmaker[Session]:
    return build_session_factory(engine)


def _comparison_settings(
    tmp_path: Path, *, llm_enabled: bool, llm_model: str = MODEL
) -> Settings:
    """Settings with every llm field set explicitly (the P5-1/P7-3
    convention - the machine-local root ``.env`` cannot change test
    outcomes); the workspace points at tmp_path (never resolved: the
    comparison pipeline reads database rows only)."""
    return Settings(
        database_url="sqlite://",  # in-memory; get_session is overridden
        github_token="",  # real .env token blocked
        llm_base_url=BASE_URL,
        llm_model=llm_model,
        llm_api_key=FAKE_API_KEY,  # synthetic - never a real key
        llm_timeout_seconds=30,
        llm_enabled=llm_enabled,
        repository_workspace=str(tmp_path / "workspace"),
    )


def _build_app(session_factory: sessionmaker[Session], settings: Settings) -> FastAPI:
    """``create_app`` with the given settings and ``get_session``
    overridden (P1-3 convention)."""
    application = create_app(settings)

    def override_get_session() -> Iterator[Session]:
        yield session_factory()

    application.dependency_overrides[get_session] = override_get_session
    return application


def _make_client(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    *,
    llm_enabled: bool = True,
    llm_model: str = MODEL,
) -> TestClient:
    """A TestClient over an app with the comparison settings the test
    needs (the gate tests vary ``llm_enabled``/``llm_model``)."""
    settings = _comparison_settings(
        tmp_path, llm_enabled=llm_enabled, llm_model=llm_model
    )
    return TestClient(_build_app(session_factory, settings))


# --- seeding helpers (each helper commits immediately; the FK pragma
# makes the seeding order load-bearing: repositories before runs,
# runs before facts/evidence, both before relations) ----------------------------


def _seed_repository(
    session_factory: sessionmaker[Session], id_int: int, *, full_name: str
) -> uuid.UUID:
    repository_id = uuid.UUID(int=id_int)
    with session_factory() as session:
        session.add(
            Repository(
                id=repository_id,
                provider="GITHUB",
                external_id=str(id_int),
                full_name=full_name,
                name=full_name.split("/")[1],
                visibility="PUBLIC",
                html_url=f"https://github.com/{full_name}",
                clone_url=f"https://github.com/{full_name}.git",
            )
        )
        session.commit()
    return repository_id


def _seed_run(
    session_factory: sessionmaker[Session],
    id_int: int,
    repository_id: uuid.UUID,
    *,
    status: str = "SUCCEEDED",
    started_at: datetime = T_JAN,
) -> uuid.UUID:
    run_id = uuid.UUID(int=id_int)
    with session_factory() as session:
        session.add(
            AnalysisRun(
                id=run_id,
                repository_id=repository_id,
                status=status,
                analyzer_version=ANALYZER_VERSION,
                evaluation_schema_version=EVALUATION_SCHEMA_VERSION,
                started_at=started_at,
            )
        )
        session.commit()
    return run_id


def _seed_fact(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    *,
    category: str,
    fact_key: str,
    value: dict,
    source_type: str = "STATIC_ANALYSIS",
) -> None:
    with session_factory() as session:
        session.add(
            RepositoryFact(
                analysis_run_id=run_id,
                category=category,
                fact_key=fact_key,
                value_json=json.dumps(value),
                availability="PRESENT",
                source_type=source_type,
            )
        )
        session.commit()


def _seed_evidence(
    session_factory: sessionmaker[Session],
    id_int: int,
    run_id: uuid.UUID,
    repository_id: uuid.UUID,
    *,
    category: str = "documentation",
    source_type: str = "FILE",
    observation: str = "observed at the repository root",
    validity: str = "VALID",
) -> uuid.UUID:
    evidence_id = uuid.UUID(int=id_int)
    with session_factory() as session:
        session.add(
            Evidence(
                id=evidence_id,
                analysis_run_id=run_id,
                repository_id=repository_id,
                category=category,
                source_type=source_type,
                observation=observation,
                validity_status=validity,
            )
        )
        session.commit()
    return evidence_id


def _seed_relation(
    session_factory: sessionmaker[Session],
    *,
    source_id: uuid.UUID,
    target_id: uuid.UUID,
    relation_type: str,
    score: int = 50,
    explanation: str = "pre-existing comparison row",
) -> None:
    """Seed one persisted relation row directly (the run-resolution
    pins input; the P8-4 orchestration-test pattern)."""
    with session_factory() as session:
        session.add(
            RepositoryRelation(
                source_analysis_run_id=source_id,
                target_analysis_run_id=target_id,
                relation_type=relation_type,
                similarity_score=score,
                explanation=explanation,
                evidence_ids_json=["00000000-0000-0000-0000-000000000065"],
            )
        )
        session.commit()


def _seed_comparable_pair(session_factory: sessionmaker[Session]) -> None:
    """The rows+skips dataset: repos 10/11, runs 1/2 (SUCCEEDED), the
    P8-4 standard facts/evidence MINUS side B's structure facts - the
    STRUCTURE dimension skips ``no_usable_signals`` (structure evidence
    exists on both sides; no sub-signal is structurally available) while
    TECH_STACK, PURPOSE_SIMILARITY, and the derived POSSIBLE_DUPLICATE
    produce rows.

    Side A: languages.python; dependencies.pyproject [fastapi];
    structure directories 10/2 + symlinks [tools/link]; documentation
    facts. Side B: languages.python+rust; dependencies.pyproject
    [fastapi, sqlalchemy] (the shared ``fastapi`` package fires the
    derivation bar); NO structure facts; documentation facts. One
    evidence row per dimension category per side (ids 101-105 /
    201-205; the documentation rows are the purpose grounding).
    """
    _seed_repository(session_factory, 10, full_name="octocat/alpha")
    _seed_repository(session_factory, 11, full_name="octocat/beta")
    _seed_run(session_factory, 1, REPO_A, started_at=T_JAN)
    _seed_run(session_factory, 2, REPO_B, started_at=T_FEB)

    # languages (side B adds rust -> the languages Jaccard is 1/2).
    _seed_fact(
        session_factory,
        RUN_A,
        category="languages",
        fact_key="languages.python",
        value={},
    )
    _seed_fact(
        session_factory,
        RUN_B,
        category="languages",
        fact_key="languages.python",
        value={},
    )
    _seed_fact(
        session_factory,
        RUN_B,
        category="languages",
        fact_key="languages.rust",
        value={},
    )
    # dependencies (the shared normalized package ``fastapi``).
    _seed_fact(
        session_factory,
        RUN_A,
        category="dependencies",
        fact_key="dependencies.pyproject",
        value={"dependencies": ["fastapi>=0.1"]},
        source_type="MANIFEST",
    )
    _seed_fact(
        session_factory,
        RUN_B,
        category="dependencies",
        fact_key="dependencies.pyproject",
        value={"dependencies": ["fastapi>=0.1", "sqlalchemy>=2.0"]},
        source_type="MANIFEST",
    )
    # structure - side A only (side B absent -> no_usable_signals).
    _seed_fact(
        session_factory,
        RUN_A,
        category="structure",
        fact_key="structure.directories",
        value={"count": 10, "empty_count": 2},
        source_type="FILE",
    )
    _seed_fact(
        session_factory,
        RUN_A,
        category="structure",
        fact_key="structure.symlinks",
        value={"paths": ["tools/link"]},
        source_type="FILE",
    )
    # documentation facts (the comparison context summary input).
    _seed_fact(
        session_factory,
        RUN_A,
        category="documentation",
        fact_key="readme",
        value={"paths": ["README.md"]},
        source_type="FILE",
    )
    _seed_fact(
        session_factory,
        RUN_B,
        category="documentation",
        fact_key="readme",
        value={"paths": ["README.md"]},
        source_type="FILE",
    )

    # evidence: per-dimension citations + the purpose grounding
    # (documentation VALID rows; ids 104/204 are cited by the stub).
    _seed_evidence(
        session_factory,
        101,
        RUN_A,
        REPO_A,
        category="languages",
        source_type="STATIC_ANALYSIS",
        observation="languages.python detected",
    )
    _seed_evidence(
        session_factory,
        102,
        RUN_A,
        REPO_A,
        category="dependencies",
        source_type="MANIFEST",
        observation="pyproject manifest parsed",
    )
    _seed_evidence(
        session_factory,
        103,
        RUN_A,
        REPO_A,
        category="structure",
        observation="structure profile collected",
    )
    _seed_evidence(
        session_factory,
        104,
        RUN_A,
        REPO_A,
        observation="README.md present at the repository root",
    )
    _seed_evidence(
        session_factory,
        105,
        RUN_A,
        REPO_A,
        observation="LICENSE present at the repository root",
    )
    _seed_evidence(
        session_factory,
        201,
        RUN_B,
        REPO_B,
        category="languages",
        source_type="STATIC_ANALYSIS",
        observation="languages.python detected",
    )
    _seed_evidence(
        session_factory,
        202,
        RUN_B,
        REPO_B,
        category="dependencies",
        source_type="MANIFEST",
        observation="pyproject manifest parsed",
    )
    _seed_evidence(
        session_factory,
        203,
        RUN_B,
        REPO_B,
        category="structure",
        observation="structure profile collected",
    )
    _seed_evidence(
        session_factory,
        204,
        RUN_B,
        REPO_B,
        observation="README.md present at the repository root",
    )
    _seed_evidence(
        session_factory,
        205,
        RUN_B,
        REPO_B,
        observation="LICENSE present at the repository root",
    )


# --- LLM stub helpers (the P5-1 MockTransport / P7-3 factory-seam
# convention - the route module's ``OpenAIClient`` is patched, so the
# gate tests prove the client was never created) -------------------------------


def _purpose_payload() -> str:
    """A valid single-dimension PurposeSimilarityResult JSON citing one
    grounding row per side (the P8-3 schema shape; score 85 clears the
    derivation bar, the passthrough pin)."""
    payload: dict[str, object] = {
        "score": 85,
        "explanation": "Both projects are task-management web APIs.",
        "evidence_ids": [str(EVIDENCE_README_A), str(EVIDENCE_README_B)],
        "confidence_label": "high",
    }
    return json.dumps(payload)


def _completion_handler(_request: httpx.Request) -> httpx.Response:
    """A 200 Chat Completions body carrying the valid purpose payload
    (the P5-1 response shape)."""
    return httpx.Response(
        200,
        json={
            "id": "chatcmpl-test",
            "model": MODEL,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": _purpose_payload()},
                    "finish_reason": "stop",
                }
            ],
            "usage": None,
        },
    )


def _server_error_handler(_request: httpx.Request) -> httpx.Response:
    """A 500 body - ``raise_for_status`` -> ``LLMAdapterError`` -> the
    REAL ``execute_purpose_comparison`` wraps it as
    ``ComparisonSemanticError`` (no service mock needed: the failure
    flows through the real pipeline)."""
    return httpx.Response(500, json={"error": "upstream boom"})


def _patch_llm_factory(
    monkeypatch: pytest.MonkeyPatch,
    handler: Callable[[httpx.Request], httpx.Response],
) -> tuple[list[Settings], list[httpx.Request]]:
    """Patch the route module's ``OpenAIClient`` with a factory wiring an
    ``httpx.MockTransport`` (the P7-3 ``_patch_llm_factory`` convention -
    no real endpoint calls). Returns ``(factory_calls, handler_calls)``:
    the gate tests prove the client was never created (``factory_calls``
    empty) and no LLM request was made (``handler_calls`` empty)."""
    factory_calls: list[Settings] = []
    handler_calls: list[httpx.Request] = []

    def tracking_handler(request: httpx.Request) -> httpx.Response:
        handler_calls.append(request)
        return handler(request)

    def factory(settings: Settings) -> OpenAIClient:
        factory_calls.append(settings)
        return OpenAIClient(
            settings,
            http_client=httpx.Client(transport=httpx.MockTransport(tracking_handler)),
        )

    monkeypatch.setattr(comparison_routes, "OpenAIClient", factory)
    return factory_calls, handler_calls


def _trigger(client: TestClient, repository_a: uuid.UUID, repository_b: uuid.UUID):
    return client.post(
        "/comparisons",
        json={
            "repository_a_id": str(repository_a),
            "repository_b_id": str(repository_b),
        },
    )


def _list(
    client: TestClient, repository_a: uuid.UUID | str, repository_b: uuid.UUID | str
):
    return client.get(
        "/comparisons",
        params={
            "repository_a_id": str(repository_a),
            "repository_b_id": str(repository_b),
        },
    )


def _relation_count(session_factory: sessionmaker[Session]) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(RepositoryRelation)) or 0


# --- 1. gate order (ruling 1 edge pre-check BEFORE the R5 gate) ----------------


def test_trigger_self_pair_returns_422_before_gate(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Ruling 1: the pure edge validation runs BEFORE the R5 gate - with
    # llm_enabled=False the self pair is still 422 (not 409), the
    # factory is never invoked (client never created), and the MockTransport
    # handler sees zero calls. The service self-pair guard stays as
    # defense-in-depth (unreachable from the route).
    client = _make_client(session_factory, tmp_path, llm_enabled=False)
    factory_calls, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = _trigger(client, REPO_A, REPO_A)

    assert response.status_code == 422
    assert response.json() == {"detail": _MSG_COMPARISON_SELF_PAIR}
    assert factory_calls == []  # the edge pre-check precedes the gate
    assert handler_calls == []
    assert _relation_count(session_factory) == 0


def test_trigger_llm_disabled_returns_409(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Gate 1: llm_enabled=False -> 409 + the fixed message BEFORE any
    # client creation or service call (the R-D2 mirror). The factory is
    # never invoked and the handler sees zero calls; no row exists.
    client = _make_client(session_factory, tmp_path, llm_enabled=False)
    factory_calls, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = _trigger(client, REPO_A, REPO_B)

    assert response.status_code == 409
    assert response.json() == {"detail": _MSG_LLM_DISABLED}
    assert factory_calls == []  # client never created - the gate precedes it
    assert handler_calls == []  # zero MockTransport calls
    assert _relation_count(session_factory) == 0


def test_trigger_llm_model_unset_returns_409(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Gate 2: llm_enabled=True + llm_model="" (incomplete config) ->
    # 409 + the fixed message - blocked BEFORE any LLM cost. No client,
    # no handler call, no row.
    client = _make_client(session_factory, tmp_path, llm_model="")
    factory_calls, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = _trigger(client, REPO_A, REPO_B)

    assert response.status_code == 409
    assert response.json() == {"detail": _MSG_LLM_MODEL_UNSET}
    assert factory_calls == []
    assert handler_calls == []
    assert _relation_count(session_factory) == 0


# --- 2. error mapping (ruling 3 table) -----------------------------------------


def test_trigger_unknown_repository_returns_404(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # One repository seeded; the other side unknown -> the service
    # raises AnalysisRepositoryNotFoundError BEFORE any write -> 404
    # with the analysis router constant (the reevaluation precedent).
    # The LLM is never called (the failure precedes it).
    _seed_repository(session_factory, 10, full_name="octocat/alpha")
    client = _make_client(session_factory, tmp_path)
    _, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = _trigger(client, REPO_A, uuid.UUID(int=99))

    assert response.status_code == 404
    assert response.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}
    assert handler_calls == []
    assert _relation_count(session_factory) == 0


def test_trigger_conflict_returns_409_never_echoing_run_ids(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The P8-4 conflict discipline passthrough: the first trigger
    # commits the pair's rows; re-triggering the SAME run pair hits the
    # early pair-level pre-check -> 409 + the route-local fixed message.
    # The never-echo pin: the service message cites the run ids - the
    # response carries NONE of them (P7-2 W-7 / the P8-4 never-echo
    # ruling). The second trigger makes no LLM call (the pre-check
    # precedes the load/pipeline).
    _seed_comparable_pair(session_factory)
    client = _make_client(session_factory, tmp_path)
    _, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    first = _trigger(client, REPO_A, REPO_B)
    second = _trigger(client, REPO_A, REPO_B)

    assert first.status_code == 200
    assert second.status_code == 409
    assert second.json() == {"detail": _MSG_COMPARISON_CONFLICT}
    # Never-echo: the run ids (and the service message vocabulary) are
    # absent from the response body.
    assert str(RUN_A) not in second.text
    assert str(RUN_B) not in second.text
    assert "silent overwrite" not in second.text
    assert len(handler_calls) == 1  # the second trigger made no LLM call
    assert _relation_count(session_factory) == 3  # the first trigger's rows


def test_trigger_semantic_error_returns_502_zero_rows(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The MockTransport 500 flows through the REAL pipeline:
    # raise_for_status -> LLMAdapterError -> execute_purpose_comparison
    # wraps -> ComparisonSemanticError propagates UNWRAPPED (the P8-3
    # contract; the P8-4 atomicity ruling: zero rows) -> 502 + the
    # single fixed message. The internal message ("LLM endpoint ...")
    # is never reflected; the failure is observable as an empty pair.
    _seed_comparable_pair(session_factory)
    client = _make_client(session_factory, tmp_path)
    _, handler_calls = _patch_llm_factory(monkeypatch, _server_error_handler)

    response = _trigger(client, REPO_A, REPO_B)

    assert response.status_code == 502
    assert response.json() == {"detail": _MSG_COMPARISON_INCOMPLETE}
    assert "LLM endpoint" not in response.text  # internal message not echoed
    assert len(handler_calls) == 1  # the LLM call happened (and failed)
    assert _relation_count(session_factory) == 0  # atomicity: zero rows
    assert _list(client, REPO_A, REPO_B).json() == {"items": [], "count": 0}


def test_trigger_service_value_error_returns_502(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The service ValueError reachable after the self-pair pre-check:
    # the full-form attribution anomaly (an Evidence row of run A keyed
    # to repository B - a data-integrity defect the write-side guard
    # should prevent). It propagates unwrapped (zero rows) -> the
    # single 502 fixed message (the P7-3 unexpected-service-ValueError
    # precedent). The failure precedes the LLM (validation is step 6).
    _seed_repository(session_factory, 10, full_name="octocat/alpha")
    _seed_repository(session_factory, 11, full_name="octocat/beta")
    _seed_run(session_factory, 1, REPO_A, started_at=T_JAN)
    _seed_run(session_factory, 2, REPO_B, started_at=T_FEB)
    # The attribution anomaly: run A's evidence row points at repo B.
    _seed_evidence(session_factory, 301, RUN_A, REPO_B)
    client = _make_client(session_factory, tmp_path)
    _, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = _trigger(client, REPO_A, REPO_B)

    assert response.status_code == 502
    assert response.json() == {"detail": _MSG_COMPARISON_INCOMPLETE}
    assert handler_calls == []  # validation precedes the LLM call
    assert _relation_count(session_factory) == 0


def test_trigger_malformed_body_uuid_returns_422(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
) -> None:
    # The body validation tier: a malformed uuid in the request body is
    # FastAPI's standard 422 (deliberately asymmetric with the routers'
    # opaque path ids - the established convention, do not "unify").
    client = _make_client(session_factory, tmp_path)

    response = client.post(
        "/comparisons",
        json={"repository_a_id": "not-a-uuid", "repository_b_id": str(REPO_B)},
    )

    assert response.status_code == 422


# --- 3. happy path (MockTransport LLM - the P5-1 convention) --------------------


def test_trigger_happy_path_serializes_rows_and_skips(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 200 with the full envelope: 3 rows (TECH_STACK, PURPOSE, the
    # derived POSSIBLE_DUPLICATE) + 1 verbatim skip (STRUCTURE
    # no_usable_signals - side B carries no structure facts). Every row
    # serializes all 8 public fields; the canonical pair keys are the
    # normalized run order; the purpose score passes through (85) and
    # the derivation inherits it; exactly one LLM call, one client.
    _seed_comparable_pair(session_factory)
    client = _make_client(session_factory, tmp_path)
    factory_calls, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = _trigger(client, REPO_A, REPO_B)
    body = response.json()

    assert response.status_code == 200
    assert set(body) == {"relations", "skips"}
    relations = body["relations"]
    assert {row["relation_type"] for row in relations} == {
        "TECH_STACK_SIMILARITY",
        "PURPOSE_SIMILARITY",
        "POSSIBLE_DUPLICATE",
    }
    for row in relations:
        assert set(row) == _RELATION_FIELDS
        uuid.UUID(row["id"])  # parses as a uuid
        # The canonical storage keys (ruling 1: UUID string order -
        # run 1 <= run 2 here).
        assert row["source_analysis_run_id"] == str(RUN_A)
        assert row["target_analysis_run_id"] == str(RUN_B)
        assert isinstance(row["similarity_score"], int)
        assert 0 <= row["similarity_score"] <= 100
        assert row["explanation"].strip()
        assert isinstance(row["evidence_ids"], list) and row["evidence_ids"]
        assert all(isinstance(item, str) for item in row["evidence_ids"])
        datetime.fromisoformat(row["created_at"])  # ISO 8601 (naive UTC)
    by_type = {row["relation_type"]: row for row in relations}
    # Passthrough pins: the purpose score is the stub's (no invention);
    # the derived row inherits the purpose score (constraint iv).
    assert by_type["PURPOSE_SIMILARITY"]["similarity_score"] == 85
    assert by_type["POSSIBLE_DUPLICATE"]["similarity_score"] == 85
    # The skips payload verbatim (pinned codes - no vocabulary invented).
    assert body["skips"] == [
        {"relation_type": "STRUCTURE_SIMILARITY", "reason": "no_usable_signals"}
    ]
    assert len(handler_calls) == 1
    assert len(factory_calls) == 1
    assert _relation_count(session_factory) == 3


# --- 4. honest zero-row state (skips-only is a 200 state) ----------------------


def test_trigger_zero_row_honest_state(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Comparable runs WITHOUT facts/evidence: every dimension skips
    # honestly (TECH_STACK/STRUCTURE no_present_facts; PURPOSE
    # no_citable_evidence - the grounding precondition fails before any
    # LLM call). 200 + empty relations + the three pinned skips
    # verbatim (completion criterion 4 - deferral is a state, not an
    # error); zero rows; the client is constructed but never used.
    _seed_repository(session_factory, 10, full_name="octocat/alpha")
    _seed_repository(session_factory, 11, full_name="octocat/beta")
    _seed_run(session_factory, 1, REPO_A, started_at=T_JAN)
    _seed_run(session_factory, 2, REPO_B, started_at=T_FEB)
    client = _make_client(session_factory, tmp_path)
    factory_calls, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = _trigger(client, REPO_A, REPO_B)
    body = response.json()

    assert response.status_code == 200
    assert body["relations"] == []
    assert body["skips"] == [
        {"relation_type": "TECH_STACK_SIMILARITY", "reason": "no_present_facts"},
        {"relation_type": "STRUCTURE_SIMILARITY", "reason": "no_present_facts"},
        {"relation_type": "PURPOSE_SIMILARITY", "reason": "no_citable_evidence"},
    ]
    assert handler_calls == []  # no LLM call - grounding precondition
    assert len(factory_calls) == 1  # client constructed, never used
    assert _relation_count(session_factory) == 0


# --- 5. the list route ----------------------------------------------------------


def test_list_empty_without_runs(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
) -> None:
    # Both repositories exist but carry no comparable run -> the
    # honest empty envelope (no pair key - not a 404/409; criterion 4
    # "no comparison data yet").
    _seed_repository(session_factory, 10, full_name="octocat/alpha")
    _seed_repository(session_factory, 11, full_name="octocat/beta")
    client = _make_client(session_factory, tmp_path)

    response = _list(client, REPO_A, REPO_B)

    assert response.status_code == 200
    assert response.json() == {"items": [], "count": 0}


def test_list_after_trigger_returns_pair_rows(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The trigger's rows are observable through the list endpoint (the
    # same pair; id sets match - the list order is (created_at, id)
    # ascending while the trigger order is the save order).
    _seed_comparable_pair(session_factory)
    client = _make_client(session_factory, tmp_path)
    _patch_llm_factory(monkeypatch, _completion_handler)

    triggered = _trigger(client, REPO_A, REPO_B).json()
    listed = _list(client, REPO_A, REPO_B).json()

    assert listed["count"] == 3
    assert {row["id"] for row in listed["items"]} == {
        row["id"] for row in triggered["relations"]
    }
    for row in listed["items"]:
        assert row["source_analysis_run_id"] == str(RUN_A)
        assert row["target_analysis_run_id"] == str(RUN_B)


def test_list_swap_order_identical(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Order-agnostic reads (ruling: a read must not depend on
    # write-order discipline): swapping the query ids yields the
    # identical rows in the identical order.
    _seed_comparable_pair(session_factory)
    client = _make_client(session_factory, tmp_path)
    _patch_llm_factory(monkeypatch, _completion_handler)
    _trigger(client, REPO_A, REPO_B)

    forward = _list(client, REPO_A, REPO_B)
    swapped = _list(client, REPO_B, REPO_A)

    assert forward.status_code == 200
    assert swapped.status_code == 200
    assert swapped.json() == forward.json()


def test_list_unknown_repository_returns_404(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
) -> None:
    # Either side missing -> 404 (the trigger mirror - existence
    # checked BEFORE run resolution; the same opaque fixed message).
    _seed_repository(session_factory, 11, full_name="octocat/beta")
    client = _make_client(session_factory, tmp_path)

    response = _list(client, uuid.UUID(int=99), REPO_B)

    assert response.status_code == 404
    assert response.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}


def test_list_malformed_query_returns_422(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
) -> None:
    # The query validation tier: a malformed uuid query parameter is
    # FastAPI's standard 422 (the body/query asymmetry with the opaque
    # path ids is the established convention).
    client = _make_client(session_factory, tmp_path)

    response = _list(client, "not-a-uuid", REPO_B)

    assert response.status_code == 422


def test_list_resolves_latest_run_old_pair_falls_off(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The latest-run resolution defines "the current comparison": after
    # a newer SUCCEEDED run on side A, the list resolves the NEW run
    # pair - the old pair's rows stay in the database (append-only, no
    # deletion) but fall off this surface naturally (the module
    # docstring record; a re-trigger compares the new pair).
    _seed_comparable_pair(session_factory)
    client = _make_client(session_factory, tmp_path)
    _patch_llm_factory(monkeypatch, _completion_handler)
    assert _trigger(client, REPO_A, REPO_B).status_code == 200

    # A newer SUCCEEDED run for repository A (T_MAR > T_JAN).
    _seed_run(session_factory, 3, REPO_A, started_at=T_MAR)

    listed = _list(client, REPO_A, REPO_B).json()
    assert listed == {"items": [], "count": 0}  # new pair - no rows yet
    assert _relation_count(session_factory) == 3  # old rows persist


def test_list_excludes_failed_run(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The ruling mirror pin: a NEWER FAILED run is excluded from
    # comparability - the list still resolves the older SUCCEEDED run
    # and returns the existing pair's rows.
    _seed_comparable_pair(session_factory)
    client = _make_client(session_factory, tmp_path)
    _patch_llm_factory(monkeypatch, _completion_handler)
    assert _trigger(client, REPO_A, REPO_B).status_code == 200

    # A newer FAILED run for repository A (no grounding guarantee).
    _seed_run(session_factory, 3, REPO_A, status="FAILED", started_at=T_MAR)

    listed = _list(client, REPO_A, REPO_B).json()
    assert listed["count"] == 3  # RUN_A still resolves (FAILED excluded)


def test_list_partially_succeeded_run_comparable(
    session_factory: sessionmaker[Session], tmp_path: Path
) -> None:
    # The ruling mirror pin: PARTIALLY_SUCCEEDED is comparable and the
    # LATEST comparable run wins - side A's newer PARTIALLY_SUCCEEDED
    # run (T_FEB > T_JAN) is the resolved side; the rows seeded for
    # that pair (canonical order: run 2 <= run 3) are returned.
    _seed_repository(session_factory, 10, full_name="octocat/alpha")
    _seed_repository(session_factory, 11, full_name="octocat/beta")
    _seed_run(session_factory, 1, REPO_A, started_at=T_JAN)
    run_ap = _seed_run(
        session_factory, 3, REPO_A, status="PARTIALLY_SUCCEEDED", started_at=T_FEB
    )
    _seed_run(session_factory, 2, REPO_B, started_at=T_FEB)
    _seed_relation(
        session_factory,
        source_id=RUN_B,  # canonical: str(RUN_B) <= str(run_ap)
        target_id=run_ap,
        relation_type="TECH_STACK_SIMILARITY",
        score=42,
    )
    client = _make_client(session_factory, tmp_path)

    listed = _list(client, REPO_A, REPO_B).json()

    assert listed["count"] == 1
    row = listed["items"][0]
    assert row["relation_type"] == "TECH_STACK_SIMILARITY"
    assert row["similarity_score"] == 42
    assert row["source_analysis_run_id"] == str(RUN_B)
    assert row["target_analysis_run_id"] == str(run_ap)


# --- 6. vocabulary + surface pins ------------------------------------------------


def test_relation_type_literal_mirror_pins_domain_vocabulary() -> None:
    # The P7-1 W-4 drift convention: the API Literal mirror equals the
    # domain constant exactly (a domain vocabulary change fails here).
    assert set(get_args(RelationTypeLiteral)) == RELATION_TYPES


def test_route_surface_count(
    session_factory: sessionmaker[Session], tmp_path: Path
) -> None:
    # The surface growth pin: 18 route decorators before P8-5 + 2
    # (POST /comparisons + GET /comparisons) = 20 operations in the
    # OpenAPI surface (FastAPI 0.168 wraps included routers, so the
    # public openapi() operation count is the stable surface probe -
    # the APIRoute instances live behind _IncludedRouter internals).
    application = _build_app(
        session_factory, _comparison_settings(tmp_path, llm_enabled=True)
    )
    paths = application.openapi()["paths"]
    operations = sum(len(methods) for methods in paths.values())
    assert operations == 20
    # The comparison path carries both methods (the pair resource).
    assert set(paths["/comparisons"]) == {"post", "get"}
