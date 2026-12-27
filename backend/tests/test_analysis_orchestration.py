"""Analysis orchestration service tests (Phase 3-4).

Two layers (spec §Tests):

- **Unit tests** with a ``tmp_path`` synthetic tree and a monkeypatched git
  collector (the module-attribute seam — the P3-3 pattern; the spec pins the
  entry-point signature, so there is no ``runner`` parameter): lifecycle
  status transitions (the three FAILED paths, PARTIALLY_SUCCEEDED error
  inflow, SUCCEEDED), fact-assembly duplicate prevention, the ``commit_sha``
  flow (pass / None), boundary-validation failure, the unexpected-crash
  FAILED path, and the logging prohibitions (no token / repository content).
- **Integration tests** for the five fixtures (``tests/analysis_fixtures.py``):
  each fixture is a ``tmp_path`` synthetic tree plus a **real local git
  repository** (no network, no real token, no repository code execution — the
  P3-3 convention), cross-checked against ground truth at count/path/string
  granularity (spec: "원본 파일 및 Git 정보와 결과 대조" — exact comparison,
  not presence booleans).

The real ``repository_intelligence.db`` is never touched (isolated SQLite per
test, P3-1 convention). Synthetic token values only (ARCHITECTURE section 10).
"""

import dataclasses
import json
import logging
import re
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.services import analysis_orchestration
from app.application.services.analysis_orchestration import (
    AnalysisRepositoryNotFoundError,
    run_analysis,
)
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.repositories.models import Repository
from app.infrastructure.analyzers import (
    ECOSYSTEM_NOT_SUPPORTED_REASON,
    FactCandidate,
    ScanError,
    error_entry,
    scan_repository,
    unknown_value,
)
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory
from tests.analysis_fixtures import (
    build_empty_repository_fixture,
    build_existence_only_fixture,
    build_js_ts_app_fixture,
    build_large_special_files_fixture,
    build_python_baseline_fixture,
    head_sha,
    write_file,
)

# Synthetic value only - never a real token (ARCHITECTURE section 10).
FAKE_TOKEN = "ghp_test-token-abcdef0123456789"
# A distinctive marker placed in fixture file content: it must never reach
# the logs (repository content is not logged — AGENTS.md safety).
CONTENT_LEAK_MARKER = "REPOLENS_LOG_LEAK_MARKER_9f3a"

_SHA_40_HEX = re.compile(r"^[0-9a-f]{40}$")
_VALID_SHA = "a" * 40


# --- fixtures / helpers -------------------------------------------------------


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'orchestration_test.db').as_posix()}"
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


def _settings(workspace: Path, *, github_token: str = "") -> Settings:
    return Settings(
        database_url="sqlite://",
        github_token=github_token,
        repository_workspace=str(workspace),
    )


def _seed_repository(
    session_factory: sessionmaker[Session],
    *,
    full_name: str = "octocat/hello-world",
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


def _seed_analyzable_repository(
    session_factory: sessionmaker[Session],
    workspace: Path,
    *,
    local_path: str = "octocat/hello-world",
    tree_files: dict[str, str] | None = None,
) -> uuid.UUID:
    """Seed a repository whose ``local_path`` resolves to a real tmp tree."""
    owner, name = local_path.split("/")
    repo_dir = workspace / owner / name
    repo_dir.mkdir(parents=True, exist_ok=True)
    for rel_path, content in (tree_files or {}).items():
        write_file(repo_dir, rel_path, content)
    return _seed_repository(
        session_factory, full_name=local_path, local_path=local_path
    )


def _load_facts(
    session_factory: sessionmaker[Session], run_id: uuid.UUID
) -> dict[tuple[str, str], RepositoryFact]:
    with session_factory() as session:
        rows = session.scalars(
            select(RepositoryFact).where(RepositoryFact.analysis_run_id == run_id)
        ).all()
    return {(row.category, row.fact_key): row for row in rows}


def _fact_value(fact: RepositoryFact) -> dict:
    return json.loads(fact.value_json)


# --- fake git collector (unit-test seam; the spec pins the entry signature) ---


def _git_fact(
    fact_key: str, value: dict, availability: str = "PRESENT"
) -> FactCandidate:
    return FactCandidate(
        category="git",
        fact_key=fact_key,
        value=value,
        availability=availability,
        source_type="GIT_HISTORY",
    )


def _present_git_facts(sha: str = _VALID_SHA) -> list[FactCandidate]:
    return [
        _git_fact("git.head_sha", {"sha": sha}),
        _git_fact("git.branch", {"name": "main"}),
        _git_fact("git.commit_count", {"count": 1}),
        _git_fact(
            "git.recent_commits",
            {
                "commits": [
                    {"sha": sha, "date": "2026-12-27T00:00:00+00:00", "subject": "c"}
                ]
            },
        ),
    ]


def _fake_git_collector(facts: list[FactCandidate]):
    def collector(repo_path: Path) -> list[FactCandidate]:
        return list(facts)

    return collector


def _run(
    session_factory: sessionmaker[Session], settings: Settings, repo_id: uuid.UUID
) -> AnalysisRun:
    with session_factory() as session:
        return run_analysis(session, settings, repo_id)


# --- unit: repository lookup / not-found --------------------------------------


def test_missing_repository_raises_not_found(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # No run can be keyed to a missing row (FK) — a typed LookupError is the
    # recorded convention (worker decision 1); no run row is created.
    with session_factory() as session, pytest.raises(AnalysisRepositoryNotFoundError):
        run_analysis(session, _settings(workspace), uuid.uuid4())
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AnalysisRun)) == 0


# --- unit: FAILED paths (decision 9 shape: error_summary set, commit_sha None) --


def test_no_local_clone_failed_run(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    repo_id = _seed_repository(session_factory, local_path=None)
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "FAILED"
    assert run.error_summary is not None
    assert run.commit_sha is None
    # No facts persisted on the no-clone path (analysis never started).
    assert _load_facts(session_factory, run.id) == {}


def test_clone_directory_missing_failed_run(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # local_path recorded but the directory was never created (or is gone).
    repo_id = _seed_repository(session_factory, local_path="octocat/gone")
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "FAILED"
    assert run.error_summary is not None
    assert run.commit_sha is None


def test_boundary_validation_failure_traversal(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # A traversal attempt in the stored local_path fails closed (the segment
    # regex rejects '..'), without scanning.
    repo_id = _seed_repository(session_factory, local_path="octocat/..")
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "FAILED"
    assert run.error_summary is not None
    assert run.commit_sha is None


def test_boundary_validation_failure_too_many_segments(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    repo_id = _seed_repository(session_factory, local_path="a/b/c")
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "FAILED"
    assert run.error_summary is not None


def test_scan_root_error_failed_run(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The boundary check passes (real dir), then the scan root error is a
    # FAILED path (the TOCTOU window between check and scan).
    repo_id = _seed_analyzable_repository(session_factory, workspace)

    def boom(repo_path: Path) -> object:
        raise FileNotFoundError("scan root does not exist")

    monkeypatch.setattr(analysis_orchestration, "scan_repository", boom)
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "FAILED"
    assert run.error_summary is not None
    assert run.commit_sha is None


def test_unexpected_crash_becomes_failed_run(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Worker decision 5: an unexpected exception (not a typed scan-root
    # error) becomes a FAILED run — no zombie RUNNING row.
    repo_id = _seed_analyzable_repository(session_factory, workspace)

    def boom(repo_path: Path) -> object:
        raise RuntimeError("unexpected")

    monkeypatch.setattr(analysis_orchestration, "scan_repository", boom)
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "FAILED"
    assert run.error_summary is not None
    assert run.commit_sha is None
    # The run row is terminal (not left RUNNING).
    with session_factory() as session:
        loaded = session.get(AnalysisRun, run.id)
    assert loaded is not None
    assert loaded.status == "FAILED"


# --- unit: SUCCEEDED / PARTIALLY_SUCCEEDED status mapping ---------------------


def test_succeeded_status_and_commit_sha(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_id = _seed_analyzable_repository(
        session_factory, workspace, tree_files={"README.md": "# hi\n"}
    )
    monkeypatch.setattr(
        analysis_orchestration,
        "collect_git_history",
        _fake_git_collector(_present_git_facts()),
    )
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "SUCCEEDED"
    assert run.error_summary is None
    assert run.commit_sha == _VALID_SHA


def test_partially_succeeded_from_scan_errors(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A recorded scan error downgrades an otherwise-complete run.
    repo_id = _seed_analyzable_repository(session_factory, workspace)
    real_scan = analysis_orchestration.scan_repository

    def fake_scan(repo_path: Path):
        scan = real_scan(repo_path)
        return dataclasses.replace(
            scan, errors=[ScanError(path="x", kind="stat_failed")]
        )

    monkeypatch.setattr(analysis_orchestration, "scan_repository", fake_scan)
    monkeypatch.setattr(
        analysis_orchestration,
        "collect_git_history",
        _fake_git_collector(_present_git_facts()),
    )
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "PARTIALLY_SUCCEEDED"
    assert run.error_summary is not None
    assert "scan_errors" in run.error_summary


def test_partially_succeeded_from_truncated_limit(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The file-count limit reached is a 한도 (limit) trigger (worker decision
    # 3) — not an "UNKNOWN presence" criterion.
    repo_id = _seed_analyzable_repository(session_factory, workspace)
    real_scan = analysis_orchestration.scan_repository

    def fake_scan(repo_path: Path):
        return dataclasses.replace(real_scan(repo_path), truncated=True)

    monkeypatch.setattr(analysis_orchestration, "scan_repository", fake_scan)
    monkeypatch.setattr(
        analysis_orchestration,
        "collect_git_history",
        _fake_git_collector(_present_git_facts()),
    )
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "PARTIALLY_SUCCEEDED"
    assert run.error_summary is not None
    assert "scan_truncated" in run.error_summary


def test_partially_succeeded_from_fact_error(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A detector-recorded error (e.g. a git/parse failure surfacing on a
    # fact) downgrades the run even with a clean scan.
    repo_id = _seed_analyzable_repository(session_factory, workspace)

    def fake_ci(repo_path: Path, scan):
        return [
            FactCandidate(
                category="ci",
                fact_key="ci.config",
                value=unknown_value(error_entry("parse_failed")),
                availability="UNKNOWN",
                source_type="FILE",
            )
        ]

    monkeypatch.setattr(analysis_orchestration, "detect_ci", fake_ci)
    monkeypatch.setattr(
        analysis_orchestration,
        "collect_git_history",
        _fake_git_collector(_present_git_facts()),
    )
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "PARTIALLY_SUCCEEDED"
    assert run.error_summary is not None
    assert "parse_failed" in run.error_summary


def test_by_design_unknown_does_not_downgrade(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # An existence-only UNKNOWN fact (carries a reason, no errors) must not
    # downgrade the run (decisions 2-3: complete information, not failure).
    repo_id = _seed_analyzable_repository(session_factory, workspace)

    def fake_manifests(repo_path: Path, scan):
        return [
            FactCandidate(
                category="dependencies",
                fact_key="dependencies.go",
                value={"reason": ECOSYSTEM_NOT_SUPPORTED_REASON},
                availability="UNKNOWN",
                source_type="MANIFEST",
            )
        ]

    monkeypatch.setattr(analysis_orchestration, "detect_manifests", fake_manifests)
    monkeypatch.setattr(
        analysis_orchestration,
        "collect_git_history",
        _fake_git_collector(_present_git_facts()),
    )
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.status == "SUCCEEDED"
    assert run.error_summary is None


# --- unit: commit_sha flow ----------------------------------------------------


def test_commit_sha_none_when_head_unknown(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_id = _seed_analyzable_repository(session_factory, workspace)
    facts = _present_git_facts()
    facts[0] = _git_fact(
        "git.head_sha",
        unknown_value(error_entry("git_not_found")),
        availability="UNKNOWN",
    )
    monkeypatch.setattr(
        analysis_orchestration, "collect_git_history", _fake_git_collector(facts)
    )
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.commit_sha is None


def test_commit_sha_none_when_head_not_applicable(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_id = _seed_analyzable_repository(session_factory, workspace)
    facts = _present_git_facts()
    facts[0] = _git_fact(
        "git.head_sha", {"reason": "empty_repository"}, availability="NOT_APPLICABLE"
    )
    monkeypatch.setattr(
        analysis_orchestration, "collect_git_history", _fake_git_collector(facts)
    )
    run = _run(session_factory, _settings(workspace), repo_id)
    assert run.commit_sha is None


def test_commit_sha_defensive_recheck_rejects_malformed(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # A PRESENT head fact with a malformed sha must never reach the run
    # column (worker decision 6: defensive re-check).
    repo_id = _seed_analyzable_repository(session_factory, workspace)
    facts = _present_git_facts(sha="not-a-valid-sha")
    monkeypatch.setattr(
        analysis_orchestration, "collect_git_history", _fake_git_collector(facts)
    )
    with caplog.at_level(logging.WARNING):
        run = _run(session_factory, _settings(workspace), repo_id)
    assert run.commit_sha is None
    assert "malformed" in caplog.text


# --- unit: fact-assembly duplicate prevention --------------------------------


def test_fact_assembly_dedup_first_wins(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A detector fact colliding with an orchestration fact key: the earlier
    # (detector) fact wins and the key is upserted exactly once (worker
    # decision 4 — the spec forbids upserting the same key twice).
    repo_id = _seed_analyzable_repository(session_factory, workspace)

    def fake_ci(repo_path: Path, scan):
        return [
            FactCandidate(
                category="structure",
                fact_key="structure.directories",
                value={"count": 999},
                availability="PRESENT",
                source_type="STATIC_ANALYSIS",
            )
        ]

    monkeypatch.setattr(analysis_orchestration, "detect_ci", fake_ci)
    monkeypatch.setattr(
        analysis_orchestration,
        "collect_git_history",
        _fake_git_collector(_present_git_facts()),
    )
    run = _run(session_factory, _settings(workspace), repo_id)
    facts = _load_facts(session_factory, run.id)
    # Exactly one structure.directories row, carrying the first (detector) value.
    directories = [k for k in facts if k == ("structure", "structure.directories")]
    assert len(directories) == 1
    assert _fact_value(facts[("structure", "structure.directories")]) == {"count": 999}


# --- unit: logging prohibitions -----------------------------------------------


def test_logging_excludes_token_and_repository_content(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Repository content and the token must never reach the logs (AGENTS.md
    # safety; 7.4 decision 6 — logs carry lifecycle boundaries only).
    repo_id = _seed_analyzable_repository(
        session_factory,
        workspace,
        tree_files={"secret.txt": f"{CONTENT_LEAK_MARKER}\n", "README.md": "# x\n"},
    )
    monkeypatch.setattr(
        analysis_orchestration,
        "collect_git_history",
        _fake_git_collector(_present_git_facts()),
    )
    settings = _settings(workspace, github_token=FAKE_TOKEN)
    with caplog.at_level(logging.INFO):
        run = _run(session_factory, settings, repo_id)
    assert run.status == "SUCCEEDED"
    assert FAKE_TOKEN not in caplog.text
    assert CONTENT_LEAK_MARKER not in caplog.text
    # Lifecycle boundaries are logged (start / facts count / finish).
    assert "analysis run started" in caplog.text
    assert "analysis facts collected" in caplog.text
    assert "analysis run finished" in caplog.text


# --- unit: append-only re-trigger ---------------------------------------------


def test_retrigger_creates_new_run(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 7.4 decision 6: re-trigger creates a new run (append-only history).
    repo_id = _seed_analyzable_repository(session_factory, workspace)
    monkeypatch.setattr(
        analysis_orchestration,
        "collect_git_history",
        _fake_git_collector(_present_git_facts()),
    )
    settings = _settings(workspace)
    first = _run(session_factory, settings, repo_id)
    second = _run(session_factory, settings, repo_id)
    assert first.id != second.id
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(AnalysisRun)) == 2


# =============================================================================
# Integration: the five fixtures (real local git, ground-truth cross-check)
# =============================================================================


def _analyze_fixture(
    session_factory: sessionmaker[Session],
    workspace: Path,
    builder,
    *,
    name: str,
    github_token: str = "",
):
    """Build a fixture inside the workspace, seed the row, run, load facts."""
    repo_path = workspace / "octocat" / name
    fixture = builder(repo_path)
    repo_id = _seed_repository(
        session_factory,
        full_name=f"octocat/{name}",
        local_path=f"octocat/{name}",
    )
    run = _run(
        session_factory, _settings(workspace, github_token=github_token), repo_id
    )
    facts = _load_facts(session_factory, run.id)
    return fixture, run, facts


def test_fixture_1_python_baseline_full(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    fixture, run, facts = _analyze_fixture(
        session_factory, workspace, build_python_baseline_fixture, name="baseline"
    )

    # run SUCCEEDED, commit_sha set to the real HEAD (40-hex cross-check).
    assert run.status == "SUCCEEDED"
    assert run.error_summary is None
    assert run.commit_sha == head_sha(fixture.path)
    assert _SHA_40_HEX.match(run.commit_sha or "")

    # deps parsing counts exact (pyproject [project] deps 3; requirements 2 lines).
    pyproject = _fact_value(facts[("dependencies", "dependencies.pyproject")])
    assert facts[("dependencies", "dependencies.pyproject")].availability == "PRESENT"
    assert pyproject["dependencies"] == ["requests>=2.31", "flask>=3.0", "click>=8.1"]
    assert pyproject["total_count"] == 3
    requirements = _fact_value(facts[("dependencies", "dependencies.requirements")])
    assert requirements["requirements"] == ["pytest>=8.0", "ruff==0.17.8"]
    assert requirements["total_count"] == 2

    # manifest paths exact.
    assert _fact_value(facts[("manifest", "manifest.pyproject")])["paths"] == [
        "pyproject.toml"
    ]
    assert _fact_value(facts[("manifest", "manifest.requirements")])["paths"] == [
        "requirements.txt"
    ]

    # testing.files count=2 with exact sample paths.
    testing = _fact_value(facts[("testing", "testing.files")])
    assert facts[("testing", "testing.files")].availability == "PRESENT"
    assert testing["count"] == 2
    assert testing["sample_paths"] == ["tests/test_alpha.py", "tests/test_beta.py"]

    # ci.config path exact.
    ci = _fact_value(facts[("ci", "ci.config")])
    assert facts[("ci", "ci.config")].availability == "PRESENT"
    assert ci["paths"] == [".github/workflows/ci.yml"]

    # documentation: README + LICENSE present at exact paths.
    assert _fact_value(facts[("documentation", "readme")])["paths"] == ["README.md"]
    assert _fact_value(facts[("documentation", "license")])["paths"] == ["LICENSE"]

    # git: head 40-hex, branch, commit_count=3, Korean subject round-trip.
    head = _fact_value(facts[("git", "git.head_sha")])
    assert _SHA_40_HEX.match(head["sha"])
    assert _fact_value(facts[("git", "git.branch")]) == {"name": "main"}
    assert _fact_value(facts[("git", "git.commit_count")])["count"] == 3
    commits = _fact_value(facts[("git", "git.recent_commits")])["commits"]
    # git log is newest-first; the Korean subject round-trips exactly.
    assert [c["subject"] for c in commits] == [
        "add ci workflow",
        "초기 커밋 가나다",
        "initial commit",
    ]

    # languages: the two test files are python (count + code_bytes ground truth).
    python_lang = _fact_value(facts[("languages", "languages.python")])
    assert python_lang["files"] == 2
    expected_bytes = sum(
        len(fixture.files[p].encode("utf-8"))
        for p in ("tests/test_alpha.py", "tests/test_beta.py")
    )
    assert python_lang["code_bytes"] == expected_bytes


def test_fixture_2_js_ts_app(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    fixture, run, facts = _analyze_fixture(
        session_factory, workspace, build_js_ts_app_fixture, name="js-ts-app"
    )
    assert run.status == "SUCCEEDED"

    # license ABSENT (definitive non-existence — no LICENSE file at all).
    license_fact = facts[("documentation", "license")]
    assert license_fact.availability == "ABSENT"
    assert _fact_value(license_fact)["paths"] == []
    # readme PRESENT.
    assert facts[("documentation", "readme")].availability == "PRESENT"

    # dependencies.package_json: three-section counts exact.
    pkg = _fact_value(facts[("dependencies", "dependencies.package_json")])
    assert (
        facts[("dependencies", "dependencies.package_json")].availability == "PRESENT"
    )
    assert pkg["dependencies"] == {"react": "^18.2.0", "lodash": "^4.17.21"}
    assert pkg["devDependencies"] == {"vitest": "^3.0.0"}
    assert pkg["peerDependencies"] == {}
    assert pkg["total_count"] == 3
    assert pkg["truncated"] is False

    # testing PRESENT (2 *.test.ts files); testing.directories ABSENT (no test
    # directory component).
    testing = _fact_value(facts[("testing", "testing.files")])
    assert facts[("testing", "testing.files")].availability == "PRESENT"
    assert testing["count"] == 2
    assert facts[("testing", "testing.directories")].availability == "ABSENT"

    # commit_sha set.
    assert run.commit_sha == head_sha(fixture.path)


def test_fixture_3_existence_only_ecosystems(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    fixture, run, facts = _analyze_fixture(
        session_factory, workspace, build_existence_only_fixture, name="existence-only"
    )

    # By-design UNKNOWN does NOT downgrade: run SUCCEEDED.
    assert run.status == "SUCCEEDED"
    assert run.error_summary is None
    assert run.commit_sha == head_sha(fixture.path)

    # manifests 2 PRESENT at exact paths.
    assert _fact_value(facts[("manifest", "manifest.go_mod")])["paths"] == ["go.mod"]
    assert facts[("manifest", "manifest.go_mod")].availability == "PRESENT"
    assert _fact_value(facts[("manifest", "manifest.cargo_toml")])["paths"] == [
        "Cargo.toml"
    ]
    assert facts[("manifest", "manifest.cargo_toml")].availability == "PRESENT"

    # dependencies.go/rust UNKNOWN with the fixed ecosystem reason.
    go_dep = facts[("dependencies", "dependencies.go")]
    assert go_dep.availability == "UNKNOWN"
    assert _fact_value(go_dep)["reason"] == ECOSYSTEM_NOT_SUPPORTED_REASON
    rust_dep = facts[("dependencies", "dependencies.rust")]
    assert rust_dep.availability == "UNKNOWN"
    assert _fact_value(rust_dep)["reason"] == ECOSYSTEM_NOT_SUPPORTED_REASON

    # testing ABSENT (no tests), ci.config ABSENT, readme/license ABSENT.
    assert facts[("testing", "testing.files")].availability == "ABSENT"
    assert facts[("testing", "testing.directories")].availability == "ABSENT"
    assert facts[("ci", "ci.config")].availability == "ABSENT"
    assert facts[("documentation", "readme")].availability == "ABSENT"
    assert facts[("documentation", "license")].availability == "ABSENT"

    # COMMON OBLIGATION: UNKNOWN and ABSENT coexist in one run and are
    # clearly distinct (pinned by assertion).
    assert go_dep.availability == "UNKNOWN"
    assert facts[("testing", "testing.files")].availability == "ABSENT"
    assert go_dep.availability != facts[("testing", "testing.files")].availability


def test_fixture_4_empty_repository(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    _fixture, run, facts = _analyze_fixture(
        session_factory, workspace, build_empty_repository_fixture, name="empty-repo"
    )
    assert run.status == "SUCCEEDED"
    # commit_sha None (decision 11 — an empty repository has no HEAD sha).
    assert run.commit_sha is None

    # git facts 4 NOT_APPLICABLE (the decision 3 example — not an error).
    for fact_key in (
        "git.head_sha",
        "git.branch",
        "git.commit_count",
        "git.recent_commits",
    ):
        fact = facts[("git", fact_key)]
        assert fact.availability == "NOT_APPLICABLE"
        assert _fact_value(fact)["reason"] == "empty_repository"

    # scan-based facts are normal.
    assert _fact_value(facts[("size", "size.total_files")])["count"] == 2
    assert facts[("documentation", "readme")].availability == "PRESENT"
    assert facts[("languages", "languages.python")].availability == "PRESENT"


def test_fixture_5_large_and_special_files(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    fixture, run, facts = _analyze_fixture(
        session_factory, workspace, build_large_special_files_fixture, name="special"
    )

    # Ground-truth cross-check at the scan level: Unicode paths preserved as
    # relative POSIX; oversized/binary counts exact; not truncated.
    scan = scan_repository(fixture.path)
    paths = {scanned.path for scanned in scan.files}
    assert "한글.txt" in paths
    assert "big.txt" in paths
    assert "payload.dat" in paths
    assert "level1/level2/level3/inner.txt" in paths
    assert scan.oversized_count == 1
    assert scan.binary_count == 1
    assert scan.truncated is False

    # Orchestration size facts mirror the ground truth exactly.
    assert run.status == "SUCCEEDED"
    oversized = _fact_value(facts[("size", "size.oversized_files")])
    assert oversized == {"count": 1, "truncated": False}
    binary = _fact_value(facts[("size", "size.binary_files")])
    assert binary == {"count": 1, "truncated": False}
    total = _fact_value(facts[("size", "size.total_files")])
    assert total == {"count": 4, "truncated": False}
    # Nesting depth is reflected in the directory count.
    directories = _fact_value(facts[("structure", "structure.directories")])
    assert directories["count"] == 3  # level1, level1/level2, level1/level2/level3
