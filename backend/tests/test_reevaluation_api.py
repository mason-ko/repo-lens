"""Re-evaluation trigger API tests (Phase 7-3).

Covers the P7-3 acceptance criteria against the fixed wire contract
(ruling R-D2; DEVELOPMENT_PLAN Phase 7 task "분석 진행 상태" :191 —
the trigger is a user action; §7.6 decision 1 carryover, decision 11
R5 경계 수렴, decision 12 caller policy):

1. R5 수렴 게이트 (BEFORE client creation / pipeline call):
   ``llm_enabled=False`` -> 409 fixed message (client 미생성: the
   factory is never invoked and the MockTransport handler sees zero
   calls) / ``llm_model=""`` -> 409 fixed message (an empty
   ``model_identifier`` never reaches a run row).
2. Happy path: MockTransport LLM (the P5-1 convention) + the P5-5
   fake ``run_analysis`` seam -> 200 with the full envelope (new run
   SUCCEEDED + prompt_version/model_identifier recorded, evaluation
   count, synthesized recommendation — R-S4.7 "Phase 7 트리거가 합성").
3. A FAILED run (analysis failure) is NOT an error: the REAL pipeline
   (a repository without a local clone — no fake) -> 200 honest state
   (run.status FAILED + count 0 + recommendation null).
4. Repository 404 family: unknown + malformed -> the identical opaque
   fixed message (the service's ``AnalysisRepositoryNotFoundError``
   mapping for the unknown id; the route parse for the malformed).
5. Error mapping: the pipeline failure (the MockTransport 500 flows
   through the REAL ``execute_evaluation`` wrapping -> unwrapped
   ``EvaluationExecutionError``) and the persistence failure
   (``save_evaluation_result`` boom -> ``ReevaluationError``) -> 502 +
   the single fixed message, with the run/evaluation rows observed
   committed through the run-list/evaluations endpoints.
6. The synthesis failure (``generate_recommendation`` save boom ->
   rollback + original re-raise, R-S4.6) -> 502 + the same fixed
   message; the run/evaluations stay validly committed (a trigger
   retry is safe — idempotent; recorded in the report).

Task constraints: no real network/GitHub (every HTTP goes through
``httpx.MockTransport`` with a ``.invalid`` base URL — the P5-1
convention; synthetic API key only); the real
``repository_intelligence.db`` is never touched (tmp_path SQLite);
``run_analysis`` is faked through the P5-5 module-attribute seam where
the real pipeline is not the subject (its re-execution is verified by
the P3-4 integration tests). No repository code execution beyond the
existing analysis pipeline's own file scanning (the FAILED-run test
uses a repository without a local clone — the boundary resolution
fails before any scan).
"""

import json
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.routes import reevaluation as reevaluation_routes
from app.api.routes.analysis import _MSG_REPOSITORY_NOT_FOUND
from app.api.routes.reevaluation import (
    _MSG_LLM_DISABLED,
    _MSG_LLM_MODEL_UNSET,
    _MSG_REEVALUATION_INCOMPLETE,
)
from app.application.evaluation import PROMPT_VERSION
from app.application.services import (
    evaluation_orchestration,
    recommendation_orchestration,
)
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.evidence.models import Evidence
from app.domain.recommendation.models import RECOMMENDED_CATEGORIES
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    get_session,
)
from app.infrastructure.llm.client import OpenAIClient
from app.main import create_app

# Synthetic values only — never a real key (ARCHITECTURE section 10;
# the P5-1 test convention).
FAKE_API_KEY = "sk-fake-reeval-test-key-0123456789abcdef"
# .invalid TLD: MockTransport never resolves it; no real endpoint exists.
BASE_URL = "http://llm.test.invalid/v1"
MODEL = "reeval-test-model"

# Deterministic evidence id so the mocked LLM payload can cite it
# (the P5-5 convention).
EVIDENCE_ID = uuid.UUID(int=7)

# The 9 RecommendationOut fields (DATA_MODEL :104-124 — the P7-2 pin).
_RECOMMENDATION_FIELDS = {
    "id",
    "analysis_run_id",
    "recommended_category",
    "summary",
    "rationale",
    "overall_confidence",
    "evidence_ids",
    "limitations",
    "created_at",
}


# --- fixtures / helpers -------------------------------------------------------


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """Isolated SQLite engine with the declarative schema (P1-1
    convention)."""
    url = f"sqlite:///{(tmp_path / 'reevaluation_api_test.db').as_posix()}"
    engine = build_engine(url)
    Base.metadata.create_all(engine)
    try:
        yield build_session_factory(engine)
    finally:
        engine.dispose()


def _reeval_settings(
    tmp_path: Path, *, llm_enabled: bool, llm_model: str = MODEL
) -> Settings:
    """Settings with every llm field set explicitly (the P5-1
    convention — the machine-local root ``.env`` cannot change test
    outcomes); the workspace points at tmp_path (never resolved:
    ``run_analysis`` is faked or fails at the boundary before workspace
    resolution)."""
    return Settings(
        database_url="sqlite://",  # in-memory; get_session is overridden
        github_token="",  # real .env token blocked
        llm_base_url=BASE_URL,
        llm_model=llm_model,
        llm_api_key=FAKE_API_KEY,  # synthetic — never a real key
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
    """A TestClient over an app with the re-evaluation settings the test
    needs (the gate tests vary ``llm_enabled``/``llm_model``)."""
    settings = _reeval_settings(tmp_path, llm_enabled=llm_enabled, llm_model=llm_model)
    return TestClient(_build_app(session_factory, settings))


def _seed_repository(
    session_factory: sessionmaker[Session],
    *,
    external_id: str = "1",
    full_name: str = "acme/widgets",
) -> uuid.UUID:
    """Seed one repository row; return its id (direct construction —
    the P4-3/P7-1/P7-2 ``_seed_repository`` pattern). ``local_path``
    stays None — the real pipeline's no-clone FAILED shape."""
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
        session.add(repository)
        session.commit()
        return repository.id


def _fake_run_analysis() -> Callable[..., AnalysisRun]:
    """A stand-in for P3-4 ``run_analysis`` through the P5-5
    module-attribute seam (``monkeypatch.setattr(evaluation_orchestration,
    "run_analysis", ...)``): seeds the new run (RUNNING -> SUCCEEDED),
    one fact row, and one evidence row (deterministic ``EVIDENCE_ID`` —
    the payload cites it) with per-call commits, mirroring the real
    helper's observable contract. The real pipeline re-execution is
    verified by the P3-4 integration tests."""

    def fake(
        session: Session, settings: Settings, repository_id: uuid.UUID
    ) -> AnalysisRun:
        run = AnalysisRun(
            repository_id=repository_id,
            status="RUNNING",
            analyzer_version="1.0.0",
            evaluation_schema_version="1",
        )
        session.add(run)
        session.commit()
        session.add(
            RepositoryFact(
                analysis_run_id=run.id,
                category="structure",
                fact_key="structure.directories",
                value_json=json.dumps({"count": 10, "empty_count": 2}),
                availability="PRESENT",
                source_type="STATIC_ANALYSIS",
            )
        )
        session.add(
            Evidence(
                id=EVIDENCE_ID,
                analysis_run_id=run.id,
                repository_id=repository_id,
                category="structure",
                source_type="STATIC_ANALYSIS",
                observation="directories: 10 (empty: 2)",
            )
        )
        session.commit()
        run.status = "SUCCEEDED"
        session.commit()
        session.refresh(run)
        return run

    return fake


def _payload() -> str:
    """A valid one-criterion EvaluationResult JSON citing ``EVIDENCE_ID``
    (the P5-5 payload shape — proven through the real
    ``execute_evaluation``)."""
    criterion: dict[str, object] = {
        "criterion": "technical_depth",
        "score": 80,
        "reasoning": "Grounded in the collected evidence.",
        "evidence_ids": [str(EVIDENCE_ID)],
        "confidence_label": "medium",
        "limitations": ["shallow scan"],
        "missing_information": ["no coverage data"],
    }
    return json.dumps({"evaluations": [criterion]})


def _completion_handler(_request: httpx.Request) -> httpx.Response:
    """A 200 Chat Completions body carrying the valid payload (the P5-1
    response shape)."""
    return httpx.Response(
        200,
        json={
            "id": "chatcmpl-test",
            "model": MODEL,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": _payload()},
                    "finish_reason": "stop",
                }
            ],
            "usage": None,
        },
    )


def _server_error_handler(_request: httpx.Request) -> httpx.Response:
    """A 500 body — ``raise_for_status`` -> ``LLMAdapterError`` -> the
    REAL ``execute_evaluation`` wraps it as ``EvaluationExecutionError``
    (no service mock needed: the failure flows through the real
    pipeline)."""
    return httpx.Response(500, json={"error": "upstream boom"})


def _patch_llm_factory(
    monkeypatch: pytest.MonkeyPatch,
    handler: Callable[[httpx.Request], httpx.Response],
) -> tuple[list[Settings], list[httpx.Request]]:
    """Patch the route module's ``OpenAIClient`` with a factory wiring a
    ``httpx.MockTransport`` (the P5-1 ``make_client`` convention — no
    real endpoint calls). Returns ``(factory_calls, handler_calls)``:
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

    monkeypatch.setattr(reevaluation_routes, "OpenAIClient", factory)
    return factory_calls, handler_calls


# --- 1. R5 수렴 게이트 (ruling R-D2 — before any client/pipeline work) --------


def test_reevaluation_llm_disabled_returns_409(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Gate 1: llm_enabled=False -> 409 + the fixed message BEFORE any
    # client creation or pipeline call (§7.6 decision 12 caller-policy
    # execution point). The factory is never invoked (client 미생성)
    # and the MockTransport handler sees zero calls; no run row exists
    # (the pipeline was never called). The static-analysis path is
    # unaffected (run_analysis stays LLM-independent — P3-4).
    repository_id = _seed_repository(session_factory)
    client = _make_client(session_factory, tmp_path, llm_enabled=False)
    factory_calls, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = client.post(f"/repositories/{repository_id}/reevaluation")

    assert response.status_code == 409
    assert response.json() == {"detail": _MSG_LLM_DISABLED}
    assert factory_calls == []  # client 미생성 — the gate precedes it
    assert handler_calls == []  # MockTransport 호출 0
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AnalysisRun)) == 0


def test_reevaluation_llm_model_unset_returns_409(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Gate 2: llm_enabled=True + llm_model="" (incomplete config) ->
    # 409 + the fixed message — an empty model_identifier is blocked
    # BEFORE it could be recorded on a run row (§7.6 decision 11 R5
    # 경계 수렴). No client, no pipeline call, no run row.
    repository_id = _seed_repository(session_factory)
    client = _make_client(session_factory, tmp_path, llm_model="")
    factory_calls, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = client.post(f"/repositories/{repository_id}/reevaluation")

    assert response.status_code == 409
    assert response.json() == {"detail": _MSG_LLM_MODEL_UNSET}
    assert factory_calls == []
    assert handler_calls == []
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AnalysisRun)) == 0


# --- 2. happy path (MockTransport LLM — the P5-1 convention) ------------------


def test_reevaluation_happy_path(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 200 with the full envelope: the NEW run (SUCCEEDED +
    # prompt_version/model_identifier recorded), the evaluation count
    # (service passthrough), and the synthesized recommendation
    # (R-S4.7 — the trigger composes the idempotent
    # generate_recommendation for the new run; a non-null recommendation
    # proves the synthesis ran — nothing was seeded for the new run).
    repository_id = _seed_repository(session_factory)
    client = _make_client(session_factory, tmp_path)
    monkeypatch.setattr(evaluation_orchestration, "run_analysis", _fake_run_analysis())
    factory_calls, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = client.post(f"/repositories/{repository_id}/reevaluation")
    body = response.json()

    assert response.status_code == 200
    assert set(body) == {"run", "evaluations_count", "recommendation"}
    run = body["run"]
    assert run["status"] == "SUCCEEDED"
    assert run["repository_id"] == str(repository_id)
    assert run["prompt_version"] == PROMPT_VERSION
    assert run["model_identifier"] == MODEL  # getattr(llm_client, "model")
    assert body["evaluations_count"] == 1  # the payload's one criterion
    rec = body["recommendation"]
    assert rec is not None  # synthesis ran on the new run
    assert set(rec) == _RECOMMENDATION_FIELDS
    assert rec["analysis_run_id"] == run["id"]
    assert rec["recommended_category"] in RECOMMENDED_CATEGORIES
    assert rec["overall_confidence"] in ("HIGH", "MEDIUM", "LOW")
    # Exactly one LLM call; the client was constructed exactly once.
    assert len(handler_calls) == 1
    assert len(factory_calls) == 1


# --- 3. FAILED run: honest 200 state (the REAL pipeline) ----------------------


def test_reevaluation_failed_run_returns_honest_state(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A FAILED run (analysis failure) is NOT an error: the REAL pipeline
    # (no run_analysis fake — a repository without a local clone fails
    # the boundary resolution, the P3-4 decision 9 shape) produces the
    # honest 200 state: run.status FAILED + evaluations_count 0 +
    # recommendation null (the P5-5 skip contract — grounding 없는
    # 합성은 정직 skip). The client is constructed (the gate passed)
    # but the LLM is never called (zero handler calls).
    repository_id = _seed_repository(session_factory)  # local_path None
    client = _make_client(session_factory, tmp_path)
    factory_calls, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    response = client.post(f"/repositories/{repository_id}/reevaluation")
    body = response.json()

    assert response.status_code == 200
    assert set(body) == {"run", "evaluations_count", "recommendation"}
    assert body["run"]["status"] == "FAILED"
    assert body["run"]["error_summary"]  # honest FAILED shape (fixed summary)
    assert body["evaluations_count"] == 0
    assert body["recommendation"] is None
    assert handler_calls == []  # no LLM call — no grounding
    assert len(factory_calls) == 1  # client constructed, never used


# --- 4. repository 404 family --------------------------------------------------


def test_reevaluation_repository_404_family(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Unknown + malformed repository_id -> the identical opaque 404
    # (the analysis router's repository message, reused read-only —
    # malformed == unknown). The gate passes (llm enabled): the unknown
    # id reaches the service, which raises
    # AnalysisRepositoryNotFoundError BEFORE run creation (ruling R-D2
    # mapping — no pre-lookup duplicates the service's check); the
    # malformed id short-circuits at the route parse. The LLM is never
    # called and no run row exists.
    client = _make_client(session_factory, tmp_path)
    _, handler_calls = _patch_llm_factory(monkeypatch, _completion_handler)

    unknown = client.post(f"/repositories/{uuid.uuid4()}/reevaluation")
    malformed = client.post("/repositories/not-a-uuid/reevaluation")

    assert unknown.status_code == 404
    assert unknown.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}
    assert malformed.status_code == 404
    assert malformed.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}
    assert handler_calls == []  # no LLM call on either path
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AnalysisRun)) == 0


# --- 5. pipeline error mapping -> 502 (run/평가 row 커밋 유지 관측) ------------


def test_reevaluation_execution_error_returns_502(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The MockTransport 500 flows through the REAL pipeline:
    # raise_for_status -> LLMAdapterError -> execute_evaluation wraps ->
    # EvaluationExecutionError propagates UNWRAPPED (the P5-5 contract)
    # -> 502 + the single fixed message (the internal message is never
    # reflected). The run/evaluation rows stay COMMITTED (honest state
    # — observable through the run-list/evaluations endpoints; only the
    # response reports failure): the run keeps its analysis-phase
    # terminal status with the honest "no evaluation" shape (zero rows
    # + NULL version columns).
    repository_id = _seed_repository(session_factory)
    client = _make_client(session_factory, tmp_path)
    monkeypatch.setattr(evaluation_orchestration, "run_analysis", _fake_run_analysis())
    _, handler_calls = _patch_llm_factory(monkeypatch, _server_error_handler)

    response = client.post(f"/repositories/{repository_id}/reevaluation")

    assert response.status_code == 502
    assert response.json() == {"detail": _MSG_REEVALUATION_INCOMPLETE}
    assert "LLM endpoint" not in response.text  # internal message not reflected
    assert len(handler_calls) == 1  # the LLM call happened (and failed)

    runs_body = client.get(f"/repositories/{repository_id}/analysis-runs").json()
    assert runs_body["count"] == 1
    run = runs_body["items"][0]
    assert run["status"] == "SUCCEEDED"  # analysis-phase terminal kept
    assert run["prompt_version"] is None
    assert run["model_identifier"] is None
    evaluations_body = client.get(f"/analysis-runs/{run['id']}/evaluations").json()
    assert evaluations_body == {"items": [], "count": 0}


def test_reevaluation_persistence_error_returns_502(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A save_evaluation_result failure wraps as ReevaluationError (the
    # original chained; the session rolled back first — the P5-5
    # contract) -> 502 + the SAME single fixed message. The run keeps
    # its committed analysis-phase state with the honest "no
    # evaluation" shape (the in-memory prompt_version was rolled back,
    # never committed).
    repository_id = _seed_repository(session_factory)
    client = _make_client(session_factory, tmp_path)
    monkeypatch.setattr(evaluation_orchestration, "run_analysis", _fake_run_analysis())

    def boom(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("database is locked")

    monkeypatch.setattr(evaluation_orchestration, "save_evaluation_result", boom)
    _patch_llm_factory(monkeypatch, _completion_handler)

    response = client.post(f"/repositories/{repository_id}/reevaluation")

    assert response.status_code == 502
    assert response.json() == {"detail": _MSG_REEVALUATION_INCOMPLETE}
    runs_body = client.get(f"/repositories/{repository_id}/analysis-runs").json()
    assert runs_body["count"] == 1
    run = runs_body["items"][0]
    assert run["status"] == "SUCCEEDED"
    assert run["prompt_version"] is None  # rolled back — never committed
    evaluations_body = client.get(f"/analysis-runs/{run['id']}/evaluations").json()
    assert evaluations_body == {"items": [], "count": 0}


# --- 6. synthesis failure -> 502 (run/평가 유효 커밋; 멱등 재시도 안전) --------


def test_reevaluation_generate_failure_returns_502(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A generate_recommendation save failure rolls back + re-raises the
    # original unwrapped (R-S4.6 — no new exception class) -> 502 + the
    # SAME single fixed message. The injected type is the service's
    # documented caller-handled surface (ValueError — the guard family;
    # IntegrityError — the commit race — maps identically). The
    # run/evaluation rows stay VALIDLY COMMITTED (the evaluation save
    # committed before the synthesis — observable through the endpoints;
    # the recommendation row was not saved). A trigger retry is safe:
    # the synthesis is idempotent (recorded in the Phase 7-3 report).
    repository_id = _seed_repository(session_factory)
    client = _make_client(session_factory, tmp_path)
    monkeypatch.setattr(evaluation_orchestration, "run_analysis", _fake_run_analysis())

    def boom(*_args: object, **_kwargs: object) -> None:
        # Mirrors the save_recommendation guard family (R-S2.2 message).
        raise ValueError("recommendation draft carries no evidence ids")

    monkeypatch.setattr(recommendation_orchestration, "save_recommendation", boom)
    _patch_llm_factory(monkeypatch, _completion_handler)

    response = client.post(f"/repositories/{repository_id}/reevaluation")

    assert response.status_code == 502
    assert response.json() == {"detail": _MSG_REEVALUATION_INCOMPLETE}
    # Run + evaluations validly committed; the recommendation absent.
    runs_body = client.get(f"/repositories/{repository_id}/analysis-runs").json()
    assert runs_body["count"] == 1
    run = runs_body["items"][0]
    assert run["status"] == "SUCCEEDED"
    assert run["prompt_version"] == PROMPT_VERSION  # evaluation committed
    evaluations_body = client.get(f"/analysis-runs/{run['id']}/evaluations").json()
    assert evaluations_body["count"] == 1  # validly committed
    rec_body = client.get(f"/analysis-runs/{run['id']}/recommendation").json()
    assert rec_body == {"recommendation": None}  # save failed — no row
