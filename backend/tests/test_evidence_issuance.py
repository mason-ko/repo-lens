"""Evidence issuance tests (Phase 4-2).

Two layers (spec §Tests):

- **Unit tests** with synthetic ``ScanResult`` + ``FactCandidate`` injection
  into ``issue_run_evidence`` directly (the pinned entry point): the full
  five-source-type mapping table, the coverage rule (PRESENT/ABSENT
  obligation vs. by-design UNKNOWN/NOT_APPLICABLE exemption — 7.5 decision
  3 / 7.4 decision 3), the excerpt 2 KiB boundary with the truncation mark
  (decision 8), deterministic locator derivation (requirements/pyproject
  line ranges measured, everything else ``None`` — line numbers are never
  invented), ``content_hash`` sha256 exactness with the unreadable/
  undecodable ``None`` policy (decision 7), the ``EVIDENCE_MAX_PER_RUN``
  cap stop-with-warning (decision 9 — never a silent truncation), the
  symlink-sample never-followed rule, the dependencies-merge duplicate
  avoidance, the pinned git observation vocabulary, and the exception
  isolation contract (halt + warning, partial issuance kept, session
  usable).
- **Integration tests** through ``run_analysis`` with the real fixture
  builders (P3-3/P3-4 convention — real local git, no network, no code
  execution): the FAILED paths issue zero evidence; the python-baseline
  run is cross-checked against file/git ground truth at hash/locator/
  observation granularity with run-scope consistency (DATA_MODEL :85);
  PARTIALLY_SUCCEEDED issues the available grounding; the empty repository
  issues zero ``GIT_HISTORY`` (NOT_APPLICABLE — decision 3); the
  existence-only fixture shows UNKNOWN carrying no grounding obligation.

The real ``repository_intelligence.db`` is never touched (isolated SQLite
per test, per-engine ``PRAGMA foreign_keys=ON`` — the P3-1/P4-1 convention).
Synthetic token values only (ARCHITECTURE section 10).
"""

import dataclasses
import hashlib
import logging
import re
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.application.services import analysis_orchestration, evidence_issuance
from app.application.services.analysis_orchestration import run_analysis
from app.application.services.evidence_issuance import (
    FILE_SAMPLE_LIMIT,
    GIT_SUBJECT_MAX_CHARS,
    GITHUB_METADATA_CATEGORY,
    TRUNCATION_MARK,
    issue_run_evidence,
)
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.evidence.models import EVIDENCE_EXCERPT_MAX_BYTES, Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.analyzers import FactCandidate, ScanError
from app.infrastructure.analyzers.scanner import ScanResult
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory
from tests.analysis_fixtures import (
    build_empty_repository_fixture,
    build_existence_only_fixture,
    build_python_baseline_fixture,
    head_sha,
    write_file,
)

_VALID_SHA = "a" * 40


# --- fixtures / helpers (P3-1/P4-1 isolated-SQLite convention) ----------------


def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
    """SQLite enforces foreign keys only when this PRAGMA is set per connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    """Isolated SQLite engine with FK enforcement and the declarative schema."""
    url = f"sqlite:///{(tmp_path / 'evidence_issuance_test.db').as_posix()}"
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


def _scan(
    files: list[str] | None = None, *, total_files: int | None = None
) -> ScanResult:
    """A synthetic ScanResult — the issuer consumes facts; scan grounds coverage."""
    return ScanResult(
        files=[],
        total_files=total_files if total_files is not None else len(files or []),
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


def _present_git_facts(sha: str = _VALID_SHA) -> list[FactCandidate]:
    return [
        _fact("git", "git.head_sha", {"sha": sha}),
        _fact("git", "git.branch", {"name": "main"}),
        _fact("git", "git.commit_count", {"count": 1}),
        _fact(
            "git",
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


def _sha256_of(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


# =============================================================================
# Unit: the five-source-type mapping table (the pinned table, end to end)
# =============================================================================


def test_mapping_table_five_source_types(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # One run whose facts exercise every source type: the mapping table
    # (spec §발급 매핑) holds row for row — GITHUB_METADATA first, then the
    # per-fact rows, then the coverage grounding for the merged-away
    # dependencies category.
    write_file(tmp_path, "README.md", "# hi\n")
    write_file(tmp_path, "requirements.txt", "pytest>=8.0\n")
    repository, run = issuance_setup
    facts = [
        _fact("documentation", "readme", {"paths": ["README.md"]}),
        _fact("manifest", "manifest.requirements", {"paths": ["requirements.txt"]}),
        _fact(
            "dependencies",
            "dependencies.requirements",
            {"requirements": ["pytest>=8.0"], "total_count": 1},
        ),
        _fact(
            "git",
            "git.recent_commits",
            {
                "commits": [
                    {
                        "sha": "b" * 40,
                        "date": "2026-12-27T09:00:00+00:00",
                        "subject": "init",
                    }
                ]
            },
        ),
        _fact("structure", "structure.directories", {"count": 3, "empty_count": 1}),
        _fact("languages", "languages.python", {"files": 1, "code_bytes": 9}),
        _fact("size", "size.total_files", {"count": 2}),
    ]

    with session_factory() as session:
        issued = issue_run_evidence(
            session,
            run=run,
            repository=repository,
            repo_path=tmp_path,
            scan=_scan(["README.md", "requirements.txt"]),
            facts=facts,
        )

        # GITHUB_METADATA first: the analysis-time row fields, fixed vocabulary.
        assert issued[0].source_type == "GITHUB_METADATA"
        assert issued[0].category == GITHUB_METADATA_CATEGORY
        assert issued[0].observation == (
            "repository metadata: full_name=octocat/hello-world; "
            "visibility=PUBLIC; default_branch=main"
        )
        assert issued[0].source_path is None
        assert issued[0].content_hash is None

        # The five source types all appear.
        assert {row.source_type for row in issued} == {
            "GITHUB_METADATA",
            "FILE",
            "MANIFEST",
            "GIT_HISTORY",
            "STATIC_ANALYSIS",
        }

        by_key = {(row.category, row.source_type): row for row in issued[1:]}
        # FILE grounding: hash + excerpt read at issuance (decision 7).
        readme = issued[1]
        assert readme.source_type == "FILE"
        assert readme.category == "documentation"
        assert readme.source_path == "README.md"
        assert readme.observation == "file present: README.md"
        assert readme.content_hash == _sha256_of(b"# hi\n")
        assert readme.excerpt == "# hi\n"
        # MANIFEST grounding: the dependency summary is merged, not duplicated.
        manifest = by_key[("manifest", "MANIFEST")]
        assert manifest.source_path == "requirements.txt"
        assert manifest.observation == (
            "manifest present: requirements.txt; dependencies: 1 declared"
        )
        # GIT_HISTORY grounding: one row per commit, fixed vocabulary.
        git = by_key[("git", "GIT_HISTORY")]
        assert git.observation == ("commit bbbbbbbb 2026-12-27T09:00:00+00:00 init")
        assert git.source_path is None
        # GIT_HISTORY locator (P4-4 adjustment): the machine-readable commit
        # sha is recorded under locator_json["commit_sha"] (40-hex, verbatim
        # from the fact value) for the P4-3 validator's re-check; the
        # observation keeps the 8-char human-readable summary.
        assert git.locator_json == {"commit_sha": "b" * 40}
        # STATIC_ANALYSIS aggregates: summary observations.
        assert by_key[("structure", "STATIC_ANALYSIS")].observation == (
            "directories: 3 (empty: 1)"
        )
        assert by_key[("languages", "STATIC_ANALYSIS")].observation == (
            "language python: 1 files, 9 code bytes"
        )
        assert by_key[("size", "STATIC_ANALYSIS")].observation == "total files: 2"
        # Coverage grounding: dependencies merged into the manifest row, so
        # the category gets its decision-3 coverage row.
        coverage = by_key[("dependencies", "STATIC_ANALYSIS")]
        assert coverage.observation.startswith(
            "coverage grounding: category 'dependencies'"
        )
        # Run-scope consistency (DATA_MODEL :85) + default VALID.
        assert all(row.analysis_run_id == run.id for row in issued)
        assert all(row.repository_id == repository.id for row in issued)
        assert all(row.validity_status == "VALID" for row in issued)

    # Per-call commits: every issued row is persisted and re-queryable.
    rows = _load_evidence(session_factory, run.id)
    assert len(rows) == len(issued)


def test_file_sample_limit_bounds_path_samples(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # Decision 9: bounded samples — a documentation fact with more paths than
    # FILE_SAMPLE_LIMIT issues only the first FILE_SAMPLE_LIMIT FILE rows.
    paths = [f"docs/doc{i:02d}.md" for i in range(FILE_SAMPLE_LIMIT + 5)]
    repository, run = issuance_setup
    facts = [_fact("documentation", "readme", {"paths": paths})]

    with session_factory() as session:
        issued = issue_run_evidence(
            session,
            run=run,
            repository=repository,
            repo_path=tmp_path,
            scan=_scan(),
            facts=facts,
        )
        file_rows = [row for row in issued if row.source_type == "FILE"]
        assert len(file_rows) == FILE_SAMPLE_LIMIT
        assert [row.source_path for row in file_rows] == paths[:FILE_SAMPLE_LIMIT]


# =============================================================================
# Unit: coverage rule — PRESENT/ABSENT obligation, UNKNOWN/NOT_APPLICABLE none
# =============================================================================


def test_coverage_rule_obligation_and_exemptions(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # ABSENT determinations (no path to ground) and by-design UNKNOWN /
    # NOT_APPLICABLE facts (7.4 decision 3 — honest non-collection): the
    # obligation covers PRESENT/ABSENT categories only (decision 3).
    write_file(tmp_path, "go.mod", "module example.com/app\n")
    repository, run = issuance_setup
    facts = [
        _fact("documentation", "license", {"paths": []}, availability="ABSENT"),
        _fact("manifest", "manifest.go", {"paths": ["go.mod"]}),
        _fact(
            "dependencies",
            "dependencies.go",
            {"reason": "existence_only"},
            availability="UNKNOWN",
        ),
        _fact(
            "git", "git.head_sha", {"sha": _VALID_SHA}, availability="NOT_APPLICABLE"
        ),
        _fact(
            "testing",
            "testing.files",
            {"count": 0, "sample_paths": []},
            availability="ABSENT",
        ),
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

        categories = {row.category for row in issued}
        # UNKNOWN (dependencies) and NOT_APPLICABLE (git) carry no obligation
        # and produce no row at all.
        assert "dependencies" not in categories
        assert "git" not in categories
        # ABSENT documentation/testing get their coverage-grounding rows.
        for category in ("documentation", "testing"):
            coverage = [
                row
                for row in issued
                if row.category == category
                and row.source_type == "STATIC_ANALYSIS"
                and row.observation.startswith("coverage grounding:")
            ]
            assert len(coverage) == 1
        # The existence-only manifest still grounds — but its UNKNOWN
        # dependency is never merged (no summary suffix).
        go_mod = [row for row in issued if row.source_path == "go.mod"]
        assert len(go_mod) == 1
        assert go_mod[0].source_type == "MANIFEST"
        assert go_mod[0].observation == "manifest present: go.mod"


# =============================================================================
# Unit: excerpt 2 KiB boundary + truncation mark (decision 8)
# =============================================================================


def test_excerpt_two_kib_boundary_and_truncation_mark(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # Exactly at the cap: verbatim, no mark. Over the cap: cut on a character
    # boundary, mark appended, total <= 2048 UTF-8 bytes — never silent.
    mark_bytes = TRUNCATION_MARK.encode("utf-8")
    budget = EVIDENCE_EXCERPT_MAX_BYTES - len(mark_bytes)
    write_file(tmp_path, "exact.txt", "a" * EVIDENCE_EXCERPT_MAX_BYTES)
    write_file(tmp_path, "over.txt", "b" * (EVIDENCE_EXCERPT_MAX_BYTES + 952))
    write_file(tmp_path, "korean.txt", "한" * 700)  # 2100 UTF-8 bytes
    repository, run = issuance_setup
    facts = [
        _fact(
            "documentation",
            "readme",
            {"paths": ["exact.txt", "korean.txt", "over.txt"]},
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
        by_path = {row.source_path: row for row in issued if row.source_type == "FILE"}

        exact = by_path["exact.txt"]
        assert exact.excerpt == "a" * EVIDENCE_EXCERPT_MAX_BYTES
        assert TRUNCATION_MARK not in exact.excerpt

        over = by_path["over.txt"]
        assert over.excerpt == "b" * budget + TRUNCATION_MARK
        assert len(over.excerpt.encode("utf-8")) == EVIDENCE_EXCERPT_MAX_BYTES

        # The cut lands on a character boundary: 2034 bytes = 678 whole 한
        # characters (3 bytes each), no replacement/partial sequence.
        korean = by_path["korean.txt"]
        assert korean.excerpt == "한" * (budget // 3) + TRUNCATION_MARK
        assert len(korean.excerpt.encode("utf-8")) == EVIDENCE_EXCERPT_MAX_BYTES
        assert "\ufffd" not in korean.excerpt


# =============================================================================
# Unit: content_hash policy — sha256 exact, unreadable/undecodable None (decision 7)
# =============================================================================


def test_content_hash_exact_unreadable_and_undecodable(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # Hash = sha256 of the raw bytes read at issuance. A file lost after the
    # scan and a non-UTF-8 file both yield hash/excerpt None with the failure
    # recorded in the observation — the evidence is still issued; a hash is
    # never invented.
    write_file(tmp_path, "readme.md", "# payload\n")
    write_file(tmp_path, "binary.md", b"\xff\xfe\x00not-utf8")
    repository, run = issuance_setup
    facts = [
        _fact(
            "documentation",
            "readme",
            {"paths": ["binary.md", "gone.md", "readme.md"]},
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
        by_path = {row.source_path: row for row in issued if row.source_type == "FILE"}
        assert len(by_path) == 3  # failures still issue rows

        ok = by_path["readme.md"]
        assert ok.content_hash == _sha256_of(b"# payload\n")
        assert ok.excerpt == "# payload\n"
        assert ok.observation == "file present: readme.md"

        gone = by_path["gone.md"]
        assert gone.content_hash is None
        assert gone.excerpt is None
        assert gone.observation == (
            "file present: gone.md; content unreadable at issuance"
        )

        binary = by_path["binary.md"]
        assert binary.content_hash is None
        assert binary.excerpt is None
        assert binary.observation == (
            "file present: binary.md; content not UTF-8 decodable"
        )


# =============================================================================
# Unit: locator derivation — deterministic only (decision 8; never invented)
# =============================================================================


def test_locator_derivation_requirements_and_pyproject(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # requirements.txt: the parser's rule mirrored (#-stripped non-empty
    # lines), 1-based inclusive range. pyproject.toml: the [project]
    # dependencies block (multi-line and inline), section-aware so
    # optional-dependencies/dynamic/tool sections never collide.
    write_file(
        tmp_path,
        "requirements.txt",
        "# comment\n\npytest>=8.0  # inline note\n\nflask>=3.0\n",
    )
    write_file(
        tmp_path,
        "pyproject.toml",
        '[project]\nname = "x"\ndependencies = [\n    "a",\n    "b",\n]\n[tool.ruff]\n',
    )
    write_file(
        tmp_path,
        "nested/pyproject.toml",
        '[build-system]\nrequires = ["setuptools"]\n[project]\nname = "n"\n'
        'dependencies = ["solo>=1"]\n',
    )
    write_file(tmp_path, "package.json", '{"dependencies": {"react": "^18"}}\n')
    write_file(tmp_path, "go.mod", "module example.com/app\n")
    repository, run = issuance_setup
    facts = [
        _fact("manifest", "manifest.requirements", {"paths": ["requirements.txt"]}),
        _fact(
            "manifest",
            "manifest.pyproject",
            {"paths": ["nested/pyproject.toml", "pyproject.toml"]},
        ),
        _fact("manifest", "manifest.package_json", {"paths": ["package.json"]}),
        _fact("manifest", "manifest.go", {"paths": ["go.mod"]}),
        # Unreadable manifest: locator None (never derived from nothing).
        _fact("manifest", "manifest.setup_py", {"paths": ["setup.py"]}),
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
        locators = {
            row.source_path: row.locator_json
            for row in issued
            if row.source_type == "MANIFEST"
        }

    assert locators["requirements.txt"] == {"line_start": 3, "line_end": 5}
    assert locators["pyproject.toml"] == {"line_start": 3, "line_end": 6}
    assert locators["nested/pyproject.toml"] == {"line_start": 5, "line_end": 5}
    # Not pinned for derivation: line numbers are never invented.
    assert locators["package.json"] is None
    assert locators["go.mod"] is None
    assert locators["setup.py"] is None


# =============================================================================
# Unit: EVIDENCE_MAX_PER_RUN cap — stop with warning, never silent (decision 9)
# =============================================================================


def test_cap_reached_stops_with_warning(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The cap halts issuance with a warning (no silent truncation); rows
    # issued before the cap are committed (per-call commit) and the session
    # stays clean — no rollback was needed.
    monkeypatch.setattr(evidence_issuance, "EVIDENCE_MAX_PER_RUN", 3)
    paths = [f"docs/doc{i:02d}.md" for i in range(10)]
    repository, run = issuance_setup
    facts = [
        _fact("documentation", "readme", {"paths": paths}),
        _fact("ci", "ci.config", {"paths": ["ci.yml"]}),
    ]

    with caplog.at_level(logging.WARNING), session_factory() as session:
        issued = issue_run_evidence(
            session,
            run=run,
            repository=repository,
            repo_path=tmp_path,
            scan=_scan(),
            facts=facts,
        )
        # metadata (1) + the first two FILE rows (2) = the cap; the third
        # would-be row stops issuance.
        assert len(issued) == 3
        assert [row.source_type for row in issued] == [
            "GITHUB_METADATA",
            "FILE",
            "FILE",
        ]
        assert any("cap reached" in record.message for record in caplog.records)

    # No rollback happened: the capped run's rows are exactly the issued ones.
    rows = _load_evidence(session_factory, run.id)
    assert len(rows) == 3


# =============================================================================
# Unit: git observation vocabulary (pinned) + bounds
# =============================================================================


def test_git_observation_vocabulary_pinned(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # The GIT_HISTORY observation is the fixed vocabulary
    # "commit <sha8> <date> <subject>" with the subject cut (unmarked) at
    # GIT_SUBJECT_MAX_CHARS, the commit list bounded at the collector limit,
    # and malformed entries skipped — never fabricated.
    normal = {
        "sha": "abcdef1234567890abcdef1234567890abcdef12",
        "date": "2026-12-27T09:00:00+00:00",
        "subject": "initial commit",
    }
    long_subject = dict(normal, sha="1" * 40, subject="x" * 150)
    malformed = {"sha": 123, "date": "2026-12-27T09:00:00+00:00", "subject": "BAD"}
    filler = [
        dict(normal, sha=f"{i:040x}", subject=f"filler {i}") for i in range(4, 27)
    ]
    commits = [normal, long_subject, malformed, *filler]
    repository, run = issuance_setup
    facts = [_fact("git", "git.recent_commits", {"commits": commits})]

    with session_factory() as session:
        issued = issue_run_evidence(
            session,
            run=run,
            repository=repository,
            repo_path=tmp_path,
            scan=_scan(),
            facts=facts,
        )
        git_rows = [row for row in issued if row.source_type == "GIT_HISTORY"]

        # 25 valid entries (the malformed one is skipped without consuming
        # budget), bounded at the collector limit of 20 issued rows.
        assert len(git_rows) == 20
        assert git_rows[0].observation == (
            "commit abcdef12 2026-12-27T09:00:00+00:00 initial commit"
        )
        long_row = next(
            row for row in git_rows if row.observation.startswith("commit 11111111")
        )
        subject = long_row.observation.removeprefix(
            f"commit {long_subject['sha'][:8]} {long_subject['date']} "
        )
        assert subject == "x" * GIT_SUBJECT_MAX_CHARS  # unmarked cut, bounded
        assert all("BAD" not in row.observation for row in git_rows)
        assert all(
            row.source_path is None and row.content_hash is None and row.excerpt is None
            for row in git_rows
        )
        # GIT_HISTORY locator adjustment (P4-4): locator_json records the
        # machine-readable commit sha (40-hex, verbatim from the fact value)
        # under "commit_sha" — the key the P4-3 validator reads for its
        # re-check — while the observation keeps the 8-char summary.
        assert git_rows[0].locator_json == {"commit_sha": normal["sha"]}
        assert all(
            isinstance(row.locator_json, dict)
            and isinstance(row.locator_json.get("commit_sha"), str)
            and re.fullmatch(r"[0-9a-f]{40}", row.locator_json["commit_sha"])
            for row in git_rows
        )


# =============================================================================
# Unit: symlink samples are recorded, never followed (boundary discipline)
# =============================================================================


def test_symlink_samples_never_followed(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # Even when a readable file sits at the recorded path, the symlink sample
    # carries no excerpt and no content hash — issuance must not read through
    # a link (it could leave the repository boundary).
    write_file(tmp_path, "link.txt", "SECRET TARGET CONTENT\n")
    repository, run = issuance_setup
    facts = [
        _fact("structure", "structure.symlinks", {"count": 1, "paths": ["link.txt"]})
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
        # All attribute assertions stay inside the session: per-call commits
        # expire the instances, so detached access outside would not refresh.
        symlink = [
            row
            for row in issued
            if row.source_type == "FILE" and row.source_path == "link.txt"
        ]
        assert len(symlink) == 1
        assert (
            symlink[0].observation == "symlink recorded: link.txt (link not followed)"
        )
        assert symlink[0].excerpt is None
        assert symlink[0].content_hash is None
        # The aggregate row still lands, and no content leaked anywhere.
        assert any(row.observation == "symlinks: 1" for row in issued)
        assert not any("SECRET" in (row.excerpt or row.observation) for row in issued)


# =============================================================================
# Unit: dependencies merge — no duplicate row, coverage still guaranteed
# =============================================================================


def test_dependencies_merge_avoids_duplicate_rows(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
) -> None:
    # The paired dependencies fact is merged into the manifest observation
    # (one MANIFEST row per path — the duplicate-avoidance decision), and the
    # dependencies category still gets its decision-3 coverage row.
    write_file(tmp_path, "requirements.txt", "pytest>=8.0\nruff==0.17.8\n")
    repository, run = issuance_setup
    facts = [
        _fact("manifest", "manifest.requirements", {"paths": ["requirements.txt"]}),
        _fact(
            "dependencies",
            "dependencies.requirements",
            {"requirements": ["pytest>=8.0", "ruff==0.17.8"], "total_count": 2},
        ),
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
        # Assertions stay inside the session (per-call commits expire the
        # instances; detached access outside would not refresh).
        manifest_rows = [row for row in issued if row.source_type == "MANIFEST"]
        assert len(manifest_rows) == 1
        assert manifest_rows[0].observation == (
            "manifest present: requirements.txt; dependencies: 2 declared"
        )
        assert manifest_rows[0].locator_json == {"line_start": 1, "line_end": 2}
        # No second row for the same path; the dependencies category is
        # covered by the grounding row instead.
        assert not any(
            row.source_type == "MANIFEST" and row.category == "dependencies"
            for row in issued
        )
        coverage = [
            row
            for row in issued
            if row.category == "dependencies"
            and row.source_type == "STATIC_ANALYSIS"
            and row.observation.startswith("coverage grounding:")
        ]
        assert len(coverage) == 1


# =============================================================================
# Unit: exception isolation — halt + warning, partial kept, session usable
# =============================================================================


def test_issuance_exception_isolation_unit(
    session_factory: sessionmaker[Session],
    issuance_setup: tuple[Repository, AnalysisRun],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # An internal failure mid-issuance: warning logged, issuance halted
    # (partial kept via the per-call commits), no exception escapes, and the
    # session stays usable (rollback completed) — the run is never broken.
    write_file(tmp_path, "README.md", "# hi\n")
    real_issue = evidence_issuance.issue_evidence
    calls = {"n": 0}

    def flaky(session: Session, **kwargs: object):
        calls["n"] += 1
        if calls["n"] > 2:
            raise RuntimeError("boom")
        return real_issue(session, **kwargs)

    monkeypatch.setattr(evidence_issuance, "issue_evidence", flaky)
    repository, run = issuance_setup
    facts = [
        _fact("documentation", "readme", {"paths": ["README.md"]}),
        _fact("testing", "testing.files", {"count": 1, "sample_paths": ["t.py"]}),
    ]

    with caplog.at_level(logging.WARNING), session_factory() as session:
        issued = issue_run_evidence(
            session,
            run=run,
            repository=repository,
            repo_path=tmp_path,
            scan=_scan(),
            facts=facts,
        )
        # metadata + README kept; the testing row's issuance raised and the
        # halt swallowed it.
        assert len(issued) == 2
        assert [row.source_type for row in issued] == ["GITHUB_METADATA", "FILE"]
        assert any("issuance halted" in record.message for record in caplog.records)
        # The session survived the rollback and is still usable.
        assert session.scalar(select(func.count()).select_from(Evidence)) == 2

    # The run itself is untouched by the issuance failure.
    with session_factory() as session:
        stored = session.get(AnalysisRun, run.id)
        assert stored is not None
        assert stored.status == "RUNNING"
    assert len(_load_evidence(session_factory, run.id)) == 2


# =============================================================================
# Orchestration: FAILED paths issue zero evidence
# =============================================================================


def test_failed_run_issues_zero_evidence(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # The no-clone FAILED path returns before fact persistence — the issuer
    # is never reached, so a FAILED run carries zero evidence rows.
    repo_id = _seed_repository(session_factory, local_path=None)
    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "FAILED"
    assert _load_evidence(session_factory, run.id) == []


def test_missing_clone_directory_issues_zero_evidence(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # The boundary/clone-missing FAILED path: same zero-evidence contract.
    repo_id = _seed_repository(session_factory, local_path="octocat/gone")
    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "FAILED"
    assert _load_evidence(session_factory, run.id) == []


# =============================================================================
# Orchestration: an issuance failure never breaks the run (integration)
# =============================================================================


def test_issuance_error_does_not_break_run(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A DB-touching failure inside the issuer halts issuance but leaves the
    # run SUCCEEDED with its facts persisted (no run-status impact).
    repo_id = _seed_analyzable_repository(
        session_factory, workspace, tree_files={"README.md": "# hi\n"}
    )
    monkeypatch.setattr(
        analysis_orchestration,
        "collect_git_history",
        _fake_git_collector(_present_git_facts()),
    )
    real_issue = evidence_issuance.issue_evidence
    calls = {"n": 0}

    def flaky(session: Session, **kwargs: object):
        calls["n"] += 1
        if calls["n"] > 2:
            raise RuntimeError("boom")
        return real_issue(session, **kwargs)

    monkeypatch.setattr(evidence_issuance, "issue_evidence", flaky)

    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "SUCCEEDED"
    assert run.error_summary is None
    assert run.commit_sha == _VALID_SHA
    # Facts persisted as usual; exactly the pre-failure evidence rows landed.
    assert _load_facts(session_factory, run.id) != {}
    assert len(_load_evidence(session_factory, run.id)) == 2


# =============================================================================
# Integration: the real fixtures through run_analysis
# =============================================================================


def test_integration_python_baseline_ground_truth(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # The SUCCEEDED run's evidence is cross-checked against the fixture's
    # file/git ground truth at hash/locator/observation granularity (spec
    # §Tests — 대조, not presence booleans), with run-scope consistency.
    fixture = build_python_baseline_fixture(workspace / "octocat" / "baseline")
    repo_id = _seed_repository(
        session_factory, full_name="octocat/baseline", local_path="octocat/baseline"
    )
    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "SUCCEEDED"
    assert run.error_summary is None

    facts = _load_facts(session_factory, run.id)
    rows = _load_evidence(session_factory, run.id)
    assert rows

    # Run-scope consistency (DATA_MODEL :85) + issuance-time VALID.
    assert all(row.analysis_run_id == run.id for row in rows)
    assert all(row.repository_id == repo_id for row in rows)
    assert all(row.validity_status == "VALID" for row in rows)

    # All five source types issue in one baseline run.
    assert {row.source_type for row in rows} == {
        "GITHUB_METADATA",
        "FILE",
        "MANIFEST",
        "GIT_HISTORY",
        "STATIC_ANALYSIS",
    }

    # Coverage criterion (:124): every category with PRESENT/ABSENT facts
    # carries at least one evidence row in the same run and category.
    obligation = {
        category
        for (category, _), fact in facts.items()
        if fact.availability in ("PRESENT", "ABSENT")
    }
    assert len(obligation) == 9  # the baseline run touches every category
    assert obligation <= {row.category for row in rows}

    # GITHUB_METADATA: the analysis-time row fields.
    metadata = [row for row in rows if row.source_type == "GITHUB_METADATA"]
    assert len(metadata) == 1
    assert metadata[0].observation == (
        "repository metadata: full_name=octocat/baseline; "
        "visibility=PUBLIC; default_branch=(none)"
    )

    # FILE grounding: README hash + excerpt match the on-disk bytes exactly.
    readme_rows = [
        row
        for row in rows
        if row.source_path == "README.md" and row.source_type == "FILE"
    ]
    assert len(readme_rows) == 1
    raw_readme = (fixture.path / "README.md").read_bytes()
    assert readme_rows[0].content_hash == _sha256_of(raw_readme)
    assert readme_rows[0].excerpt == raw_readme.decode("utf-8")

    # MANIFEST grounding: pyproject + requirements hashes, merged dependency
    # summaries, and the deterministic locator line ranges (measured).
    pyproject_rows = [row for row in rows if row.source_path == "pyproject.toml"]
    assert len(pyproject_rows) == 1
    pyproject = pyproject_rows[0]
    assert pyproject.source_type == "MANIFEST"
    raw_pyproject = (fixture.path / "pyproject.toml").read_bytes()
    assert pyproject.content_hash == _sha256_of(raw_pyproject)
    assert pyproject.excerpt == raw_pyproject.decode("utf-8")
    # [project] line 1; dependencies = [ line 3 ... ] line 7.
    assert pyproject.locator_json == {"line_start": 3, "line_end": 7}
    assert "; dependencies: 3 declared" in pyproject.observation
    requirements_rows = [row for row in rows if row.source_path == "requirements.txt"]
    assert len(requirements_rows) == 1
    assert requirements_rows[0].locator_json == {"line_start": 2, "line_end": 3}
    assert "; dependencies: 2 declared" in requirements_rows[0].observation

    # FILE grounding spans documentation/testing/ci at the fixture's paths.
    file_paths = {
        row.source_path
        for row in rows
        if row.source_type == "FILE" and row.source_path is not None
    }
    assert file_paths == {
        "README.md",
        "LICENSE",
        ".github/workflows/ci.yml",
        "tests/test_alpha.py",
        "tests/test_beta.py",
    }

    # GIT_HISTORY: one row per commit; the fixed vocabulary carries the
    # subjects (the Korean one round-trips exactly).
    git_rows = [row for row in rows if row.source_type == "GIT_HISTORY"]
    assert len(git_rows) == len(fixture.commit_subjects) == 3
    assert all(row.source_path is None and row.content_hash is None for row in git_rows)
    observations = [row.observation for row in git_rows]
    assert all(observation.startswith("commit ") for observation in observations)
    for subject in fixture.commit_subjects:
        assert any(subject in observation for observation in observations)
    # GIT_HISTORY locator (P4-4 adjustment): locator_json["commit_sha"] is
    # 40-hex and the observation's 8-char prefix derives from it; the HEAD
    # commit cross-checks against the fixture's independent ground truth.
    for row in git_rows:
        locator = row.locator_json
        assert isinstance(locator, dict)
        sha = locator.get("commit_sha")
        assert isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha)
        assert row.observation.startswith(f"commit {sha[:8]} ")
    head = head_sha(fixture.path)
    assert any(row.locator_json["commit_sha"] == head for row in git_rows)

    # Aggregates issue per structure/languages/size fact.
    assert any(
        row.category == "size"
        and row.source_type == "STATIC_ANALYSIS"
        and row.observation.startswith("total files: ")
        for row in rows
    )


def test_integration_partially_succeeded_issues_available_grounding(
    session_factory: sessionmaker[Session],
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # PARTIALLY_SUCCEEDED (a recorded scan error downgrades the run): the
    # available grounding still issues — issuance is not status-gated beyond
    # the FAILED paths (which never reach the issuer).
    repo_id = _seed_analyzable_repository(
        session_factory, workspace, tree_files={"README.md": "# hi\n"}
    )
    real_scan = analysis_orchestration.scan_repository

    def fake_scan(repo_path: Path) -> ScanResult:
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
    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "PARTIALLY_SUCCEEDED"
    assert run.error_summary is not None

    rows = _load_evidence(session_factory, run.id)
    assert rows
    assert any(row.source_type == "GITHUB_METADATA" for row in rows)
    assert any(
        row.source_path == "README.md" and row.source_type == "FILE" for row in rows
    )
    assert all(row.analysis_run_id == run.id for row in rows)


def test_integration_empty_repository_no_git_history(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # The empty repository (unborn HEAD): the four git facts are
    # NOT_APPLICABLE — decision 3's example. Zero GIT_HISTORY rows and zero
    # git-category rows (no obligation), while the rest of the grounding
    # issues normally and the run stays SUCCEEDED.
    build_empty_repository_fixture(workspace / "octocat" / "empty")
    repo_id = _seed_repository(
        session_factory, full_name="octocat/empty", local_path="octocat/empty"
    )
    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "SUCCEEDED"
    assert run.commit_sha is None

    rows = _load_evidence(session_factory, run.id)
    assert not any(row.source_type == "GIT_HISTORY" for row in rows)
    assert not any(row.category == "git" for row in rows)
    # The non-git grounding still issues (README FILE row + metadata).
    assert any(
        row.source_path == "README.md" and row.source_type == "FILE" for row in rows
    )
    assert any(row.source_type == "GITHUB_METADATA" for row in rows)


def test_integration_existence_only_unknown_no_obligation(
    session_factory: sessionmaker[Session], workspace: Path
) -> None:
    # The existence-only fixture: dependencies.go/rust are by-design UNKNOWN
    # (no grounding obligation, no row), the manifests still ground with
    # locator None (existence-only parsers) and no merged summary, and the
    # ABSENT testing category gets its coverage row.
    build_existence_only_fixture(workspace / "octocat" / "existence-only")
    repo_id = _seed_repository(
        session_factory,
        full_name="octocat/existence-only",
        local_path="octocat/existence-only",
    )
    with session_factory() as session:
        run = run_analysis(session, _settings(workspace), repo_id)
    assert run.status == "SUCCEEDED"

    rows = _load_evidence(session_factory, run.id)
    # UNKNOWN (by design) carries no obligation: no dependencies rows at all.
    assert not any(row.category == "dependencies" for row in rows)
    # Existence-only manifests: grounded, locator None, no dependency merge.
    go_mod = [row for row in rows if row.source_path == "go.mod"]
    assert len(go_mod) == 1
    assert go_mod[0].source_type == "MANIFEST"
    assert go_mod[0].locator_json is None
    assert go_mod[0].observation == "manifest present: go.mod"
    cargo = [row for row in rows if row.source_path == "Cargo.toml"]
    assert len(cargo) == 1
    assert cargo[0].observation == "manifest present: Cargo.toml"
    # ABSENT testing (definitive non-existence): coverage grounding row.
    assert any(
        row.category == "testing"
        and row.source_type == "STATIC_ANALYSIS"
        and row.observation.startswith("coverage grounding:")
        for row in rows
    )
