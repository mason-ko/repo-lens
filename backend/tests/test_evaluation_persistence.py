"""Evaluation persistence helper tests (Phase 5-5).

Covers the P5-5 acceptance criteria for ``evaluation_persistence``:
``save_evaluation_result`` (one row per item with the column mapping —
score/grade NULL semantics, confidence uppercasing, JSON lists; the
run ``prompt_version``/``model_identifier`` version recording of
ARCHITECTURE section 7; the deferred-judgement NULL score; the
defensive empty-list fast-fail; the confidence-label guard) and
``list_evaluations`` (``created_at`` ascending with the deterministic
id tie-break, run isolation). Per-call commit is proven by re-querying
from a fresh session (the P1-1/P3-1/P4-1 convention). Foreign-key
rejection uses the per-engine SQLite ``PRAGMA foreign_keys=ON``
convention (P3-1; the production engine does not set it — recorded
limitation).

Task constraint: tests use temporary/isolated databases only — the real
``repository_intelligence.db`` is never touched by a fixture.
"""

import uuid
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.evaluation import PROMPT_VERSION
from app.application.evaluation.schemas import EvaluationCriterion, EvaluationResult
from app.application.services.evaluation_persistence import (
    list_evaluations,
    save_evaluation_result,
)
from app.domain.analysis.models import AnalysisRun
from app.domain.evaluation.models import (
    EVALUATION_CONFIDENCE_LABELS,
    Evaluation,
    validate_confidence_label,
)
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'evaluation_persistence_test.db').as_posix()}"
    engine = build_engine(url)
    event.listen(engine, "connect", _enable_sqlite_fks)
    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> sessionmaker[Session]:
    """Session factory bound to the isolated engine."""
    return build_session_factory(engine)


@pytest.fixture
def repository_id(session_factory: sessionmaker[Session]) -> uuid.UUID:
    """A persisted Repository row (foreign-key target for the run)."""
    with session_factory() as session:
        repository = Repository(
            provider="GITHUB",
            external_id="123456789",
            full_name="octocat/hello-world",
            name="hello-world",
            visibility="PUBLIC",
            html_url="https://github.com/octocat/hello-world",
            clone_url="https://github.com/octocat/hello-world.git",
        )
        session.add(repository)
        session.commit()
        return repository.id


@pytest.fixture
def analysis_run(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> AnalysisRun:
    """A persisted AnalysisRun (detached after the fixture session closes)."""
    with session_factory() as session:
        run = AnalysisRun(
            repository_id=repository_id,
            status="SUCCEEDED",
            analyzer_version="1.0.0",
            evaluation_schema_version="1",
        )
        session.add(run)
        session.commit()
        # commit expires the instance; refresh reloads the attributes while
        # the session is still open, so the detached object stays usable.
        session.refresh(run)
        return run


def _criterion(**overrides: object) -> EvaluationCriterion:
    """A valid criterion; ``overrides`` replace payload fields (P5-4 convention)."""
    payload: dict[str, object] = {
        "criterion": "technical_depth",
        "score": 70,
        "reasoning": "Grounded in the collected evidence.",
        "evidence_ids": [str(uuid.uuid4())],
        "confidence_label": "medium",
    }
    payload.update(overrides)
    return EvaluationCriterion(**payload)


# --- save_evaluation_result ---------------------------------------------------


def test_save_evaluation_result_persists_one_row_per_item(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # One row per criterion with the full column mapping; the per-call
    # commit is proven by a fresh-session re-query.
    first_evidence_id = str(uuid.uuid4())
    second_evidence_id = str(uuid.uuid4())
    result = EvaluationResult(
        evaluations=[
            _criterion(
                criterion="technical_depth",
                score=80,
                confidence_label="medium",
                evidence_ids=[first_evidence_id],
                limitations=["shallow scan"],
            ),
            _criterion(
                criterion="documentation",
                score=None,
                confidence_label="high",
                evidence_ids=[second_evidence_id],
                missing_information=["no coverage data"],
            ),
        ]
    )
    run_id = analysis_run.id

    with session_factory() as session:
        rows = save_evaluation_result(session, analysis_run, result)
        assert len(rows) == 2
        row_ids = [row.id for row in rows]

    with session_factory() as session:
        stored = [session.get(Evaluation, row_id) for row_id in row_ids]
        assert all(stored)
        first, second = stored
        assert first.analysis_run_id == run_id
        assert first.criterion == "technical_depth"
        assert first.score == 80
        assert first.grade is None  # R4: MVP never produces a grade.
        assert first.reasoning == "Grounded in the collected evidence."
        # P5-3 lowercase -> DATA_MODEL uppercase (DATA_MODEL :97).
        assert first.confidence_label == "MEDIUM"
        assert first.evidence_ids_json == [first_evidence_id]
        assert first.limitations_json == ["shallow scan"]
        assert first.missing_information_json == []
        assert first.created_at is not None

        assert second.analysis_run_id == run_id
        assert second.criterion == "documentation"
        assert second.score is None  # deferred judgement — not zero.
        assert second.confidence_label == "HIGH"
        assert second.evidence_ids_json == [second_evidence_id]
        assert second.missing_information_json == ["no coverage data"]

        assert session.scalar(select(func.count()).select_from(Evaluation)) == 2


def test_save_evaluation_result_records_run_version_fields(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # ARCHITECTURE section 7 provenance: prompt_version is whatever
    # execute_evaluation (P5-4) set in memory on success — the save
    # commit persists it; model_identifier is recorded when given. The
    # run must be attached to the saving session (the real flow passes
    # the run_analysis-returned run of the same session).
    run_id = analysis_run.id
    result = EvaluationResult(evaluations=[_criterion()])

    with session_factory() as session:
        run = session.get(AnalysisRun, run_id)
        assert run is not None
        run.prompt_version = PROMPT_VERSION  # as execute_evaluation does
        save_evaluation_result(session, run, result, model_identifier="stub-model")

    with session_factory() as session:
        run = session.get(AnalysisRun, run_id)
        assert run.prompt_version == PROMPT_VERSION
        assert run.model_identifier == "stub-model"


def test_save_evaluation_result_model_identifier_optional(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # Without a model identifier the run column stays NULL (the getattr
    # fallback of the orchestration passes None when the client exposes
    # no model attribute).
    run_id = analysis_run.id
    result = EvaluationResult(evaluations=[_criterion()])

    with session_factory() as session:
        save_evaluation_result(session, analysis_run, result)

    with session_factory() as session:
        run = session.get(AnalysisRun, run_id)
        assert run.model_identifier is None


def test_save_evaluation_result_deferred_judgement_score_is_null(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # DATA_MODEL :102: NULL means unevaluable (deferred), never 0.
    result = EvaluationResult(evaluations=[_criterion(score=None)])
    run_id = analysis_run.id

    with session_factory() as session:
        save_evaluation_result(session, analysis_run, result)

    with session_factory() as session:
        row = session.scalar(
            select(Evaluation).where(Evaluation.analysis_run_id == run_id)
        )
        assert row is not None
        assert row.score is None
        assert row.score != 0


def test_save_evaluation_result_empty_evaluations_fast_fails(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # Impossible per the P5-3 schema (evaluations_not_empty, >= 1);
    # model_construct bypasses validation to exercise the defensive
    # guard — fast-fail before any DB touch.
    result = EvaluationResult.model_construct(evaluations=[])
    with session_factory() as session:
        with pytest.raises(ValueError, match="no evaluation items"):
            save_evaluation_result(session, analysis_run, result)
        assert session.scalar(select(func.count()).select_from(Evaluation)) == 0


def test_save_evaluation_result_rejects_unknown_confidence_label(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # The Pydantic Literal makes an invalid label unreachable through
    # the sanctioned path; model_construct bypasses validation to
    # exercise the app-layer guard (fast-fail, no DB touch).
    item = EvaluationCriterion.model_construct(
        criterion="technical_depth",
        score=None,
        reasoning="Grounded in the collected evidence.",
        evidence_ids=[str(uuid.uuid4())],
        confidence_label="bogus",
        limitations=[],
        missing_information=[],
    )
    result = EvaluationResult.model_construct(evaluations=[item])
    with session_factory() as session:
        with pytest.raises(ValueError, match="unknown confidence label"):
            save_evaluation_result(session, analysis_run, result)
        assert session.scalar(select(func.count()).select_from(Evaluation)) == 0


# --- list_evaluations ----------------------------------------------------------


def test_list_evaluations_created_at_order_and_run_isolation(
    session_factory: sessionmaker[Session],
    analysis_run: AnalysisRun,
    repository_id: uuid.UUID,
) -> None:
    # Rows are inserted directly with explicit created_at/id to pin the
    # (created_at, id) ordering (save_evaluation_result uses one clock
    # reading per call); run B's rows must never mix into run A's listing.
    run_a_id = analysis_run.id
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

        morning = datetime(2026, 12, 27, 9, 0, 0)
        late_morning = datetime(2026, 12, 27, 10, 0, 0)
        tied = datetime(2026, 12, 27, 11, 0, 0)
        session.add_all(
            [
                Evaluation(
                    id=uuid.UUID(int=2),
                    analysis_run_id=run_a_id,
                    criterion="late item",
                    score=None,
                    reasoning="second",
                    confidence_label="LOW",
                    evidence_ids_json=["evidence-a"],
                    limitations_json=[],
                    missing_information_json=None,
                    created_at=late_morning,
                ),
                Evaluation(
                    id=uuid.UUID(int=1),
                    analysis_run_id=run_a_id,
                    criterion="early item",
                    score=50,
                    reasoning="first",
                    confidence_label="HIGH",
                    evidence_ids_json=["evidence-a"],
                    limitations_json=[],
                    missing_information_json=[],
                    created_at=morning,
                ),
                Evaluation(
                    id=uuid.UUID(int=10),
                    analysis_run_id=run_a_id,
                    criterion="tie low id",
                    score=None,
                    reasoning="tie",
                    confidence_label="MEDIUM",
                    evidence_ids_json=["evidence-a"],
                    limitations_json=[],
                    missing_information_json=[],
                    created_at=tied,
                ),
                Evaluation(
                    id=uuid.UUID(int=20),
                    analysis_run_id=run_a_id,
                    criterion="tie high id",
                    score=None,
                    reasoning="tie",
                    confidence_label="MEDIUM",
                    evidence_ids_json=["evidence-a"],
                    limitations_json=[],
                    missing_information_json=[],
                    created_at=tied,
                ),
                Evaluation(
                    id=uuid.UUID(int=3),
                    analysis_run_id=run_b_id,
                    criterion="other run",
                    score=60,
                    reasoning="run b",
                    confidence_label="LOW",
                    evidence_ids_json=["evidence-b"],
                    limitations_json=[],
                    missing_information_json=[],
                    created_at=morning,
                ),
            ]
        )
        session.commit()

    with session_factory() as session:
        rows_a = list_evaluations(session, run_a_id)
        # created_at ascending; the tie at 11:00 breaks by id (10 < 20).
        assert [row.id for row in rows_a] == [
            uuid.UUID(int=1),
            uuid.UUID(int=2),
            uuid.UUID(int=10),
            uuid.UUID(int=20),
        ]
        # Run scoping: run B's row never mixes in.
        assert all(row.analysis_run_id == run_a_id for row in rows_a)


# --- domain model unit validation ----------------------------------------------


def test_validate_confidence_label_accepts_uppercase_vocabulary() -> None:
    # DATA_MODEL :97 vocabulary (uppercase); the constant is the
    # app-layer authority (no CHECK constraint — generous schema).
    assert EVALUATION_CONFIDENCE_LABELS == frozenset({"HIGH", "MEDIUM", "LOW"})
    for label in sorted(EVALUATION_CONFIDENCE_LABELS):
        validate_confidence_label(label)  # must not raise


def test_validate_confidence_label_rejects_unknown_values() -> None:
    # Lowercase (the P5-3 schema form) is rejected here — the domain
    # vocabulary is uppercase; the save path uppercases before validating.
    for bad in ("high", "medium", "low", "High", "BOGUS", ""):
        with pytest.raises(ValueError, match="unknown confidence label"):
            validate_confidence_label(bad)


def test_evaluation_table_nullability_and_index() -> None:
    # score/grade nullable (R4 + deferred judgement), missing_information
    # nullable (R3), evidence/limitations JSON non-null; the lookup index
    # and the run foreign key exist (Evidence/P4-1 conventions).
    table = Evaluation.__table__
    assert table.name == "evaluations"
    nullable = {column.name for column in table.columns if column.nullable}
    assert {"score", "grade", "missing_information_json"} <= nullable
    assert not {"criterion", "reasoning", "confidence_label"} & nullable
    index_names = {index.name for index in table.indexes}
    assert "ix_evaluations_analysis_run_id" in index_names
    assert any(
        fk.parent.name == "analysis_run_id" and fk.target_fullname == "analysis_runs.id"
        for fk in table.foreign_keys
    )
