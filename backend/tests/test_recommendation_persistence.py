"""Recommendation persistence helper tests (Phase 6-4).

Covers the P6-4 acceptance criteria for ``recommendation_persistence``:
``save_recommendation`` (the 9-field fidelity including the JSON lists,
the per-call commit, the naive ``created_at`` single clock; the
duplicate pre-check ``ValueError`` citing the run id before any DB
touch — the P6-1 no-overwrite promise; the :169 empty-evidence guard;
the empty summary/rationale guard; the domain-validator guards) and
``get_recommendation`` (the 0..1 lookup — ``None`` for a run without a
recommendation, the row after save). The JSON round-trip proves the
lists come back as Python lists.

Task constraint: tests use temporary/isolated databases only — the real
``repository_intelligence.db`` is never touched by a fixture.
"""

import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.recommendation import RecommendationDraft
from app.application.services.recommendation_persistence import (
    get_recommendation,
    save_recommendation,
)
from app.domain.analysis.models import AnalysisRun
from app.domain.recommendation.models import Recommendation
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
    url = f"sqlite:///{(tmp_path / 'recommendation_persistence_test.db').as_posix()}"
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


def _draft(**overrides: object) -> RecommendationDraft:
    """A valid draft; ``overrides`` replace fields (P6-3 dataclass shape)."""
    payload: dict[str, object] = {
        "recommended_category": "KEEP",
        "summary": "KEEP derived from mean score 70.0 over 1 scored criterion.",
        "rationale": "Gate check: no NEEDS_REVIEW gate fired.",
        "overall_confidence": "MEDIUM",
        "evidence_ids": (str(uuid.uuid4()),),
        "limitations": ("shallow scan",),
    }
    payload.update(overrides)
    return RecommendationDraft(**payload)


# --- save_recommendation -------------------------------------------------------


def test_save_recommendation_persists_all_fields(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # One row with the full 1:1 draft mapping (the 9 fields: id,
    # analysis_run_id, the four draft text fields, the two JSON lists,
    # created_at); the per-call commit is proven by a fresh-session
    # re-query (the P1-1/P3-1/P4-1/P5-5 convention).
    draft = _draft()
    run_id = analysis_run.id

    with session_factory() as session:
        saved = save_recommendation(session, analysis_run, draft)
        saved_id = saved.id

    with session_factory() as session:
        row = session.get(Recommendation, saved_id)
        assert row is not None
        assert row.analysis_run_id == run_id
        assert row.recommended_category == draft.recommended_category
        assert row.summary == draft.summary
        assert row.rationale == draft.rationale
        assert row.overall_confidence == draft.overall_confidence
        assert row.evidence_ids_json == list(draft.evidence_ids)
        assert row.limitations_json == list(draft.limitations)
        # Single project-wide clock: naive UTC (P3-1 convention).
        assert row.created_at is not None
        assert row.created_at.tzinfo is None

        assert session.scalar(select(func.count()).select_from(Recommendation)) == 1


def test_save_recommendation_duplicate_run_raises_before_commit(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # The P6-1 promise: the save layer pre-checks and raises a clear
    # error citing the run id — silent overwrite is forbidden. The raise
    # happens before any DB touch (no side effects).
    draft = _draft()
    with session_factory() as session:
        saved = save_recommendation(session, analysis_run, draft)
        saved_id = saved.id

    conflicting = _draft(recommended_category="PIN_CANDIDATE", summary="overwrite?")
    with session_factory() as session:
        with pytest.raises(ValueError, match=str(analysis_run.id)):
            save_recommendation(session, analysis_run, conflicting)
        # No side effects: still exactly one row, unchanged; the session
        # stays usable (nothing was committed or left pending).
        assert session.scalar(select(func.count()).select_from(Recommendation)) == 1
        row = session.get(Recommendation, saved_id)
        assert row is not None
        assert row.recommended_category == draft.recommended_category
        assert row.summary == draft.summary


def test_save_recommendation_empty_evidence_ids_fast_fails(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # :169 persistence-level enforcement: every recommendation must cite
    # grounding. Unreachable through the P6-3 policy (the P5-3 schema
    # requires >= 1 evidence id per criterion); a directly-inserted
    # legacy row with an empty evidence list would empty the policy
    # union — fast-fail before any DB touch.
    draft = _draft(evidence_ids=())
    with session_factory() as session:
        with pytest.raises(ValueError, match="no evidence ids"):
            save_recommendation(session, analysis_run, draft)
        assert session.scalar(select(func.count()).select_from(Recommendation)) == 0


def test_save_recommendation_empty_summary_or_rationale_fast_fails(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # Defensive: the P6-3 templates always produce non-empty text, but a
    # whitespace-only summary/rationale must never persist (:169).
    for field in ("summary", "rationale"):
        draft = _draft(**{field: "   "})
        with session_factory() as session:
            with pytest.raises(ValueError, match="non-empty"):
                save_recommendation(session, analysis_run, draft)
            assert session.scalar(select(func.count()).select_from(Recommendation)) == 0


def test_save_recommendation_invalid_draft_values_fast_fail(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # Defensive re-validation against callers outside the policy (the
    # P6-1 domain validators — fast-fail before any DB touch).
    bad_cases = (
        ({"recommended_category": "BOGUS"}, "unknown recommended category"),
        ({"overall_confidence": "BOGUS"}, "unknown recommendation confidence"),
    )
    for overrides, message in bad_cases:
        draft = _draft(**overrides)
        with session_factory() as session:
            with pytest.raises(ValueError, match=message):
                save_recommendation(session, analysis_run, draft)
            assert session.scalar(select(func.count()).select_from(Recommendation)) == 0


def test_save_recommendation_json_lists_round_trip(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # The JSON columns come back as Python lists (tuple in -> list out).
    evidence_ids = (str(uuid.uuid4()), str(uuid.uuid4()))
    limitations = ("shallow scan", "no coverage data")
    draft = _draft(evidence_ids=evidence_ids, limitations=limitations)
    run_id = analysis_run.id

    with session_factory() as session:
        save_recommendation(session, analysis_run, draft)

    with session_factory() as session:
        row = get_recommendation(session, run_id)
        assert row is not None
        assert row.evidence_ids_json == list(evidence_ids)
        assert row.limitations_json == list(limitations)
        assert isinstance(row.evidence_ids_json, list)
        assert isinstance(row.limitations_json, list)


# --- get_recommendation ----------------------------------------------------------


def test_get_recommendation_zero_to_one(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> None:
    # 0..1 lookup: None for a run without a recommendation; the row
    # after save (the UNIQUE analysis_run_id guarantees at most one).
    run_id = analysis_run.id
    with session_factory() as session:
        assert get_recommendation(session, run_id) is None

    draft = _draft()
    with session_factory() as session:
        saved = save_recommendation(session, analysis_run, draft)
        saved_id = saved.id

    with session_factory() as session:
        found = get_recommendation(session, run_id)
        assert found is not None
        assert found.id == saved_id
        assert found.recommended_category == draft.recommended_category
