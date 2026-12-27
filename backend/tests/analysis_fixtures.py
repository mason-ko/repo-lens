"""Synthetic fixture builders for the Phase 3-4 integration tests.

Each builder creates a ``tmp_path`` synthetic tree plus a **real local git
repository** (P3-3 convention: no network, no real token, no repository code
execution). ``git_init``/``git_commit``/``git_commit_empty`` mirror
``tests/test_git_history.py``'s fixture helpers — the established real-git
pattern (fixed identity via ``-c`` flags, ``commit.gpgsign=false``, no global
git-config dependency).

The builders return a :class:`FixtureRepo` whose ``files`` mapping is the
ground-truth source the tests cross-check against (spec: "원본 파일 및 Git
정보와 결과 대조" — exact comparison at count/path/string granularity, not
presence booleans). File contents are written exactly as given; the expected
values in the tests are stated independently from the original files.

``git_commit_empty`` uses ``--allow-empty``: it increments the commit count
and carries a subject without touching the tree, so the fixture's file
ground truth stays exact across multi-commit histories.
"""

from dataclasses import dataclass, field
from pathlib import Path

from app.infrastructure.git import run_git

# Fixture 5's oversized file: one byte over the scanner's 1 MiB content cap
# (``MAX_CONTENT_BYTES``) — statistics-only, content never read (P3-2).
OVERSIZED_SIZE_BYTES = 1 * 1024 * 1024 + 1


@dataclass(frozen=True)
class FixtureRepo:
    """One synthetic fixture repository.

    Attributes:
        path: the repository root (inside the test's managed workspace).
        files: relative POSIX path -> written content (``str`` as UTF-8,
            ``bytes`` verbatim) — the ground-truth source for assertions.
        commit_subjects: commit subjects in creation order.
    """

    path: Path
    files: dict[str, str | bytes] = field(default_factory=dict)
    commit_subjects: list[str] = field(default_factory=list)


def write_file(repo: Path, rel_path: str, content: str | bytes) -> None:
    """Write one fixture file (parents created) with **exact bytes**.

    ``str`` content is encoded as UTF-8 and written verbatim — never via
    text mode, whose Windows ``\\n`` -> ``\\r\\n`` translation would make the
    on-disk size diverge from the content string and break the byte-count
    ground-truth cross-checks (the scanner honestly measures disk bytes).
    """
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        target.write_bytes(content)
    else:
        target.write_bytes(content.encode("utf-8"))


def git_init(repo: Path, branch: str = "main") -> None:
    """``git init`` the fixture root (parents created); no commits yet."""
    repo.mkdir(parents=True, exist_ok=True)
    result = run_git(["init", "-b", branch, "."], cwd=repo)
    assert result.exit_code == 0, result.stderr


def git_commit(repo: Path, message: str) -> None:
    """Stage everything and commit.

    git for Windows converts the ``-m`` argv UTF-16 -> UTF-8 exactly (P3-3.1
    verified), so non-ASCII (Korean) subjects round-trip through the collector.
    """
    add = run_git(["add", "-A"], cwd=repo)
    assert add.exit_code == 0, add.stderr
    result = run_git(
        [
            "-c",
            "user.name=RepoLens Fixture",
            "-c",
            "user.email=fixture@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-m",
            message,
        ],
        cwd=repo,
    )
    assert result.exit_code == 0, result.stderr


def git_commit_empty(repo: Path, message: str) -> None:
    """An empty commit (``--allow-empty``): counts + subject, tree untouched."""
    result = run_git(
        [
            "-c",
            "user.name=RepoLens Fixture",
            "-c",
            "user.email=fixture@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "--allow-empty",
            "-m",
            message,
        ],
        cwd=repo,
    )
    assert result.exit_code == 0, result.stderr


def head_sha(repo: Path) -> str:
    """The current HEAD sha — an independent ground-truth cross-check."""
    result = run_git(["rev-parse", "HEAD"], cwd=repo)
    assert result.exit_code == 0, result.stderr
    return result.stdout.strip()


def _build(repo_path: Path, files: dict[str, str | bytes]) -> None:
    for rel_path, content in files.items():
        write_file(repo_path, rel_path, content)


# --- fixture 1: Python baseline full ------------------------------------------

_PYPROJECT_CONTENT = """[project]
name = "baseline-app"
dependencies = [
    "requests>=2.31",
    "flask>=3.0",
    "click>=8.1",
]
"""

_REQUIREMENTS_CONTENT = """# runtime dependencies
pytest>=8.0
ruff==0.17.8
"""


def build_python_baseline_fixture(repo_path: Path) -> FixtureRepo:
    """Fixture 1 (spec §5 fixture 1): Python baseline full.

    pyproject.toml (``[project]`` deps 3) + requirements.txt (2 lines + 1
    comment) + ``tests/`` (test_*.py 2) + README.md + LICENSE +
    ``.github/workflows/ci.yml``; git 3 commits (one Korean subject).
    """
    files = {
        "pyproject.toml": _PYPROJECT_CONTENT,
        "requirements.txt": _REQUIREMENTS_CONTENT,
        "tests/test_alpha.py": "def test_alpha():\n    assert True\n",
        "tests/test_beta.py": "def test_beta():\n    assert True\n",
        "README.md": "# Baseline App\n",
        "LICENSE": "MIT License\n",
        ".github/workflows/ci.yml": "name: ci\n",
    }
    _build(repo_path, files)
    git_init(repo_path)
    subjects = ["initial commit", "초기 커밋 가나다", "add ci workflow"]
    git_commit(repo_path, subjects[0])
    git_commit_empty(repo_path, subjects[1])
    git_commit_empty(repo_path, subjects[2])
    return FixtureRepo(path=repo_path, files=files, commit_subjects=subjects)


# --- fixture 2: JS/TS app -----------------------------------------------------

_PACKAGE_JSON_CONTENT = """{
  "name": "js-ts-app",
  "dependencies": {
    "react": "^18.2.0",
    "lodash": "^4.17.21"
  },
  "devDependencies": {
    "vitest": "^3.0.0"
  }
}
"""


def build_js_ts_app_fixture(repo_path: Path) -> FixtureRepo:
    """Fixture 2 (spec §5 fixture 2): JS/TS app.

    package.json (deps 2 + devDeps 1) + ``*.test.ts`` 2 + README only (no
    LICENSE) — license ``ABSENT`` (definitive non-existence after a completed
    scan), dependencies.package_json three-section counts, testing PRESENT.
    """
    files = {
        "package.json": _PACKAGE_JSON_CONTENT,
        "src/app.test.ts": "describe('app', () => {});\n",
        "src/util.test.ts": "describe('util', () => {});\n",
        "README.md": "# JS TS App\n",
    }
    _build(repo_path, files)
    git_init(repo_path)
    git_commit(repo_path, "initial commit")
    return FixtureRepo(path=repo_path, files=files, commit_subjects=["initial commit"])


# --- fixture 3: existence-only ecosystems -------------------------------------


def build_existence_only_fixture(repo_path: Path) -> FixtureRepo:
    """Fixture 3 (spec §5 fixture 3): existence-only ecosystems.

    go.mod + Cargo.toml + minimal source + no tests — manifests 2 PRESENT,
    dependencies.go/rust ``UNKNOWN`` (fixed ecosystem reason), testing
    ``ABSENT``. The representative case where ``UNKNOWN`` and ``ABSENT``
    coexist in one run and must stay clearly distinct.
    """
    files = {
        "go.mod": "module example.com/app\n\ngo 1.22\n",
        "Cargo.toml": '[package]\nname = "app"\nversion = "0.1.0"\n',
        "src/main.go": "package main\n",
        "src/main.rs": "fn main() {}\n",
    }
    _build(repo_path, files)
    git_init(repo_path)
    git_commit(repo_path, "initial commit")
    return FixtureRepo(path=repo_path, files=files, commit_subjects=["initial commit"])


# --- fixture 4: empty repository ----------------------------------------------


def build_empty_repository_fixture(repo_path: Path) -> FixtureRepo:
    """Fixture 4 (spec §5 fixture 4): empty repository (git init, 0 commits).

    A few files present; the four git facts are ``NOT_APPLICABLE`` (the
    decision 3 example — not an error), scan-based facts are normal, and the
    run's ``commit_sha`` stays ``None`` (decision 11).
    """
    files = {
        "README.md": "# Empty Repo\n",
        "src/app.py": "print('empty')\n",
    }
    _build(repo_path, files)
    git_init(repo_path)  # no commits — unborn HEAD
    return FixtureRepo(path=repo_path, files=files, commit_subjects=[])


# --- fixture 5: large and special files ---------------------------------------


def build_large_special_files_fixture(repo_path: Path) -> FixtureRepo:
    """Fixture 5 (spec §5 fixture 5): large and special files.

    One file over 1 MiB (``oversized_count=1``, statistics only) + one NUL
    binary (``payload.dat`` — ``.dat`` is outside the binary-extension fast
    path, so the NUL sniff decides) + one Unicode-named file (``한글.txt``) +
    nesting depth (``level1/level2/level3/``). ``truncated`` stays False;
    paths preserve Unicode as relative POSIX.
    """
    files: dict[str, str | bytes] = {
        "big.txt": b"x" * OVERSIZED_SIZE_BYTES,
        "payload.dat": b"header\x00tail\n",
        "한글.txt": "유니코드 파일\n",
        "level1/level2/level3/inner.txt": "nested\n",
    }
    _build(repo_path, files)
    git_init(repo_path)
    git_commit(repo_path, "initial commit")
    return FixtureRepo(path=repo_path, files=files, commit_subjects=["initial commit"])
