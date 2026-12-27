"""Recommendation generation orchestration tests (Phase 6-4).

Covers the P6-4 acceptance criteria for ``generate_recommendation``: the
honest skip without grounding (zero evaluation rows — including a FAILED
run; ``None`` + the ``no_evaluations`` reason code in the log), the happy
path (directly-inserted evaluation rows -> the deterministic P6-3 policy,
no LLM seam -> the persisted ``Recommendation`` matches the policy
draft), the idempotent re-call (the existing row returned as-is — no
duplicate row, no field rewrite), the save-failure rollback (the
original exception propagates unwrapped; the session stays usable — the
P5-5 monkeypatch precedent), and the logging discipline (run id /
category / reason only — no repository content; the P5-5 caplog
convention).

Unit-test centric per the task: the policy is deterministic (no LLM
seam needed) and the evaluation rows are inserted directly (the P5-5
persisted shape); composing synthesis into the re-evaluation trigger is
a Phase 7 responsibility (R-S4.7 — ``reevaluate_repository`` untouched).
Domain rows live in an isolated SQLite database (tmp_path per test — the
real ``repository_intelligence.db`` is never touched).
"""

import logging
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.recommendation import RecommendationDraft, derive_recommendation
from app.application.services import recommendation_orchestration
from app.application.services.evaluation_persistence import list_evaluations
from app.application.services.recommendation_orchestration import (
    generate_recommendation,
)
from app.application.services.recommendation_persistence import get_recommendation
from app.domain.analysis.models import AnalysisRun
from app.domain.evaluation.models import Evaluation
from app.domain.recommendation.models import Recommendation
from app.domain.repositories.models import Repository, utc_now_naive
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory

# A distinctive marker placed in repository/evaluation content: it must
# never reach the logs or exception messages (P3-4/P5-5 convention).
CONTENT_LEAK_MARKER = "REPOLENS_LOG_LEAK_MARKER_9f3a"


# --- fixtures / helpers -------------------------------------------------------


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'recommendation_orchestration_test.db').as_posix()}"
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


def _make_run(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    *,
    status: str = "SUCCEEDED",
) -> uuid.UUID:
    """Persist an AnalysisRun directly; return its id."""
    with session_factory() as session:
        run = AnalysisRun(
            repository_id=repository_id,
            status=status,
            analyzer_version="1.0.0",
            evaluation_schema_version="1",
        )
        session.add(run)
        session.commit()
        session.refresh(run)
        return run.id


def _add_evaluation(
    session: Session,
    run_id: uuid.UUID,
    *,
    score: int | None = 80,
    evidence_ids: list[str] | None = None,
    reasoning: str = "Grounded in the collected evidence.",
) -> None:
    """Insert one P5-5-persisted-shape Evaluation row directly (no LLM)."""
    if evidence_ids is None:
        evidence_ids = [str(uuid.uuid4())]
    session.add(
        Evaluation(
            analysis_run_id=run_id,
            criterion="technical_depth",
            score=score,
            reasoning=reasoning,
            confidence_label="MEDIUM",
            evidence_ids_json=evidence_ids,
            limitations_json=[],
            missing_information_json=[],
        )
    )
    session.commit()


# --- honest skip without grounding (contract test 8) ----------------------------


def test_generate_recommendation_without_evaluations_returns_none(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Honest skip: a run with zero evaluation rows has no grounding —
    # None + a warning log carrying the fixed reason code. A FAILED run
    # naturally lands here (a failed analysis leaves no rows behind).
    caplog.set_level(logging.INFO)
    succeeded_run_id = _make_run(session_factory, repository_id)
    failed_run_id = _make_run(session_factory, repository_id, status="FAILED")

    with session_factory() as session:
        run_a = session.get(AnalysisRun, succeeded_run_id)
        assert run_a is not None
        assert generate_recommendation(session, run_a) is None
        run_b = session.get(AnalysisRun, failed_run_id)
        assert run_b is not None
        assert generate_recommendation(session, run_b) is None

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Recommendation)) == 0
    # The skip reason code (fixed vocabulary) and the run ids in the log.
    assert caplog.text.count("no_evaluations") == 2
    assert str(succeeded_run_id) in caplog.text
    assert str(failed_run_id) in caplog.text


# --- happy path: deterministic policy synthesis (contract test 9) ---------------


def test_generate_recommendation_persists_policy_recommendation(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # Directly-inserted evaluation rows -> the deterministic P6-3 policy
    # (no LLM seam) -> the persisted row matches the policy draft; the
    # per-call commit is proven by a fresh-session re-query, and the
    # evaluation rows stay untouched (append-only).
    run_id = _make_run(session_factory, repository_id)
    evidence_id = str(uuid.uuid4())

    with session_factory() as session:
        _add_evaluation(session, run_id, score=80, evidence_ids=[evidence_id])
        run = session.get(AnalysisRun, run_id)
        assert run is not None
        persisted = generate_recommendation(session, run)
        assert persisted is not None
        returned_id = persisted.id

    assert returned_id is not None
    with session_factory() as session:
        row = get_recommendation(session, run_id)
        assert row is not None
        # The returned object is the committed row.
        assert row.id == returned_id
        # The persisted row matches the policy-derived draft (the
        # orchestration wiring — the policy values themselves are the
        # P6-3 tests' concern).
        evaluations = list_evaluations(session, run_id)
        expected = derive_recommendation(evaluations)
        assert row.recommended_category == expected.recommended_category
        assert row.summary == expected.summary
        assert row.rationale == expected.rationale
        assert row.overall_confidence == expected.overall_confidence
        assert row.evidence_ids_json == list(expected.evidence_ids)
        assert row.limitations_json == list(expected.limitations)
        # Append-only: the evaluation rows are untouched.
        assert len(evaluations) == 1


# --- idempotent re-call (contract test 10) --------------------------------------


def test_generate_recommendation_is_idempotent(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # Re-call friendly: the second call returns the existing row as-is —
    # no duplicate row, no field rewrite (same id, same created_at, same
    # content). The persistence layer stays strict (no overwrite).
    run_id = _make_run(session_factory, repository_id)

    with session_factory() as session:
        _add_evaluation(session, run_id, score=80)
        run = session.get(AnalysisRun, run_id)
        assert run is not None
        first = generate_recommendation(session, run)
        assert first is not None
        first_id = first.id
        first_created_at = first.created_at
        first_summary = first.summary
        first_category = first.recommended_category

    with session_factory() as session:
        run = session.get(AnalysisRun, run_id)
        assert run is not None
        second = generate_recommendation(session, run)

    assert second is not None
    assert second.id == first_id
    assert second.created_at == first_created_at
    assert second.summary == first_summary
    assert second.recommended_category == first_category
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Recommendation)) == 1


# --- save failure: rollback + unwrapped re-raise (contract test 11) -------------


def test_generate_recommendation_save_failure_rolls_back_and_reraises(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Unexpected save failure: the original exception propagates
    # unwrapped (no new exception class — R-S4.6) and the session is
    # rolled back first (the P5-5 precedent). The boom leaves a pending
    # row to prove the rollback discards it — a query without the
    # rollback would autoflush it into the database.
    run_id = _make_run(session_factory, repository_id)

    def boom(
        session: Session, run: AnalysisRun, _draft: RecommendationDraft
    ) -> Recommendation:
        session.add(
            Recommendation(
                analysis_run_id=run.id,
                recommended_category="KEEP",
                summary="pending row that the rollback must discard",
                rationale="pending",
                overall_confidence="HIGH",
                evidence_ids_json=["e1"],
                limitations_json=[],
                created_at=utc_now_naive(),
            )
        )
        raise RuntimeError("database is locked")

    monkeypatch.setattr(recommendation_orchestration, "save_recommendation", boom)

    with session_factory() as session:
        _add_evaluation(session, run_id, score=80)
        run = session.get(AnalysisRun, run_id)
        assert run is not None
        with pytest.raises(RuntimeError, match="database is locked"):
            generate_recommendation(session, run)
        # Rollback happened: the pending row is gone and the session is
        # usable (nothing was committed).
        assert session.scalar(select(func.count()).select_from(Recommendation)) == 0


# --- logging discipline (contract test 12) --------------------------------------


def test_generate_recommendation_logs_carry_no_repository_content(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The marker sits in the repository description and the evaluation
    # reasoning; the logs must carry run id / category / reason only
    # (P3-4/P5-5 convention — no repository content, no tokens).
    caplog.set_level(logging.INFO)
    run_id = _make_run(session_factory, repository_id)

    with session_factory() as session:
        _add_evaluation(
            session,
            run_id,
            score=80,
            reasoning=f"Grounded in the collected evidence. {CONTENT_LEAK_MARKER}",
        )
        run = session.get(AnalysisRun, run_id)
        assert run is not None
        generate_recommendation(session, run)

    assert CONTENT_LEAK_MARKER not in caplog.text
    assert "octocat/hello-world" not in caplog.text
    # The success log records the run id and the derived category.
    assert "recommendation generated" in caplog.text
    assert str(run_id) in caplog.text
