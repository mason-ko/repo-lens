"""User decision API tests (Phase 7-3).

Covers the P7-3 acceptance criteria against the fixed wire contract
(ruling R-D1; DEVELOPMENT_PLAN Phase 7 — the Decision History screen
:185, the "최종 분류 변경" task :194, and the completion criterion
"사용자가 최종 분류를 변경 가능" :200; PRD FR-06/FR-10):

1. ``POST /repositories/{repository_id}/decisions``: happy path (field
   fidelity + append-only new row — a second record adds, never
   updates), invalid category 422 fixed message (the submitted value
   is never reflected), repository 404 family (unknown + malformed —
   the identical opaque fixed message), ``recommendation_id`` reference
   storage (an existing row).
2. ``GET /repositories/{repository_id}/decisions/current``: no history
   -> **200 + null** (a state, not a 404 — the availability philosophy
   mirror; the P7-2 recommendation envelope precedent), most recent of
   two seeded rows (explicit ``created_at`` — the P6-5 determinism
   pattern), repository 404 family.
3. ``GET /repositories/{repository_id}/decisions/history``: the service
   ``(created_at, id)`` ascending order passed through (explicit
   ``created_at`` tie + out-of-order insertion pins the id tie-break —
   the P6-5/P7-2 precedent), repository scoping (other repositories'
   decisions never mix in).
4. Separation (ruling R-D1/R-D5 — :171 "AI 추천이 사용자 결정을
   덮어쓰지 않음"): after a record referencing a recommendation, the
   recommendation row is unchanged (row comparison) and the response
   carries decision fields only (response-side).
5. Contract-shape regression: the response key sets are pinned (the
   P7-4 frontend porting target) + the schema Literal mirror pinned
   against the domain constants (the P7-1/P7-2 W-4 drift-pin pattern).

Task constraints: no real network/GitHub; the real
``repository_intelligence.db`` is never touched (tmp_path SQLite); rows
are seeded by direct model construction (the P4-1/P6-5/P7-1
ordering-test pattern — explicit ids/timestamps for determinism). No
repository code execution; no LLM calls (the decision surface is
pure persistence + reads).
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

from app.api.routes.analysis import _MSG_REPOSITORY_NOT_FOUND
from app.api.routes.decision import _MSG_INVALID_CATEGORY
from app.api.schemas.decision import FinalCategoryLiteral
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun
from app.domain.recommendation.models import (
    RECOMMENDED_CATEGORIES,
    Recommendation,
    UserDecision,
)
from app.domain.repositories.models import Repository, utc_now_naive
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    get_session,
)
from app.main import create_app

# The 6 DecisionOut fields (DATA_MODEL :126-137 — no grade-family field).
_DECISION_FIELDS = {
    "id",
    "repository_id",
    "recommendation_id",
    "final_category",
    "decision_reason",
    "created_at",
}


# --- fixtures / helpers -------------------------------------------------------


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """Isolated SQLite engine with the declarative schema (P1-1 convention)."""
    url = f"sqlite:///{(tmp_path / 'decision_api_test.db').as_posix()}"
    engine = build_engine(url)
    Base.metadata.create_all(engine)
    try:
        yield build_session_factory(engine)
    finally:
        engine.dispose()


def _hermetic_settings() -> Settings:
    """Settings that keep real ``.env`` values out of the app under test
    (the repositories/analysis/evaluation API test pattern — in-memory db
    URL since ``get_session`` is overridden, empty token)."""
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
    P4-3/P7-1/P7-2 ``_seed_repository`` pattern)."""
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
    """Seed one analysis run (direct model construction — the P7-2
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


def _seed_recommendation(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    *,
    category: str = "IMPROVE",
    rec_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Seed one recommendation row (direct model construction — the P7-2
    persisted shape, minimal fields). Returns the row id."""
    with session_factory() as session:
        row = Recommendation(
            analysis_run_id=run_id,
            recommended_category=category,
            summary="IMPROVE derived from the weak criteria.",
            rationale="Gate check: no NEEDS_REVIEW gate fired.",
            overall_confidence="MEDIUM",
            evidence_ids_json=["e1"],
            limitations_json=[],
        )
        if rec_id is not None:
            row.id = rec_id
        session.add(row)
        session.commit()
        return row.id


def _seed_decision(
    session_factory: sessionmaker[Session],
    repository_id: uuid.UUID,
    *,
    final_category: str = "KEEP",
    recommendation_id: uuid.UUID | None = None,
    decision_reason: str | None = None,
    created_at: datetime | None = None,
    decision_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Seed one user decision row (direct model construction — the P6-5
    ordering-test pattern). Explicit ``decision_id``/``created_at`` give
    the ordering tests determinism. Returns the row id."""
    with session_factory() as session:
        row = UserDecision(
            repository_id=repository_id,
            recommendation_id=recommendation_id,
            final_category=final_category,
            decision_reason=decision_reason,
            created_at=created_at or utc_now_naive(),
        )
        if decision_id is not None:
            row.id = decision_id
        session.add(row)
        session.commit()
        return row.id


# --- schema drift pin ----------------------------------------------------------


def test_schema_literals_mirror_domain_constants() -> None:
    # The API schema Literal mirrors the domain constant exactly (the
    # P7-1/P7-2 W-4 pattern); this pins against drift. The user decision
    # path accepts all six categories (R-D2.1 — DELETE_CANDIDATE is the
    # user's path; the P6-3 unreachable rule governs the AI output only).
    assert set(get_args(FinalCategoryLiteral)) == RECOMMENDED_CATEGORIES


# --- 1. POST /repositories/{repository_id}/decisions ---------------------------


def test_record_decision_happy_path(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # Field fidelity (all 6 DATA_MODEL :126-137 fields verbatim) + the
    # append-only new row: a second record ADDS a row and never updates
    # the first (R-D2.2 — DATA_MODEL :137/:183).
    repository_id = _seed_repository(session_factory)

    first = client.post(
        f"/repositories/{repository_id}/decisions",
        json={
            "final_category": "KEEP",
            "recommendation_id": None,
            "decision_reason": "actively maintained",
        },
    )
    body = first.json()

    assert first.status_code == 200
    assert set(body) == _DECISION_FIELDS
    assert body["repository_id"] == str(repository_id)
    assert body["final_category"] == "KEEP"
    assert body["decision_reason"] == "actively maintained"
    assert body["recommendation_id"] is None  # a direct decision (DATA_MODEL :131)
    UUID(body["id"])  # uuid-form string (opaque discipline)
    first_id = body["id"]

    # The persisted row matches the response (the service committed it).
    with session_factory() as session:
        row = session.get(UserDecision, UUID(first_id))
        assert row is not None
        assert row.final_category == "KEEP"
        assert row.decision_reason == "actively maintained"
        assert row.repository_id == repository_id

    # Append-only: a second record (optional fields omitted) inserts a
    # NEW row; the first row is untouched.
    second = client.post(
        f"/repositories/{repository_id}/decisions",
        json={"final_category": "IMPROVE"},
    )
    assert second.status_code == 200
    assert second.json()["final_category"] == "IMPROVE"
    assert second.json()["id"] != first_id

    with session_factory() as session:
        count = session.scalar(
            select(func.count())
            .select_from(UserDecision)
            .where(UserDecision.repository_id == repository_id)
        )
        assert count == 2  # two rows — appended, never updated
        first_row = session.get(UserDecision, UUID(first_id))
        assert first_row.final_category == "KEEP"  # unchanged


def test_record_decision_invalid_category_returns_422(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # An out-of-vocabulary category -> 422 with the SINGLE fixed message
    # (the service validator's ValueError mapped — ruling R-D1); the
    # submitted value is NEVER reflected (opaque), and the validator
    # fast-fails before any DB touch (no row committed).
    repository_id = _seed_repository(session_factory)

    response = client.post(
        f"/repositories/{repository_id}/decisions",
        json={"final_category": "not-a-category"},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": _MSG_INVALID_CATEGORY}
    assert "not-a-category" not in response.text  # value not reflected
    with session_factory() as session:
        count = session.scalar(
            select(func.count())
            .select_from(UserDecision)
            .where(UserDecision.repository_id == repository_id)
        )
        assert count == 0  # fast-fail: no DB side effect


def test_record_decision_repository_404_family(client: TestClient) -> None:
    # Unknown + malformed repository_id -> the identical opaque fixed
    # message (the analysis router's repository message, reused
    # read-only — malformed == unknown, P4-3 decision 1; no existence
    # disclosure, 422 not invented for the path id).
    unknown = client.post(
        f"/repositories/{uuid.uuid4()}/decisions",
        json={"final_category": "KEEP"},
    )
    malformed = client.post(
        "/repositories/not-a-uuid/decisions",
        json={"final_category": "KEEP"},
    )

    assert unknown.status_code == 404
    assert unknown.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}
    assert malformed.status_code == 404
    assert malformed.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}


def test_record_decision_with_recommendation_reference(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # A decision referencing an EXISTING recommendation row stores the
    # reference (read-only — R-D2.3: no existence pre-lookup at the
    # route; the FK declaration carries the constraint). Parent-before-
    # child seed order (repository -> run -> recommendation).
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    rec_id = _seed_recommendation(session_factory, run_id, rec_id=uuid.UUID(int=77))

    response = client.post(
        f"/repositories/{repository_id}/decisions",
        json={
            "final_category": "IMPROVE",
            "recommendation_id": str(rec_id),
            "decision_reason": "agreed with the recommendation",
        },
    )
    body = response.json()

    assert response.status_code == 200
    assert body["recommendation_id"] == str(rec_id)
    assert body["final_category"] == "IMPROVE"
    with session_factory() as session:
        row = session.get(UserDecision, UUID(body["id"]))
        assert row is not None
        assert row.recommendation_id == rec_id  # reference stored


# --- 2. GET /repositories/{repository_id}/decisions/current --------------------


def test_get_current_decision_absent_returns_null(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # A repository WITHOUT decision history: 200 + {"decision": null} —
    # a state, not an error (the availability philosophy mirror, "결측은
    # 부정 사실 아님"; the P7-2 recommendation precedent). NOT a 404.
    repository_id = _seed_repository(session_factory)

    response = client.get(f"/repositories/{repository_id}/decisions/current")

    assert response.status_code == 200
    assert response.json() == {"decision": None}


def test_get_current_decision_returns_latest(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # "현재 결정은 가장 최근의 유효한 결정" (DATA_MODEL :137): the
    # (created_at, id) DESCENDING first. Explicit created_at gives
    # determinism (the P6-5 ordering-test pattern — the route's records
    # use the real clock and cannot be timed from the test).
    repository_id = _seed_repository(session_factory)
    early = _seed_decision(
        session_factory,
        repository_id,
        final_category="KEEP",
        created_at=datetime(2026, 12, 26, 8, 0, 0),
        decision_id=uuid.UUID(int=200),  # higher id, EARLIER time —
        # created_at dominates the order (id is only the tie-break).
    )
    late = _seed_decision(
        session_factory,
        repository_id,
        final_category="IMPROVE",
        decision_reason="newer decision",
        created_at=datetime(2026, 12, 27, 9, 0, 0),
        decision_id=uuid.UUID(int=100),
    )
    assert early != late

    response = client.get(f"/repositories/{repository_id}/decisions/current")
    body = response.json()

    assert response.status_code == 200
    assert set(body) == {"decision"}
    assert body["decision"]["id"] == str(late)
    assert body["decision"]["final_category"] == "IMPROVE"


def test_get_current_decision_repository_404_family(client: TestClient) -> None:
    # Unknown + malformed repository_id -> the identical opaque 404
    # (the pre-lookup runs regardless of the decision's presence).
    unknown = client.get(f"/repositories/{uuid.uuid4()}/decisions/current")
    malformed = client.get("/repositories/not-a-uuid/decisions/current")

    assert unknown.status_code == 404
    assert unknown.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}
    assert malformed.status_code == 404
    assert malformed.json() == {"detail": _MSG_REPOSITORY_NOT_FOUND}


# --- 3. GET /repositories/{repository_id}/decisions/history --------------------


def test_list_decision_history_ascending_passthrough(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # The service (created_at, id) ASCENDING order passes through
    # unchanged (ruling R-D1 — no re-sorting at the route). The id
    # tie-break is pinned by inserting the higher-id late-tie row
    # BEFORE the lower-id one: insertion order (A, C, B) must not leak
    # — the response order is (A, B, C) (the P6-5/P7-2 precedent).
    repository_id = _seed_repository(session_factory)
    early = datetime(2026, 12, 27, 8, 0, 0)
    late = datetime(2026, 12, 27, 9, 0, 0)
    id_a = _seed_decision(
        session_factory,
        repository_id,
        final_category="KEEP",
        created_at=early,
        decision_id=uuid.UUID(int=100),
    )
    # Inserted out of id order on purpose (300 before 200) to pin the
    # tie-break within the equal created_at.
    _seed_decision(
        session_factory,
        repository_id,
        final_category="IMPROVE",
        created_at=late,
        decision_id=uuid.UUID(int=300),
    )
    id_b = _seed_decision(
        session_factory,
        repository_id,
        final_category="ARCHIVE_CANDIDATE",
        created_at=late,
        decision_id=uuid.UUID(int=200),
    )

    response = client.get(f"/repositories/{repository_id}/decisions/history")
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


def test_list_decision_history_scoped(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # Repository scoping is mandatory (DATA_MODEL :172-173): another
    # repository's decisions never mix in — even with an EARLIER
    # created_at that would sort first.
    repo_a = _seed_repository(session_factory, external_id="1", full_name="octocat/a")
    repo_b = _seed_repository(session_factory, external_id="2", full_name="octocat/b")
    _seed_decision(
        session_factory,
        repo_b,
        final_category="DELETE_CANDIDATE",
        created_at=datetime(2026, 12, 25, 7, 0, 0),  # earliest — must not appear
        decision_id=uuid.UUID(int=400),
    )
    id_a = _seed_decision(
        session_factory,
        repo_a,
        created_at=datetime(2026, 12, 26, 8, 0, 0),
        decision_id=uuid.UUID(int=100),
    )

    response = client.get(f"/repositories/{repo_a}/decisions/history")
    body = response.json()

    assert response.status_code == 200
    assert body["count"] == 1
    assert [item["id"] for item in body["items"]] == [str(id_a)]
    assert all(item["repository_id"] == str(repo_a) for item in body["items"])


# --- 4. separation: the decision router never writes recommendations -----------


def test_record_decision_does_not_touch_recommendation(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # Ruling R-D1/R-D5 (:171 "AI 추천이 사용자 결정을 덮어쓰지 않음"):
    # after a record referencing a recommendation, the recommendation
    # row is unchanged (row comparison — count, id, and field values)
    # and the response carries decision fields only (response-side — no
    # recommendation data merged into the decision surface).
    repository_id = _seed_repository(session_factory)
    run_id = _seed_run(session_factory, repository_id)
    rec_id = _seed_recommendation(
        session_factory, run_id, category="IMPROVE", rec_id=uuid.UUID(int=77)
    )

    with session_factory() as session:
        rec_before = session.get(Recommendation, rec_id)
        assert rec_before is not None
        snapshot = (
            rec_before.recommended_category,
            rec_before.summary,
            rec_before.rationale,
            rec_before.overall_confidence,
            list(rec_before.evidence_ids_json),
            list(rec_before.limitations_json),
            rec_before.created_at,
        )

    response = client.post(
        f"/repositories/{repository_id}/decisions",
        json={"final_category": "KEEP", "recommendation_id": str(rec_id)},
    )
    assert response.status_code == 200
    body = response.json()

    # Response-side: the 6 decision fields only — no recommendation data.
    assert set(body) == _DECISION_FIELDS
    assert "recommended_category" not in body
    assert "summary" not in body

    # Row comparison: the recommendation is byte-identical.
    with session_factory() as session:
        count = session.scalar(select(func.count()).select_from(Recommendation))
        assert count == 1  # no new recommendation row
        rec_after = session.get(Recommendation, rec_id)
        assert rec_after is not None
        assert rec_after.id == rec_id
        assert (
            rec_after.recommended_category,
            rec_after.summary,
            rec_after.rationale,
            rec_after.overall_confidence,
            list(rec_after.evidence_ids_json),
            list(rec_after.limitations_json),
            rec_after.created_at,
        ) == snapshot


# --- 5. contract shape regression (P7-4 porting target) ------------------------


def test_contract_key_sets_pinned(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    # The response key sets are fixed (the P7-4 frontend client ports
    # this contract verbatim): DecisionOut (6 fields), the current
    # envelope ({"decision"}), and the history envelope
    # ({"items", "count"} — the P1/P7-1/P7-2 shape).
    repository_id = _seed_repository(session_factory)
    _seed_decision(
        session_factory,
        repository_id,
        created_at=datetime(2026, 12, 27, 8, 0, 0),
        decision_id=uuid.UUID(int=100),
    )

    posted = client.post(
        f"/repositories/{repository_id}/decisions",
        json={"final_category": "KEEP"},
    ).json()
    current = client.get(f"/repositories/{repository_id}/decisions/current").json()
    history = client.get(f"/repositories/{repository_id}/decisions/history").json()

    assert set(posted) == _DECISION_FIELDS
    assert set(current) == {"decision"}
    assert set(current["decision"]) == _DECISION_FIELDS
    assert set(history) == {"items", "count"}
    assert set(history["items"][0]) == _DECISION_FIELDS
