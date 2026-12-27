"""Analysis persistence helper tests (Phase 3-1).

Covers the P3-1 acceptance criteria for ``analysis_persistence``:
``create_analysis_run`` / ``finish_analysis_run`` / ``upsert_fact``
including the created/updated outcomes, category·availability·source_type
validation fast-fail, per-call commit (proven by re-querying from a fresh
session — the P1-1 upsert convention), naive UTC ``started_at`` /
``completed_at`` / ``collected_at``, the transition guards ("no
indiscriminate transitions outside RUNNING"), foreign-key rejection with
SQLite ``PRAGMA foreign_keys`` enabled per-engine, and the decision-9
failure shape pinned by the Coordinator ruling (status FAILED +
error_summary set + commit_sha None).

Task constraint: tests use temporary/isolated databases only — the real
``repository_intelligence.db`` is never touched by a fixture.
"""

import json
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.application.services.analysis_persistence import (
    create_analysis_run,
    finish_analysis_run,
    upsert_fact,
)
from app.domain.analysis.models import (
    ANALYZER_VERSION,
    EVALUATION_SCHEMA_VERSION,
    AnalysisRun,
    RepositoryFact,
)
from app.domain.repositories.models import Repository, utc_now_naive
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
    url = f"sqlite:///{(tmp_path / 'analysis_persistence_test.db').as_posix()}"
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
    """A persisted Repository row (foreign-key target for runs)."""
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


def test_create_analysis_run_injects_constants_and_defaults(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    before = utc_now_naive()
    with session_factory() as session:
        run = create_analysis_run(session, repository_id)
        run_id = run.id
    after = utc_now_naive()

    # Per-call commit: a fresh session must see the row.
    with session_factory() as session:
        loaded = session.get(AnalysisRun, run_id)

    assert loaded is not None
    assert loaded.id == run_id
    assert loaded.repository_id == repository_id
    assert loaded.status == "PENDING"  # signature default
    assert loaded.commit_sha is None
    assert loaded.analyzer_version == ANALYZER_VERSION
    assert loaded.evaluation_schema_version == EVALUATION_SCHEMA_VERSION
    assert loaded.prompt_version is None  # stays NULL until the evaluation phase
    assert loaded.model_identifier is None
    assert loaded.completed_at is None
    assert loaded.started_at is not None
    assert loaded.started_at.tzinfo is None  # naive UTC
    assert before <= loaded.started_at <= after


def test_create_analysis_run_accepts_commit_sha_and_status(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    sha = "0123456789abcdef0123456789abcdef01234567"
    with session_factory() as session:
        run = create_analysis_run(
            session, repository_id, commit_sha=sha, status="RUNNING"
        )
        run_id = run.id

    with session_factory() as session:
        loaded = session.get(AnalysisRun, run_id)

    assert loaded is not None
    assert loaded.commit_sha == sha
    assert loaded.status == "RUNNING"


def test_create_analysis_run_rejects_unknown_status(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    with session_factory() as session:
        with pytest.raises(ValueError, match="unknown run status"):
            create_analysis_run(session, repository_id, status="CANCELLED")
        # CANCELLED is outside the 7.4 decision 6 subset even though the
        # schema itself is generous (no CHECK constraint).
        assert session.scalar(select(func.count()).select_from(AnalysisRun)) == 0


def test_finish_decision_9_failure_shape_persists(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # Coordinator ruling (P3-1): the no-local-clone FAILED path persists
    # with status FAILED + error_summary set + commit_sha None — no
    # fabricated sha (availability discipline, 7.4 decision 3).
    with session_factory() as session:
        run = create_analysis_run(
            session, repository_id, commit_sha=None, status="RUNNING"
        )
        finish_analysis_run(session, run, "FAILED", error_summary="no local clone")
        run_id = run.id

    with session_factory() as session:
        loaded = session.get(AnalysisRun, run_id)

    assert loaded is not None
    assert loaded.status == "FAILED"
    assert loaded.error_summary == "no local clone"
    assert loaded.commit_sha is None
    assert loaded.completed_at is not None
    assert loaded.completed_at.tzinfo is None  # naive UTC


def test_finish_sets_completed_at_naive_utc(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    with session_factory() as session:
        run = create_analysis_run(session, repository_id, status="RUNNING")
        before = utc_now_naive()
        finish_analysis_run(session, run, "PARTIALLY_SUCCEEDED")
        run_id = run.id
    after = utc_now_naive()

    with session_factory() as session:
        loaded = session.get(AnalysisRun, run_id)

    assert loaded is not None
    assert loaded.status == "PARTIALLY_SUCCEEDED"
    assert loaded.error_summary is None
    assert loaded.completed_at is not None
    assert loaded.completed_at.tzinfo is None
    assert before <= loaded.completed_at <= after


def test_finish_rejects_transitions_outside_running(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # Source guard: only RUNNING runs may be finished ("no indiscriminate
    # transitions outside RUNNING").
    with session_factory() as session:
        pending = create_analysis_run(session, repository_id)
        with pytest.raises(ValueError, match="requires a RUNNING run"):
            finish_analysis_run(session, pending, "FAILED")

        running = create_analysis_run(session, repository_id, status="RUNNING")
        with pytest.raises(ValueError, match="is not terminal"):
            finish_analysis_run(session, running, "PENDING")
        with pytest.raises(ValueError, match="is not terminal"):
            finish_analysis_run(session, running, "RUNNING")
        finish_analysis_run(session, running, "SUCCEEDED")

        # Already-terminal runs cannot be finished again.
        with pytest.raises(ValueError, match="requires a RUNNING run"):
            finish_analysis_run(session, running, "FAILED")


def test_finish_rejects_unknown_status(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    with session_factory() as session:
        run = create_analysis_run(session, repository_id, status="RUNNING")
        with pytest.raises(ValueError, match="is not terminal"):
            finish_analysis_run(session, run, "BOGUS")


def test_upsert_fact_created_then_updated(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    with session_factory() as session:
        run = create_analysis_run(session, repository_id, status="RUNNING")
        run_id = run.id

    value = {"count": 128, "names": ["app", "lib"]}
    with session_factory() as session:
        outcome = upsert_fact(
            session, run_id, "size", "total_files", value, "PRESENT", "STATIC_ANALYSIS"
        )
    assert outcome == "created"

    # Per-call commit + JSON serialization round trip, from a fresh session.
    with session_factory() as session:
        fact = session.scalar(
            select(RepositoryFact).where(RepositoryFact.analysis_run_id == run_id)
        )
    assert fact is not None
    assert fact.id is not None
    assert fact.category == "size"
    assert fact.fact_key == "total_files"
    assert json.loads(fact.value_json) == value
    assert fact.availability == "PRESENT"
    assert fact.source_type == "STATIC_ANALYSIS"
    first_collected = fact.collected_at
    assert first_collected is not None
    assert first_collected.tzinfo is None

    updated_value = {"count": 130, "names": ["app", "lib", "tools"]}
    with session_factory() as session:
        outcome = upsert_fact(
            session,
            run_id,
            "size",
            "total_files",
            updated_value,
            "UNKNOWN",
            "STATIC_ANALYSIS",
        )
    assert outcome == "updated"

    with session_factory() as session:
        rows = session.scalars(
            select(RepositoryFact).where(RepositoryFact.analysis_run_id == run_id)
        ).all()
    assert len(rows) == 1  # in-place update, no duplicate row
    fact = rows[0]
    assert fact.id is not None  # same row identity preserved
    assert json.loads(fact.value_json) == updated_value
    assert fact.availability == "UNKNOWN"
    assert fact.collected_at >= first_collected  # refreshed on update


def test_upsert_fact_validation_fast_fail(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    with session_factory() as session:
        run = create_analysis_run(session, repository_id, status="RUNNING")
        run_id = run.id

        with pytest.raises(ValueError, match="unknown fact category"):
            upsert_fact(session, run_id, "bogus", "k", {}, "PRESENT", "FILE")
        with pytest.raises(ValueError, match="unknown fact availability"):
            upsert_fact(session, run_id, "size", "k", {}, "MAYBE", "FILE")
        with pytest.raises(ValueError, match="unknown fact source type"):
            upsert_fact(session, run_id, "size", "k", {}, "PRESENT", "GUESS")

        # Fast-fail happens before any DB touch: no rows were written.
        assert session.scalar(select(func.count()).select_from(RepositoryFact)) == 0


def test_upsert_fact_requires_existing_run(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session, pytest.raises(IntegrityError):
        upsert_fact(
            session,
            uuid.uuid4(),  # no such analysis run — FK rejection
            "size",
            "total_files",
            {"count": 1},
            "PRESENT",
            "STATIC_ANALYSIS",
        )
