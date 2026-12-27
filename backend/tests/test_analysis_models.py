"""Analysis domain model tests (Phase 3-1).

Covers the P3-1 acceptance criteria at the model level: table creation via
``Base.metadata.create_all`` on an isolated temporary SQLite database, the
field correspondence with docs/DATA_MODEL.md section 2 (names and
nullability — ``commit_sha`` nullable per the Coordinator ruling, to be
recorded as PROJECT_CONTEXT 7.4 decision 11), unique
``(analysis_run_id, category, fact_key)`` enforcement, foreign-key
rejection (SQLite ``PRAGMA foreign_keys`` enabled per-engine — the
production engine does not set it, recorded limitation), the app-layer
status/category constants (7.4 decisions 6/7/8), and the naive UTC
timestamp convention.

Task constraint: tests use temporary/isolated databases only — the real
``repository_intelligence.db`` is never touched by a fixture.
"""

import uuid
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import event, inspect, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.domain.analysis.models import (
    ANALYZER_VERSION,
    EVALUATION_SCHEMA_VERSION,
    FACT_AVAILABILITY,
    FACT_CATEGORIES,
    FACT_SOURCE_TYPES,
    RUN_STATUSES,
    TERMINAL_RUN_STATUSES,
    AnalysisRun,
    RepositoryFact,
    validate_availability,
    validate_category,
    validate_source_type,
)
from app.domain.repositories.models import Repository, utc_now_naive
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory

# docs/DATA_MODEL.md section 2 AnalysisRun field list (11 fields).
ANALYSIS_RUN_FIELDS = frozenset(
    {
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
)

# docs/DATA_MODEL.md section 2 RepositoryFact field list (8 fields).
REPOSITORY_FACT_FIELDS = frozenset(
    {
        "id",
        "analysis_run_id",
        "category",
        "fact_key",
        "value_json",
        "availability",
        "source_type",
        "collected_at",
    }
)

# Nullable AnalysisRun columns: the four DATA_MODEL-marked fields plus
# commit_sha (Coordinator ruling 2026-12-27 — the PENDING-at-creation and
# decision-9 failure shapes persist without a HEAD sha).
ANALYSIS_RUN_NULLABLE = frozenset(
    {
        "commit_sha",
        "prompt_version",
        "model_identifier",
        "completed_at",
        "error_summary",
    }
)


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'analysis_model_test.db').as_posix()}"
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


def _sample_run(repository_id: uuid.UUID, **overrides: object) -> AnalysisRun:
    values: dict[str, object] = {
        "repository_id": repository_id,
        "status": "RUNNING",
        "commit_sha": None,
        "analyzer_version": ANALYZER_VERSION,
        "evaluation_schema_version": EVALUATION_SCHEMA_VERSION,
    }
    values.update(overrides)
    return AnalysisRun(**values)


def _sample_fact(run_id: uuid.UUID, fact_key: str = "has_readme", **overrides: object):
    values: dict[str, object] = {
        "analysis_run_id": run_id,
        "category": "documentation",
        "fact_key": fact_key,
        "value_json": '{"present": true}',
        "availability": "PRESENT",
        "source_type": "FILE",
    }
    values.update(overrides)
    return RepositoryFact(**values)


def test_columns_match_data_model_section_2(engine: Engine) -> None:
    reflected_runs = {
        column["name"] for column in inspect(engine).get_columns("analysis_runs")
    }
    assert reflected_runs == ANALYSIS_RUN_FIELDS
    assert set(AnalysisRun.__table__.columns.keys()) == ANALYSIS_RUN_FIELDS

    reflected_facts = {
        column["name"] for column in inspect(engine).get_columns("repository_facts")
    }
    assert reflected_facts == REPOSITORY_FACT_FIELDS
    assert set(RepositoryFact.__table__.columns.keys()) == REPOSITORY_FACT_FIELDS


def test_nullability_matches_spec(engine: Engine) -> None:
    run_nullable = {
        column["name"]
        for column in inspect(engine).get_columns("analysis_runs")
        if column["nullable"]
    }
    assert run_nullable == ANALYSIS_RUN_NULLABLE

    fact_nullable = {
        column["name"]
        for column in inspect(engine).get_columns("repository_facts")
        if column["nullable"]
    }
    assert fact_nullable == frozenset()  # every RepositoryFact field is required


def test_unique_run_category_key_rejects_duplicate(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    with session_factory() as session:
        run = _sample_run(repository_id)
        session.add(run)
        session.commit()
        run_id = run.id

    with session_factory() as session:
        session.add(_sample_fact(run_id, fact_key="has_readme"))
        session.commit()
        # Same (analysis_run_id, category, fact_key), different value: the
        # unique constraint must reject the second row (upsert idempotency
        # foundation — the persistence helper updates in place instead).
        session.add(_sample_fact(run_id, fact_key="has_readme", value_json='{"n": 2}'))
        with pytest.raises(IntegrityError):
            session.commit()

    # The same fact_key under a different run or category is a distinct row.
    with session_factory() as session:
        other_run = _sample_run(repository_id, status="SUCCEEDED")
        session.add(other_run)
        session.flush()  # Python-side default assigns the id
        session.add(_sample_fact(other_run.id, fact_key="has_readme"))
        session.add(_sample_fact(run_id, fact_key="license_file", category="manifest"))
        session.commit()  # must not raise


def test_run_requires_existing_repository(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session:
        session.add(_sample_run(uuid.uuid4()))
        with pytest.raises(IntegrityError):
            session.commit()


def test_fact_requires_existing_run(session_factory: sessionmaker[Session]) -> None:
    with session_factory() as session:
        session.add(_sample_fact(uuid.uuid4()))
        with pytest.raises(IntegrityError):
            session.commit()


def test_status_constants_are_the_spec_subset() -> None:
    # PROJECT_CONTEXT 7.4 decision 6: the ARCHITECTURE section 8 enum subset;
    # CANCELLED is unused in the MVP.
    assert RUN_STATUSES == frozenset(
        {"PENDING", "RUNNING", "SUCCEEDED", "PARTIALLY_SUCCEEDED", "FAILED"}
    )
    assert "CANCELLED" not in RUN_STATUSES
    assert TERMINAL_RUN_STATUSES <= RUN_STATUSES
    assert TERMINAL_RUN_STATUSES == frozenset(
        {"SUCCEEDED", "PARTIALLY_SUCCEEDED", "FAILED"}
    )


def test_fact_constants_match_decisions_7_and_8() -> None:
    assert FACT_CATEGORIES == frozenset(
        {
            "structure",
            "languages",
            "manifest",
            "dependencies",
            "documentation",
            "testing",
            "ci",
            "git",
            "size",
        }
    )
    assert FACT_AVAILABILITY == frozenset(
        {"PRESENT", "ABSENT", "UNKNOWN", "NOT_APPLICABLE"}
    )
    assert FACT_SOURCE_TYPES == frozenset(
        {"FILE", "MANIFEST", "GIT_HISTORY", "STATIC_ANALYSIS"}
    )
    assert ANALYZER_VERSION == "1.0.0"
    assert EVALUATION_SCHEMA_VERSION == "1"


def test_validators_accept_spec_values_and_reject_others() -> None:
    validate_category("structure")
    validate_availability("NOT_APPLICABLE")
    validate_source_type("GIT_HISTORY")
    with pytest.raises(ValueError):
        validate_category("bogus")
    with pytest.raises(ValueError):
        validate_availability("MAYBE")
    with pytest.raises(ValueError):
        validate_source_type("GUESS")


def test_round_trip_preserves_all_fields(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    run_id = uuid.uuid4()
    fact_id = uuid.uuid4()
    started = datetime(2026, 12, 27, 10, 0, 0, 123456)
    completed = datetime(2026, 12, 27, 11, 30, 0, 654321)
    collected = datetime(2026, 12, 27, 10, 5, 0, 654321)
    with session_factory() as session:
        session.add(
            AnalysisRun(
                id=run_id,
                repository_id=repository_id,
                status="SUCCEEDED",
                commit_sha="0123456789abcdef0123456789abcdef01234567",
                analyzer_version=ANALYZER_VERSION,
                prompt_version="prompt-v1",
                evaluation_schema_version=EVALUATION_SCHEMA_VERSION,
                model_identifier="local-llm",
                started_at=started,
                completed_at=completed,
                error_summary=None,
            )
        )
        session.add(
            RepositoryFact(
                id=fact_id,
                analysis_run_id=run_id,
                category="size",
                fact_key="total_files",
                value_json='{"count": 128}',
                availability="PRESENT",
                source_type="STATIC_ANALYSIS",
                collected_at=collected,
            )
        )
        session.commit()

    with session_factory() as session:
        run = session.get(AnalysisRun, run_id)
        fact = session.get(RepositoryFact, fact_id)

    assert run is not None
    assert run.id == run_id
    assert run.repository_id == repository_id
    assert run.status == "SUCCEEDED"
    assert run.commit_sha == "0123456789abcdef0123456789abcdef01234567"
    assert run.analyzer_version == ANALYZER_VERSION
    assert run.prompt_version == "prompt-v1"
    assert run.evaluation_schema_version == EVALUATION_SCHEMA_VERSION
    assert run.model_identifier == "local-llm"
    # Microsecond precision must survive the SQLite round trip.
    assert run.started_at == started
    assert run.completed_at == completed
    assert run.error_summary is None

    assert fact is not None
    assert fact.id == fact_id
    assert fact.analysis_run_id == run_id
    assert fact.category == "size"
    assert fact.fact_key == "total_files"
    assert fact.value_json == '{"count": 128}'
    assert fact.availability == "PRESENT"
    assert fact.source_type == "STATIC_ANALYSIS"
    assert fact.collected_at == collected


def test_run_persists_with_null_commit_sha(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # Coordinator ruling (7.4 decision 11 pending record): a run created
    # before git-history collection — and the decision-9 no-clone FAILED
    # shape — persists with commit_sha None instead of a fabricated sha.
    with session_factory() as session:
        run = _sample_run(repository_id, commit_sha=None)
        session.add(run)
        session.commit()
        run_id = run.id

    with session_factory() as session:
        loaded = session.get(AnalysisRun, run_id)

    assert loaded is not None
    assert loaded.commit_sha is None


def test_timestamp_defaults_are_naive_utc(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    before = utc_now_naive()
    with session_factory() as session:
        run = _sample_run(repository_id)
        session.add(run)
        session.flush()  # Python-side defaults assign the id
        session.add(_sample_fact(run.id))
        session.commit()
        run_id = run.id
    after = utc_now_naive()

    with session_factory() as session:
        loaded_run = session.get(AnalysisRun, run_id)
        loaded_fact = session.scalar(select(RepositoryFact))

    assert loaded_run is not None
    assert loaded_run.started_at is not None
    assert loaded_run.started_at.tzinfo is None  # naive; UTC by project convention
    assert before <= loaded_run.started_at <= after
    assert loaded_fact is not None
    assert loaded_fact.collected_at is not None
    assert loaded_fact.collected_at.tzinfo is None
    assert before <= loaded_fact.collected_at <= after
