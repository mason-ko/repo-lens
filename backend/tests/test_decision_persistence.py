"""User decision persistence helper tests (Phase 6-5).

Covers the P6-5 acceptance criteria for ``decision_persistence``:
``record_decision`` (field fidelity including the nullable
``recommendation_id``/``decision_reason``, the per-call commit, the
naive ``created_at`` single clock; the domain-validator guard; the
user-path all-six-categories rule including ``DELETE_CANDIDATE`` —
contrasted with the AI unreachable-by-design rule; the append-only
history), ``get_current_decision`` (``None`` without history; the most
recent valid decision in ``(created_at, id)`` descending order with the
id tie-break) and ``list_decision_history`` (``(created_at, id)``
ascending, repository scoping). Plus the :171 separation guarantee (AI
recommendation never overwrites user decisions — the bidirectional
behavioral proof) and the logging discipline.

Ordering/tie-break tests insert rows directly with explicit
``created_at``/``id`` to pin the deterministic order — the P5-5
``list_evaluations`` precedent (``record_decision`` uses the real
clock).

Task constraint: tests use temporary/isolated databases only — the real
``repository_intelligence.db`` is never touched by a fixture.
"""

import logging
import uuid
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.recommendation import RecommendationDraft
from app.application.services.decision_persistence import (
    get_current_decision,
    list_decision_history,
    record_decision,
)
from app.application.services.recommendation_persistence import save_recommendation
from app.domain.analysis.models import AnalysisRun
from app.domain.recommendation.models import (
    RECOMMENDED_CATEGORIES,
    Recommendation,
    UserDecision,
)
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory

CONTENT_LEAK_MARKER = "REPOLENS_LOG_LEAK_MARKER_9f3a"


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'decision_persistence_test.db').as_posix()}"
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
    """A persisted Repository row (foreign-key target for the decisions)."""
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


@pytest.fixture
def recommendation(
    session_factory: sessionmaker[Session], analysis_run: AnalysisRun
) -> Recommendation:
    """A persisted Recommendation row (the AI side; detached after close)."""
    with session_factory() as session:
        row = Recommendation(
            analysis_run_id=analysis_run.id,
            recommended_category="KEEP",
            summary="KEEP derived from the deterministic policy.",
            rationale="Gate check: no NEEDS_REVIEW gate fired.",
            overall_confidence="MEDIUM",
            evidence_ids_json=[str(uuid.uuid4())],
            limitations_json=["shallow scan"],
        )
        session.add(row)
        session.commit()
        session.refresh(row)
        return row


def _other_repository_id(session_factory: sessionmaker[Session]) -> uuid.UUID:
    """A second persisted Repository row (scoping contrast)."""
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
        return other.id


# --- record_decision ----------------------------------------------------------


def test_record_decision_persists_all_fields(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # One row with full field fidelity (id, repository_id, the nullable
    # recommendation_id/decision_reason defaults, final_category,
    # created_at); the per-call commit is proven by a fresh-session
    # re-query (the P1-1/P3-1/P4-1/P5-5/P6-4 convention).
    with session_factory() as session:
        recorded = record_decision(session, repository_id, "KEEP")
        recorded_id = recorded.id

    with session_factory() as session:
        row = session.get(UserDecision, recorded_id)
        assert row is not None
        assert row.repository_id == repository_id
        # DATA_MODEL :131-132 defaults: direct decision, no reason.
        assert row.recommendation_id is None
        assert row.final_category == "KEEP"
        assert row.decision_reason is None
        # Single project-wide clock: naive UTC (P3-1 convention).
        assert row.created_at is not None
        assert row.created_at.tzinfo is None

        assert session.scalar(select(func.count()).select_from(UserDecision)) == 1


def test_record_decision_invalid_category_fast_fails(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # The P6-1 domain validator fast-fails before any DB touch: the
    # vocabulary is exact spelling (DATA_MODEL :118-124) — lowercase,
    # typo, and empty string are all rejected.
    for bad in ("keep", "BOGUS", ""):
        with session_factory() as session:
            with pytest.raises(ValueError, match="unknown recommended category"):
                record_decision(session, repository_id, bad)
            assert session.scalar(select(func.count()).select_from(UserDecision)) == 0


def test_record_decision_accepts_all_six_categories_including_delete_candidate(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # The user path accepts the full RECOMMENDED_CATEGORIES vocabulary
    # including DELETE_CANDIDATE — the P6-3 policy's unreachable-by-
    # design rule (R-P3) governs the AI output path only; the user
    # decision is the path to DELETE_CANDIDATE (policy.py module
    # docstring). Separation semantics (:171): the AI stays
    # conservative, the user holds final authority (FR-06/FR-10).
    categories = sorted(RECOMMENDED_CATEGORIES)
    assert "DELETE_CANDIDATE" in categories

    with session_factory() as session:
        for category in categories:
            record_decision(session, repository_id, category)
        assert session.scalar(select(func.count()).select_from(UserDecision)) == len(
            categories
        )


def test_record_decision_with_recommendation_reference_round_trip(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    recommendation: Recommendation,
) -> None:
    # A decision referencing a persisted recommendation: the FK is
    # recorded as given (R-D2.3 — no pre-lookup; the valid case is
    # proven with an in-memory row) and the get_current_decision
    # retrieval returns it (round trip).
    recommendation_id = recommendation.id

    with session_factory() as session:
        record_decision(
            session,
            repository_id,
            "ARCHIVE_CANDIDATE",
            recommendation_id=recommendation_id,
            decision_reason="user reviewed the archive candidates",
        )

    with session_factory() as session:
        current = get_current_decision(session, repository_id)
        assert current is not None
        assert current.recommendation_id == recommendation_id
        assert current.final_category == "ARCHIVE_CANDIDATE"
        assert current.decision_reason == "user reviewed the archive candidates"


def test_record_decision_append_only_keeps_prior_rows(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # Append-only (DATA_MODEL :137/:183): a second decision inserts a
    # new row; the first row keeps category/created_at/reason exactly
    # (no update/delete path exists in the module).
    with session_factory() as session:
        first = record_decision(session, repository_id, "KEEP", decision_reason="ok")
        first_id = first.id
        first_created_at = first.created_at
        first_category = first.final_category
        first_reason = first.decision_reason

    with session_factory() as session:
        record_decision(session, repository_id, "IMPROVE", decision_reason="needs docs")

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(UserDecision)) == 2
        row = session.get(UserDecision, first_id)
        assert row is not None
        assert row.final_category == first_category
        assert row.created_at == first_created_at
        assert row.decision_reason == first_reason


# --- get_current_decision ------------------------------------------------------


def test_get_current_decision_none_without_history_then_recorded_row(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # No history -> None (DATA_MODEL :137); after one recorded decision
    # the service-path round trip returns that row.
    with session_factory() as session:
        assert get_current_decision(session, repository_id) is None

    with session_factory() as session:
        recorded = record_decision(session, repository_id, "KEEP")
        recorded_id = recorded.id

    with session_factory() as session:
        current = get_current_decision(session, repository_id)
        assert current is not None
        assert current.id == recorded_id


def test_get_current_decision_most_recent_wins_deterministically(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # Rows are inserted directly with explicit created_at/id to pin the
    # (created_at, id) DESCENDING order (record_decision uses the real
    # clock; the P5-5 list_evaluations precedent). The same-created_at
    # tie breaks by id (10 < 20 -> the id-20 row wins); the other
    # repository's later row never mixes in (repository scoping —
    # DATA_MODEL :172-173).
    other_repo_id = _other_repository_id(session_factory)
    morning = datetime(2026, 12, 27, 9, 0, 0)
    late_morning = datetime(2026, 12, 27, 10, 0, 0)
    tied = datetime(2026, 12, 27, 11, 0, 0)
    afternoon = datetime(2026, 12, 27, 12, 0, 0)

    with session_factory() as session:
        session.add_all(
            [
                UserDecision(
                    id=uuid.UUID(int=1),
                    repository_id=repository_id,
                    final_category="KEEP",
                    created_at=morning,
                ),
                UserDecision(
                    id=uuid.UUID(int=2),
                    repository_id=repository_id,
                    final_category="IMPROVE",
                    created_at=late_morning,
                ),
                UserDecision(
                    id=uuid.UUID(int=10),
                    repository_id=repository_id,
                    final_category="ARCHIVE_CANDIDATE",
                    created_at=tied,
                ),
                UserDecision(
                    id=uuid.UUID(int=20),
                    repository_id=repository_id,
                    final_category="DELETE_CANDIDATE",
                    created_at=tied,
                ),
                UserDecision(
                    id=uuid.UUID(int=3),
                    repository_id=other_repo_id,
                    final_category="PIN_CANDIDATE",
                    created_at=afternoon,
                ),
            ]
        )
        session.commit()

    with session_factory() as session:
        current = get_current_decision(session, repository_id)
        assert current is not None
        # The tie at 11:00 breaks by id: the id-20 row is the current one.
        assert current.id == uuid.UUID(int=20)
        assert current.final_category == "DELETE_CANDIDATE"

        other_current = get_current_decision(session, other_repo_id)
        assert other_current is not None
        assert other_current.id == uuid.UUID(int=3)


# --- list_decision_history -----------------------------------------------------


def test_list_decision_history_order_and_repository_scope(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # Same pinned-insertion convention: (created_at, id) ASCENDING; the
    # tie at 11:00 breaks by id (10 < 20); the other repository's row
    # never mixes in (repository scoping — DATA_MODEL :172-173).
    other_repo_id = _other_repository_id(session_factory)
    morning = datetime(2026, 12, 27, 9, 0, 0)
    late_morning = datetime(2026, 12, 27, 10, 0, 0)
    tied = datetime(2026, 12, 27, 11, 0, 0)

    with session_factory() as session:
        session.add_all(
            [
                UserDecision(
                    id=uuid.UUID(int=2),
                    repository_id=repository_id,
                    final_category="IMPROVE",
                    created_at=late_morning,
                ),
                UserDecision(
                    id=uuid.UUID(int=1),
                    repository_id=repository_id,
                    final_category="KEEP",
                    created_at=morning,
                ),
                UserDecision(
                    id=uuid.UUID(int=20),
                    repository_id=repository_id,
                    final_category="DELETE_CANDIDATE",
                    created_at=tied,
                ),
                UserDecision(
                    id=uuid.UUID(int=10),
                    repository_id=repository_id,
                    final_category="ARCHIVE_CANDIDATE",
                    created_at=tied,
                ),
                UserDecision(
                    id=uuid.UUID(int=3),
                    repository_id=other_repo_id,
                    final_category="PIN_CANDIDATE",
                    created_at=morning,
                ),
            ]
        )
        session.commit()

    with session_factory() as session:
        rows = list_decision_history(session, repository_id)
        # created_at ascending; the tie at 11:00 breaks by id (10 < 20).
        assert [row.id for row in rows] == [
            uuid.UUID(int=1),
            uuid.UUID(int=2),
            uuid.UUID(int=10),
            uuid.UUID(int=20),
        ]
        # Repository scoping: the other repository's row never mixes in.
        assert all(row.repository_id == repository_id for row in rows)


# --- AI/user separation guarantee (DATA_MODEL :171, FR-06/FR-10) ----------------


def test_record_decision_does_not_overwrite_recommendation(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    recommendation: Recommendation,
) -> None:
    # Coexistence: a recommendation (AI output) plus a decision
    # referencing it — record_decision leaves every recommendation
    # field unchanged (read-only reference — :171 mirrored: the user
    # decision never overwrites the AI recommendation either).
    recommendation_id = recommendation.id

    with session_factory() as session:
        record_decision(
            session, repository_id, "IMPROVE", recommendation_id=recommendation_id
        )

    with session_factory() as session:
        row = session.get(Recommendation, recommendation_id)
        assert row is not None
        assert row.analysis_run_id == recommendation.analysis_run_id
        assert row.recommended_category == recommendation.recommended_category
        assert row.summary == recommendation.summary
        assert row.rationale == recommendation.rationale
        assert row.overall_confidence == recommendation.overall_confidence
        assert row.evidence_ids_json == recommendation.evidence_ids_json
        assert row.limitations_json == recommendation.limitations_json
        assert row.created_at == recommendation.created_at
        # Both rows coexist: the decision was recorded, the recommendation
        # untouched (count 1 each).
        assert session.scalar(select(func.count()).select_from(UserDecision)) == 1
        assert session.scalar(select(func.count()).select_from(Recommendation)) == 1


def test_ai_recommendation_write_does_not_touch_user_decisions(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    analysis_run: AnalysisRun,
) -> None:
    # The AI-side write path (save_recommendation — the P6-4
    # persistence helper) runs after a decision exists: the decision
    # row keeps every field exactly (:171 structural proof — the AI
    # path never writes user_decisions; grep-verified: no AI-side
    # module references UserDecision/user_decisions).
    with session_factory() as session:
        recorded = record_decision(session, repository_id, "KEEP", decision_reason="ok")
        recorded_id = recorded.id
        recorded_created_at = recorded.created_at

    draft = RecommendationDraft(
        recommended_category="IMPROVE",
        summary="IMPROVE derived from the deterministic policy.",
        rationale="Gate check: no NEEDS_REVIEW gate fired.",
        overall_confidence="MEDIUM",
        evidence_ids=(str(uuid.uuid4()),),
        limitations=("shallow scan",),
    )
    with session_factory() as session:
        save_recommendation(session, analysis_run, draft)

    with session_factory() as session:
        row = session.get(UserDecision, recorded_id)
        assert row is not None
        assert row.final_category == "KEEP"
        assert row.created_at == recorded_created_at
        assert row.decision_reason == "ok"
        # Still exactly one decision: the AI write added a recommendation
        # row only, never a decision row.
        assert session.scalar(select(func.count()).select_from(UserDecision)) == 1


# --- logging discipline ---------------------------------------------------------


def test_record_decision_logs_carry_no_repository_content(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The marker sits in the free-text decision_reason (the only user
    # text reaching the helper); the logs must carry repository id /
    # category only (R-D6 — P6-4 R-S5 mirror: no repository content, no
    # tokens).
    caplog.set_level(logging.INFO)

    with session_factory() as session:
        record_decision(
            session,
            repository_id,
            "ARCHIVE_CANDIDATE",
            decision_reason=f"duplicate of octocat/hello-world {CONTENT_LEAK_MARKER}",
        )

    assert CONTENT_LEAK_MARKER not in caplog.text
    assert "octocat/hello-world" not in caplog.text
    # The success log records the repository id and the final category.
    assert "user decision recorded" in caplog.text
    assert str(repository_id) in caplog.text
    assert "ARCHIVE_CANDIDATE" in caplog.text
