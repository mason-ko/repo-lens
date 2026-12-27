"""Comparison orchestration tests (Phase 8-4, wave task 6).

Covers the R-84.7 scenario matrix for ``compare_repositories``: the entry
signature pin (repository pair + injected client + caller-owned session,
no settings), the guards (self-pair ValueError, the defensive same-run
guard, the reused ``AnalysisRepositoryNotFoundError``), the run-resolution
ruling (latest terminal non-FAILED, ``(started_at, id)`` DESC, FAILED/
PENDING excluded, PARTIALLY_SUCCEEDED comparable), pair normalization
(canonical storage keys regardless of call order), the dimension assembly
(deterministic rows + the mapped purpose row + the single-clock
persistence), the skip assembly (grounding precondition, deferred
judgement - no row, other dimensions save normally), the POSSIBLE_DUPLICATE
derivation (the FR-08 :147 language-only ban pin, the grounding/
threshold/corroboration bars, the passthrough score, the evidence union),
the atomicity ruling (semantic failure and the full-form validation
failure -> zero rows + propagation; skip is not an error), the conflict
pre-checks (run-id-citing errors in both call orders + the IntegrityError
backstop), the zero-row outcome (no DB touch), and the logging
prohibitions (run ids/counts/reason codes only - never repository
content, the P3-4 convention).

The ``OpenAIClient`` is mocked with ``unittest.mock.MagicMock(spec=...)``
(the P8-3 convention - no real endpoint calls). Domain rows live in an
isolated SQLite database (tmp_path per test - the real
``repository_intelligence.db`` is never touched); all ids are fixed
synthetic ``uuid.UUID(int=N)`` values (the P8-2/P8-3 convention).
"""

import inspect
import json
import logging
import uuid
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.application.comparison import (
    PURPOSE_RELATION_TYPE,
    SKIP_DEFERRED_JUDGEMENT,
    SKIP_NO_CITABLE_EVIDENCE,
    SKIP_NO_PRESENT_FACTS,
    SKIP_NO_USABLE_SIGNALS,
    ComparisonDimensionResult,
    ComparisonSemanticError,
)
from app.application.services import comparison_orchestration
from app.application.services.analysis_orchestration import (
    AnalysisRepositoryNotFoundError,
)
from app.application.services.comparison_orchestration import (
    ComparisonOutcome,
    compare_repositories,
)
from app.application.services.comparison_persistence import (
    ComparisonConflictError,
    save_comparison_results,
)
from app.domain.analysis.models import (
    ANALYZER_VERSION,
    EVALUATION_SCHEMA_VERSION,
    AnalysisRun,
    RepositoryFact,
)
from app.domain.comparison.models import RepositoryRelation
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory
from app.infrastructure.llm import ChatCompletionResponse, LLMAdapterError, OpenAIClient

# A distinctive marker placed in repository/evidence content: it must
# never reach the logs or exception messages (the P3-4/P5-5 convention).
CONTENT_LEAK_MARKER = "REPOLENS_LOG_LEAK_MARKER_9f3a"

# Fixed synthetic ids (the P8-2/P8-3 policy-test convention).
REPO_A = uuid.UUID(int=10)
REPO_B = uuid.UUID(int=11)
RUN_A = uuid.UUID(int=1)
RUN_B = uuid.UUID(int=2)

# Evidence ids per side: languages=+0, dependencies=+1, structure=+2,
# documentation readme=+3, documentation license=+4 (base 100/200).
EVIDENCE_LANG_A = uuid.UUID(int=101)
EVIDENCE_DEP_A = uuid.UUID(int=102)
EVIDENCE_STRUCT_A = uuid.UUID(int=103)
EVIDENCE_README_A = uuid.UUID(int=104)
EVIDENCE_LICENSE_A = uuid.UUID(int=105)
EVIDENCE_LANG_B = uuid.UUID(int=201)
EVIDENCE_DEP_B = uuid.UUID(int=202)
EVIDENCE_STRUCT_B = uuid.UUID(int=203)
EVIDENCE_README_B = uuid.UUID(int=204)
EVIDENCE_LICENSE_B = uuid.UUID(int=205)

# The purpose judgement cites every grounding row (both sides).
GROUNDING_IDS = [
    str(EVIDENCE_README_A),
    str(EVIDENCE_LICENSE_A),
    str(EVIDENCE_README_B),
    str(EVIDENCE_LICENSE_B),
]

T_JAN = datetime(2026, 1, 1, 12, 0, 0)
T_FEB = datetime(2026, 2, 1, 12, 0, 0)


# --- fixtures ----------------------------------------------------------------


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'comparison_orchestration_test.db').as_posix()}"
    engine = build_engine(url)
    event.listen(engine, "connect", _enable_sqlite_fks)
    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> sessionmaker[Session]:
    return build_session_factory(engine)


# --- seeding helpers (each helper commits immediately) --------------------------


def _add_repository(
    session_factory: sessionmaker[Session],
    id_int: int,
    *,
    full_name: str = "octocat/repo",
    description: str | None = None,
) -> uuid.UUID:
    repository_id = uuid.UUID(int=id_int)
    with session_factory() as session:
        session.add(
            Repository(
                id=repository_id,
                provider="GITHUB",
                external_id=str(id_int),
                full_name=full_name,
                name=full_name.split("/")[1],
                description=description,
                visibility="PUBLIC",
                html_url=f"https://github.com/{full_name}",
                clone_url=f"https://github.com/{full_name}.git",
            )
        )
        session.commit()
    return repository_id


def _add_run(
    session_factory: sessionmaker[Session],
    id_int: int,
    repository_id: uuid.UUID,
    *,
    status: str = "SUCCEEDED",
    started_at: datetime = T_JAN,
) -> uuid.UUID:
    run_id = uuid.UUID(int=id_int)
    with session_factory() as session:
        session.add(
            AnalysisRun(
                id=run_id,
                repository_id=repository_id,
                status=status,
                analyzer_version=ANALYZER_VERSION,
                evaluation_schema_version=EVALUATION_SCHEMA_VERSION,
                started_at=started_at,
            )
        )
        session.commit()
    return run_id


def _add_fact(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    *,
    category: str,
    fact_key: str,
    value: dict,
    availability: str = "PRESENT",
    source_type: str = "STATIC_ANALYSIS",
) -> None:
    with session_factory() as session:
        session.add(
            RepositoryFact(
                analysis_run_id=run_id,
                category=category,
                fact_key=fact_key,
                value_json=json.dumps(value),
                availability=availability,
                source_type=source_type,
            )
        )
        session.commit()


def _add_evidence(
    session_factory: sessionmaker[Session],
    id_int: int,
    run_id: uuid.UUID,
    repository_id: uuid.UUID,
    *,
    category: str = "documentation",
    source_type: str = "FILE",
    observation: str = "observed at the repository root",
    validity: str = "VALID",
) -> uuid.UUID:
    evidence_id = uuid.UUID(int=id_int)
    with session_factory() as session:
        session.add(
            Evidence(
                id=evidence_id,
                analysis_run_id=run_id,
                repository_id=repository_id,
                category=category,
                source_type=source_type,
                observation=observation,
                validity_status=validity,
            )
        )
        session.commit()
    return evidence_id


def _add_relation(
    session_factory: sessionmaker[Session],
    *,
    source_id: uuid.UUID,
    target_id: uuid.UUID,
    relation_type: str,
    score: int = 50,
    explanation: str = "pre-existing comparison row",
    evidence_ids: tuple[str, ...] = ("00000000-0000-0000-0000-000000000065",),
) -> None:
    """Seed one persisted relation row directly (the conflict pre-check input)."""
    with session_factory() as session:
        session.add(
            RepositoryRelation(
                source_analysis_run_id=source_id,
                target_analysis_run_id=target_id,
                relation_type=relation_type,
                similarity_score=score,
                explanation=explanation,
                evidence_ids_json=list(evidence_ids),
            )
        )
        session.commit()


def _seed_standard_pair(
    session_factory: sessionmaker[Session],
    *,
    languages_a: tuple[str, ...] = ("python",),
    languages_b: tuple[str, ...] = ("python", "rust"),
    dependencies_a: tuple[str, ...] = ("fastapi>=0.1",),
    dependencies_b: tuple[str, ...] = ("fastapi>=0.1", "sqlalchemy>=2.0"),
    include_dependencies: bool = True,
    doc_evidence_validity: str = "VALID",
) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID]:
    """The happy-path dataset for repos 10/11 (runs 1/2).

    Side A: languages.python; dependencies.pyproject [fastapi]; directories
    10/2; symlinks [tools/link]; readme+license documentation facts.
    Side B: languages.python+rust; dependencies.pyproject [fastapi,
    sqlalchemy]; directories 20/4; symlinks [tools/link, docs/link];
    readme+license documentation facts. One evidence row per dimension
    category per side (ids 101-105 / 201-205). Returns the four ids.
    """
    _add_repository(session_factory, 10, full_name="octocat/alpha")
    _add_repository(session_factory, 11, full_name="octocat/beta")
    _add_run(session_factory, 1, REPO_A, started_at=T_JAN)
    _add_run(session_factory, 2, REPO_B, started_at=T_FEB)

    for language in languages_a:
        _add_fact(
            session_factory,
            RUN_A,
            category="languages",
            fact_key=f"languages.{language}",
            value={},
        )
    for language in languages_b:
        _add_fact(
            session_factory,
            RUN_B,
            category="languages",
            fact_key=f"languages.{language}",
            value={},
        )
    if include_dependencies:
        _add_fact(
            session_factory,
            RUN_A,
            category="dependencies",
            fact_key="dependencies.pyproject",
            value={"dependencies": list(dependencies_a)},
            source_type="MANIFEST",
        )
        _add_fact(
            session_factory,
            RUN_B,
            category="dependencies",
            fact_key="dependencies.pyproject",
            value={"dependencies": list(dependencies_b)},
            source_type="MANIFEST",
        )
    _add_fact(
        session_factory,
        RUN_A,
        category="structure",
        fact_key="structure.directories",
        value={"count": 10, "empty_count": 2},
        source_type="FILE",
    )
    _add_fact(
        session_factory,
        RUN_A,
        category="structure",
        fact_key="structure.symlinks",
        value={"paths": ["tools/link"]},
        source_type="FILE",
    )
    _add_fact(
        session_factory,
        RUN_B,
        category="structure",
        fact_key="structure.directories",
        value={"count": 20, "empty_count": 4},
        source_type="FILE",
    )
    _add_fact(
        session_factory,
        RUN_B,
        category="structure",
        fact_key="structure.symlinks",
        value={"paths": ["tools/link", "docs/link"]},
        source_type="FILE",
    )
    _add_fact(
        session_factory,
        RUN_A,
        category="documentation",
        fact_key="readme",
        value={"paths": ["README.md"]},
        source_type="FILE",
    )
    _add_fact(
        session_factory,
        RUN_A,
        category="documentation",
        fact_key="license",
        value={"paths": ["LICENSE"]},
        source_type="FILE",
    )
    _add_fact(
        session_factory,
        RUN_B,
        category="documentation",
        fact_key="readme",
        value={"paths": ["README.md"]},
        source_type="FILE",
    )
    _add_fact(
        session_factory,
        RUN_B,
        category="documentation",
        fact_key="license",
        value={"paths": ["LICENSE"]},
        source_type="FILE",
    )

    _add_evidence(
        session_factory,
        101,
        RUN_A,
        REPO_A,
        category="languages",
        source_type="STATIC_ANALYSIS",
        observation="languages.python detected",
    )
    _add_evidence(
        session_factory,
        103,
        RUN_A,
        REPO_A,
        category="structure",
        observation="structure profile collected",
    )
    _add_evidence(
        session_factory,
        104,
        RUN_A,
        REPO_A,
        observation="README.md present at the repository root",
        validity=doc_evidence_validity,
    )
    _add_evidence(
        session_factory,
        105,
        RUN_A,
        REPO_A,
        observation="LICENSE present at the repository root",
        validity=doc_evidence_validity,
    )
    _add_evidence(
        session_factory,
        201,
        RUN_B,
        REPO_B,
        category="languages",
        source_type="STATIC_ANALYSIS",
        observation="languages.python detected",
    )
    _add_evidence(
        session_factory,
        203,
        RUN_B,
        REPO_B,
        category="structure",
        observation="structure profile collected",
    )
    _add_evidence(
        session_factory,
        204,
        RUN_B,
        REPO_B,
        observation="README.md present at the repository root",
        validity=doc_evidence_validity,
    )
    _add_evidence(
        session_factory,
        205,
        RUN_B,
        REPO_B,
        observation="LICENSE present at the repository root",
        validity=doc_evidence_validity,
    )
    if include_dependencies:
        _add_evidence(
            session_factory,
            102,
            RUN_A,
            REPO_A,
            category="dependencies",
            source_type="MANIFEST",
            observation="pyproject manifest parsed",
        )
        _add_evidence(
            session_factory,
            202,
            RUN_B,
            REPO_B,
            category="dependencies",
            source_type="MANIFEST",
            observation="pyproject manifest parsed",
        )
    return REPO_A, REPO_B, RUN_A, RUN_B


# --- LLM client helpers (the P8-3 convention) -----------------------------------


def make_llm_client(
    *, content: str | None = None, error: Exception | None = None
) -> MagicMock:
    """A mocked ``OpenAIClient`` - no real endpoint calls (P5-4 convention)."""
    client = MagicMock(spec=OpenAIClient)
    if error is not None:
        client.chat_completion.side_effect = error
    else:
        client.chat_completion.return_value = ChatCompletionResponse(
            content=content if content is not None else "",
            model="stub-model",
            finish_reason="stop",
            usage=None,
        )
    return client


def purpose_payload(**overrides: object) -> str:
    """A valid single-dimension comparison JSON string citing all grounding."""
    payload: dict[str, object] = {
        "score": 85,
        "explanation": "Both projects are task-management web APIs.",
        "evidence_ids": GROUNDING_IDS,
        "confidence_label": "high",
    }
    payload.update(overrides)
    return json.dumps(payload)


def standard_client(**overrides: object) -> MagicMock:
    """The happy-path mocked client (score 85 - above the derivation bar)."""
    return make_llm_client(content=purpose_payload(**overrides))


def _relation_count(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(RepositoryRelation)) or 0


def _skip_pairs(outcome: ComparisonOutcome) -> list[tuple[str, str]]:
    return [(skip.relation_type, skip.reason) for skip in outcome.skips]


# --- signature + guards ---------------------------------------------------------


def test_entry_signature_pin() -> None:
    """The entry contract: repository pair + injected client + session only.

    No settings parameter (necessity never demonstrated - AGENTS.md), no
    run parameters (run resolution is internal), the LLM client is
    parameter-injected (the P8-3 client-injection discipline; the
    ``llm_enabled``/``llm_model`` gate is P8-5 scope).
    """
    parameters = list(inspect.signature(compare_repositories).parameters)
    assert parameters == ["session", "repository_a_id", "repository_b_id", "llm_client"]


def test_self_pair_guard_raises_value_error(
    session_factory: sessionmaker[Session],
) -> None:
    """P8-1 ruling 4: a comparison needs two repositories (ruling 4)."""
    repository_id = _add_repository(session_factory, 10, full_name="octocat/alpha")
    with session_factory() as session, pytest.raises(ValueError) as excinfo:
        compare_repositories(session, repository_id, repository_id, standard_client())
    assert str(repository_id) in str(excinfo.value)
    with session_factory() as session:
        assert _relation_count(session) == 0


@pytest.mark.parametrize("missing_side", ["a", "b"])
def test_missing_repository_raises_not_found(
    session_factory: sessionmaker[Session], missing_side: str
) -> None:
    """The single-source error class (P7-2 W-1 cross-module import
    precedent); the fixed opaque message carries no content."""
    present = _add_repository(session_factory, 10, full_name="octocat/alpha")
    missing = uuid.UUID(int=99)
    args = (missing, present) if missing_side == "a" else (present, missing)
    with (
        session_factory() as session,
        pytest.raises(AnalysisRepositoryNotFoundError) as excinfo,
    ):
        compare_repositories(session, args[0], args[1], standard_client())
    assert str(excinfo.value) == "repository not found"


def test_same_run_guard_defensive(
    session_factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Both sides resolving to one run -> ValueError (defensive; the FK makes
    it unreachable through distinct repository rows - pinned with a faked
    resolver, the P3-3/P3-4 module-attribute seam precedent)."""
    repository_a = _add_repository(session_factory, 10, full_name="octocat/alpha")
    repository_b = _add_repository(session_factory, 11, full_name="octocat/beta")
    _add_run(session_factory, 1, repository_a, started_at=T_JAN)
    with session_factory() as session:
        run_row = session.get(AnalysisRun, RUN_A)
    assert run_row is not None
    monkeypatch.setattr(
        comparison_orchestration,
        "_latest_comparable_run",
        lambda _session, _repository_id: run_row,
    )
    with (
        session_factory() as session,
        pytest.raises(ValueError) as excinfo,
    ):
        compare_repositories(session, repository_a, repository_b, standard_client())
    assert str(RUN_A) in str(excinfo.value)


# --- run resolution ruling -------------------------------------------------------


def test_run_resolution_latest_comparable_wins(
    session_factory: sessionmaker[Session],
) -> None:
    """The latest terminal non-FAILED run per repository; ``(started_at, id)``
    DESC (P7-1 convention). FAILED/PENDING are excluded even when newer;
    PARTIALLY_SUCCEEDED is comparable; an id tie-break decides equal
    ``started_at``. Observability: the persisted rows reference the
    resolved runs."""
    _add_repository(session_factory, 10, full_name="octocat/alpha")
    _add_repository(session_factory, 11, full_name="octocat/beta")
    # Side A run history: older SUCCEEDED, newer FAILED, newest PENDING,
    # then two same-timestamp comparables (14 PARTIALLY / 15 SUCCEEDED -
    # the id DESC tie-break resolves to 15).
    _add_run(session_factory, 11, REPO_A, status="SUCCEEDED", started_at=T_JAN)
    _add_run(
        session_factory, 12, REPO_A, status="FAILED", started_at=datetime(2026, 6, 1)
    )
    _add_run(
        session_factory, 13, REPO_A, status="PENDING", started_at=datetime(2026, 7, 1)
    )
    _add_run(
        session_factory,
        14,
        REPO_A,
        status="PARTIALLY_SUCCEEDED",
        started_at=datetime(2026, 3, 1),
    )
    resolved_run = _add_run(
        session_factory, 15, REPO_A, status="SUCCEEDED", started_at=datetime(2026, 3, 1)
    )
    # The resolved run carries the facts/evidence (the losers carry none -
    # resolving to them would skip every dimension and empty ``rows``).
    _add_fact(
        session_factory,
        resolved_run,
        category="languages",
        fact_key="languages.python",
        value={},
    )
    _add_fact(
        session_factory,
        resolved_run,
        category="dependencies",
        fact_key="dependencies.pyproject",
        value={"dependencies": ["fastapi>=0.1"]},
        source_type="MANIFEST",
    )
    _add_evidence(
        session_factory,
        111,
        resolved_run,
        REPO_A,
        category="languages",
        source_type="STATIC_ANALYSIS",
    )
    _add_evidence(
        session_factory,
        112,
        resolved_run,
        REPO_A,
        category="dependencies",
        source_type="MANIFEST",
    )
    _add_run(session_factory, 2, REPO_B, started_at=T_FEB)
    _add_fact(
        session_factory,
        RUN_B,
        category="languages",
        fact_key="languages.python",
        value={},
    )
    _add_fact(
        session_factory,
        RUN_B,
        category="dependencies",
        fact_key="dependencies.pyproject",
        value={"dependencies": ["fastapi>=0.1"]},
        source_type="MANIFEST",
    )
    _add_evidence(
        session_factory,
        211,
        RUN_B,
        REPO_B,
        category="languages",
        source_type="STATIC_ANALYSIS",
    )
    _add_evidence(
        session_factory,
        212,
        RUN_B,
        REPO_B,
        category="dependencies",
        source_type="MANIFEST",
    )

    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, standard_client())
        # Canonical pair: str(run 2) < str(run 15) -> source=RUN_B, target=15.
        assert len(outcome.rows) == 1
        row = outcome.rows[0]
        assert row.relation_type == "TECH_STACK_SIMILARITY"
        assert row.source_analysis_run_id == RUN_B
        assert row.target_analysis_run_id == uuid.UUID(int=15)
        excluded = {
            uuid.UUID(int=11),
            uuid.UUID(int=12),
            uuid.UUID(int=13),
            uuid.UUID(int=14),
        }
        assert row.source_analysis_run_id not in excluded
        assert row.target_analysis_run_id not in excluded


def test_side_without_run_skips_all_dimensions(
    session_factory: sessionmaker[Session],
) -> None:
    """A repository without a comparable run contributes no facts/evidence:
    every dimension skips honestly (completion criterion 4), no row is
    persisted (zero-row outcome - no DB touch), and the LLM is never
    called (the grounding precondition gates it)."""
    _seed_standard_pair(session_factory)
    # Repo A keeps the full dataset; the compared counterpart was never
    # analyzed (no runs at all).
    lonely = _add_repository(session_factory, 12, full_name="octocat/lonely")
    client = standard_client()
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, lonely, client)
        assert outcome.rows == []
        assert _relation_count(session) == 0
        assert _skip_pairs(outcome) == [
            ("TECH_STACK_SIMILARITY", SKIP_NO_USABLE_SIGNALS),
            ("STRUCTURE_SIMILARITY", SKIP_NO_USABLE_SIGNALS),
            (PURPOSE_RELATION_TYPE, SKIP_NO_CITABLE_EVIDENCE),
        ]
    client.chat_completion.assert_not_called()


def test_both_sides_without_run_skip_all_dimensions(
    session_factory: sessionmaker[Session],
) -> None:
    """No runs on either side: the empty-facts skip code (the policy's
    pinned ``no_present_facts``) + the grounding precondition skip."""
    first = _add_repository(session_factory, 10, full_name="octocat/alpha")
    second = _add_repository(session_factory, 11, full_name="octocat/beta")
    client = standard_client()
    with session_factory() as session:
        outcome = compare_repositories(session, first, second, client)
        assert outcome.rows == []
        assert _skip_pairs(outcome) == [
            ("TECH_STACK_SIMILARITY", SKIP_NO_PRESENT_FACTS),
            ("STRUCTURE_SIMILARITY", SKIP_NO_PRESENT_FACTS),
            (PURPOSE_RELATION_TYPE, SKIP_NO_CITABLE_EVIDENCE),
        ]
    client.chat_completion.assert_not_called()


# --- normalization (ruling 1) ----------------------------------------------------


def test_normalization_canonical_pair_key_regardless_of_call_order(
    session_factory: sessionmaker[Session],
) -> None:
    """``(A, B)`` and ``(B, A)`` converge on one storage key: the canonical
    UUID-string order decides ``source``/``target``, never the call order.
    Two independent pairs are compared (one per call order) because the
    same pair twice is a conflict (ruling 2)."""
    # Pair 1: call order (A, B); run ids 1/2 -> canonical (1, 2).
    _seed_standard_pair(session_factory)
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, standard_client())
        assert all(
            row.source_analysis_run_id == RUN_A and row.target_analysis_run_id == RUN_B
            for row in outcome.rows
        )
    # Pair 2: repos 12/13 with runs 20/3 -> canonical (3, 20); the call
    # order is (20-side, 3-side) - the reversed string order.
    _add_repository(session_factory, 12, full_name="octocat/gamma")
    _add_repository(session_factory, 13, full_name="octocat/delta")
    run_gamma = _add_run(session_factory, 20, uuid.UUID(int=12), started_at=T_JAN)
    run_delta = _add_run(session_factory, 3, uuid.UUID(int=13), started_at=T_FEB)
    for run_id, repository_id in (
        (run_gamma, uuid.UUID(int=12)),
        (run_delta, uuid.UUID(int=13)),
    ):
        _add_fact(
            session_factory,
            run_id,
            category="languages",
            fact_key="languages.python",
            value={},
        )
        _add_evidence(
            session_factory,
            300 + int(run_id),
            run_id,
            repository_id,
            category="languages",
            source_type="STATIC_ANALYSIS",
        )
    with session_factory() as session:
        outcome = compare_repositories(
            session, uuid.UUID(int=12), uuid.UUID(int=13), standard_client()
        )
        assert outcome.rows, "the deterministic dimension must produce a row"
        assert all(
            row.source_analysis_run_id == run_delta
            and row.target_analysis_run_id == run_gamma
            for row in outcome.rows
        )
        assert str(outcome.rows[0].source_analysis_run_id) < str(
            outcome.rows[0].target_analysis_run_id
        )


# --- dimension + purpose assembly ------------------------------------------------


def test_happy_path_row_mapping_and_single_clock(
    session_factory: sessionmaker[Session],
) -> None:
    """The four-row happy path: the deterministic dimensions (TECH 75 /
    STRUCTURE 50 from the seeded overlap), the mapped purpose row (score +
    explanation passthrough, sorted evidence ids, ``sub_signals=()`` - no
    column), the derived row, the canonical pair keys, and one shared
    naive-UTC ``created_at`` (single clock - R-S2.4 mirror)."""
    _seed_standard_pair(session_factory)
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, standard_client())
        by_type = {row.relation_type: row for row in outcome.rows}
        assert set(by_type) == {
            "TECH_STACK_SIMILARITY",
            "STRUCTURE_SIMILARITY",
            PURPOSE_RELATION_TYPE,
            "POSSIBLE_DUPLICATE",
        }
        assert outcome.skips == []

        tech = by_type["TECH_STACK_SIMILARITY"]
        assert tech.source_analysis_run_id == RUN_A
        assert tech.target_analysis_run_id == RUN_B
        assert tech.similarity_score == 75  # mean(0.5 languages, 1.0 dependencies)
        assert "Languages: 1 shared of 2 union" in tech.explanation
        assert "Dependencies: 1 shared of 1 manifest fact keys" in tech.explanation
        assert tech.evidence_ids_json == sorted(
            str(uuid.UUID(int=row_id)) for row_id in (101, 102, 201, 202)
        )
        assert tech.id is not None
        assert tech.created_at is not None
        assert tech.created_at.tzinfo is None  # naive UTC

        structure = by_type["STRUCTURE_SIMILARITY"]
        assert structure.similarity_score == 50  # mean(0.5 symlinks, 0.5 directories)
        assert "Symlinks: 1 shared of 2 union" in structure.explanation
        assert "Directories: counts 10 vs 20" in structure.explanation

        purpose = by_type[PURPOSE_RELATION_TYPE]
        assert purpose.similarity_score == 85
        assert purpose.explanation == "Both projects are task-management web APIs."
        assert purpose.evidence_ids_json == sorted(GROUNDING_IDS)

        # One clock for the whole call (single ``utc_now_naive``).
        created_ats = {row.created_at for row in outcome.rows}
        assert len(created_ats) == 1


def test_purpose_skip_no_grounding_keeps_other_dimensions(
    session_factory: sessionmaker[Session],
) -> None:
    """The precondition skip (P8-3 handoff): either side without citable
    grounding -> ``SKIP_NO_CITABLE_EVIDENCE``, no row, no LLM call - while
    the deterministic dimensions save normally (a skip is not an error)."""
    _seed_standard_pair(session_factory, doc_evidence_validity="STALE")
    client = standard_client()
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, client)
        assert {row.relation_type for row in outcome.rows} == {
            "TECH_STACK_SIMILARITY",
            "STRUCTURE_SIMILARITY",
        }
        assert _skip_pairs(outcome) == [
            (PURPOSE_RELATION_TYPE, SKIP_NO_CITABLE_EVIDENCE)
        ]
    client.chat_completion.assert_not_called()


def test_purpose_skip_deferred_judgement_records_no_row(
    session_factory: sessionmaker[Session],
) -> None:
    """The deferred detection (P8-3 seam): ``score is None`` ->
    ``SKIP_DEFERRED_JUDGEMENT``, no purpose row, no derivation - the
    deterministic rows save normally."""
    _seed_standard_pair(session_factory)
    client = make_llm_client(
        content=purpose_payload(score=None, confidence_label="low")
    )
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, client)
        assert {row.relation_type for row in outcome.rows} == {
            "TECH_STACK_SIMILARITY",
            "STRUCTURE_SIMILARITY",
        }
        assert _skip_pairs(outcome) == [
            (PURPOSE_RELATION_TYPE, SKIP_DEFERRED_JUDGEMENT)
        ]
    client.chat_completion.assert_called_once()


# --- POSSIBLE_DUPLICATE derivation (ruling 5 - FR-08 :147) ------------------------


def test_derivation_never_fires_on_language_identity_alone(
    session_factory: sessionmaker[Session],
) -> None:
    """Constraint (i) pin: exact language match (languages sub-signal 1.0 -
    even a perfect overlap) plus a missing purpose grounding never derives
    a POSSIBLE_DUPLICATE row."""
    _seed_standard_pair(
        session_factory,
        languages_b=("python",),  # exact match with side A
        doc_evidence_validity="STALE",  # purpose grounding absent
    )
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, standard_client())
        assert "POSSIBLE_DUPLICATE" not in {row.relation_type for row in outcome.rows}
        tech = next(
            row for row in outcome.rows if row.relation_type == "TECH_STACK_SIMILARITY"
        )
        # The exact match is visible in the TECH row (and only there).
        assert tech.similarity_score == 100
        assert "Languages: 1 shared of 1 union" in tech.explanation


def test_derivation_below_threshold_does_not_fire(
    session_factory: sessionmaker[Session],
) -> None:
    """Constraint (i)/(v) pin: exact language match plus a LOW purpose
    score (40 < 70) never derives a POSSIBLE_DUPLICATE row - the purpose
    row itself still saves."""
    _seed_standard_pair(session_factory, languages_b=("python",))
    client = make_llm_client(content=purpose_payload(score=40))
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, client)
        by_type = {row.relation_type: row for row in outcome.rows}
        assert "POSSIBLE_DUPLICATE" not in by_type
        assert by_type[PURPOSE_RELATION_TYPE].similarity_score == 40


def test_derivation_requires_dependency_corroboration(
    session_factory: sessionmaker[Session],
) -> None:
    """The corroboration bar: a high purpose score without a dependencies
    sub-signal (no manifest facts at all) never derives - the semantic
    judgement alone is below the proposed rule's bar."""
    _seed_standard_pair(session_factory, include_dependencies=False)
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, standard_client())
        by_type = {row.relation_type: row for row in outcome.rows}
        assert "POSSIBLE_DUPLICATE" not in by_type
        # The TECH row exists on the languages signal alone (0.5 -> 50).
        assert by_type["TECH_STACK_SIMILARITY"].similarity_score == 50


def test_derivation_requires_shared_packages(
    session_factory: sessionmaker[Session],
) -> None:
    """The corroboration bar: disjoint dependency packages (zero shared
    normalized names) never derive - even with a high purpose score."""
    _seed_standard_pair(session_factory, dependencies_b=("django>=5.0",))
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, standard_client())
        by_type = {row.relation_type: row for row in outcome.rows}
        assert "POSSIBLE_DUPLICATE" not in by_type
        tech = by_type["TECH_STACK_SIMILARITY"]
        assert "packages: 0 shared" in tech.explanation


def test_derivation_fires_with_threshold_and_corroboration(
    session_factory: sessionmaker[Session],
) -> None:
    """The firing rule: purpose 85 >= 70 + 1 shared normalized package ->
    the derived row carries the passthrough score, the ASCII template with
    data tokens, the evidence union (purpose citations + TECH_STACK
    citations - FR-08 per-claim grounding), and sorted evidence ids."""
    _seed_standard_pair(session_factory)
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, standard_client())
        derived = next(
            row for row in outcome.rows if row.relation_type == "POSSIBLE_DUPLICATE"
        )
        assert derived.similarity_score == 85  # passthrough (no invention)
        assert "threshold 70" in derived.explanation
        assert "shared dependency packages: 1" in derived.explanation
        assert "language or framework identity alone" in derived.explanation
        expected_evidence = sorted(
            {
                *GROUNDING_IDS,
                *(str(uuid.UUID(int=row_id)) for row_id in (101, 102, 201, 202)),
            }
        )
        assert derived.evidence_ids_json == expected_evidence
        assert derived.evidence_ids_json  # non-empty (constraint iii)


# --- atomicity ruling -------------------------------------------------------------


def test_atomicity_semantic_error_persists_zero_rows(
    session_factory: sessionmaker[Session],
) -> None:
    """An LLM execution failure propagates (``ComparisonSemanticError``,
    the original chained) with **zero rows** persisted; the caller's
    session stays usable."""
    _seed_standard_pair(session_factory)
    client = make_llm_client(error=LLMAdapterError("endpoint unreachable"))
    with session_factory() as session:
        with pytest.raises(ComparisonSemanticError) as excinfo:
            compare_repositories(session, REPO_A, REPO_B, client)
        assert isinstance(excinfo.value.__cause__, LLMAdapterError)
        assert _relation_count(session) == 0
        # The session survives the failure (nothing was written).
        assert session.scalar(select(1)) == 1


def test_atomicity_attribution_mismatch_persists_zero_rows(
    session_factory: sessionmaker[Session],
) -> None:
    """The full-form run-to-repository validation (DATA_MODEL :85): a
    loaded evidence row pointing at the wrong repository is a data-
    integrity anomaly -> unwrapped ValueError citing the run/repository
    ids, zero rows, and no LLM call (validation precedes execution)."""
    _seed_standard_pair(session_factory)
    with session_factory() as session:
        row = session.get(Evidence, EVIDENCE_README_A)
        assert row is not None
        row.repository_id = REPO_B  # corrupt the attribution
        session.commit()
    client = standard_client()
    with session_factory() as session:
        with pytest.raises(ValueError) as excinfo:
            compare_repositories(session, REPO_A, REPO_B, client)
        message = str(excinfo.value)
        assert str(RUN_A) in message
        assert str(REPO_A) in message
        assert str(REPO_B) in message
        assert _relation_count(session) == 0
    client.chat_completion.assert_not_called()


def test_atomicity_skip_is_not_an_error(
    session_factory: sessionmaker[Session],
) -> None:
    """The skip/error distinction: an honest skip (precondition) records no
    row for its dimension while the other dimensions' rows commit - the
    call succeeds with a partial row set + a skip list."""
    _seed_standard_pair(session_factory, doc_evidence_validity="STALE")
    with session_factory() as session:
        outcome = compare_repositories(session, REPO_A, REPO_B, standard_client())
        assert len(outcome.rows) == 2  # the deterministic dimensions saved
        assert len(outcome.skips) == 1  # the purpose dimension deferred
        assert _relation_count(session) == 2


# --- conflict pre-checks (ruling 2) ------------------------------------------------


@pytest.mark.parametrize("reversed_call", [False, True])
def test_conflict_precheck_cites_run_ids(
    session_factory: sessionmaker[Session], reversed_call: bool
) -> None:
    """A same-run re-comparison is a conflict (ruling 2 - no silent
    overwrite): the early pair-level pre-check fires before facts load and
    before any LLM cost, citing the run ids + the existing types. The
    reversed call order converges through normalization - the app-layer
    check catches what the same-order UNIQUE cannot."""
    _seed_standard_pair(session_factory)
    _add_relation(
        session_factory,
        source_id=RUN_A,
        target_id=RUN_B,
        relation_type="TECH_STACK_SIMILARITY",
    )
    client = standard_client()
    args = (REPO_B, REPO_A) if reversed_call else (REPO_A, REPO_B)
    with session_factory() as session:
        with pytest.raises(ComparisonConflictError) as excinfo:
            compare_repositories(session, args[0], args[1], client)
        message = str(excinfo.value)
        assert str(RUN_A) in message
        assert str(RUN_B) in message
        assert "TECH_STACK_SIMILARITY" in message
        assert "silent overwrite" in message
        # The pre-seeded row stands; nothing new was written.
        assert _relation_count(session) == 1
    client.chat_completion.assert_not_called()


def test_integrity_error_backstop_wraps_and_rolls_back(
    session_factory: sessionmaker[Session],
) -> None:
    """The narrow IntegrityError backstop (P7-3 W-4 discipline): a commit-
    time integrity violation (here: a foreign-key misuse by a direct
    caller - the pre-check/race surface in production) rolls the session
    back and re-raises wrapped, with the original chained; the caller's
    session stays usable and zero rows persist."""
    _add_repository(session_factory, 10, full_name="octocat/alpha")
    run_a = _add_run(session_factory, 1, REPO_A, started_at=T_JAN)
    result = ComparisonDimensionResult(
        relation_type="TECH_STACK_SIMILARITY",
        score=50,
        explanation="backstop probe",
        evidence_ids=(str(EVIDENCE_LANG_A),),
        sub_signals=(),
    )
    bogus_run_id = uuid.UUID(int=999)  # never seeded - the FK rejects it
    with session_factory() as session:
        with pytest.raises(ComparisonConflictError) as excinfo:
            save_comparison_results(
                session,
                source_analysis_run_id=bogus_run_id,
                target_analysis_run_id=run_a,
                results=[result],
            )
        assert isinstance(excinfo.value.__cause__, IntegrityError)
        # Rollback kept the session usable; zero rows persisted.
        assert _relation_count(session) == 0
        assert session.scalar(select(1)) == 1


# --- logging discipline -------------------------------------------------------------


def test_logging_never_carries_repository_content(
    session_factory: sessionmaker[Session], caplog: pytest.LogCaptureFixture
) -> None:
    """P3-4/P5-5 discipline: the summary log carries run ids/counts/reason
    codes only - never repository content (the leak marker probe sits in
    the repository description and an evidence observation)."""
    _add_repository(
        session_factory,
        10,
        full_name="octocat/alpha",
        description=f"Alpha project {CONTENT_LEAK_MARKER}",
    )
    _add_repository(session_factory, 11, full_name="octocat/beta")
    _add_run(session_factory, 1, REPO_A, started_at=T_JAN)
    _add_run(session_factory, 2, REPO_B, started_at=T_FEB)
    _add_fact(
        session_factory,
        RUN_A,
        category="languages",
        fact_key="languages.python",
        value={},
    )
    _add_evidence(
        session_factory,
        101,
        RUN_A,
        REPO_A,
        category="languages",
        source_type="STATIC_ANALYSIS",
        observation=f"languages.python detected {CONTENT_LEAK_MARKER}",
    )
    caplog.set_level(logging.INFO)
    with session_factory() as session:
        compare_repositories(session, REPO_A, REPO_B, standard_client())
    assert CONTENT_LEAK_MARKER not in caplog.text
    assert "octocat/alpha" not in caplog.text
    assert str(RUN_A) in caplog.text
    assert "comparison computed" in caplog.text
