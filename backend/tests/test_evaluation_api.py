"""Evaluation/recommendation/improvement-spec API tests (Phase 7-2).

Covers the P7-2 acceptance criteria against the fixed wire contract
(rulings R-E1..R-E4; DEVELOPMENT_PLAN Phase 7 "API 연동" — the Evaluation
Review screen :184, the recommendation 근거 확인 :197, and the Flow D
improvement-spec markdown docs/PRD.md :57-62):

1. ``GET /analysis-runs/{run_id}/evaluations``: run scoping (other runs
   never mix in), the service ``(created_at, id)`` order passed through
   (no re-sorting at the route — the id tie-break pinned by inserting
   out of order), empty-list shape, ``score`` None passthrough (a
   deferred judgement is null, never zero — DATA_MODEL :102).
2. Recommendation 404 family: unknown + malformed run_id -> the identical
   opaque fixed message (the analysis router's run message, reused).
3. ``GET /analysis-runs/{run_id}/recommendation``: full-field 200
   envelope when present, **200 + null when absent** (a state, not a
   404 — ``get_recommendation`` 0..1; the availability philosophy
   mirror), run 404 family.
4. ``POST /analysis-runs/{run_id}/improvement-spec`` happy path: an
   IMPROVE fixture -> 200 ``{"markdown": ...}`` with the six FR-11
   headings and the generation warning (Flow D boundary) present.
5. Spec refusal 409 family: no recommendation / not IMPROVE / empty
   evaluations / no targets — all a single fixed message (the generator's
   internal ValueError messages are never reflected), run 404 family.
6. Contract-shape regression: the response key sets are pinned (the
   P7-4 frontend porting target) + the schema Literal mirrors pinned
   against the domain constants (the P7-1 W-4 drift-pin pattern).
7. No side effect: after a successful spec POST the recommendation and
   evaluation rows are unchanged (read + pure generation only —
   ``generate_recommendation`` is never called on this path).

Task constraints: no real network/GitHub; the real
``repository_intelligence.db`` is never touched (tmp_path SQLite); rows
are seeded by direct model construction (the P4-1/P6-5 ordering-test
pattern — explicit ids/timestamps for determinism). No repository code
execution; no LLM calls (the spec generator is a pure string function).
"""

import uuid
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import get_args
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.routes.analysis import _MSG_RUN_NOT_FOUND
from app.api.routes.evaluation import _MSG_SPEC_NOT_GENERATABLE
from app.api.schemas.evaluation import (
    EvaluationConfidenceLiteral,
    RecommendationConfidenceLiteral,
    RecommendedCategoryLiteral,
)
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun
from app.domain.evaluation.models import (
    EVALUATION_CONFIDENCE_LABELS,
    Evaluation,
)
from app.domain.recommendation.models import (
    RECOMMENDATION_CONFIDENCE_LABELS,
    RECOMMENDED_CATEGORIES,
    Recommendation,
)
from app.domain.repositories.models import Repository, utc_now_naive
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    get_session,
)
from app.main import create_app

# The 9 EvaluationOut review fields (ruling R-E3 — grade stays out, R4).
_EVALUATION_FIELDS = {
    "id",
    "criterion",
    "score",
    "confidence_label",
    "reasoning",
    "evidence_ids",
    "limitations",
    "missing_information",
    "created_at",
}

# The 9 RecommendationOut fields (DATA_MODEL :104-124).
_RECOMMENDATION_FIELDS = {
    "id",
    "analysis_run_id",
    "recommended_category",
    "summary",
    "rationale",
    "overall_confidence",
    "evidence_ids",
    "limitations",
    "created_at",
}

# FR-11 (:168-175) canonical heading names, in document order.
_FR11_HEADINGS = (
    "## 개선 목표",
    "## 관련 근거",
    "## 작업 범위",
    "## 금지 사항",
    "## 기대 결과",
    "## 완료 조건",
)


# --- fixtures / helpers -------------------------------------------------------


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """Isolated SQLite engine with the declarative schema (P1-1 convention)."""
    url = f"sqlite:///{(tmp_path / 'evaluation_api_test.db').as_posix()}"
    engine = build_engine(url)
    Base.metadata.create_all(engine)
    try:
        yield build_session_factory(engine)
    finally:
        engine.dispose()


def _hermetic_settings() -> Settings:
    """Settings that keep real ``.env`` values out of the app under test
    (the repositories/analysis API test pattern — in-memory db URL since
    ``get_session`` is overridden, empty token)."""
    return Settings(database_url="sqlite://", github_token="")


def _build_app(session_factory: sessionmaker[Session]) -> FastAPI:
    """``create_app`` with ``get_session`` overridden (P1-3 convention)."""
    application = create_app(_hermetic_settings())

    def override_get_session() -> Iterator[Session]:
        yield session_factory()

    application.dependency_overrides[get_session] = override_get_session
    return application


@pytest.fixture
def app(session_factory: sessionmaker[Session]) -> FastAPI:
    return _build_app(session_factory)


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app)


def _seed_repository(
    session_factory: sessionmaker[Session],
    *,
    external_id: str = "1",
    full_name: str = "acme/widgets",
) -> uuid.UUID:
    """Seed one repository row; return its id (direct construction — the
    P4-3/P7-1 ``_seed_repository`` pattern)."""
    with session_factory() as session:
        repository = Repository(
            provider="GITHUB",
            external_id=external_id,
            full_name=full_name,
            name=full_name.split("/")[-1],
            visibility="PUBLIC",
            html_url=f"https://github.com/{full_name}",
            clone_url=f"https://github.com/{full_name}.git",
        )
        session.add(repository)
        session.commit()
        return repository.id


def _seed_run(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    *,
    run_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Seed one analysis run (direct model construction — the P4-3
    ``_seed_run`` pattern); explicit ``run_id`` gives determinism.
    Returns the run id."""
    with session_factory() as session:
        run = AnalysisRun(
            repository_id=repository_id,
            status="SUCCEEDED",
            analyzer_version="1.0.0",
            evaluation_schema_version="1",
        )
        if run_id is not None:
            run.id = run_id
        session.add(run)
        session.commit()
        return run.id


def _seed_evaluation(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    *,
    criterion: str,
    score: int | None,
    reasoning: str = "test reasoning",
    confidence_label: str = "HIGH",
    evidence_ids: tuple[str, ...] = ("e1",),
    limitations: tuple[str, ...] = (),
    missing: tuple[str, ...] | None = None,
    created_at: datetime | None = None,
    eval_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Seed one evaluation row (direct model construction — the P4-1
    ordering-test pattern). ``missing=None`` writes the R3 column as NULL;
    a tuple (even empty) writes a list. Explicit ``eval_id``/``created_at``
    give the ordering tests determinism. Returns the row id."""
    with session_factory() as session:
        row = Evaluation(
            analysis_run_id=run_id,
            criterion=criterion,
            score=score,
            reasoning=reasoning,
            confidence_label=confidence_label,
            evidence_ids_json=list(evidence_ids),
            limitations_json=list(limitations),
            missing_information_json=list(missing) if missing is not None else None,
            created_at=created_at or utc_now_naive(),
        )
        if eval_id is not None:
            row.id = eval_id
        session.add(row)
        session.commit()
        return row.id


def _seed_recommendation(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    *,
    category: str = "IMPROVE",
    summary: str = "IMPROVE derived from the weak criteria.",
    rationale: str = "Gate check: no NEEDS_REVIEW gate fired.",
    overall_confidence: str = "MEDIUM",
    evidence_ids: tuple[str, ...] = ("e1",),
    limitations: tuple[str, ...] = (),
    rec_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Seed one recommendation row (direct model construction — the P6-4
    persisted shape). Returns the row id."""
    with session_factory() as session:
        row = Recommendation(
            analysis_run_id=run_id,
            recommended_category=category,
            summary=summary,
            rationale=rationale,
            overall_confidence=overall_confidence,
            evidence_ids_json=list(evidence_ids),
            limitations_json=list(limitations),
        )
        if rec_id is not None:
            row.id = rec_id
        session.add(row)
        session.commit()
        return row.id


def _seed_improve_fixture(
    session_factory: sessionmaker[Session],
    *,
    full_name: str = "acme/widgets",
) -> tuple[uuid.UUID, uuid.UUID]:
    """A happy-path spec fixture: repository -> run -> IMPROVE
    recommendation -> evaluations (one weak, one deferred, one fine).
    Returns ``(run_id, recommendation_id)``."""
    repository_id = _seed_repository(session_factory, full_name=full_name)
    run_id = _seed_run(session_factory, repository_id)
    recommendation_id = _seed_recommendation(session_factory, run_id)
    _seed_evaluation(
        session_factory,
        run_id,
        criterion="documentation",
        score=40,
        evidence_ids=("e-doc",),
        limitations=("limited doc",),
        reasoning="docs are thin",
    )
    _seed_evaluation(
        session_factory,
        run_id,
        criterion="testing_verification",
        score=None,
        evidence_ids=("e-test",),
        missing=("no CI workflow found",),
        reasoning="deferred — no test signal",
    )
    _seed_evaluation(
        session_factory,
        run_id,
        criterion="purpose_clarity",
        score=85,
        reasoning="purpose is clear",
    )
    return run_id, recommendation_id


# --- schema drift pin ----------------------------------------------------------


def test_schema_literals_mirror_domain_constants() -> None:
    # The API schema Literals mirror the domain constants exactly (the
    # P7-1 W-4 pattern); this pins against drift. The two confidence
    # constants stay separate mirrors even though their values coincide
    # (domain autonomy — domain/recommendation keeps its own constant).
    assert set(get_args(RecommendedCategoryLiteral)) == RECOMMENDED_CATEGORIES
    assert (
        set(get_args(RecommendationConfidenceLiteral))
        == RECOMMENDATION_CONFIDENCE_LABELS
    )
    assert set(get_args(EvaluationConfidenceLiteral)) == EVALUATION_CONFIDENCE_LABELS


# --- 1. GET /analysis-runs/{run_id}/evaluations --------------------------------


def test_list_evaluations_scoped_and_ordered(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # Run scoping (other runs' evaluations never mix in) + the service
    # (created_at, id) order passed through unchanged (ruling R-E2 — no
    # re-sorting at the route). The id tie-break is pinned by inserting
    # the higher-id deferred-tie row BEFORE the lower-id one: insertion
    # order (A, C, B) must not leak — the response order is (A, B, C).
    repo_a = _seed_repository(session_factory, external_id="1", full_name="octocat/a")
    repo_b = _seed_repository(session_factory, external_id="2", full_name="octocat/b")
    run_a = _seed_run(session_factory, repo_a, run_id=uuid.UUID(int=10))
    run_b = _seed_run(session_factory, repo_b, run_id=uuid.UUID(int=20))
    early = datetime(2026, 12, 27, 8, 0, 0)
    late = datetime(2026, 12, 27, 9, 0, 0)
    id_a = _seed_evaluation(
        session_factory,
        run_a,
        criterion="purpose_clarity",
        score=80,
        created_at=early,
        eval_id=uuid.UUID(int=100),
    )
    # Inserted out of id order on purpose (C before B) to pin the tie-break.
    _seed_evaluation(
        session_factory,
        run_a,
        criterion="documentation",
        score=40,
        created_at=late,
        eval_id=uuid.UUID(int=300),
    )
    id_b = _seed_evaluation(
        session_factory,
        run_a,
        criterion="testing_verification",
        score=None,
        created_at=late,
        eval_id=uuid.UUID(int=200),
    )
    # A different run's evaluation (earliest created_at) must never appear.
    _seed_evaluation(
        session_factory,
        run_b,
        criterion="reusability",
        score=70,
        created_at=datetime(2026, 12, 27, 7, 0, 0),
        eval_id=uuid.UUID(int=400),
    )

    response = client.get(f"/analysis-runs/{run_a}/evaluations")
    body = response.json()

    assert response.status_code == 200
    assert set(body) == {"items", "count"}
    assert body["count"] == 3
    # (created_at, id) ASC: 08:00 first; the 09:00 tie -> id 200 before 300.
    assert [item["id"] for item in body["items"]] == [
        str(id_a),
        str(id_b),
        str(uuid.UUID(int=300)),
    ]
    # Run scoping: every item belongs to run A.
    assert all(item["criterion"] != "reusability" for item in body["items"])


def test_list_evaluations_empty_shape(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # A run without evaluations: the same list envelope, empty.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)

    response = client.get(f"/analysis-runs/{run_id}/evaluations")

    assert response.status_code == 200
    assert response.json() == {"items": [], "count": 0}


def test_list_evaluations_score_null_passthrough(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # score None = a deferred (보류) judgement -> null, never zero
    # (DATA_MODEL :102; AGENTS "missing data is not a negative fact"). A
    # real 0 stays 0 (None and 0 are distinct). missing_information None
    # -> null (the R3 column); reasoning/evidence/limitations verbatim.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    id_null = _seed_evaluation(
        session_factory,
        run_id,
        criterion="documentation",
        score=None,
        reasoning="deferred judgement",
        missing=None,
    )
    id_zero = _seed_evaluation(
        session_factory,
        run_id,
        criterion="testing_verification",
        score=0,
        reasoning="no tests at all",
        missing=("no CI",),
        limitations=("thin suite",),
        evidence_ids=("e1", "e2"),
    )

    body = client.get(f"/analysis-runs/{run_id}/evaluations").json()
    by_id = {item["id"]: item for item in body["items"]}

    null_row = by_id[str(id_null)]
    assert null_row["score"] is None  # not 0 — 보류 stays null
    assert null_row["missing_information"] is None  # R3 null passthrough
    assert null_row["reasoning"] == "deferred judgement"
    zero_row = by_id[str(id_zero)]
    assert zero_row["score"] == 0  # a real zero stays zero (not conflated)
    assert zero_row["missing_information"] == ["no CI"]
    assert zero_row["limitations"] == ["thin suite"]
    assert zero_row["evidence_ids"] == ["e1", "e2"]


def test_list_evaluations_run_404_family(client: TestClient) -> None:
    # Unknown + malformed run_id -> the identical opaque fixed message
    # (the analysis router's run message, reused read-only — malformed ==
    # unknown, 404 not 422, no existence disclosure).
    unknown = client.get(f"/analysis-runs/{uuid.uuid4()}/evaluations")
    malformed = client.get("/analysis-runs/not-a-uuid/evaluations")

    assert unknown.status_code == 404
    assert unknown.json() == {"detail": _MSG_RUN_NOT_FOUND}
    assert malformed.status_code == 404
    assert malformed.json() == {"detail": _MSG_RUN_NOT_FOUND}


# --- 2. GET /analysis-runs/{run_id}/recommendation -----------------------------


def test_get_recommendation_full_fields(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # 200 envelope {"recommendation": {...}} with all 9 fields when the
    # run has a recommendation (the 근거 확인 surface :197).
    repository_id = _seed_repository(session_factory)
    # Parent before child (the P7-1 seed order): the run exists before the
    # recommendation references it (no reliance on FK non-enforcement).
    run_id = _seed_run(session_factory, repository_id, run_id=uuid.UUID(int=42))
    rec_id = _seed_recommendation(
        session_factory,
        run_id,
        category="IMPROVE",
        summary="IMPROVE from weak criteria",
        rationale="gate clear",
        overall_confidence="HIGH",
        evidence_ids=("e1", "e2"),
        limitations=("lim",),
        rec_id=uuid.UUID(int=77),
    )

    response = client.get(f"/analysis-runs/{run_id}/recommendation")
    body = response.json()

    assert response.status_code == 200
    assert set(body) == {"recommendation"}
    rec = body["recommendation"]
    assert set(rec) == _RECOMMENDATION_FIELDS
    assert rec["id"] == str(rec_id)
    UUID(rec["id"])  # uuid-form string (opaque discipline)
    assert rec["analysis_run_id"] == str(run_id)
    assert rec["recommended_category"] == "IMPROVE"
    assert rec["summary"] == "IMPROVE from weak criteria"
    assert rec["rationale"] == "gate clear"
    assert rec["overall_confidence"] == "HIGH"
    assert rec["evidence_ids"] == ["e1", "e2"]
    assert rec["limitations"] == ["lim"]


def test_get_recommendation_absent_returns_null(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # A run WITHOUT a recommendation: 200 + {"recommendation": null} —
    # a state, not an error (get_recommendation 0..1; ruling R-E2; the
    # availability philosophy mirror "결측은 부정 사실 아님"). NOT a 404.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)

    response = client.get(f"/analysis-runs/{run_id}/recommendation")

    assert response.status_code == 200
    assert response.json() == {"recommendation": None}


def test_get_recommendation_run_404_family(client: TestClient) -> None:
    # The run-existence check is independent of the recommendation's
    # presence: unknown + malformed run_id -> the identical opaque 404.
    unknown = client.get(f"/analysis-runs/{uuid.uuid4()}/recommendation")
    malformed = client.get("/analysis-runs/not-a-uuid/recommendation")

    assert unknown.status_code == 404
    assert unknown.json() == {"detail": _MSG_RUN_NOT_FOUND}
    assert malformed.status_code == 404
    assert malformed.json() == {"detail": _MSG_RUN_NOT_FOUND}


# --- 3. POST /analysis-runs/{run_id}/improvement-spec --------------------------


def test_post_improvement_spec_happy_path(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # An IMPROVE fixture -> 200 {"markdown": ...} with the six FR-11
    # headings and the generation warning (Flow D :61-62 boundary)
    # present; the header carries the repository full name.
    run_id, _ = _seed_improve_fixture(session_factory, full_name="acme/widgets")

    response = client.post(f"/analysis-runs/{run_id}/improvement-spec")
    body = response.json()

    assert response.status_code == 200
    assert set(body) == {"markdown"}
    markdown = body["markdown"]
    assert isinstance(markdown, str)
    # The six FR-11 canonical headings, each present.
    for heading in _FR11_HEADINGS:
        assert heading in markdown
    # The generation warning (Flow D boundary) passes through verbatim.
    assert "- 생성 경고: AI 파생 초안 — 사용자 검토 필요" in markdown
    assert "RepoLens는 코드를 수정하지 않으며" in markdown
    # Header + metadata carry the repository full name and category.
    assert "# 개선 작업 명세서 — acme/widgets" in markdown
    assert "추천 카테고리: IMPROVE" in markdown


def test_post_improvement_spec_no_recommendation_returns_409(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # A run with evaluations but NO recommendation: 409 single fixed
    # message (the route refuses before the generator; the internal
    # cause is diagnosed via the recommendation endpoint).
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    _seed_evaluation(
        session_factory,
        run_id,
        criterion="documentation",
        score=40,
    )

    response = client.post(f"/analysis-runs/{run_id}/improvement-spec")

    assert response.status_code == 409
    assert response.json() == {"detail": _MSG_SPEC_NOT_GENERATABLE}


def test_post_improvement_spec_not_improve_returns_409(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # A KEEP recommendation (Flow D is improvement-only): 409 single
    # fixed message; the generator's internal "limited to IMPROVE"
    # message is never reflected.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    _seed_recommendation(session_factory, run_id, category="KEEP")
    _seed_evaluation(
        session_factory,
        run_id,
        criterion="documentation",
        score=40,
    )

    response = client.post(f"/analysis-runs/{run_id}/improvement-spec")

    assert response.status_code == 409
    assert response.json() == {"detail": _MSG_SPEC_NOT_GENERATABLE}
    assert "limited to IMPROVE" not in response.text
    assert "generate_improvement_spec_markdown" not in response.text


def test_post_improvement_spec_empty_evaluations_returns_409(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # An IMPROVE recommendation but NO evaluations (the policy
    # precondition — seed the run + recommendation only): 409 single
    # fixed message; the generator's "requires at least one evaluation
    # row" message is never reflected.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    _seed_recommendation(session_factory, run_id, category="IMPROVE")

    response = client.post(f"/analysis-runs/{run_id}/improvement-spec")

    assert response.status_code == 409
    assert response.json() == {"detail": _MSG_SPEC_NOT_GENERATABLE}
    assert "requires at least one evaluation row" not in response.text


def test_post_improvement_spec_no_targets_returns_409(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # An IMPROVE recommendation whose evaluations are all scored >= 60
    # with none deferred (no improvement target): 409 single fixed
    # message; the generator's "no improvement targets" message is never
    # reflected.
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    _seed_recommendation(session_factory, run_id, category="IMPROVE")
    _seed_evaluation(session_factory, run_id, criterion="documentation", score=85)
    _seed_evaluation(
        session_factory, run_id, criterion="testing_verification", score=90
    )

    response = client.post(f"/analysis-runs/{run_id}/improvement-spec")

    assert response.status_code == 409
    assert response.json() == {"detail": _MSG_SPEC_NOT_GENERATABLE}
    assert "no improvement targets" not in response.text


def test_post_improvement_spec_run_404_family(client: TestClient) -> None:
    # Unknown + malformed run_id -> the identical opaque 404 (run
    # existence check precedes every refusal path).
    unknown = client.post(f"/analysis-runs/{uuid.uuid4()}/improvement-spec")
    malformed = client.post("/analysis-runs/not-a-uuid/improvement-spec")

    assert unknown.status_code == 404
    assert unknown.json() == {"detail": _MSG_RUN_NOT_FOUND}
    assert malformed.status_code == 404
    assert malformed.json() == {"detail": _MSG_RUN_NOT_FOUND}


# --- 4. contract shape regression (P7-4 porting target) ------------------------


def test_contract_key_sets_pinned(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # The response key sets are fixed (the P7-4 frontend client ports this
    # contract verbatim): evaluation item (9 fields), list envelope
    # ({"items", "count"}), recommendation envelope ({"recommendation"}),
    # recommendation item (9 fields), spec envelope ({"markdown"}).
    run_id, _ = _seed_improve_fixture(session_factory)

    eval_body = client.get(f"/analysis-runs/{run_id}/evaluations").json()
    rec_body = client.get(f"/analysis-runs/{run_id}/recommendation").json()
    spec_body = client.post(f"/analysis-runs/{run_id}/improvement-spec").json()

    assert set(eval_body) == {"items", "count"}
    assert set(eval_body["items"][0]) == _EVALUATION_FIELDS
    assert set(rec_body) == {"recommendation"}
    assert set(rec_body["recommendation"]) == _RECOMMENDATION_FIELDS
    assert set(spec_body) == {"markdown"}


# --- 5. no side effect (read + pure generation only) ---------------------------


def test_post_improvement_spec_no_side_effects(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # After a successful spec POST the recommendation and evaluation rows
    # are unchanged (count, ids, and a field value) — the endpoint reads
    # rows and renders the pure generator only; generate_recommendation
    # is never called on this path (ruling R-E2).
    run_id, recommendation_id = _seed_improve_fixture(session_factory)

    with session_factory() as session:
        rec_before = session.scalar(select(func.count()).select_from(Recommendation))
        eval_ids_before = sorted(
            str(row)
            for row in session.scalars(
                select(Evaluation.id).where(Evaluation.analysis_run_id == run_id)
            )
        )
        rec_row_before = session.get(Recommendation, recommendation_id)
        summary_before = rec_row_before.summary

    response = client.post(f"/analysis-runs/{run_id}/improvement-spec")
    assert response.status_code == 200

    with session_factory() as session:
        rec_after = session.scalar(select(func.count()).select_from(Recommendation))
        eval_ids_after = sorted(
            str(row)
            for row in session.scalars(
                select(Evaluation.id).where(Evaluation.analysis_run_id == run_id)
            )
        )
        rec_row_after = session.get(Recommendation, recommendation_id)

    assert rec_after == rec_before == 1  # no new recommendation row
    assert eval_ids_after == eval_ids_before  # no evaluation added/removed
    assert rec_row_after.summary == summary_before  # row content unchanged
