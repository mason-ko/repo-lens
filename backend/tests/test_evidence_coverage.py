"""Phase 4 completion-criterion validation (Phase 4-4).

Verifies the DEVELOPMENT_PLAN Phase 4 completion criteria (docs/
DEVELOPMENT_PLAN.md :123-127) at the integration level, on top of the
P4-2 issuance and P4-3 service/API test layers:

- **Coverage guarantee** (:124 "모든 주요 Fact에 출처가 연결됨"; PROJECT_CONTEXT
  7.5 decision 3; P4-2 report rule 1): every category carrying >=1
  PRESENT/ABSENT fact has >=1 Evidence row in the same run and category
  (coverage-grounding rows included); ``UNKNOWN`` (by design) /
  ``NOT_APPLICABLE`` facts carry no obligation — flagging their absence as
  a violation would be wrong (honest non-collection, 7.4 decision 3).
  ``GITHUB_METADATA`` rows are run-level context and are excluded from the
  category coverage computation (P4-2 rule 3).
- **Run isolation** (:127 "분석 실행 간 근거가 섞이지 않음"): one run's
  Evidence links only to the same run's facts/categories; another run's
  rows never contribute to the current run's coverage (the lookup API
  enforces the run scope; issuance-level run_id consistency is verified).
- **Rejection** (:125-126 "잘못된 경로·줄 범위 거부"): invalid paths
  (absolute, ``..`` segments) never ground content at issuance (the
  ``_is_safe_rel_path`` defense in depth), a symlink escape is recorded
  but never followed, and no issued locator carries an invalid line range
  (the persistence-side shape guard is pinned in test_evidence_persistence;
  here the issuance pipeline *output* is checked).
- **Integration flow**: ``run_analysis`` -> evidence issuance -> lookup API
  (``GET /analysis-runs/{run_id}/evidence``) -> validate API
  (``POST /evidence/{evidence_id}/validate``) end to end, with the
  coverage/isolation/rejection criteria holding across the whole pipeline.
- **GIT_HISTORY locator adjustment** (the P4-3 report §Risks coordination
  point): ``locator_json["commit_sha"]`` (40-hex) is recorded at issuance
  and the P4-3 validator reads it for the read-only ``cat-file -e``
  re-check (the commit-exists reason proves the sha was consumed).

Test strategy (task spec): fixture reuse (the P3-3/P3-4 representative
builders + the P4-2 integration conventions — real local git, no network,
no code execution); assertions at the issuance level (per-category row
counts, locator structure, run_id consistency), the API level (lookup
envelope, validate lifecycle), and the integration level (the full
``run_analysis`` flow). Coverage is recomputed from persisted state
(facts + evidence rows) — the issuer's internal ``_issue_coverage_grounding``
is never called directly.

The real ``repository_intelligence.db`` is never touched (isolated SQLite
per test, per-engine ``PRAGMA foreign_keys=ON`` — the P3-1/P4-1 convention).
Synthetic token values only (ARCHITECTURE section 10).
"""

import hashlib
import json
import re
import subprocess
import sys
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import event, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.services.analysis_orchestration import run_analysis
from app.application.services.evidence_issuance import issue_run_evidence
from app.application.services.evidence_service import _REASON_COMMIT_EXISTS
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.analyzers import FactCandidate
from app.infrastructure.analyzers.scanner import ScanResult
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    get_session,
)
from app.main import create_app
from tests.analysis_fixtures import (
    build_js_ts_app_fixture,
    build_python_baseline_fixture,
    git_init,
    head_sha,
    write_file,
)

# commit sha format (40 lowercase hex) — mirrors the collector's and the
# validator's pinned pattern; used to assert the recorded locator shape.
_SHA_40_HEX = re.compile(r"[0-9a-f]{40}")


# --- fixtures / helpers (P3-1/P4-1/P4-2/P4-3 conventions) --------------------


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'evidence_coverage_test.db').as_posix()}"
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


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """A managed workspace root inside tmp_path (never the repo root)."""
    root = tmp_path / "workspace"
    root.mkdir()
    return root


def _settings(workspace: Path) -> Settings:
    return Settings(
        database_url="sqlite://",
        github_token="",
        repository_workspace=str(workspace),
    )


def _build_app(session_factory: sessionmaker[Session], settings: Settings) -> FastAPI:
    """``create_app`` with ``get_session`` overridden (P1-3 convention)."""
    application = create_app(settings)

    def override_get_session() -> Iterator[Session]:
        yield session_factory()

    application.dependency_overrides[get_session] = override_get_session
    return application


@pytest.fixture
def client(session_factory: sessionmaker[Session], workspace: Path) -> TestClient:
    return TestClient(_build_app(session_factory, _settings(workspace)))


def _seed_repository(
    session_factory: sessionmaker[Session],
    *,
    full_name: str,
    local_path: str | None = None,
    external_id: str = "1",
) -> uuid.UUID:
    """Persist one repository row directly (tests control local_path)."""
    with session_factory() as session:
        row = Repository(
            provider="GITHUB",
            external_id=external_id,
            full_name=full_name,
            name=full_name.split("/")[-1],
            visibility="PUBLIC",
            html_url=f"https://github.com/{full_name}",
            clone_url=f"https://github.com/{full_name}.git",
        )
        row.local_path = local_path
        session.add(row)
        session.commit()
        return row.id


@pytest.fixture
def issuance_setup(
    session_factory: sessionmaker[Session],
) -> tuple[Repository, AnalysisRun]:
    """A persisted repository + RUNNING run (detached but loaded, P4-1 pattern)."""
    with session_factory() as session:
        repository = Repository(
            provider="GITHUB",
            external_id="42",
            full_name="octocat/hello-world",
            name="hello-world",
            visibility="PUBLIC",
            html_url="https://github.com/octocat/hello-world",
            clone_url="https://github.com/octocat/hello-world.git",
            default_branch="main",
        )
        session.add(repository)
        session.commit()
        run = AnalysisRun(
            repository_id=repository.id,
            status="RUNNING",
            analyzer_version="1.0.0",
            evaluation_schema_version="1",
        )
        session.add(run)
        session.commit()
        # The commits expired both instances; refreshing while the session is
        # still open keeps the detached objects usable (P4-1 fixture
        # convention — and the run commit expires the repository too).
        session.refresh(repository)
        session.refresh(run)
        return repository, run


def _scan(files: list[str] | None = None) -> ScanResult:
    """A synthetic ScanResult — the issuer consumes facts; scan grounds coverage."""
    return ScanResult(
        files=[],
        total_files=len(files or []),
        total_bytes=0,
        directories_count=1,
        empty_directories_count=0,
        binary_count=0,
        oversized_count=0,
        truncated=False,
        language_counts={},
        other_extensions={},
        largest_files=[],
        symlinks=[],
        errors=[],
        excluded_dirs_applied=(),
        skipped_dirs_count=0,
        content_excluded_counts={},
    )


# Fact source types mirror the P3-2/P3-3 category discipline (FACT_SOURCE_TYPES).
_SOURCE_BY_CATEGORY = {
    "documentation": "FILE",
    "testing": "FILE",
    "ci": "FILE",
    "manifest": "MANIFEST",
    "dependencies": "MANIFEST",
    "git": "GIT_HISTORY",
    "structure": "STATIC_ANALYSIS",
    "languages": "STATIC_ANALYSIS",
    "size": "STATIC_ANALYSIS",
}


def _fact(
    category: str, fact_key: str, value: dict, availability: str = "PRESENT"
) -> FactCandidate:
    return FactCandidate(
        category=category,
        fact_key=fact_key,
        value=value,
        availability=availability,
        source_type=_SOURCE_BY_CATEGORY[category],
    )


def _load_evidence(
    session_factory: sessionmaker[Session], run_id: uuid.UUID
) -> list[Evidence]:
    with session_factory() as session:
        return list(
            session.scalars(
                select(Evidence).where(Evidence.analysis_run_id == run_id)
            ).all()
        )


def _load_facts(
    session_factory: sessionmaker[Session], run_id: uuid.UUID
) -> dict[tuple[str, str], RepositoryFact]:
    with session_factory() as session:
        rows = session.scalars(
            select(RepositoryFact).where(RepositoryFact.analysis_run_id == run_id)
        ).all()
    return {(row.category, row.fact_key): row for row in rows}


# --- the validation contract, recomputed from persisted state -----------------
# (P4-2 report §P4-4 검증 계약 규칙 — the issuer's internal coverage logic is
# never called; the rules are re-derived from the facts + evidence rows.)


def _obligation_categories(facts: dict[tuple[str, str], RepositoryFact]) -> set[str]:
    """Categories carrying >=1 PRESENT/ABSENT fact (decision 3; P4-2 rule 1).

    ``UNKNOWN`` (by design) and ``NOT_APPLICABLE`` facts carry no grounding
    obligation — their Evidence absence is honest non-collection, never a
    violation (7.4 decision 3).
    """
    return {
        category
        for (category, _), fact in facts.items()
        if fact.availability in ("PRESENT", "ABSENT")
    }


def _covered_categories(rows: list[Evidence]) -> set[str]:
    """Categories with >=1 Evidence row, GITHUB_METADATA excluded (rule 3).

    The metadata row is run-level context (worker decision 1 — it shares the
    "structure" bucket but satisfies nothing), so it never counts toward a
    category's coverage.
    """
    return {row.category for row in rows if row.source_type != "GITHUB_METADATA"}


def _assert_locators_valid(rows: list[Evidence]) -> None:
    """No issued row carries an invalid locator (completion criterion :126).

    Line ranges must be 1-based inclusive (``line_start <= line_end``, both
    integers); the persistence-side shape guard (``validate_locator``) is
    pinned in test_evidence_persistence — here the *issuance pipeline
    output* is checked end to end. The only other locator shape in
    production is the GIT_HISTORY ``commit_sha`` convention (40-hex).
    """
    for row in rows:
        locator = row.locator_json
        if locator is None:
            continue
        start = locator.get("line_start")
        end = locator.get("line_end")
        if start is None and end is None:
            assert set(locator) == {"commit_sha"}, f"unexpected locator: {locator!r}"
            sha = locator.get("commit_sha")
            assert isinstance(sha, str), f"commit_sha must be a string: {locator!r}"
            assert _SHA_40_HEX.fullmatch(sha), f"commit_sha must be 40-hex: {sha!r}"
            continue
        assert start is not None and end is not None, f"partial range: {locator!r}"
        for name, value in (("line_start", start), ("line_end", end)):
            assert isinstance(value, int) and not isinstance(value, bool), (
                f"locator {name} must be an integer: {value!r}"
            )
            assert value >= 1, f"locator {name} must be 1-based: {value!r}"
        assert start <= end, f"line_start must be <= line_end: {locator!r}"


def _make_junction(link: Path, target: Path) -> bool:
    """Create a Windows junction ``link -> target``; False when refused.

    The P3-2 ``test_file_scanner._make_junction`` pattern (duplicated rather
    than imported — test modules are self-contained; junction creation needs
    no privilege on Windows, so the boundary discipline stays covered on
    machines like the dev box that refuse symlink creation).
    """
    proc = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        check=False,
        capture_output=True,
    )
    return proc.returncode == 0 and link.is_junction()


def _build_mixed_availability_repo(repo_path: Path) -> None:
    """One tree exercising all four fact availabilities in a single run.

    - manifest PRESENT (go.mod + Cargo.toml — existence-only parsers)
    - dependencies UNKNOWN (existence-only ecosystems, 7.4 decision 2 —
      honest non-collection, never ABSENT)
    - documentation/testing/ci ABSENT (definitive non-existence after a
      completed scan)
    - git NOT_APPLICABLE (git init, no commits — unborn HEAD; the decision 3
      example)
    - structure/languages/size PRESENT (scan aggregates)
    """
    write_file(repo_path, "go.mod", "module example.com/app\n")
    write_file(repo_path, "Cargo.toml", '[package]\nname = "app"\nversion = "0.1.0"\n')
    write_file(repo_path, "src/main.go", "package main\n")
    write_file(repo_path, "src/main.rs", "fn main() {}\n")
    git_init(repo_path)  # no commits — unborn HEAD


# =============================================================================
# Coverage guarantee (:124 — decision 3; P4-2 rules 1/3)
# =============================================================================


def test_coverage_rule_mixed_availability_categories(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # Every category carrying >=1 PRESENT/ABSENT fact has >=1 Evidence row
    # in the same run and category; UNKNOWN/NOT_APPLICABLE facts carry no
    # obligation — flagging their absence as a violation would be wrong.
    repo_dir = workspace / "octocat" / "mixed"
    _build_mixed_availability_repo(repo_dir)
    repo_id = _seed_repository(
        session_factory, full_name="octocat/mixed", local_path="octocat/mixed"
    )
    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "SUCCEEDED"

    facts = _load_facts(session_factory, run.id)
    rows = _load_evidence(session_factory, run.id)
    assert rows

    # The run genuinely exercises all four availabilities.
    assert {fact.availability for fact in facts.values()} == {
        "PRESENT",
        "ABSENT",
        "UNKNOWN",
        "NOT_APPLICABLE",
    }

    obligation = _obligation_categories(facts)
    # The exempt categories carry no PRESENT/ABSENT fact at all.
    assert "dependencies" not in obligation  # UNKNOWN only (existence-only)
    assert "git" not in obligation  # NOT_APPLICABLE only (empty repository)
    assert obligation == {
        "manifest",
        "documentation",
        "testing",
        "ci",
        "structure",
        "languages",
        "size",
    }

    # Per-category row counts (issuance level — the issuer's internal
    # coverage logic is never called; persisted rows are asserted directly).
    by_category: dict[str, list[Evidence]] = {}
    for row in rows:
        by_category.setdefault(row.category, []).append(row)
    # Exempt categories: zero rows — and that is not a violation.
    assert by_category.get("dependencies", []) == []
    assert by_category.get("git", []) == []
    # Obligated categories: >=1 row each (the coverage guarantee).
    for category in sorted(obligation):
        assert len(by_category.get(category, [])) >= 1, category
    # The ABSENT categories (no path-level grounding exists) are covered by
    # their coverage-grounding rows.
    for category in ("documentation", "testing", "ci"):
        grounding = [
            row
            for row in by_category[category]
            if row.source_type == "STATIC_ANALYSIS"
            and row.observation.startswith("coverage grounding:")
        ]
        assert len(grounding) == 1, category

    # Coverage recomputed from persisted state holds, with GITHUB_METADATA
    # rows excluded from the computation (P4-2 rule 3).
    assert obligation <= _covered_categories(rows)

    # The metadata row: exactly one, run-level context in the "structure"
    # bucket — excluded from the coverage computation above, satisfying
    # nothing.
    metadata = [row for row in rows if row.source_type == "GITHUB_METADATA"]
    assert len(metadata) == 1
    assert metadata[0].category == "structure"


def test_github_metadata_row_excluded_from_coverage_computation(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # P4-2 rule 3: the GITHUB_METADATA row is run-level context sharing the
    # "structure" bucket (worker decision 1) — it must never satisfy or mask
    # a category obligation. Direct proof: a run whose only structure fact
    # is ABSENT still receives its coverage-grounding row. Had the coverage
    # computation counted the metadata row, "structure" would already be
    # covered and the grounding row would never be issued.
    repository, run = issuance_setup
    facts = [
        _fact(
            "structure",
            "structure.directories",
            {"count": 0, "empty_count": 0},
            availability="ABSENT",
        )
    ]

    with session_factory() as session:
        issued = issue_run_evidence(
            session,
            run=run,
            repository=repository,
            repo_path=tmp_path,
            scan=_scan(),
            facts=facts,
        )
        structure_rows = [row for row in issued if row.category == "structure"]
        # metadata row + coverage grounding row: the exclusion is in effect.
        assert len(structure_rows) == 2
        assert structure_rows[0].source_type == "GITHUB_METADATA"
        grounding = [
            row for row in structure_rows if row.source_type == "STATIC_ANALYSIS"
        ]
        assert len(grounding) == 1
        assert grounding[0].observation.startswith(
            "coverage grounding: category 'structure'"
        )
        assert "has 1 PRESENT/ABSENT fact(s)" in grounding[0].observation
        # The recomputed coverage rule holds for this run (the grounding row
        # is the non-metadata coverage of the obligation).
        assert {"structure"} <= _covered_categories(issued)


# =============================================================================
# Run isolation (:127 — evidence never mixes across analysis runs)
# =============================================================================


def test_run_isolation_evidence_never_mixes_across_runs(
    session_factory: sessionmaker[Session],
    workspace: Path,
    client: TestClient,
) -> None:
    # Two runs on two repositories: each run's Evidence links only to the
    # same run's facts/categories, coverage is computed per run from that
    # run's rows only, and the lookup API exposes no cross-run rows.
    build_python_baseline_fixture(workspace / "octocat" / "baseline")
    build_js_ts_app_fixture(workspace / "octocat" / "jsapp")
    repo_a = _seed_repository(
        session_factory,
        full_name="octocat/baseline",
        local_path="octocat/baseline",
        external_id="101",
    )
    repo_b = _seed_repository(
        session_factory,
        full_name="octocat/jsapp",
        local_path="octocat/jsapp",
        external_id="102",
    )
    with session_factory() as session:
        run_a = run_analysis(session, _settings(workspace), repo_a)
    with session_factory() as session:
        run_b = run_analysis(session, _settings(workspace), repo_b)
    assert run_a.status == "SUCCEEDED"
    assert run_b.status == "SUCCEEDED"

    rows_a = _load_evidence(session_factory, run_a.id)
    rows_b = _load_evidence(session_factory, run_b.id)
    facts_a = _load_facts(session_factory, run_a.id)
    facts_b = _load_facts(session_factory, run_b.id)
    assert rows_a and rows_b

    # Issuance-level run_id consistency: every row belongs to exactly one
    # run and its repository (the DATA_MODEL :85 guard fires at issuance).
    assert all(
        row.analysis_run_id == run_a.id and row.repository_id == repo_a
        for row in rows_a
    )
    assert all(
        row.analysis_run_id == run_b.id and row.repository_id == repo_b
        for row in rows_b
    )
    ids_a = {str(row.id) for row in rows_a}
    ids_b = {str(row.id) for row in rows_b}
    assert ids_a.isdisjoint(ids_b)

    # Evidence links only to the same run's facts: every grounding row's
    # category appears among the same run's fact categories (the
    # GITHUB_METADATA row is run-level context — exactly one per run).
    categories_a = {category for (category, _) in facts_a}
    categories_b = {category for (category, _) in facts_b}
    assert {
        row.category for row in rows_a if row.source_type != "GITHUB_METADATA"
    } <= categories_a
    assert {
        row.category for row in rows_b if row.source_type != "GITHUB_METADATA"
    } <= categories_b
    assert sum(1 for row in rows_a if row.source_type == "GITHUB_METADATA") == 1
    assert sum(1 for row in rows_b if row.source_type == "GITHUB_METADATA") == 1

    # Coverage is computed per run from that run's rows only — the other
    # run's evidence never contributes (each run's obligation is satisfied
    # by its own grounding alone).
    assert _obligation_categories(facts_a) <= _covered_categories(rows_a)
    assert _obligation_categories(facts_b) <= _covered_categories(rows_b)

    # Lookup API enforces the run scope: each run sees only its own rows
    # (unfiltered and with a category filter); run B never exposes run A.
    body_a = client.get(
        f"/analysis-runs/{run_a.id}/evidence", params={"limit": 200}
    ).json()
    assert body_a["count"] == len(rows_a)
    assert {item["id"] for item in body_a["items"]} == ids_a
    assert all(item["analysis_run_id"] == str(run_a.id) for item in body_a["items"])
    filtered = client.get(
        f"/analysis-runs/{run_a.id}/evidence",
        params={"category": "git", "limit": 200},
    ).json()
    git_a = [row for row in rows_a if row.category == "git"]
    assert filtered["count"] == len(git_a)
    assert all(item["analysis_run_id"] == str(run_a.id) for item in filtered["items"])
    body_b = client.get(
        f"/analysis-runs/{run_b.id}/evidence", params={"limit": 200}
    ).json()
    assert body_b["count"] == len(rows_b)
    assert {item["id"] for item in body_b["items"]}.isdisjoint(ids_a)


# =============================================================================
# Rejection (:125-126 — invalid paths and line ranges never ground evidence)
# =============================================================================


def test_unsafe_paths_never_grounded_at_issuance(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # The ``_is_safe_rel_path`` defense in depth: absolute POSIX paths and
    # ``..`` segments carried by fact values never touch the filesystem. The
    # row records the rejection honestly (fixed suffix), carries no content
    # grounding (excerpt/hash None), and no outside content leaks into any
    # row (the ``..`` paths resolve onto the canary file below if read).
    # The canary sits at the ``..`` paths' resolution target (the repo_dir's
    # parent) — if issuance ever read through an unsafe path, its content
    # would leak into an excerpt.
    write_file(tmp_path, "outside.py", "SECRET OUTSIDE CONTENT\n")
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    write_file(repo_dir, "safe.md", "# safe\n")
    repository, run = issuance_setup
    unsafe_paths = ["/etc/passwd", "../outside.py", "src/../../outside.py"]
    facts = [_fact("documentation", "readme", {"paths": [*unsafe_paths, "safe.md"]})]

    with session_factory() as session:
        issued = issue_run_evidence(
            session,
            run=run,
            repository=repository,
            repo_path=repo_dir,
            scan=_scan(),
            facts=facts,
        )
        by_path = {row.source_path: row for row in issued if row.source_type == "FILE"}
        assert set(by_path) == {*unsafe_paths, "safe.md"}
        for unsafe in unsafe_paths:
            row = by_path[unsafe]
            assert row.observation.endswith("; path rejected as unsafe")
            assert row.excerpt is None
            assert row.content_hash is None
        safe = by_path["safe.md"]
        assert safe.observation == "file present: safe.md"
        assert safe.content_hash == hashlib.sha256(b"# safe\n").hexdigest()
        # No outside content leaked into any row.
        assert not any(
            "SECRET OUTSIDE CONTENT" in (row.excerpt or "") for row in issued
        )


def test_symlink_escape_never_grounded_end_to_end(
    session_factory: sessionmaker[Session],
    workspace: Path,
    tmp_path: Path,
) -> None:
    # Boundary discipline through the full pipeline: a link escaping the
    # repository is recorded by the scanner (structure.symlinks fact) and
    # never followed — the issuance sample carries no excerpt/content hash,
    # and no outside content appears in any row or fact value.
    # (P3-2 convention: a real symlink when the OS permits, otherwise a
    # Windows junction — junction creation needs no privilege — so the
    # escape verification runs on machines like the dev box.)
    repo_dir = workspace / "octocat" / "sym"
    write_file(repo_dir, "README.md", "# sym repo\n")
    outside = tmp_path / "outside_secret"
    outside.mkdir()
    write_file(outside, "secret.txt", "SECRET OUTSIDE CONTENT\n")
    link_path = repo_dir / "escape"
    try:
        link_path.symlink_to(outside, target_is_directory=True)
    except OSError:
        if sys.platform == "win32" and not _make_junction(link_path, outside):
            pytest.skip("OS refuses symlink/junction creation")
    git_init(repo_dir)  # no commits — the run stays clean (git NOT_APPLICABLE)
    repo_id = _seed_repository(
        session_factory, full_name="octocat/sym", local_path="octocat/sym"
    )
    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "SUCCEEDED"

    rows = _load_evidence(session_factory, run.id)
    facts = _load_facts(session_factory, run.id)

    # The scanner recorded the link as a structure fact — never traversed.
    sym_fact = facts.get(("structure", "structure.symlinks"))
    assert sym_fact is not None
    assert sym_fact.availability == "PRESENT"
    assert "escape" in json.loads(sym_fact.value_json)["paths"]

    # The symlink sample row: recorded, never followed — no content fields.
    samples = [row for row in rows if row.source_path == "escape"]
    assert len(samples) == 1
    assert samples[0].source_type == "FILE"
    assert samples[0].observation == "symlink recorded: escape (link not followed)"
    assert samples[0].excerpt is None
    assert samples[0].content_hash is None

    # No outside content leaked anywhere (no row, no fact value).
    assert not any(
        "SECRET OUTSIDE CONTENT" in (row.excerpt or "")
        or "SECRET OUTSIDE CONTENT" in row.observation
        for row in rows
    )
    assert not any("secret.txt" in (row.source_path or "") for row in rows)
    assert not any(
        "SECRET OUTSIDE CONTENT" in fact.value_json for fact in facts.values()
    )


# =============================================================================
# Integration flow: run_analysis -> issuance -> lookup API -> validate API
# =============================================================================


def test_integration_full_flow_lookup_and_validate(
    session_factory: sessionmaker[Session],
    workspace: Path,
    client: TestClient,
) -> None:
    # End-to-end pipeline check: the coverage/isolation/rejection criteria
    # hold across run_analysis -> issuance -> lookup API -> validate API.
    fixture = build_python_baseline_fixture(workspace / "octocat" / "baseline")
    repo_id = _seed_repository(
        session_factory,
        full_name="octocat/baseline",
        local_path="octocat/baseline",
    )
    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "SUCCEEDED"
    assert run.error_summary is None
    assert run.commit_sha == head_sha(fixture.path)

    rows = _load_evidence(session_factory, run.id)
    facts = _load_facts(session_factory, run.id)
    assert rows

    # Issuance distribution: all five source types issue in one baseline run.
    assert {row.source_type for row in rows} == {
        "GITHUB_METADATA",
        "FILE",
        "MANIFEST",
        "GIT_HISTORY",
        "STATIC_ANALYSIS",
    }
    # Coverage criterion (:124): the baseline run touches every category.
    obligation = _obligation_categories(facts)
    assert len(obligation) == 9
    assert obligation <= _covered_categories(rows)
    # Isolation criterion (:127): every row belongs to this run/repository.
    assert all(
        row.analysis_run_id == run.id and row.repository_id == repo_id for row in rows
    )
    # Rejection criterion (:126): no invalid locator shape is ever issued.
    _assert_locators_valid(rows)
    # Decision 7: issued rows start VALID.
    assert all(row.validity_status == "VALID" for row in rows)

    # Lookup API: the full run's evidence is visible, run-scoped, with
    # count = the pre-pagination total.
    response = client.get(f"/analysis-runs/{run.id}/evidence", params={"limit": 200})
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == len(rows)
    assert len(body["items"]) == len(rows)
    assert {item["id"] for item in body["items"]} == {str(row.id) for row in rows}
    assert all(item["analysis_run_id"] == str(run.id) for item in body["items"])
    assert all(item["validity_status"] == "VALID" for item in body["items"])

    # Validate API: re-check every row — the happy path keeps them all
    # VALID (FILE/MANIFEST hash match; GIT commits exist via the recorded
    # locator sha; GITHUB_METADATA/STATIC_ANALYSIS are not subject to
    # re-check and maintain their state).
    for row in rows:
        response = client.post(f"/evidence/{row.id}/validate")
        assert response.status_code == 200
        data = response.json()
        assert data["evidence_id"] == str(row.id)
        assert data["validity_status"] == "VALID"
        assert data["reason"]  # fixed vocabulary, never empty

    # The re-check pass changed nothing else: same rows, same scope, still
    # VALID (coverage/isolation survive the whole pipeline).
    rows_after = _load_evidence(session_factory, run.id)
    assert len(rows_after) == len(rows)
    assert all(row.validity_status == "VALID" for row in rows_after)
    assert all(row.analysis_run_id == run.id for row in rows_after)
    assert _obligation_categories(facts) <= _covered_categories(rows_after)


# =============================================================================
# GIT_HISTORY locator adjustment (P4-3 report §Risks coordination point)
# =============================================================================


def test_git_history_locator_recorded_and_revalidated(
    session_factory: sessionmaker[Session],
    workspace: Path,
    client: TestClient,
) -> None:
    # The issuer records locator_json["commit_sha"] (40-hex) — the key the
    # P4-3 validator reads for its read-only cat-file re-check — and the
    # validator consumes it (the commit-exists reason proves the sha was
    # read; the "no valid commit sha recorded" maintenance would mean the
    # locator was missing). P4-3's real-local-git end-to-end case,
    # re-confirmed at the integration level (no network, no code execution).
    fixture = build_python_baseline_fixture(workspace / "octocat" / "baseline")
    repo_id = _seed_repository(
        session_factory,
        full_name="octocat/baseline",
        local_path="octocat/baseline",
    )
    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "SUCCEEDED"

    rows = _load_evidence(session_factory, run.id)
    git_rows = [row for row in rows if row.source_type == "GIT_HISTORY"]
    assert len(git_rows) == len(fixture.commit_subjects) == 3

    # Locator: machine-readable 40-hex commit_sha; the observation keeps the
    # 8-char human-readable summary vocabulary (P4-4 adjustment).
    for row in git_rows:
        locator = row.locator_json
        assert isinstance(locator, dict)
        sha = locator.get("commit_sha")
        assert isinstance(sha, str)
        assert _SHA_40_HEX.fullmatch(sha)
        assert row.observation.startswith(f"commit {sha[:8]} ")
        assert row.source_path is None
        assert row.content_hash is None

    # Ground truth: the HEAD commit's sha appears among the recorded
    # locators (analysis_fixtures.head_sha — independent of the issuer).
    head = head_sha(fixture.path)
    assert any(row.locator_json["commit_sha"] == head for row in git_rows)

    # The validator reads the locator sha and re-checks: the commit object
    # exists -> VALID with the commit-exists reason.
    for row in git_rows:
        response = client.post(f"/evidence/{row.id}/validate")
        assert response.status_code == 200
        data = response.json()
        assert data["validity_status"] == "VALID"
        assert data["reason"] == _REASON_COMMIT_EXISTS
