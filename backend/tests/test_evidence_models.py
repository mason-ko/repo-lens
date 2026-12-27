"""Evidence domain model tests (Phase 4-1).

Covers the P4-1 acceptance criteria at the model level: table creation via
``Base.metadata.create_all`` on an isolated temporary SQLite database, the
field correspondence with docs/DATA_MODEL.md section 2 :72-83 (12 fields —
the task text says "13" but both DATA_MODEL and PROJECT_CONTEXT 7.5
decision 2 enumerate the same 12; recorded in the P4-1 report),
nullability (``source_path``/``locator_json``/``excerpt``/``content_hash``),
the source_type/validity_status constants (5/3, 7.5 decision 2), the
excerpt byte-cap fast-fail (7.5 decision 8 — bytes, not characters), the
reused category validator (FACT_CATEGORIES identity — reuse, not copy),
foreign-key and lookup-index presence, the append-only shape (no unique
constraint), the naive UTC ``collected_at`` default, and a full-field round
trip including the JSON locator.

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
from sqlalchemy.orm import Session, sessionmaker

from app.domain.analysis.models import (
    ANALYZER_VERSION,
    EVALUATION_SCHEMA_VERSION,
    FACT_CATEGORIES,
    AnalysisRun,
)
from app.domain.analysis.models import validate_category as analysis_validate_category
from app.domain.evidence.models import (
    EVIDENCE_EXCERPT_MAX_BYTES,
    EVIDENCE_SOURCE_TYPES,
    EVIDENCE_VALIDITY_STATUSES,
    Evidence,
    validate_category,
    validate_excerpt,
    validate_source_type,
    validate_validity_status,
)
from app.domain.repositories.models import Repository, utc_now_naive
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory

# docs/DATA_MODEL.md section 2 :72-83 Evidence field list (12 fields — the
# task text says "13"; the enumerated list in both sources has 12).
EVIDENCE_FIELDS = frozenset(
    {
        "id",
        "analysis_run_id",
        "repository_id",
        "category",
        "source_type",
        "source_path",
        "locator_json",
        "observation",
        "excerpt",
        "content_hash",
        "collected_at",
        "validity_status",
    }
)

# Nullable Evidence columns: the four DATA_MODEL-marked fields (:77-81).
EVIDENCE_NULLABLE = frozenset(
    {"source_path", "locator_json", "excerpt", "content_hash"}
)


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'evidence_model_test.db').as_posix()}"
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
def run_id(
    session_factory: sessionmaker[Session], repository_id: uuid.UUID
) -> uuid.UUID:
    """A persisted AnalysisRun row (foreign-key target for evidence)."""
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


def _sample_evidence(
    run_id: uuid.UUID, repository_id: uuid.UUID, **overrides: object
) -> Evidence:
    values: dict[str, object] = {
        "analysis_run_id": run_id,
        "repository_id": repository_id,
        "category": "manifest",
        "source_type": "MANIFEST",
        "observation": "manifest declares the dependency",
    }
    values.update(overrides)
    return Evidence(**values)


def test_columns_match_data_model_section_2(engine: Engine) -> None:
    reflected = {column["name"] for column in inspect(engine).get_columns("evidence")}
    assert reflected == EVIDENCE_FIELDS
    assert set(Evidence.__table__.columns.keys()) == EVIDENCE_FIELDS


def test_nullability_matches_spec(engine: Engine) -> None:
    nullable = {
        column["name"]
        for column in inspect(engine).get_columns("evidence")
        if column["nullable"]
    }
    assert nullable == EVIDENCE_NULLABLE


def test_constants_match_decision_2() -> None:
    # PROJECT_CONTEXT 7.5 decision 2 / DATA_MODEL :76 :83 — fixed sets.
    assert EVIDENCE_SOURCE_TYPES == frozenset(
        {"GITHUB_METADATA", "GIT_HISTORY", "FILE", "MANIFEST", "STATIC_ANALYSIS"}
    )
    assert EVIDENCE_VALIDITY_STATUSES == frozenset({"VALID", "STALE", "UNAVAILABLE"})
    assert EVIDENCE_EXCERPT_MAX_BYTES == 2048


def test_validators_accept_spec_values_and_reject_others() -> None:
    for source_type in EVIDENCE_SOURCE_TYPES:
        validate_source_type(source_type)
    for status in EVIDENCE_VALIDITY_STATUSES:
        validate_validity_status(status)
    with pytest.raises(ValueError):
        validate_source_type("GUESS")
    with pytest.raises(ValueError):
        validate_validity_status("MAYBE")


def test_category_validator_is_reused_fact_validator() -> None:
    # Reuse, not copy: the evidence category vocabulary IS FACT_CATEGORIES
    # (task contract "FACT_CATEGORIES 9종 검증 헬퍼 재사용"; 7.5 decision 3).
    assert validate_category is analysis_validate_category
    assert len(FACT_CATEGORIES) == 9
    for category in FACT_CATEGORIES:
        validate_category(category)
    with pytest.raises(ValueError):
        validate_category("bogus")


def test_excerpt_cap_counts_bytes_not_characters() -> None:
    # 7.5 decision 8 — the 2 KiB cap counts UTF-8 bytes; oversized input
    # fast-fails (no silent truncation at this layer).
    validate_excerpt(None)
    validate_excerpt("a" * EVIDENCE_EXCERPT_MAX_BYTES)  # exactly at the cap
    with pytest.raises(ValueError):
        validate_excerpt("a" * (EVIDENCE_EXCERPT_MAX_BYTES + 1))
    # "가" is 3 UTF-8 bytes: 682 chars = 2046 bytes (under), 683 = 2049 (over).
    validate_excerpt("가" * 682)
    with pytest.raises(ValueError):
        validate_excerpt("가" * 683)


def test_foreign_keys_exist(engine: Engine) -> None:
    fks = inspect(engine).get_foreign_keys("evidence")
    pairs = {
        (fk["constrained_columns"][0], fk["referred_table"], fk["referred_columns"][0])
        for fk in fks
    }
    assert pairs == {
        ("analysis_run_id", "analysis_runs", "id"),
        ("repository_id", "repositories", "id"),
    }


def test_lookup_index_exists(engine: Engine) -> None:
    # 7.5 decision 10 lookup filters / decision 3 category-level join.
    indexes = {idx["name"]: idx for idx in inspect(engine).get_indexes("evidence")}
    assert "ix_evidence_analysis_run_id_category" in indexes
    assert indexes["ix_evidence_analysis_run_id_category"]["column_names"] == [
        "analysis_run_id",
        "category",
    ]


def test_no_unique_constraint_is_append_only(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    repository_id: uuid.UUID,
) -> None:
    # DATA_MODEL specifies no unique constraint — repeated
    # (analysis_run_id, category) rows must persist (append-only per run).
    with session_factory() as session:
        session.add(_sample_evidence(run_id, repository_id))
        session.add(
            _sample_evidence(
                run_id, repository_id, source_type="FILE", source_path="README.md"
            )
        )
        session.commit()  # must not raise
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Evidence)) == 2


def test_round_trip_preserves_all_fields(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    repository_id: uuid.UUID,
) -> None:
    evidence_id = uuid.uuid4()
    collected = datetime(2026, 12, 27, 10, 5, 0, 654321)
    locator = {"line_start": 3, "line_end": 7}
    with session_factory() as session:
        session.add(
            Evidence(
                id=evidence_id,
                analysis_run_id=run_id,
                repository_id=repository_id,
                category="manifest",
                source_type="MANIFEST",
                source_path="package.json",
                locator_json=locator,
                observation="dependency line in package.json",
                excerpt='"left-pad": "1.0.0"',
                content_hash="a" * 64,
                collected_at=collected,
                validity_status="VALID",
            )
        )
        session.commit()

    with session_factory() as session:
        loaded = session.get(Evidence, evidence_id)

    assert loaded is not None
    assert loaded.id == evidence_id
    assert loaded.analysis_run_id == run_id
    assert loaded.repository_id == repository_id
    assert loaded.category == "manifest"
    assert loaded.source_type == "MANIFEST"
    assert loaded.source_path == "package.json"
    assert loaded.locator_json == locator  # JSON round trip through SQLite
    assert loaded.observation == "dependency line in package.json"
    assert loaded.excerpt == '"left-pad": "1.0.0"'
    assert loaded.content_hash == "a" * 64
    assert loaded.collected_at == collected
    assert loaded.validity_status == "VALID"


def test_collected_at_default_is_naive_utc(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    repository_id: uuid.UUID,
) -> None:
    before = utc_now_naive()
    with session_factory() as session:
        evidence = _sample_evidence(run_id, repository_id)
        session.add(evidence)
        session.commit()
        evidence_id = evidence.id
    after = utc_now_naive()

    with session_factory() as session:
        loaded = session.get(Evidence, evidence_id)

    assert loaded is not None
    assert loaded.collected_at is not None
    assert loaded.collected_at.tzinfo is None  # naive; UTC by project convention
    assert before <= loaded.collected_at <= after
    assert loaded.validity_status == "VALID"  # model default at issuance
