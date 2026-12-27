"""Comparison persistence helper tests (Phase 8-4).

Covers the R-84.6 real-database round trip for ``comparison_persistence``:
the full field mapping of ``save_comparison_results`` (all eight
``RepositoryRelation`` fields, the ``evidence_ids_json`` list[str] JSON
round trip through a fresh session, the single naive-UTC clock per call),
the ruling 2 conflict surface (the same (pair, type) triple raises the
run-id-citing ``ComparisonConflictError`` with zero new writes; a
different type on the same pair is allowed - the triple, not pair,
surface), the honestly recorded reversed-pair limitation (a direct
reversed-order save converges on no existing key - normalization is the
orchestration layer's job; the P8-1 record stands), the defensive
fast-fail guards (relation-type vocabulary, non-empty explanation, the
FR-08 non-empty evidence ids), the zero-row outcome (no DB touch), and
the pair-scoped order-agnostic ``list_comparison_relations`` with the
``(created_at, id)`` deterministic order.

The fixture pattern mirrors ``test_analysis_persistence.py`` (tmp_path
SQLite engine + the FK PRAGMA listener + ``session_factory``); the real
``repository_intelligence.db`` is never touched. All ids are fixed
synthetic ``uuid.UUID(int=N)`` values (the P8-2/P8-3 convention).
"""

import json
import uuid
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.comparison import ComparisonDimensionResult
from app.application.services.comparison_persistence import (
    ComparisonConflictError,
    list_comparison_relations,
    save_comparison_results,
)
from app.domain.analysis.models import (
    ANALYZER_VERSION,
    EVALUATION_SCHEMA_VERSION,
    AnalysisRun,
)
from app.domain.comparison.models import RepositoryRelation
from app.domain.repositories.models import Repository, utc_now_naive
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory

RUN_A = uuid.UUID(int=1)
RUN_B = uuid.UUID(int=2)
RUN_C = uuid.UUID(int=3)
RUN_D = uuid.UUID(int=4)

EVIDENCE_ID_A = "00000000-0000-0000-0000-000000000065"  # uuid int=101
EVIDENCE_ID_B = "00000000-0000-0000-0000-0000000000c9"  # uuid int=201


# --- fixtures (mirror test_analysis_persistence.py) ------------------------------


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'comparison_persistence_test.db').as_posix()}"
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
def seeded_runs(session_factory: sessionmaker[Session]) -> None:
    """Repositories with runs as the foreign-key targets: repos 10/11 with
    runs 1/2 (the comparison pair) and repos 12/13 with runs 3/4 (the
    unrelated pair for the list-scoping test).

    Two commits on purpose: SQLAlchemy's unit of work does not order
    INSERTs across mappers that are linked only by a bare FK column (no
    ``relationship()``), so a single-session seed can flush
    ``analysis_runs`` before ``repositories`` and trip the FK pragma -
    the sequential-commit convention the orchestration-test seeding
    helpers follow (observed directly while writing this fixture)."""
    with session_factory() as session:
        for repo_id, full_name in (
            (10, "octocat/alpha"),
            (11, "octocat/beta"),
            (12, "octocat/gamma"),
            (13, "octocat/delta"),
        ):
            session.add(
                Repository(
                    id=uuid.UUID(int=repo_id),
                    provider="GITHUB",
                    external_id=str(repo_id),
                    full_name=full_name,
                    name=full_name.split("/")[1],
                    visibility="PUBLIC",
                    html_url=f"https://github.com/{full_name}",
                    clone_url=f"https://github.com/{full_name}.git",
                )
            )
        session.commit()
    with session_factory() as session:
        for run_id, repo_id in (
            (1, 10),
            (2, 11),
            (3, 12),
            (4, 13),
        ):
            session.add(
                AnalysisRun(
                    id=uuid.UUID(int=run_id),
                    repository_id=uuid.UUID(int=repo_id),
                    status="SUCCEEDED",
                    analyzer_version=ANALYZER_VERSION,
                    evaluation_schema_version=EVALUATION_SCHEMA_VERSION,
                    started_at=datetime(2026, 1, 1, 12, 0, 0),
                )
            )
        session.commit()


def _result(
    *,
    relation_type: str = "TECH_STACK_SIMILARITY",
    score: int = 75,
    explanation: str = "Similarity template text.",
    evidence_ids: tuple[str, ...] = (EVIDENCE_ID_A, EVIDENCE_ID_B),
) -> ComparisonDimensionResult:
    """One dimension result struct (the P8-2 shape; ``sub_signals=()``)."""
    return ComparisonDimensionResult(
        relation_type=relation_type,
        score=score,
        explanation=explanation,
        evidence_ids=evidence_ids,
        sub_signals=(),
    )


def _relation_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(RepositoryRelation)) or 0


# --- field mapping + round trip ---------------------------------------------------


def test_save_maps_all_fields_and_single_clock(
    session_factory: sessionmaker[Session], seeded_runs: None
) -> None:
    """The eight-field mapping (DATA_MODEL :139-152): ``id`` (server-side
    uuid4), the pair keys, ``relation_type``, ``similarity_score`` (int),
    ``explanation``, ``evidence_ids_json`` (list), and one shared naive
    ``created_at`` from the single clock helper (R-S2.4 mirror)."""
    before = utc_now_naive()
    results = [
        _result(relation_type="TECH_STACK_SIMILARITY", score=75),
        _result(relation_type="STRUCTURE_SIMILARITY", score=50),
    ]
    with session_factory() as session:
        rows = save_comparison_results(
            session,
            source_analysis_run_id=RUN_A,
            target_analysis_run_id=RUN_B,
            results=results,
        )
        assert len(rows) == 2
        assert all(row.id is not None for row in rows)
        assert {row.relation_type for row in rows} == {
            "TECH_STACK_SIMILARITY",
            "STRUCTURE_SIMILARITY",
        }
        assert {row.similarity_score for row in rows} == {75, 50}
        assert all(row.explanation == "Similarity template text." for row in rows)
        assert all(
            row.source_analysis_run_id == RUN_A and row.target_analysis_run_id == RUN_B
            for row in rows
        )
        # Single clock: one ``created_at`` for the whole call, naive UTC,
        # within the call boundaries.
        after = utc_now_naive()
        created_ats = {row.created_at for row in rows}
        assert len(created_ats) == 1
        created_at = created_ats.pop()
        assert created_at is not None
        assert created_at.tzinfo is None
        assert before <= created_at <= after
    # Per-call commit (the P3-1 convention): a fresh session sees the rows.
    with session_factory() as session:
        assert _relation_count(session) == 2


def test_evidence_ids_json_round_trip(
    session_factory: sessionmaker[Session], seeded_runs: None
) -> None:
    """The JSON column round trip (the P8-1 JSON-column convention): the
    P8-2-sorted string tuple persists as a ``list[str]`` and reloads
    equal from a fresh session."""
    evidence_ids = (EVIDENCE_ID_A, EVIDENCE_ID_B)
    with session_factory() as session:
        save_comparison_results(
            session,
            source_analysis_run_id=RUN_A,
            target_analysis_run_id=RUN_B,
            results=[_result(evidence_ids=evidence_ids)],
        )
    with session_factory() as session:
        row = session.scalar(select(RepositoryRelation))
        assert row is not None
        assert row.evidence_ids_json == list(evidence_ids)
        assert json.dumps(row.evidence_ids_json)  # JSON-serializable shape


# --- ruling 2 conflict surface ------------------------------------------------------


def test_duplicate_triple_raises_conflict_citing_run_ids(
    session_factory: sessionmaker[Session], seeded_runs: None
) -> None:
    """The same (pair, type) triple twice -> the run-id-citing
    ``ComparisonConflictError`` before any write; silent overwrite is
    forbidden (ruling 2) and the first row stands."""
    results = [_result()]
    with session_factory() as session:
        save_comparison_results(
            session,
            source_analysis_run_id=RUN_A,
            target_analysis_run_id=RUN_B,
            results=results,
        )
        with pytest.raises(ComparisonConflictError) as excinfo:
            save_comparison_results(
                session,
                source_analysis_run_id=RUN_A,
                target_analysis_run_id=RUN_B,
                results=results,
            )
        message = str(excinfo.value)
        assert str(RUN_A) in message
        assert str(RUN_B) in message
        assert "TECH_STACK_SIMILARITY" in message
        assert "silent overwrite" in message
        assert _relation_count(session) == 1


def test_same_pair_different_type_allowed(
    session_factory: sessionmaker[Session], seeded_runs: None
) -> None:
    """The pre-check surface is the triple (pair + type), not the pair: a
    different relation type on the same pair saves (the UNIQUE and the
    pre-check agree on the surface)."""
    with session_factory() as session:
        save_comparison_results(
            session,
            source_analysis_run_id=RUN_A,
            target_analysis_run_id=RUN_B,
            results=[_result(relation_type="TECH_STACK_SIMILARITY")],
        )
        rows = save_comparison_results(
            session,
            source_analysis_run_id=RUN_A,
            target_analysis_run_id=RUN_B,
            results=[_result(relation_type="STRUCTURE_SIMILARITY", score=50)],
        )
        assert len(rows) == 1
        assert _relation_count(session) == 2


def test_reversed_order_direct_save_limitation_pin(
    session_factory: sessionmaker[Session], seeded_runs: None
) -> None:
    """The honestly recorded reversed-pair limitation (P8-1 record stands):
    a **direct** reversed-order save sees no existing key (the triple
    pre-check and the same-order UNIQUE are both order-sensitive) - the
    orchestration layer's normalization is what prevents the divergence
    on the sanctioned path (R-84.2)."""
    with session_factory() as session:
        save_comparison_results(
            session,
            source_analysis_run_id=RUN_A,
            target_analysis_run_id=RUN_B,
            results=[_result()],
        )
        # Direct call with the reversed order: no conflict surfaces.
        rows = save_comparison_results(
            session,
            source_analysis_run_id=RUN_B,
            target_analysis_run_id=RUN_A,
            results=[_result()],
        )
        assert len(rows) == 1
        assert _relation_count(session) == 2


# --- defensive guards + zero-row outcome ---------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "match"),
    [
        ({"relation_type": "NOT_A_RELATION_TYPE"}, "unknown relation type"),
        ({"explanation": ""}, "must be non-empty"),
        ({"explanation": "   "}, "must be non-empty"),
        ({"evidence_ids": ()}, "no evidence ids"),
    ],
)
def test_defensive_guards_fast_fail_before_db_touch(
    session_factory: sessionmaker[Session],
    seeded_runs: None,
    overrides: dict,
    match: str,
) -> None:
    """R-S2.3/R-S2.2 mirror: the vocabulary, non-empty-explanation, and
    FR-08 grounding guards fast-fail with ValueError before any DB touch
    (the sanctioned policy/schema path cannot produce these)."""
    with session_factory() as session:
        with pytest.raises(ValueError, match=match):
            save_comparison_results(
                session,
                source_analysis_run_id=RUN_A,
                target_analysis_run_id=RUN_B,
                results=[_result(**overrides)],
            )
        assert _relation_count(session) == 0


def test_empty_results_no_db_touch(
    session_factory: sessionmaker[Session], seeded_runs: None
) -> None:
    """The zero-row outcome: an empty result list returns ``[]`` without
    any DB touch or commit - the honest "every dimension skipped" state
    has nothing to save atomically."""
    with session_factory() as session:
        rows = save_comparison_results(
            session,
            source_analysis_run_id=RUN_A,
            target_analysis_run_id=RUN_B,
            results=[],
        )
        assert rows == []
        assert _relation_count(session) == 0


# --- pair-scoped list ----------------------------------------------------------------


def test_list_pair_scoped_order_agnostic_and_deterministic(
    session_factory: sessionmaker[Session], seeded_runs: None
) -> None:
    """``list_comparison_relations``: pair-scoped (the unrelated pair never
    mixes in), order-agnostic (both call directions return the same rows -
    a read should not depend on write-order discipline), and deterministically
    ordered ``(created_at, id)`` (the ``list_evaluations`` precedent)."""
    with session_factory() as session:
        save_comparison_results(
            session,
            source_analysis_run_id=RUN_A,
            target_analysis_run_id=RUN_B,
            results=[
                _result(relation_type="TECH_STACK_SIMILARITY", score=75),
                _result(relation_type="STRUCTURE_SIMILARITY", score=50),
                _result(relation_type="PURPOSE_SIMILARITY", score=85),
            ],
        )
        save_comparison_results(
            session,
            source_analysis_run_id=RUN_C,
            target_analysis_run_id=RUN_D,
            results=[_result(relation_type="TECH_STACK_SIMILARITY", score=10)],
        )
        forward = list_comparison_relations(session, RUN_A, RUN_B)
        backward = list_comparison_relations(session, RUN_B, RUN_A)
        assert {row.relation_type for row in forward} == {
            "TECH_STACK_SIMILARITY",
            "STRUCTURE_SIMILARITY",
            "PURPOSE_SIMILARITY",
        }
        assert len(forward) == 3
        assert [row.id for row in forward] == [row.id for row in backward]
        # (created_at, id) ascending - the deterministic order.
        keys = [(row.created_at, row.id) for row in forward]
        assert keys == sorted(keys)
        # An unrelated pair stays scoped out.
        empty = list_comparison_relations(session, RUN_A, RUN_C)
        assert empty == []
