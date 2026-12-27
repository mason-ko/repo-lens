"""Evaluation re-evaluation orchestration tests (Phase 5-5).

Covers the design-contract test list for ``reevaluate_repository``: the
happy path (fresh run -> evaluation rows -> prompt_version +
model_identifier recorded -> run returned), append-only history (existing
runs and their rows never modified — ARCHITECTURE section 7), the FAILED
run skip (no grounding, no evaluation attempt), the unwrapped
``EvaluationExecutionError`` propagation (honest "no evaluation": zero
rows + NULL version columns), the PARTIALLY_SUCCEEDED evaluation with
available grounding, the empty-evidence skip, the ``model_identifier``
getattr fallback (MagicMock spec clients expose no instance attributes),
and the logging prohibitions (run id/status/reason only — no repository
content, P3-4 convention).

Unit-test centric per the task: ``run_analysis`` is monkeypatched through
the module-attribute seam (the P3-3/P3-4 pattern — the fake seeds the new
run's facts/evidence rows so the real orchestration steps 3-6 run against
a database); the real pipeline re-execution is already verified by the
P3-4 integration tests. The LLM client follows the P5-4 MagicMock
convention (``MagicMock(spec=OpenAIClient)`` — no real endpoint calls).
Domain rows live in an isolated SQLite database (tmp_path per test — the
real ``repository_intelligence.db`` is never touched).
"""

import json
import logging
import uuid
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.evaluation import PROMPT_VERSION
from app.application.evaluation.execution import EvaluationExecutionError
from app.application.services import evaluation_orchestration
from app.application.services.evaluation_orchestration import (
    ReevaluationError,
    reevaluate_repository,
)
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.evaluation.models import Evaluation
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory
from app.infrastructure.llm import ChatCompletionResponse, LLMAdapterError, OpenAIClient

# A distinctive marker placed in repository/evidence content: it must
# never reach the logs or exception messages (P3-4 convention).
CONTENT_LEAK_MARKER = "REPOLENS_LOG_LEAK_MARKER_9f3a"

# Deterministic evidence id so the mocked LLM payload can cite it.
EVIDENCE_ID = uuid.UUID(int=7)


# --- fixtures / helpers -------------------------------------------------------


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'evaluation_orchestration_test.db').as_posix()}"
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


@pytest.fixture
def repository_id(session_factory: sessionmaker[Session]) -> uuid.UUID:
    """A persisted Repository row; its description carries the leak marker."""
    with session_factory() as session:
        repository = Repository(
            provider="GITHUB",
            external_id="123456789",
            full_name="octocat/hello-world",
            name="hello-world",
            description=f"A synthetic test repository {CONTENT_LEAK_MARKER}",
            visibility="PUBLIC",
            html_url="https://github.com/octocat/hello-world",
            clone_url="https://github.com/octocat/hello-world.git",
        )
        session.add(repository)
        session.commit()
        return repository.id


def _settings(tmp_path: Path) -> Settings:
    # run_analysis is faked, so the workspace is never resolved; the
    # P3-4 test settings shape is kept for consistency.
    return Settings(
        database_url="sqlite://",
        repository_workspace=str(tmp_path / "workspace"),
    )


def _fake_run_analysis(
    *,
    status: str = "SUCCEEDED",
    with_facts: bool = True,
    with_evidence: bool = True,
) -> Callable[..., AnalysisRun]:
    """A stand-in for P3-4 ``run_analysis`` that seeds the new run's rows.

    Creates the run (RUNNING -> ``status``), the fact rows, and the
    evidence row (deterministic ``EVIDENCE_ID``; its observation carries
    the leak marker) with per-call commits, mirroring the real helper's
    observable contract (a refreshed run object is returned).
    """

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
        if with_facts:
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
        if with_evidence:
            session.add(
                Evidence(
                    id=EVIDENCE_ID,
                    analysis_run_id=run.id,
                    repository_id=repository_id,
                    category="structure",
                    source_type="STATIC_ANALYSIS",
                    observation=f"directories: 10 (empty: 2) {CONTENT_LEAK_MARKER}",
                )
            )
        session.commit()
        run.status = status
        session.commit()
        session.refresh(run)
        return run

    return fake


def _payload(**overrides: object) -> str:
    """A valid one-criterion EvaluationResult JSON citing ``EVIDENCE_ID``."""
    criterion: dict[str, object] = {
        "criterion": "technical_depth",
        "score": 80,
        "reasoning": "Grounded in the collected evidence.",
        "evidence_ids": [str(EVIDENCE_ID)],
        "confidence_label": "medium",
        "limitations": ["shallow scan"],
        "missing_information": ["no coverage data"],
    }
    criterion.update(overrides)
    return json.dumps({"evaluations": [criterion]})


def _llm_client(
    *, model: str | None = "stub-model", error: Exception | None = None
) -> MagicMock:
    """A mocked ``OpenAIClient`` (P5-4 convention — no real endpoint calls).

    ``model=None`` leaves the spec mock without a ``model`` attribute
    (plain ``spec`` raises AttributeError on getting non-spec attributes;
    setting an allowed one works — verified empirically), exercising the
    orchestration's getattr fallback.
    """
    client = MagicMock(spec=OpenAIClient)
    if error is not None:
        client.chat_completion.side_effect = error
    else:
        client.chat_completion.return_value = ChatCompletionResponse(
            content=_payload(),
            model="stub-model",
            finish_reason="stop",
            usage=None,
        )
    if model is not None:
        client.model = model
    return client


def _evaluation_rows(session: Session, run_id: uuid.UUID) -> list[Evaluation]:
    return list(
        session.scalars(select(Evaluation).where(Evaluation.analysis_run_id == run_id))
    )


# --- happy path and version recording (contract test 8) ------------------------


def test_reevaluate_repository_persists_evaluation(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # Fresh run -> loaded facts/evidence -> real execute_evaluation with
    # the mocked client -> rows + prompt_version + model_identifier in one
    # commit -> the refreshed run is returned.
    monkeypatch.setattr(evaluation_orchestration, "run_analysis", _fake_run_analysis())
    client = _llm_client()

    with session_factory() as session:
        returned = reevaluate_repository(
            session, _settings(tmp_path), repository_id, client
        )
        returned_id = returned.id

    client.chat_completion.assert_called_once()
    with session_factory() as session:
        run = session.get(AnalysisRun, returned_id)
        assert run is not None
        assert run.status == "SUCCEEDED"
        # prompt_version: set in memory by execute_evaluation, committed
        # by save_evaluation_result; model_identifier: recorded here.
        assert run.prompt_version == PROMPT_VERSION
        assert run.model_identifier == "stub-model"

        rows = _evaluation_rows(session, returned_id)
        assert len(rows) == 1
        row = rows[0]
        assert row.criterion == "technical_depth"
        assert row.score == 80
        assert row.grade is None
        assert row.confidence_label == "MEDIUM"
        assert row.evidence_ids_json == [str(EVIDENCE_ID)]
        assert row.limitations_json == ["shallow scan"]
        assert row.missing_information_json == ["no coverage data"]


# --- append-only history (contract test 9) -------------------------------------


def test_reevaluate_repository_never_modifies_existing_runs(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # ARCHITECTURE section 7: re-evaluation creates a new run; an earlier
    # run's state and rows stay exactly as they were.
    old_completed = datetime(2026, 12, 1, 10, 0, 0)
    with session_factory() as session:
        old_run = AnalysisRun(
            repository_id=repository_id,
            status="SUCCEEDED",
            analyzer_version="0.9.0",
            evaluation_schema_version="1",
            prompt_version="old-prompt",
            model_identifier="old-model",
            completed_at=old_completed,
        )
        session.add(old_run)
        session.commit()
        session.refresh(old_run)
        old_run_id = old_run.id
        session.add(
            Evaluation(
                id=uuid.UUID(int=99),
                analysis_run_id=old_run_id,
                criterion="old_criterion",
                score=50,
                reasoning="old reasoning",
                confidence_label="LOW",
                evidence_ids_json=[str(uuid.uuid4())],
                limitations_json=[],
                missing_information_json=[],
                created_at=datetime(2026, 12, 1, 11, 0, 0),
            )
        )
        session.commit()

    monkeypatch.setattr(evaluation_orchestration, "run_analysis", _fake_run_analysis())
    client = _llm_client()
    with session_factory() as session:
        returned = reevaluate_repository(
            session, _settings(tmp_path), repository_id, client
        )
        returned_id = returned.id

    assert returned_id != old_run_id
    with session_factory() as session:
        old = session.get(AnalysisRun, old_run_id)
        assert old is not None
        assert old.status == "SUCCEEDED"
        assert old.analyzer_version == "0.9.0"
        assert old.prompt_version == "old-prompt"
        assert old.model_identifier == "old-model"
        assert old.completed_at == old_completed
        old_rows = _evaluation_rows(session, old_run_id)
        assert [row.criterion for row in old_rows] == ["old_criterion"]
        assert old_rows[0].score == 50
        # The new run carries its own rows (append-only history).
        assert [row.criterion for row in _evaluation_rows(session, returned_id)] == [
            "technical_depth"
        ]


# --- FAILED run: no grounding, no evaluation (contract test 10) ----------------


def test_reevaluate_repository_failed_run_skips_evaluation(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # A FAILED analysis has no grounding: evaluation is never attempted
    # (honesty — the run is returned as-is), zero rows, NULL versions.
    monkeypatch.setattr(
        evaluation_orchestration,
        "run_analysis",
        _fake_run_analysis(status="FAILED", with_facts=False, with_evidence=False),
    )
    execution_spy = MagicMock()
    monkeypatch.setattr(evaluation_orchestration, "execute_evaluation", execution_spy)
    client = _llm_client()

    with session_factory() as session:
        returned = reevaluate_repository(
            session, _settings(tmp_path), repository_id, client
        )
        returned_id = returned.id
        assert returned.status == "FAILED"

    execution_spy.assert_not_called()
    client.chat_completion.assert_not_called()
    with session_factory() as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(Evaluation)
                .where(Evaluation.analysis_run_id == returned_id)
            )
            == 0
        )
        run = session.get(AnalysisRun, returned_id)
        assert run is not None
        assert run.prompt_version is None
        assert run.model_identifier is None


# --- execution failure propagates unwrapped (contract test 11) -----------------


def test_reevaluate_repository_execution_error_propagates(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # EvaluationExecutionError is not swallowed: the run keeps its
    # analysis-phase terminal status and "no evaluation" is recorded
    # honestly (zero rows + NULL prompt_version / model_identifier).
    monkeypatch.setattr(evaluation_orchestration, "run_analysis", _fake_run_analysis())
    client = _llm_client(error=LLMAdapterError("endpoint down"))

    with (
        session_factory() as session,
        pytest.raises(EvaluationExecutionError) as (exc_info),
    ):
        reevaluate_repository(session, _settings(tmp_path), repository_id, client)

    # Exception messages carry fixed text only — no repository content.
    assert CONTENT_LEAK_MARKER not in str(exc_info.value)
    with session_factory() as session:
        runs = list(
            session.scalars(
                select(AnalysisRun).where(AnalysisRun.repository_id == repository_id)
            )
        )
        assert len(runs) == 1
        assert runs[0].status == "SUCCEEDED"
        assert runs[0].prompt_version is None
        assert runs[0].model_identifier is None
        assert session.scalar(select(func.count()).select_from(Evaluation)) == 0


# --- PARTIALLY_SUCCEEDED run (contract test 12) --------------------------------


def test_reevaluate_repository_partially_succeeded_run_is_evaluated(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # A partial run issues available grounding (P3-4): the evaluation
    # runs on it and the run status is never overwritten by evaluation.
    monkeypatch.setattr(
        evaluation_orchestration,
        "run_analysis",
        _fake_run_analysis(status="PARTIALLY_SUCCEEDED"),
    )
    client = _llm_client()

    with session_factory() as session:
        returned = reevaluate_repository(
            session, _settings(tmp_path), repository_id, client
        )
        returned_id = returned.id

    assert returned.status == "PARTIALLY_SUCCEEDED"
    with session_factory() as session:
        run = session.get(AnalysisRun, returned_id)
        assert run is not None
        assert run.prompt_version == PROMPT_VERSION
        assert len(_evaluation_rows(session, returned_id)) == 1


# --- empty evidence: unexpected shape, honest skip (contract test 13) ----------


def test_reevaluate_repository_without_evidence_skips_evaluation(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # A non-FAILED run without evidence is an unexpected shape: the
    # context builder would reject empty evidence, so the orchestration
    # skips the evaluation (warning, run id only) and returns the run.
    monkeypatch.setattr(
        evaluation_orchestration,
        "run_analysis",
        _fake_run_analysis(with_evidence=False),
    )
    execution_spy = MagicMock()
    monkeypatch.setattr(evaluation_orchestration, "execute_evaluation", execution_spy)
    client = _llm_client()

    with session_factory() as session:
        returned = reevaluate_repository(
            session, _settings(tmp_path), repository_id, client
        )
        returned_id = returned.id

    execution_spy.assert_not_called()
    assert returned.status == "SUCCEEDED"
    with session_factory() as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(Evaluation)
                .where(Evaluation.analysis_run_id == returned_id)
            )
            == 0
        )


# --- model_identifier getattr fallback (contract test 14) ----------------------


def test_reevaluate_repository_model_identifier_falls_back_to_null(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # MagicMock(spec=OpenAIClient) exposes no instance attributes:
    # getattr(llm_client, "model", None) -> None -> NULL column, while
    # the evaluation itself still succeeds and records prompt_version.
    monkeypatch.setattr(evaluation_orchestration, "run_analysis", _fake_run_analysis())
    client = _llm_client(model=None)

    with session_factory() as session:
        returned = reevaluate_repository(
            session, _settings(tmp_path), repository_id, client
        )
        returned_id = returned.id

    with session_factory() as session:
        run = session.get(AnalysisRun, returned_id)
        assert run is not None
        assert run.model_identifier is None
        assert run.prompt_version == PROMPT_VERSION
        assert len(_evaluation_rows(session, returned_id)) == 1


# --- logging prohibitions (contract test 15) -----------------------------------


def test_reevaluate_repository_logs_carry_no_repository_content(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The marker sits in the repository description and the evidence
    # observation; the logs must carry run id/status/reason only
    # (P3-4 convention — no repository content, no tokens).
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(evaluation_orchestration, "run_analysis", _fake_run_analysis())
    client = _llm_client()

    with session_factory() as session:
        reevaluate_repository(session, _settings(tmp_path), repository_id, client)

    assert CONTENT_LEAK_MARKER not in caplog.text
    assert "octocat/hello-world" not in caplog.text
    # The happy-path log records the run id and the persisted count.
    assert "reevaluation persisted" in caplog.text


def test_reevaluate_repository_persistence_failure_wrapped(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # ReevaluationError wraps only save failures (integrity violations
    # etc.), chaining the original; the session stays usable (rollback)
    # and the run keeps its honest "no evaluation" shape.
    monkeypatch.setattr(evaluation_orchestration, "run_analysis", _fake_run_analysis())

    def boom(*_args: object, **_kwargs: object) -> list[Evaluation]:
        raise RuntimeError("database is locked")

    monkeypatch.setattr(evaluation_orchestration, "save_evaluation_result", boom)
    client = _llm_client()

    with session_factory() as session:
        with pytest.raises(ReevaluationError) as exc_info:
            reevaluate_repository(session, _settings(tmp_path), repository_id, client)
        assert isinstance(exc_info.value.__cause__, RuntimeError)
        # Rollback happened: the session is usable and the run row keeps
        # the analysis-phase state with no evaluation recorded.
        run = session.scalar(
            select(AnalysisRun).where(AnalysisRun.repository_id == repository_id)
        )
        assert run is not None
        assert run.status == "SUCCEEDED"
        assert run.prompt_version is None
        assert session.scalar(select(func.count()).select_from(Evaluation)) == 0
