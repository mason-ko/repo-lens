"""Evidence persistence helper tests (Phase 4-1).

Covers the P4-1 acceptance criteria for ``evidence_persistence``:
``issue_evidence`` (server-side UUID4 issuance — two issuances never
collide, decision 4; the DATA_MODEL :85 consistency guard fast-failing
before any DB touch; locator shape validation per 7.5 decision 8;
non-empty ``observation``; per-call commit proven by re-querying from a
fresh session — the P1-1/P3-1 convention), ``set_validity_status`` (the
three-status lifecycle of decision 7, subset rejection, unknown-id
rejection), ``get_evidence``, and ``list_evidence`` (run-scope defense —
DATA_MODEL :127 — plus filters and the deterministic ``(collected_at,
id)`` ordering). Foreign-key rejection uses the per-engine SQLite
``PRAGMA foreign_keys=ON`` convention (P3-1; the production engine does
not set it — recorded limitation).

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
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.application.services.evidence_persistence import (
    get_evidence,
    issue_evidence,
    list_evidence,
    set_validity_status,
)
from app.domain.analysis.models import AnalysisRun
from app.domain.evidence.models import EVIDENCE_EXCERPT_MAX_BYTES, Evidence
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
    url = f"sqlite:///{(tmp_path / 'evidence_persistence_test.db').as_posix()}"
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
    """A persisted Repository row (foreign-key target for evidence)."""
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
            status="RUNNING",
            analyzer_version="1.0.0",
            evaluation_schema_version="1",
        )
        session.add(run)
        session.commit()
        # commit expires the instance; refresh reloads the attributes while
        # the session is still open, so the detached object stays usable.
        session.refresh(run)
        return run


def _issue(
    session: Session, run: AnalysisRun, repository_id: uuid.UUID, **overrides: object
):
    values: dict[str, object] = {
        "analysis_run": run,
        "repository_id": repository_id,
        "category": "manifest",
        "source_type": "MANIFEST",
        "observation": "manifest declares the dependency",
    }
    values.update(overrides)
    return issue_evidence(session, **values)


def test_issue_evidence_server_side_uuid4(
    session_factory: sessionmaker[Session],
    analysis_run: AnalysisRun,
    repository_id: uuid.UUID,
) -> None:
    # Decision 4 / DATA_MODEL :181: server-side UUID4 — the helper has no
    # id parameter, two issuances never collide, and a fresh session sees
    # both rows (per-call commit).
    with session_factory() as session:
        first = _issue(session, analysis_run, repository_id)
        second = _issue(
            session,
            analysis_run,
            repository_id,
            category="git",
            source_type="GIT_HISTORY",
            observation="commit 4f3a2b1 touched the README",
        )
        first_id, second_id = first.id, second.id

    assert first_id != second_id
    assert first_id.version == 4
    assert second_id.version == 4

    with session_factory() as session:
        assert session.get(Evidence, first_id) is not None
        assert session.get(Evidence, second_id) is not None
        assert session.scalar(select(func.count()).select_from(Evidence)) == 2


def test_issue_evidence_consistency_guard(
    session_factory: sessionmaker[Session],
    analysis_run: AnalysisRun,
    repository_id: uuid.UUID,
) -> None:
    # DATA_MODEL :85 / 7.5 decision 2: the evidence repository_id must
    # match its analysis run's repository; fast-fail before any DB touch.
    with session_factory() as session:
        other = Repository(
            provider="GITHUB",
            external_id="987654321",
            full_name="octocat/other-repo",
            name="other-repo",
            visibility="PUBLIC",
            html_url="https://github.com/octocat/other-repo",
            clone_url="https://github.com/octocat/other-repo.git",
        )
        session.add(other)
        session.commit()
        other_id = other.id

        with pytest.raises(ValueError, match="repository_id mismatch"):
            _issue(session, analysis_run, other_id)

        # Fast-fail happened before any DB touch: no evidence row exists.
        assert session.scalar(select(func.count()).select_from(Evidence)) == 0


def test_issue_evidence_requires_existing_run(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # FK rejection (test engine PRAGMA ON): an analysis_run id that does
    # not exist in the database (transient object with an explicit id).
    ghost = AnalysisRun(
        id=uuid.uuid4(),
        repository_id=repository_id,
        status="RUNNING",
        analyzer_version="1.0.0",
        evaluation_schema_version="1",
    )
    with session_factory() as session, pytest.raises(IntegrityError):
        _issue(session, ghost, repository_id)


def test_issue_evidence_locator_validation_rejects_invalid_shapes(
    session_factory: sessionmaker[Session],
    analysis_run: AnalysisRun,
    repository_id: uuid.UUID,
) -> None:
    # 7.5 decision 8: 1-based inclusive line ranges; invalid shapes
    # fast-fail before any DB touch.
    invalid_locators = [
        {"line_start": 5, "line_end": 2},  # line_start > line_end
        {"line_start": 5},  # partial range (missing line_end)
        {"line_end": 5},  # partial range (missing line_start)
        {"line_start": 0, "line_end": 3},  # not 1-based
        {"line_start": True, "line_end": 3},  # bool is not an integer line
        {"line_start": "3", "line_end": "7"},  # not integers
        {"json_path": object()},  # not JSON-serializable
        "src/app.py:42",  # not a JSON object
    ]
    with session_factory() as session:
        for locator in invalid_locators:
            with pytest.raises(ValueError):
                _issue(session, analysis_run, repository_id, locator=locator)
        assert session.scalar(select(func.count()).select_from(Evidence)) == 0


def test_issue_evidence_locator_validation_accepts_valid_shapes(
    session_factory: sessionmaker[Session],
    analysis_run: AnalysisRun,
    repository_id: uuid.UUID,
) -> None:
    with session_factory() as session:
        none_ev = _issue(session, analysis_run, repository_id)
        range_ev = _issue(
            session,
            analysis_run,
            repository_id,
            locator={"line_start": 3, "line_end": 7},
        )
        generic_ev = _issue(
            session,
            analysis_run,
            repository_id,
            locator={"json_path": "dependencies.left-pad"},
        )
        ids = (none_ev.id, range_ev.id, generic_ev.id)

    with session_factory() as session:
        assert session.get(Evidence, ids[0]).locator_json is None
        assert session.get(Evidence, ids[1]).locator_json == {
            "line_start": 3,
            "line_end": 7,
        }
        assert session.get(Evidence, ids[2]).locator_json == {
            "json_path": "dependencies.left-pad"
        }


def test_issue_evidence_rejects_empty_observation(
    session_factory: sessionmaker[Session],
    analysis_run: AnalysisRun,
    repository_id: uuid.UUID,
) -> None:
    # Model-field contract: observation is required; empty (or whitespace)
    # string is rejected — fast-fail before any DB touch.
    with session_factory() as session:
        with pytest.raises(ValueError, match="observation is required"):
            _issue(session, analysis_run, repository_id, observation="")
        with pytest.raises(ValueError, match="observation is required"):
            _issue(session, analysis_run, repository_id, observation="   ")
        assert session.scalar(select(func.count()).select_from(Evidence)) == 0


def test_issue_evidence_rejects_oversized_excerpt(
    session_factory: sessionmaker[Session],
    analysis_run: AnalysisRun,
    repository_id: uuid.UUID,
) -> None:
    # 7.5 decision 8: the excerpt byte cap fast-fails at issuance.
    with session_factory() as session:
        with pytest.raises(ValueError, match="excerpt exceeds"):
            _issue(
                session,
                analysis_run,
                repository_id,
                excerpt="a" * (EVIDENCE_EXCERPT_MAX_BYTES + 1),
            )
        assert session.scalar(select(func.count()).select_from(Evidence)) == 0


def test_set_validity_status_lifecycle(
    session_factory: sessionmaker[Session],
    analysis_run: AnalysisRun,
    repository_id: uuid.UUID,
) -> None:
    # Decision 7: issued rows start VALID; STALE/UNAVAILABLE are
    # re-validatable (back to VALID on a content match) — any of the
    # three statuses is a valid target.
    with session_factory() as session:
        evidence = _issue(session, analysis_run, repository_id)
        evidence_id = evidence.id
        assert evidence.validity_status == "VALID"  # default at issuance

    with session_factory() as session:
        set_validity_status(session, evidence_id, "STALE")
    with session_factory() as session:
        assert session.get(Evidence, evidence_id).validity_status == "STALE"

    with session_factory() as session:
        set_validity_status(session, evidence_id, "UNAVAILABLE")
    with session_factory() as session:
        assert session.get(Evidence, evidence_id).validity_status == "UNAVAILABLE"

    with session_factory() as session:
        set_validity_status(session, evidence_id, "VALID")
    with session_factory() as session:
        assert session.get(Evidence, evidence_id).validity_status == "VALID"

    # Subset rejection + unknown-id rejection (P4-3 maps both to 404).
    with session_factory() as session:
        with pytest.raises(ValueError, match="unknown validity status"):
            set_validity_status(session, evidence_id, "BOGUS")
        with pytest.raises(ValueError, match="not found"):
            set_validity_status(session, uuid.uuid4(), "VALID")


def test_get_evidence_found_and_missing(
    session_factory: sessionmaker[Session],
    analysis_run: AnalysisRun,
    repository_id: uuid.UUID,
) -> None:
    with session_factory() as session:
        evidence = _issue(session, analysis_run, repository_id)
        evidence_id = evidence.id

    with session_factory() as session:
        loaded = get_evidence(session, evidence_id)
        assert loaded is not None
        assert loaded.id == evidence_id
        assert loaded.observation == "manifest declares the dependency"
        assert get_evidence(session, uuid.uuid4()) is None


def test_list_evidence_run_scope_guard(session_factory: sessionmaker[Session]) -> None:
    # DATA_MODEL :127: evidence never mixes across analysis runs — the
    # run scope is mandatory at the persistence level (ValueError, not
    # Python's TypeError for an omitted keyword-only argument).
    with session_factory() as session:
        with pytest.raises(ValueError, match="requires analysis_run_id"):
            list_evidence(session, category="manifest")
        with pytest.raises(ValueError, match="requires analysis_run_id"):
            list_evidence(session, analysis_run_id=None)


def test_list_evidence_filters_and_deterministic_order(
    session_factory: sessionmaker[Session],
    analysis_run: AnalysisRun,
    repository_id: uuid.UUID,
) -> None:
    # Rows are inserted directly with explicit collected_at/id to pin the
    # deterministic (collected_at, id) ordering (issue_evidence uses the
    # clock default); run B's row must never mix into run A's listing.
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
                Evidence(
                    id=uuid.UUID(int=2),
                    analysis_run_id=run_a_id,
                    repository_id=repository_id,
                    category="git",
                    source_type="GIT_HISTORY",
                    observation="earliest",
                    collected_at=morning,
                ),
                Evidence(
                    id=uuid.UUID(int=1),
                    analysis_run_id=run_a_id,
                    repository_id=repository_id,
                    category="manifest",
                    source_type="MANIFEST",
                    observation="second",
                    collected_at=late_morning,
                ),
                Evidence(
                    id=uuid.UUID(int=10),
                    analysis_run_id=run_a_id,
                    repository_id=repository_id,
                    category="size",
                    source_type="STATIC_ANALYSIS",
                    observation="tie low id",
                    collected_at=tied,
                ),
                Evidence(
                    id=uuid.UUID(int=20),
                    analysis_run_id=run_a_id,
                    repository_id=repository_id,
                    category="size",
                    source_type="STATIC_ANALYSIS",
                    observation="tie high id",
                    collected_at=tied,
                ),
                Evidence(
                    id=uuid.UUID(int=3),
                    analysis_run_id=run_b_id,
                    repository_id=repository_id,
                    category="manifest",
                    source_type="MANIFEST",
                    observation="other run",
                    collected_at=morning,
                ),
            ]
        )
        session.commit()

    with session_factory() as session:
        rows_a = list_evidence(session, analysis_run_id=run_a_id)
        # collected_at ascending; the tie at 11:00 breaks by id (10 < 20).
        assert [row.id for row in rows_a] == [
            uuid.UUID(int=2),
            uuid.UUID(int=1),
            uuid.UUID(int=10),
            uuid.UUID(int=20),
        ]
        # Run scoping: run B's row never mixes in.
        assert all(row.analysis_run_id == run_a_id for row in rows_a)

        by_category = list_evidence(
            session, analysis_run_id=run_a_id, category="manifest"
        )
        assert [row.id for row in by_category] == [uuid.UUID(int=1)]

        by_source = list_evidence(
            session, analysis_run_id=run_a_id, source_type="STATIC_ANALYSIS"
        )
        assert [row.id for row in by_source] == [uuid.UUID(int=10), uuid.UUID(int=20)]

        # Pagination passes through on the deterministic order.
        assert [
            row.id for row in list_evidence(session, analysis_run_id=run_a_id, limit=2)
        ] == [
            uuid.UUID(int=2),
            uuid.UUID(int=1),
        ]
        assert [
            row.id for row in list_evidence(session, analysis_run_id=run_a_id, offset=2)
        ] == [uuid.UUID(int=10), uuid.UUID(int=20)]
