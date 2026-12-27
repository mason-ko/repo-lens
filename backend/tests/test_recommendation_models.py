"""Recommendation domain model tests (Phase 6-1).

Covers the P6-1 acceptance criteria at the model level: table creation via
``Base.metadata.create_all`` on an isolated temporary SQLite database, the
field correspondence with docs/DATA_MODEL.md section 2 :104-137 (9 fields
Recommendation, 6 fields UserDecision) and nullability (``recommendation_id``
/``decision_reason`` nullable — :131-132), the recommended-category and
confidence vocabularies (DATA_MODEL :118-124 / :113) with fast-fail
validators, full-field round trips (JSON lists, naive UTC ``created_at``),
the 0..1 unique ``analysis_run_id`` constraint on recommendations
(IntegrityError on the second insert — unique constraints fire on SQLite
independent of the FK PRAGMA), the append-only user-decision shape (no
unique constraint — :137; multiple rows per repository), and the String(32)
category column bound.

Deliberately not asserted here (P6-1 spec): foreign-key enforcement — the
production engine does not set ``PRAGMA foreign_keys`` (inherited limitation,
P3-1/P4-1). The per-engine PRAGMA below follows the existing model-test
convention, but no FK-rejection test is made (recorded as a worker decision).

Task constraint: tests use temporary/isolated databases only — the real
``repository_intelligence.db`` is never touched by a fixture.
"""

import uuid
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import event, func, inspect, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.domain.analysis.models import (
    ANALYZER_VERSION,
    EVALUATION_SCHEMA_VERSION,
    AnalysisRun,
)
from app.domain.recommendation.models import (
    RECOMMENDATION_CONFIDENCE_LABELS,
    RECOMMENDED_CATEGORIES,
    Recommendation,
    UserDecision,
    validate_recommendation_confidence,
    validate_recommended_category,
)
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory

# docs/DATA_MODEL.md section 2 :107-116 Recommendation field list (9 fields).
RECOMMENDATION_FIELDS = frozenset(
    {
        "id",
        "analysis_run_id",
        "recommended_category",
        "summary",
        "rationale",
        "overall_confidence",
        "evidence_ids_json",
        "limitations_json",
        "created_at",
    }
)

# docs/DATA_MODEL.md section 2 :129-135 UserDecision field list (6 fields).
USER_DECISION_FIELDS = frozenset(
    {
        "id",
        "repository_id",
        "recommendation_id",
        "final_category",
        "decision_reason",
        "created_at",
    }
)

# Nullable UserDecision columns: the two DATA_MODEL-marked fields (:131-132).
USER_DECISION_NULLABLE = frozenset({"recommendation_id", "decision_reason"})


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'recommendation_model_test.db').as_posix()}"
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
    """A persisted Repository row (foreign-key target for decisions)."""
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
def run_id(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> uuid.UUID:
    """A persisted AnalysisRun row (foreign-key target for recommendations)."""
    with session_factory() as session:
        run = AnalysisRun(
            repository_id=repository_id,
            status="SUCCEEDED",
            analyzer_version=ANALYZER_VERSION,
            evaluation_schema_version=EVALUATION_SCHEMA_VERSION,
        )
        session.add(run)
        session.commit()
        return run.id


def _sample_recommendation(run_id: uuid.UUID, **overrides: object) -> Recommendation:
    values: dict[str, object] = {
        "analysis_run_id": run_id,
        "recommended_category": "IMPROVE",
        "summary": "structure is sound but documentation is thin",
        "rationale": "docs fact ABSENT; manifest and tests support the category",
        "overall_confidence": "MEDIUM",
        "evidence_ids_json": ["ev-doc-1"],
        "limitations_json": [],
    }
    values.update(overrides)
    return Recommendation(**values)


def _sample_decision(repository_id: uuid.UUID, **overrides: object) -> UserDecision:
    values: dict[str, object] = {
        "repository_id": repository_id,
        "final_category": "KEEP",
    }
    values.update(overrides)
    return UserDecision(**values)


def test_tables_created_with_data_model_fields(engine: Engine) -> None:
    # create_all smoke: both tables materialize on Base.metadata, with the
    # DATA_MODEL field lists (:107-116 / :129-135) and nullability (:131-132).
    tables = set(inspect(engine).get_table_names())
    assert {"recommendations", "user_decisions"} <= tables

    rec_columns = inspect(engine).get_columns("recommendations")
    assert {column["name"] for column in rec_columns} == RECOMMENDATION_FIELDS
    assert set(Recommendation.__table__.columns.keys()) == RECOMMENDATION_FIELDS
    assert {
        column["name"] for column in rec_columns if column["nullable"]
    } == frozenset()  # every Recommendation field is required

    dec_columns = inspect(engine).get_columns("user_decisions")
    assert {column["name"] for column in dec_columns} == USER_DECISION_FIELDS
    assert set(UserDecision.__table__.columns.keys()) == USER_DECISION_FIELDS
    assert {
        column["name"] for column in dec_columns if column["nullable"]
    } == USER_DECISION_NULLABLE


def test_recommendation_round_trip(
    session_factory: sessionmaker[Session], run_id: uuid.UUID
) -> None:
    rec_id = uuid.uuid4()
    created = datetime(2026, 12, 27, 12, 0, 0, 654321)
    with session_factory() as session:
        session.add(
            Recommendation(
                id=rec_id,
                analysis_run_id=run_id,
                recommended_category="IMPROVE",
                summary="structure is sound but documentation is thin",
                rationale="docs fact ABSENT; manifest and tests support the category",
                overall_confidence="MEDIUM",
                evidence_ids_json=["ev-doc-1", "ev-manifest-2"],
                limitations_json=["git history unavailable"],
                created_at=created,
            )
        )
        session.commit()

    with session_factory() as session:
        loaded = session.get(Recommendation, rec_id)

    assert loaded is not None
    assert loaded.id == rec_id
    assert loaded.analysis_run_id == run_id
    assert loaded.recommended_category == "IMPROVE"
    assert loaded.summary == "structure is sound but documentation is thin"
    assert (
        loaded.rationale == "docs fact ABSENT; manifest and tests support the category"
    )
    assert loaded.overall_confidence == "MEDIUM"
    assert loaded.evidence_ids_json == ["ev-doc-1", "ev-manifest-2"]  # JSON round trip
    assert loaded.limitations_json == ["git history unavailable"]
    assert loaded.created_at == created
    assert loaded.created_at.tzinfo is None  # naive; UTC by project convention


def test_user_decision_round_trip(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    run_id: uuid.UUID,
) -> None:
    # One decision referencing a recommendation, one direct decision without
    # one (recommendation_id NULL — DATA_MODEL :131) and without a reason
    # (decision_reason NULL — :132).
    decided = datetime(2026, 12, 27, 13, 0, 0, 654321)
    with session_factory() as session:
        recommendation = _sample_recommendation(run_id, recommended_category="KEEP")
        session.add(recommendation)
        session.flush()  # Python-side default assigns the id
        session.add(
            UserDecision(
                id=uuid.uuid4(),
                repository_id=repository_id,
                recommendation_id=recommendation.id,
                final_category="KEEP",
                decision_reason="agree with the AI recommendation",
                created_at=decided,
            )
        )
        session.add(
            UserDecision(
                id=uuid.uuid4(),
                repository_id=repository_id,
                recommendation_id=None,
                final_category="ARCHIVE_CANDIDATE",
                decision_reason=None,
                created_at=decided,
            )
        )
        session.commit()

    with session_factory() as session:
        loaded = session.scalars(select(UserDecision).order_by(UserDecision.id)).all()

    assert len(loaded) == 2
    by_recommendation = [d for d in loaded if d.recommendation_id is not None]
    direct = [d for d in loaded if d.recommendation_id is None]
    assert len(by_recommendation) == 1 and len(direct) == 1
    assert by_recommendation[0].repository_id == repository_id
    assert by_recommendation[0].recommendation_id is not None
    assert by_recommendation[0].final_category == "KEEP"
    assert by_recommendation[0].decision_reason == "agree with the AI recommendation"
    assert by_recommendation[0].created_at == decided
    assert direct[0].final_category == "ARCHIVE_CANDIDATE"
    assert direct[0].decision_reason is None


def test_validate_recommended_category_accepts_six_and_rejects_others() -> None:
    # DATA_MODEL :118-124 — the six categories, exact spelling.
    assert RECOMMENDED_CATEGORIES == frozenset(
        {
            "PIN_CANDIDATE",
            "KEEP",
            "IMPROVE",
            "ARCHIVE_CANDIDATE",
            "DELETE_CANDIDATE",
            "NEEDS_REVIEW",
        }
    )
    assert len(RECOMMENDED_CATEGORIES) == 6
    for category in RECOMMENDED_CATEGORIES:
        assert validate_recommended_category(category) == category
    with pytest.raises(ValueError):
        validate_recommended_category("keep")  # lowercase
    with pytest.raises(ValueError):
        validate_recommended_category("PIN_CANDIDAT")  # typo
    with pytest.raises(ValueError):
        validate_recommended_category(" KEEP")  # whitespace
    with pytest.raises(ValueError):
        validate_recommended_category("")


def test_validate_recommendation_confidence_accepts_three_and_rejects_others() -> None:
    # DATA_MODEL :113 — same values as the Evaluation confidence_label but an
    # independent constant (domain autonomy; no domain/evaluation import).
    assert RECOMMENDATION_CONFIDENCE_LABELS == frozenset({"HIGH", "MEDIUM", "LOW"})
    for label in RECOMMENDATION_CONFIDENCE_LABELS:
        assert validate_recommendation_confidence(label) == label
    with pytest.raises(ValueError):
        validate_recommendation_confidence("high")  # lowercase
    with pytest.raises(ValueError):
        validate_recommendation_confidence("CRITICAL")


def test_unique_analysis_run_id_rejects_second_recommendation(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    repository_id: uuid.UUID,
) -> None:
    # The 0..1 relation encoding (DATA_MODEL :172): a second recommendation
    # for the same run must be rejected — the save layer (P6-4) pre-checks
    # instead of silent overwrite. Unique constraints fire on SQLite
    # independent of the FK PRAGMA.
    with session_factory() as session:
        session.add(_sample_recommendation(run_id))
        session.commit()
        session.add(
            _sample_recommendation(run_id, recommended_category="KEEP", summary="other")
        )
        with pytest.raises(IntegrityError):
            session.commit()

    # A distinct run gets its own recommendation (the unique bound is per-run).
    with session_factory() as session:
        other_run = AnalysisRun(
            repository_id=repository_id,
            status="SUCCEEDED",
            analyzer_version=ANALYZER_VERSION,
            evaluation_schema_version=EVALUATION_SCHEMA_VERSION,
        )
        session.add(other_run)
        session.flush()
        session.add(_sample_recommendation(other_run.id))
        session.commit()  # must not raise
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Recommendation)) == 2


def test_user_decisions_are_append_only(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> None:
    # DATA_MODEL :137 — append-only history: no unique constraint, so multiple
    # decisions per repository persist (the P6-5 service picks the most recent).
    with session_factory() as session:
        session.add(
            _sample_decision(
                repository_id,
                final_category="KEEP",
                decision_reason="first look",
                created_at=datetime(2026, 12, 27, 10, 0, 0),
            )
        )
        session.add(
            _sample_decision(
                repository_id,
                final_category="IMPROVE",
                decision_reason="revised after review",
                created_at=datetime(2026, 12, 27, 11, 0, 0),
            )
        )
        session.add(
            _sample_decision(
                repository_id,
                final_category="ARCHIVE_CANDIDATE",
                decision_reason=None,
                created_at=datetime(2026, 12, 27, 12, 0, 0),
            )
        )
        session.commit()  # must not raise
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(UserDecision)) == 3


def test_category_columns_declare_string_32(engine: Engine) -> None:
    # The generous String(32) bound (task-pinned); SQLite does not enforce
    # VARCHAR length — this asserts the declared model/migration bound.
    rec_category = next(
        column
        for column in inspect(engine).get_columns("recommendations")
        if column["name"] == "recommended_category"
    )
    dec_category = next(
        column
        for column in inspect(engine).get_columns("user_decisions")
        if column["name"] == "final_category"
    )
    assert rec_category["type"].length == 32
    assert dec_category["type"].length == 32
    assert Recommendation.__table__.c.recommended_category.type.length == 32
    assert UserDecision.__table__.c.final_category.type.length == 32
