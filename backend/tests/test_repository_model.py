"""Repository model tests (Phase 1-1).

Covers the P1-1 acceptance criteria at the model level: table creation via
``Base.metadata.create_all`` on an isolated temporary SQLite database, the
1:1 field correspondence with docs/DATA_MODEL.md section 2 (names and
nullability), unique ``(provider, external_id)`` enforcement, and the naive
UTC timestamp convention.

Task constraint: tests use temporary/isolated databases only — the real
``repository_intelligence.db`` is never touched by a fixture.
"""

import uuid
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.domain.repositories.models import Repository, utc_now_naive
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory

# docs/DATA_MODEL.md section 2 Repository field list (17 fields).
DATA_MODEL_FIELDS = frozenset(
    {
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
        "local_path",
        "last_synced_at",
        "created_at",
        "updated_at",
    }
)

# Nullable columns per the P1-1 task scope (DATA_MODEL marks only
# last_commit_at_remote/local_path explicitly; the task resolved the rest).
NULLABLE_FIELDS = frozenset(
    {
        "description",
        "default_branch",
        "created_at_remote",
        "updated_at_remote",
        "last_commit_at_remote",
        "local_path",
    }
)


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with the declarative schema created."""
    url = f"sqlite:///{(tmp_path / 'repository_model_test.db').as_posix()}"
    engine = build_engine(url)
    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> sessionmaker[Session]:
    """Session factory bound to the isolated engine."""
    return build_session_factory(engine)


def _sample_row(**overrides: object) -> Repository:
    values: dict[str, object] = {
        "provider": "GITHUB",
        "external_id": "123456789",
        "full_name": "octocat/hello-world",
        "name": "hello-world",
        "description": "My first repository",
        "visibility": "PUBLIC",
        "html_url": "https://github.com/octocat/hello-world",
        "clone_url": "https://github.com/octocat/hello-world.git",
        "default_branch": "main",
        "created_at_remote": datetime(2020, 1, 1),
        "updated_at_remote": datetime(2024, 5, 1, 12, 30),
        "last_commit_at_remote": None,
        "local_path": None,
    }
    values.update(overrides)
    return Repository(**values)


def test_columns_match_data_model_section_2(engine: Engine) -> None:
    reflected = {
        column["name"] for column in inspect(engine).get_columns("repositories")
    }
    assert reflected == DATA_MODEL_FIELDS
    assert set(Repository.__table__.columns.keys()) == DATA_MODEL_FIELDS


def test_nullability_matches_task_scope(engine: Engine) -> None:
    columns = inspect(engine).get_columns("repositories")
    nullable = {column["name"] for column in columns if column["nullable"]}
    assert nullable == NULLABLE_FIELDS


def test_duplicate_provider_external_id_raises(session_factory) -> None:
    with session_factory() as session:
        session.add(_sample_row())
        session.commit()
        # Same (provider, external_id), different everything else: the unique
        # constraint must reject the second row (re-sync dedup foundation).
        session.add(_sample_row(full_name="someone-else/hello-world"))
        with pytest.raises(IntegrityError):
            session.commit()


def test_round_trip_preserves_all_fields(session_factory) -> None:
    row_id = uuid.uuid4()
    synced = datetime(2026, 12, 27, 9, 8, 7, 123456)
    with session_factory() as session:
        session.add(
            Repository(
                id=row_id,
                provider="GITHUB",
                external_id="123456789",
                full_name="octocat/hello-world",
                name="hello-world",
                description="My first repository",
                visibility="PUBLIC",
                html_url="https://github.com/octocat/hello-world",
                clone_url="https://github.com/octocat/hello-world.git",
                default_branch="main",
                created_at_remote=datetime(2020, 1, 1),
                updated_at_remote=datetime(2024, 5, 1, 12, 30, 0, 654321),
                last_commit_at_remote=None,
                local_path=None,
                last_synced_at=synced,
                created_at=synced,
                updated_at=synced,
            )
        )
        session.commit()

    with session_factory() as session:
        loaded = session.scalar(select(Repository).where(Repository.id == row_id))

    assert loaded is not None
    assert loaded.id == row_id
    assert loaded.provider == "GITHUB"
    assert loaded.external_id == "123456789"
    assert loaded.full_name == "octocat/hello-world"
    assert loaded.name == "hello-world"
    assert loaded.description == "My first repository"
    assert loaded.visibility == "PUBLIC"
    assert loaded.html_url == "https://github.com/octocat/hello-world"
    assert loaded.clone_url == "https://github.com/octocat/hello-world.git"
    assert loaded.default_branch == "main"
    assert loaded.created_at_remote == datetime(2020, 1, 1)
    # Microsecond precision must survive the SQLite round trip.
    assert loaded.updated_at_remote == datetime(2024, 5, 1, 12, 30, 0, 654321)
    assert loaded.last_commit_at_remote is None
    assert loaded.local_path is None
    assert loaded.last_synced_at == synced
    assert loaded.created_at == synced
    assert loaded.updated_at == synced


def test_timestamp_defaults_are_naive_utc(session_factory) -> None:
    before = utc_now_naive()
    with session_factory() as session:
        row = _sample_row()
        session.add(row)
        session.commit()
        row_id = row.id
    after = utc_now_naive()

    with session_factory() as session:
        loaded = session.get(Repository, row_id)

    assert loaded is not None
    for value in (loaded.created_at, loaded.updated_at, loaded.last_synced_at):
        assert value is not None
        assert value.tzinfo is None  # naive; UTC by project convention
        assert before <= value <= after
