"""Comparison domain model tests (Phase 8-1).

Covers the P8-1 acceptance criteria at the model level: table creation via
``Base.metadata.create_all`` on an isolated temporary SQLite database, the
field correspondence with docs/DATA_MODEL.md section 2 :139-152 (8 fields)
and nullability (``similarity_score`` nullable — :147; every other field
required), the relation-type vocabulary (DATA_MODEL :146 — four values,
exact spelling) with the fast-fail ``validate_relation_type`` (``-> str``
return; the error message quotes the received value — rule-2 message
discipline), full-field round trips (JSON list, naive UTC ``created_at``),
the ``similarity_score`` NULL default (unevaluated — never zero), the
``created_at`` ``utc_now_naive`` default, the pair+type UNIQUE constraint
``uq_repository_relations_pair_type_key`` (IntegrityError on the same-order
duplicate; a different ``relation_type`` or a reversed pair inserts fine —
reversed-pair convergence is app-layer responsibility, R-81.2 ruling 1),
the NOT NULL ``explanation`` (the row's existence is the fact that a
comparison ran), the declared source-run lookup index, and the String(32)
``relation_type`` column bound.

Deliberately not asserted here (P8-1 spec): foreign-key enforcement — the
production engine does not set ``PRAGMA foreign_keys`` (inherited limitation,
P3-1/P4-1). The per-engine PRAGMA below follows the existing model-test
convention, but no FK-rejection test is made (NC-4 honest record). The
self-pair guard (``source == target`` — R-81.2 ruling 4) and the
repository-level dedup observation (ruling 3) are app-layer responsibilities
recorded for P8-2/P8-4; the schema does not enforce them, so no test asserts
schema rejection.

Migration round-trip evidence (R-81.3 — two independent runs) is recorded in
the implementer report (P6-1 convention — alembic upgrade/downgrade/upgrade
on a temporary database, not a pytest test).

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
from app.domain.comparison.models import (
    RELATION_TYPES,
    RepositoryRelation,
    validate_relation_type,
)
from app.domain.repositories.models import Repository, utc_now_naive
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory

# docs/DATA_MODEL.md section 2 :143-150 RepositoryRelation field list (8 fields).
RELATION_FIELDS = frozenset(
    {
        "id",
        "source_analysis_run_id",
        "target_analysis_run_id",
        "relation_type",
        "similarity_score",
        "explanation",
        "evidence_ids_json",
        "created_at",
    }
)

# The only DATA_MODEL-marked nullable field (:147 similarity_score).
RELATION_NULLABLE = frozenset({"similarity_score"})


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'comparison_model_test.db').as_posix()}"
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


def _persist_repository(session: Session, external_id: str, name: str) -> uuid.UUID:
    """Persist one Repository row and return its id."""
    repository = Repository(
        provider="GITHUB",
        external_id=external_id,
        full_name=f"octocat/{name}",
        name=name,
        visibility="PUBLIC",
        html_url=f"https://github.com/octocat/{name}",
        clone_url=f"https://github.com/octocat/{name}.git",
    )
    session.add(repository)
    session.commit()
    return repository.id


@pytest.fixture
def repository_ids(
    session_factory: sessionmaker[Session],
) -> tuple[uuid.UUID, uuid.UUID]:
    """Two persisted Repository rows — the two sides of a comparison."""
    with session_factory() as session:
        first = _persist_repository(session, "111111111", "hello-world")
        second = _persist_repository(session, "222222222", "second-repo")
    return first, second


def _persist_run(session: Session, repository_id: uuid.UUID) -> uuid.UUID:
    """Persist one SUCCEEDED AnalysisRun row and return its id."""
    run = AnalysisRun(
        repository_id=repository_id,
        status="SUCCEEDED",
        analyzer_version=ANALYZER_VERSION,
        evaluation_schema_version=EVALUATION_SCHEMA_VERSION,
    )
    session.add(run)
    session.commit()
    return run.id


@pytest.fixture
def source_run_id(
    session_factory: sessionmaker[Session], repository_ids: tuple[uuid.UUID, uuid.UUID]
) -> uuid.UUID:
    """AnalysisRun on the source-side repository."""
    with session_factory() as session:
        return _persist_run(session, repository_ids[0])


@pytest.fixture
def target_run_id(
    session_factory: sessionmaker[Session], repository_ids: tuple[uuid.UUID, uuid.UUID]
) -> uuid.UUID:
    """AnalysisRun on the target-side repository (the second repository)."""
    with session_factory() as session:
        return _persist_run(session, repository_ids[1])


def _sample_relation(
    source_run_id: uuid.UUID, target_run_id: uuid.UUID, **overrides: object
) -> RepositoryRelation:
    """A relation row without ``similarity_score`` (NULL default — unevaluated)."""
    values: dict[str, object] = {
        "source_analysis_run_id": source_run_id,
        "target_analysis_run_id": target_run_id,
        "relation_type": "TECH_STACK_SIMILARITY",
        "explanation": "shared manifest dependencies; divergent directory structure",
        "evidence_ids_json": ["ev-manifest-1"],
    }
    values.update(overrides)
    return RepositoryRelation(**values)


def test_table_created_with_data_model_fields(engine: Engine) -> None:
    # create_all smoke: repository_relations materializes on Base.metadata
    # with the DATA_MODEL field list (:143-150) and the single marked
    # nullable field (similarity_score — :147).
    tables = set(inspect(engine).get_table_names())
    assert "repository_relations" in tables

    columns = inspect(engine).get_columns("repository_relations")
    assert {column["name"] for column in columns} == RELATION_FIELDS
    assert set(RepositoryRelation.__table__.columns.keys()) == RELATION_FIELDS
    assert {
        column["name"] for column in columns if column["nullable"]
    } == RELATION_NULLABLE


def test_relation_round_trip(
    session_factory: sessionmaker[Session],
    source_run_id: uuid.UUID,
    target_run_id: uuid.UUID,
) -> None:
    relation_id = uuid.uuid4()
    created = datetime(2026, 12, 28, 12, 0, 0, 654321)
    with session_factory() as session:
        session.add(
            RepositoryRelation(
                id=relation_id,
                source_analysis_run_id=source_run_id,
                target_analysis_run_id=target_run_id,
                relation_type="PURPOSE_SIMILARITY",
                similarity_score=72,
                explanation="both aim at developer productivity tooling",
                evidence_ids_json=["ev-purpose-1", "ev-readme-2"],
                created_at=created,
            )
        )
        session.commit()

    with session_factory() as session:
        loaded = session.get(RepositoryRelation, relation_id)

    assert loaded is not None
    assert loaded.id == relation_id
    assert loaded.source_analysis_run_id == source_run_id
    assert loaded.target_analysis_run_id == target_run_id
    assert loaded.relation_type == "PURPOSE_SIMILARITY"
    assert loaded.similarity_score == 72
    assert loaded.explanation == "both aim at developer productivity tooling"
    assert loaded.evidence_ids_json == [
        "ev-purpose-1",
        "ev-readme-2",
    ]  # JSON round trip
    assert loaded.created_at == created
    assert loaded.created_at.tzinfo is None  # naive; UTC by project convention


def test_similarity_score_defaults_to_null_not_zero(
    session_factory: sessionmaker[Session],
    source_run_id: uuid.UUID,
    target_run_id: uuid.UUID,
) -> None:
    # DATA_MODEL :147 nullable — NULL means unevaluated/deferred, never 0
    # (:102 score discipline; P7-6 UI convention). The helper omits
    # similarity_score, so the persisted default must read back as NULL.
    with session_factory() as session:
        session.add(_sample_relation(source_run_id, target_run_id))
        session.commit()

    with session_factory() as session:
        loaded = session.scalars(select(RepositoryRelation)).one()

    assert loaded.similarity_score is None


def test_relation_types_constant_pins_four_values() -> None:
    # DATA_MODEL :146 — the four relation types, exact spelling (whole-
    # frozenset comparison: typos and omissions both fail).
    assert RELATION_TYPES == frozenset(
        {
            "TECH_STACK_SIMILARITY",
            "STRUCTURE_SIMILARITY",
            "PURPOSE_SIMILARITY",
            "POSSIBLE_DUPLICATE",
        }
    )
    assert len(RELATION_TYPES) == 4


def test_validate_relation_type_accepts_four_and_rejects_others() -> None:
    # Every vocabulary value passes and is returned unchanged (``-> str``);
    # near-miss values fail fast.
    for relation_type in RELATION_TYPES:
        assert validate_relation_type(relation_type) == relation_type
    with pytest.raises(ValueError):
        validate_relation_type("tech_stack_similarity")  # lowercase
    with pytest.raises(ValueError):
        validate_relation_type("TECH_STACK_SIMILAR")  # typo
    with pytest.raises(ValueError):
        validate_relation_type(" TECH_STACK_SIMILARITY")  # whitespace
    with pytest.raises(ValueError):
        validate_relation_type("")


def test_validate_relation_type_error_quotes_received_value() -> None:
    # rule-2 message discipline: the ValueError quotes the received value
    # (repr) so a bad vocabulary entry is identifiable in the error.
    with pytest.raises(ValueError) as exc_info:
        validate_relation_type("tech-stack-similarity")
    assert "'tech-stack-similarity'" in str(exc_info.value)


def test_unique_pair_type_constraint_semantics(
    session_factory: sessionmaker[Session],
    source_run_id: uuid.UUID,
    target_run_id: uuid.UUID,
) -> None:
    # uq_repository_relations_pair_type_key: the same (source, target,
    # relation_type) triple is rejected (IntegrityError — unique constraints
    # fire on SQLite independent of the FK PRAGMA); the save layer (P8-4)
    # pre-checks with the run ids in the error instead of silent overwrite
    # (Recommendation 0..1 precedent). A different relation_type for the
    # same pair is a distinct key and inserts fine.
    with session_factory() as session:
        session.add(_sample_relation(source_run_id, target_run_id))
        session.commit()
        session.add(_sample_relation(source_run_id, target_run_id, explanation="other"))
        with pytest.raises(IntegrityError):
            session.commit()

    with session_factory() as session:
        session.add(
            _sample_relation(
                source_run_id,
                target_run_id,
                relation_type="STRUCTURE_SIMILARITY",
                explanation="directory structures differ materially",
            )
        )
        session.commit()  # must not raise — distinct (pair, type) key

    # R-81.2 ruling 1 honest limitation, pinned: the schema keys on the
    # stored order — the reversed pair (B, A) is a *different* schema key
    # and inserts fine; (A, B) == (B, A) convergence is app-layer
    # normalization (P8-4), not schema enforcement.
    with session_factory() as session:
        session.add(_sample_relation(target_run_id, source_run_id))
        session.commit()  # must not raise

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(RepositoryRelation)) == 3


def test_explanation_not_null_rejects_null_persistence(
    session_factory: sessionmaker[Session],
    source_run_id: uuid.UUID,
    target_run_id: uuid.UUID,
) -> None:
    # explanation is NOT NULL (DATA_MODEL does not mark it nullable —
    # contrast similarity_score :147): the row's existence *is* the fact
    # that a comparison ran; insufficient information is an honest
    # service-layer skip (no row recorded — P8-2/P8-4), not a NULL or
    # empty explanation.
    with session_factory() as session:
        session.add(_sample_relation(source_run_id, target_run_id, explanation=None))
        with pytest.raises(IntegrityError):
            session.commit()


def test_created_at_defaults_to_naive_utc(
    session_factory: sessionmaker[Session],
    source_run_id: uuid.UUID,
    target_run_id: uuid.UUID,
) -> None:
    # The single project-wide clock helper utc_now_naive is the column
    # default — naive UTC (P1-1/P3-1 convention).
    before = utc_now_naive()
    with session_factory() as session:
        session.add(_sample_relation(source_run_id, target_run_id))
        session.commit()
    after = utc_now_naive()

    with session_factory() as session:
        loaded = session.scalars(select(RepositoryRelation)).one()

    assert loaded.created_at.tzinfo is None
    assert before <= loaded.created_at <= after


def test_relation_type_column_declares_string_32(engine: Engine) -> None:
    # The generous String(32) bound (task-pinned; longest value
    # TECH_STACK_SIMILARITY is 21 chars); SQLite does not enforce VARCHAR
    # length — this asserts the declared model/migration bound.
    column = next(
        column
        for column in inspect(engine).get_columns("repository_relations")
        if column["name"] == "relation_type"
    )
    assert column["type"].length == 32
    assert RepositoryRelation.__table__.c.relation_type.type.length == 32


def test_source_run_lookup_index_declared(engine: Engine) -> None:
    # ix_repository_relations_source_analysis_run_id — run-perspective
    # comparison queries (ix_evaluations precedent); minimal single-index
    # choice (R-81.2 ruling 6 — target/composite deferred).
    indexes = {
        index["name"]: index
        for index in inspect(engine).get_indexes("repository_relations")
    }
    assert "ix_repository_relations_source_analysis_run_id" in indexes
    source_index = indexes["ix_repository_relations_source_analysis_run_id"]
    assert source_index["column_names"] == ["source_analysis_run_id"]
