"""Repository upsert service tests (Phase 1-1).

Covers the P1-1 acceptance criteria: the created/updated/unchanged three-way
outcome and — the core of the DEVELOPMENT_PLAN Phase 1 completion criterion —
re-syncing identical repository data creates no duplicate record. Also pins
the recorded conventions: ``last_synced_at`` refreshed on all three outcomes,
``updated_at`` only on field changes, remote-timestamp normalization to naive
UTC, partial-data updates, and required identity keys.

Task constraint: tests use temporary/isolated databases only (``tmp_path``) —
the real ``repository_intelligence.db`` is never touched by a fixture.
"""

import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.services.repository_upsert import upsert_repository
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with the declarative schema created."""
    url = f"sqlite:///{(tmp_path / 'repository_upsert_test.db').as_posix()}"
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


def _sample_data(**overrides: object) -> dict[str, object]:
    """GitHub-payload-shaped metadata (remote timestamps as ISO 8601 strings)."""
    data: dict[str, object] = {
        "provider": "GITHUB",
        "external_id": "123456789",
        "full_name": "octocat/hello-world",
        "name": "hello-world",
        "description": "My first repository",
        "visibility": "PUBLIC",
        "html_url": "https://github.com/octocat/hello-world",
        "clone_url": "https://github.com/octocat/hello-world.git",
        "default_branch": "main",
        "created_at_remote": "2020-01-01T00:00:00Z",
        "updated_at_remote": "2024-05-01T12:30:00Z",
        "last_commit_at_remote": None,
    }
    data.update(overrides)
    return data


def _count(session: Session) -> int:
    result = session.scalar(select(func.count()).select_from(Repository))
    assert result is not None
    return int(result)


def test_upsert_created_updated_unchanged(session_factory) -> None:
    data = _sample_data()
    with session_factory() as session:
        assert upsert_repository(session, data) == "created"
        assert _count(session) == 1

        changed = _sample_data(description="Now with a better description")
        assert upsert_repository(session, changed) == "updated"
        assert _count(session) == 1
        row = session.scalar(select(Repository))
        assert row is not None
        assert row.description == "Now with a better description"

        assert upsert_repository(session, changed) == "unchanged"
        assert _count(session) == 1


def test_resync_same_data_creates_no_duplicate(session_factory) -> None:
    # The Phase 1 completion criterion in one test: the same repository
    # synced twice yields exactly one record, with a stable identity.
    data = _sample_data()
    with session_factory() as session:
        assert upsert_repository(session, data) == "created"
        first_id = session.scalar(select(Repository.id))

        assert upsert_repository(session, data) == "unchanged"
        assert _count(session) == 1
        assert session.scalar(select(Repository.id)) == first_id


def test_unchanged_refreshes_last_synced_at_only(session_factory) -> None:
    data = _sample_data()
    with session_factory() as session:
        assert upsert_repository(session, data) == "created"
        row = session.scalar(select(Repository))
        assert row is not None
        row_id = row.id
        synced_before = row.last_synced_at
        updated_before = row.updated_at

        # The wall clock must advance for a strict comparison; 2 ms is
        # far above the resolution relied on here and negligible in cost.
        time.sleep(0.002)

        assert upsert_repository(session, data) == "unchanged"
        row = session.get(Repository, row_id)
        assert row is not None
        # last_synced_at is a fact of all three outcomes ...
        assert row.last_synced_at > synced_before
        # ... while updated_at only moves when a field changed.
        assert row.updated_at == updated_before


def test_updated_refreshes_last_synced_at_and_updated_at(session_factory) -> None:
    data = _sample_data()
    with session_factory() as session:
        assert upsert_repository(session, data) == "created"
        row = session.scalar(select(Repository))
        assert row is not None
        row_id = row.id
        synced_before = row.last_synced_at
        updated_before = row.updated_at

        time.sleep(0.002)

        assert upsert_repository(session, _sample_data(name="renamed")) == "updated"
        row = session.get(Repository, row_id)
        assert row is not None
        assert row.name == "renamed"
        assert row.last_synced_at > synced_before
        assert row.updated_at > updated_before
        # Both come from the same `now` within one upsert call.
        assert row.updated_at == row.last_synced_at


def test_update_touches_only_provided_fields(session_factory) -> None:
    with session_factory() as session:
        assert upsert_repository(session, _sample_data()) == "created"
        partial = {
            "provider": "GITHUB",
            "external_id": "123456789",
            "description": None,
        }
        assert upsert_repository(session, partial) == "updated"
        row = session.scalar(select(Repository))
        assert row is not None
        # A provided field changes even to null (None is a value, not absence).
        assert row.description is None
        # Fields absent from `data` are left untouched.
        assert row.full_name == "octocat/hello-world"
        assert row.default_branch == "main"


def test_upsert_requires_provider_and_external_id(session_factory) -> None:
    with session_factory() as session:
        with pytest.raises(ValueError):
            upsert_repository(session, {"full_name": "some/repo"})
        with pytest.raises(ValueError):
            upsert_repository(session, {"provider": "GITHUB"})
        assert _count(session) == 0


def test_upsert_ignores_unknown_keys(session_factory) -> None:
    # Callers may pass payload-derived mappings (e.g. GitHub repository JSON
    # subsets) without pre-filtering; unknown keys are ignored, not stored.
    data = _sample_data(node_id="RC_kwDOIh38M84BATy5", stargazers_count=8)
    with session_factory() as session:
        assert upsert_repository(session, data) == "created"
        row = session.scalar(select(Repository))
        assert row is not None
        assert row.full_name == "octocat/hello-world"


def test_remote_timestamps_normalized_to_naive_utc(session_factory) -> None:
    data = _sample_data(
        created_at_remote="2020-01-01T09:00:00+09:00",  # == 2020-01-01T00:00:00Z
        updated_at_remote=datetime(2024, 5, 1, 3, 30, tzinfo=UTC),
        last_commit_at_remote="2024-04-30T23:00:00-01:00",  # == 2024-05-01T00:00:00Z
    )
    with session_factory() as session:
        assert upsert_repository(session, data) == "created"
        row = session.scalar(select(Repository))
        assert row is not None
        assert row.created_at_remote == datetime(2020, 1, 1)
        assert row.updated_at_remote == datetime(2024, 5, 1, 3, 30)
        assert row.last_commit_at_remote == datetime(2024, 5, 1)
        # Equivalent instants must compare unchanged on the next sync —
        # normalization is what keeps re-sync idempotent across forms.
        assert upsert_repository(session, data) == "unchanged"
