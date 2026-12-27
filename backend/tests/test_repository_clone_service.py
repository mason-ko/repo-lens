"""Repository clone service tests (Phase 2-3).

Three layers (task spec):

- Pure unit tests with an injected fake runner (no subprocess, no network):
  clone/update routing, the pre-checks (NOT_FOUND / INVALID_NAME /
  AUTH_FAILED — asserted to reach zero git calls), the full error-code
  classification table with fake stderr fixtures, the retryable table,
  per-item commit, and PUBLIC anonymity.
- Real-git integration tests against a synthetic local fixture repository in
  ``tmp_path`` (the P2-1 integration safety pattern): clone success persists
  ``local_path``, a re-call routes to update (fetch + ff-only merge), a
  duplicate request for the same repository is prevented, and the pinned
  edge cases (empty-repository clone, diverged merge) hold. ``build_clone_url``
  is redirected to the local fixture so no network is involved; URL
  construction itself is pinned by P2-1 and asserted in the unit layer.
- No real tokens anywhere: synthetic values only (ARCHITECTURE section 10).
"""

from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.application.services import repository_clone
from app.application.services.repository_clone import run_clone_batch
from app.core.config import Settings
from app.domain.repositories.models import Repository
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import build_engine, build_session_factory
from app.infrastructure.git import (
    CLONE_TIMEOUT_SECONDS,
    FETCH_TIMEOUT_SECONDS,
    GitNotFoundError,
    GitResult,
    WorkspacePathError,
    run_git,
)

# Synthetic value only - never a real token (ARCHITECTURE section 10).
FAKE_TOKEN = "ghp_test-token-abcdef0123456789"


class ScriptedRunner:
    """Fake git runner: records calls and replays scripted outcomes.

    Each call pops the next outcome: a ``GitResult`` is returned, an
    ``Exception`` instance is raised. Exhaustion fails the test — the service
    must not call git more times than scripted (pre-check tests script no
    outcomes and assert zero calls).
    """

    def __init__(self, outcomes: list[GitResult | Exception] | None = None) -> None:
        self._outcomes = list(outcomes or [])
        self.calls: list[tuple[list[str], dict[str, object]]] = []

    def __call__(self, args: list[str], **kwargs: object) -> GitResult:
        self.calls.append((list(args), kwargs))
        if not self._outcomes:
            raise AssertionError(
                f"ScriptedRunner exhausted on call #{len(self.calls)}: {args}"
            )
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    @property
    def call_count(self) -> int:
        return len(self.calls)


def _ok(stdout: str = "", stderr: str = "") -> GitResult:
    """A successful git result (exit 0; empty-repository clones carry a
    warning on stderr but still exit 0)."""
    return GitResult(exit_code=0, stdout=stdout, stderr=stderr)


def _fail(exit_code: int = 128, stderr: str = "") -> GitResult:
    """A failed git result (non-zero exit, not timed out)."""
    return GitResult(exit_code=exit_code, stdout="", stderr=stderr)


def _timed_out(stderr: str = "") -> GitResult:
    """A killed-by-timeout git result (no exit code exists)."""
    return GitResult(exit_code=None, stdout="", stderr=stderr, timed_out=True)


def _settings(tmp_path: Path, *, github_token: str = "") -> Settings:
    """Hermetic settings: workspace inside tmp_path (never the repo root),
    synthetic token (empty by default)."""
    return Settings(
        database_url="sqlite://",
        github_token=github_token,
        repository_workspace=str(tmp_path / "workspace"),
    )


def _seed(
    session: Session,
    *,
    full_name: str = "octocat/hello-world",
    visibility: str = "PUBLIC",
    default_branch: str | None = "main",
    local_path: str | None = None,
    clone_url: str | None = None,
    external_id: str = "1",
) -> Repository:
    """Persist one repository row directly (clone tests control local_path)."""
    row = Repository(
        provider="GITHUB",
        external_id=external_id,
        full_name=full_name,
        name=full_name.split("/")[-1],
        visibility=visibility,
        html_url=f"https://github.com/{full_name}",
        clone_url=clone_url or f"https://github.com/{full_name}.git",
        default_branch=default_branch,
        local_path=local_path,
    )
    session.add(row)
    session.commit()
    return row


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    """Isolated SQLite engine with the declarative schema (P1-1 convention)."""
    url = f"sqlite:///{(tmp_path / 'clone_service_test.db').as_posix()}"
    engine = build_engine(url)
    Base.metadata.create_all(engine)
    try:
        yield build_session_factory(engine)
    finally:
        engine.dispose()


# --- Routing (clone vs update) ----------------------------------------------


def test_clone_branch_success_persists_local_path(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # local_path null -> clone: built URL + absolute target, clone timeout,
    # anonymous token; success persists "owner/name" (section 7.3 decisions
    # 3/6/7).
    workspace = tmp_path / "workspace"
    with session_factory() as session:
        row = _seed(session)
        repo_id = row.id
        runner = ScriptedRunner([_ok()])

        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    assert result.succeeded == 1
    assert result.failed == 0
    item = result.results[0]
    assert item.status == "SUCCEEDED"
    assert item.operation == "clone"
    assert item.local_path == "octocat/hello-world"
    assert item.error is None

    args, kwargs = runner.calls[0]
    assert args == [
        "clone",
        "https://github.com/octocat/hello-world.git",
        str((workspace / "octocat" / "hello-world").resolve()),
    ]
    assert kwargs["cwd"] == workspace.resolve()
    assert kwargs["timeout"] == CLONE_TIMEOUT_SECONDS
    assert kwargs["token"] is None

    with session_factory() as session:
        assert session.get(Repository, repo_id).local_path == "octocat/hello-world"


def test_clone_url_is_built_from_segments_not_api_clone_url(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # Section 7.3 decision 3: the API-provided clone_url is never passed to
    # git — the URL is built from validated full_name segments.
    with session_factory() as session:
        row = _seed(session, clone_url="https://gitlab.com/evil/hello-world.git")
        repo_id = row.id
        runner = ScriptedRunner([_ok()])
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    assert result.succeeded == 1
    args = runner.calls[0][0]
    assert args[1] == "https://github.com/octocat/hello-world.git"
    assert "gitlab.com" not in " ".join(args)


def test_update_branch_fetch_then_ff_only_merge(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # Section 7.3 decision 5: local_path set + directory exists -> update
    # (fetch --prune origin, then merge --ff-only origin/<default_branch>),
    # fetch/merge timeout (decision 7).
    target = tmp_path / "workspace" / "octocat" / "hello-world"
    target.mkdir(parents=True)
    with session_factory() as session:
        row = _seed(session, local_path="octocat/hello-world")
        repo_id = row.id
        runner = ScriptedRunner([_ok(), _ok()])

        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    item = result.results[0]
    assert item.status == "SUCCEEDED"
    assert item.operation == "update"
    assert item.local_path == "octocat/hello-world"

    fetch_args, fetch_kwargs = runner.calls[0]
    assert fetch_args == ["fetch", "--prune", "origin"]
    assert fetch_kwargs["cwd"] == target.resolve()
    assert fetch_kwargs["timeout"] == FETCH_TIMEOUT_SECONDS

    merge_args, merge_kwargs = runner.calls[1]
    assert merge_args == ["merge", "--ff-only", "origin/main"]
    assert merge_kwargs["cwd"] == target.resolve()
    assert merge_kwargs["timeout"] == FETCH_TIMEOUT_SECONDS


@pytest.mark.parametrize("default_branch", [None, ""])
def test_update_without_default_branch_is_fetch_only(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    default_branch: str | None,
) -> None:
    # Pinned edge case: default_branch null/empty -> fetch --prune only, the
    # merge step is skipped, still SUCCEEDED.
    target = tmp_path / "workspace" / "octocat" / "hello-world"
    target.mkdir(parents=True)
    with session_factory() as session:
        row = _seed(
            session, local_path="octocat/hello-world", default_branch=default_branch
        )
        repo_id = row.id
        runner = ScriptedRunner([_ok()])

        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    assert result.succeeded == 1
    assert result.results[0].operation == "update"
    assert runner.call_count == 1
    assert runner.calls[0][0] == ["fetch", "--prune", "origin"]


def test_stale_local_path_with_missing_directory_routes_to_clone(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # Section 7.3 decision 5: update requires local_path AND the directory;
    # a stored path with no directory re-clones.
    with session_factory() as session:
        row = _seed(session, local_path="octocat/hello-world")
        repo_id = row.id
        runner = ScriptedRunner([_ok()])
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    assert result.results[0].operation == "clone"
    assert runner.calls[0][0][0] == "clone"


def test_existing_directory_without_local_path_routes_to_clone(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # local_path null + directory exists -> clone; git's own existing-directory
    # rejection is the second defense (section 7.3 decisions 5/10).
    target = tmp_path / "workspace" / "octocat" / "hello-world"
    target.mkdir(parents=True)
    with session_factory() as session:
        row = _seed(session)  # local_path None
        repo_id = row.id
        runner = ScriptedRunner([_ok()])
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    assert result.results[0].operation == "clone"
    assert runner.calls[0][0][0] == "clone"


# --- Pre-checks (zero subprocess calls) -------------------------------------


def test_unknown_repository_id_is_not_found_without_subprocess(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # Batch semantics: unknown ids are per-item FAILED/NOT_FOUND — no
    # request-level 404; the lookup happens before any git call.
    runner = ScriptedRunner()
    with session_factory() as session:
        result = run_clone_batch(session, _settings(tmp_path), [uuid4()], runner=runner)

    assert result.succeeded == 0
    assert result.failed == 1
    item = result.results[0]
    assert item.status == "FAILED"
    assert item.operation == "clone"
    assert item.local_path is None
    assert item.error is not None
    assert item.error.code == "NOT_FOUND"
    assert item.error.retryable is False
    assert runner.call_count == 0


@pytest.mark.parametrize(
    "full_name",
    [
        "hello-world",  # no slash
        "a/b/c",  # three segments
        "/repo",  # empty owner
        "owner/",  # empty name
        "ow ner/repo",  # space in segment
        "../etc/passwd",  # traversal segment
    ],
)
def test_invalid_name_without_subprocess(
    tmp_path: Path, session_factory: sessionmaker[Session], full_name: str
) -> None:
    # Section 7.3 decision 2: exactly two segments, each a valid workspace
    # segment; failures are per-item INVALID_NAME before any git call.
    with session_factory() as session:
        row = _seed(session, full_name=full_name)
        repo_id = row.id
        runner = ScriptedRunner()
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    item = result.results[0]
    assert item.status == "FAILED"
    assert item.error.code == "INVALID_NAME"
    assert item.error.retryable is False
    assert runner.call_count == 0


def test_invalid_default_branch_update_without_subprocess(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # Section 7.3 decision 3: default_branch must pass validate_segment
    # before being used as a git argument — validated before the fetch runs.
    target = tmp_path / "workspace" / "octocat" / "hello-world"
    target.mkdir(parents=True)
    with session_factory() as session:
        row = _seed(
            session, local_path="octocat/hello-world", default_branch="bad branch"
        )
        repo_id = row.id
        runner = ScriptedRunner()
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    item = result.results[0]
    assert item.status == "FAILED"
    assert item.operation == "update"
    assert item.error.code == "INVALID_NAME"
    assert item.error.retryable is False
    assert runner.call_count == 0


@pytest.mark.parametrize("token", ["", "   "])
def test_private_blank_token_auth_failed_without_subprocess(
    tmp_path: Path, session_factory: sessionmaker[Session], token: str
) -> None:
    # Section 7.3 decision 4: PRIVATE + blank token -> per-item AUTH_FAILED
    # pre-check without any subprocess (P1-2 not-configured message).
    with session_factory() as session:
        row = _seed(session, visibility="PRIVATE")
        repo_id = row.id
        runner = ScriptedRunner()
        result = run_clone_batch(
            session, _settings(tmp_path, github_token=token), [repo_id], runner=runner
        )

    item = result.results[0]
    assert item.status == "FAILED"
    assert item.error.code == "AUTH_FAILED"
    assert item.error.message == "GITHUB_TOKEN is not configured"
    # Decision 8's false list does not include AUTH_FAILED: retrying after
    # setting GITHUB_TOKEN can succeed (recorded decision).
    assert item.error.retryable is True
    assert runner.call_count == 0


def test_private_token_is_passed_to_runner(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # Section 7.3 decision 4: PRIVATE -> the settings token goes to the
    # runner (env-injected by P2-1, never argv).
    with session_factory() as session:
        row = _seed(session, visibility="PRIVATE")
        repo_id = row.id
        runner = ScriptedRunner([_ok()])
        run_clone_batch(
            session,
            _settings(tmp_path, github_token=FAKE_TOKEN),
            [repo_id],
            runner=runner,
        )

    assert runner.calls[0][1]["token"] == FAKE_TOKEN


def test_public_clone_is_anonymous(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # Section 7.3 decision 4: PUBLIC runs anonymously — no token delivered,
    # even when one is configured.
    with session_factory() as session:
        row = _seed(session, visibility="PUBLIC")
        repo_id = row.id
        runner = ScriptedRunner([_ok()])
        run_clone_batch(
            session,
            _settings(tmp_path, github_token=FAKE_TOKEN),
            [repo_id],
            runner=runner,
        )

    assert runner.calls[0][1]["token"] is None


# --- Error classification (fake stderr fixtures) -----------------------------

# (stderr fixture, expected code, expected retryable) — the section 7.3
# decision 8 table exercised through fake git failures.
_CLASSIFICATION_CASES: list[tuple[str, str, bool]] = [
    (
        (
            "fatal: destination path 'workspace/octocat/repo' already exists "
            "and is not an empty directory"
        ),
        "DIRECTORY_NOT_EMPTY",
        False,
    ),
    (
        (
            "fatal: unable to access 'https://github.com/o/r.git/': "
            "Could not resolve host: github.com"
        ),
        "NETWORK",
        True,
    ),
    (
        "fatal: unable to access 'https://github.com/o/r.git/': Connection refused",
        "NETWORK",
        True,
    ),
    (
        "error: RPC failed; curl 16 Error in the HTTP2 framing layer",
        "NETWORK",
        True,
    ),
    (
        "fatal: unable to access 'https://github.com/o/r.git/': Operation timed out",
        "NETWORK",
        True,
    ),
    (
        "fatal: Authentication failed for 'https://github.com/o/r.git/'",
        "AUTH_FAILED",
        True,
    ),
    (
        "remote: Invalid username or token.",
        "AUTH_FAILED",
        True,
    ),
    (
        "remote: error: access denied for user",
        "AUTH_FAILED",
        True,
    ),
    # git wraps HTTP 403 in "unable to access ... returned error: 403"; the
    # pinned 403 pattern must stay reachable (AUTH checked before NETWORK —
    # recorded decision).
    (
        (
            "fatal: unable to access 'https://github.com/o/r.git/': "
            "The requested URL returned error: 403"
        ),
        "AUTH_FAILED",
        True,
    ),
    (
        "fatal: Not possible to fast-forward, aborting.",
        "MERGE_DIVERGED",
        False,
    ),
    (
        "merge: branches have diverged",
        "MERGE_DIVERGED",
        False,
    ),
    (
        "CONFLICT (content): Merge conflict in README.md",
        "MERGE_DIVERGED",
        False,
    ),
    (
        "fatal: unrecognized failure xyzzy",
        "UNKNOWN",
        False,
    ),
]


@pytest.mark.parametrize("stderr,code,retryable", _CLASSIFICATION_CASES)
def test_git_failure_classification_table(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    stderr: str,
    code: str,
    retryable: bool,
) -> None:
    # Whitelist classification with fake stderr fixtures (clone branch, one
    # git call); the retryable flag follows the decision 8 table.
    with session_factory() as session:
        row = _seed(session)
        repo_id = row.id
        runner = ScriptedRunner([_fail(stderr=stderr)])
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    assert result.failed == 1
    item = result.results[0]
    assert item.status == "FAILED"
    assert item.operation == "clone"
    assert item.local_path is None
    assert item.error is not None
    assert item.error.code == code
    assert item.error.retryable is retryable
    assert item.error.message  # non-empty summary or fallback


def test_failure_message_truncates_long_stderr(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # The message carries a truncated first-line summary — the full raw
    # output is never echoed (task: "원문 전체 echoing 금지").
    long_stderr = "fatal: " + "x" * 500 + "\nsecond line ignored"
    with session_factory() as session:
        row = _seed(session)
        repo_id = row.id
        runner = ScriptedRunner([_fail(stderr=long_stderr)])
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    message = result.results[0].error.message
    assert result.results[0].error.code == "UNKNOWN"
    assert len(message) <= 203  # 200-char cap + ellipsis
    assert "second line" not in message


def test_git_failure_with_empty_stderr_uses_fallback_message(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    with session_factory() as session:
        row = _seed(session)
        repo_id = row.id
        runner = ScriptedRunner([_fail(stderr="")])
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    item = result.results[0]
    assert item.error.code == "UNKNOWN"
    assert item.error.message == "git operation failed"


def test_git_not_found_exception_maps_to_git_not_found(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    with session_factory() as session:
        row = _seed(session)
        repo_id = row.id
        runner = ScriptedRunner([GitNotFoundError("git executable not found")])
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    item = result.results[0]
    assert item.status == "FAILED"
    assert item.error.code == "GIT_NOT_FOUND"
    assert item.error.retryable is False
    assert item.error.message == "git executable not found"


def test_timed_out_result_maps_to_timeout(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # Section 7.3 decision 7: the timeout kills the process -> retryable
    # TIMEOUT (a killed process never produces an exit code).
    with session_factory() as session:
        row = _seed(session)
        repo_id = row.id
        runner = ScriptedRunner([_timed_out(stderr="partial output")])
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    item = result.results[0]
    assert item.error.code == "TIMEOUT"
    assert item.error.retryable is True
    assert item.error.message == "git operation timed out"


def test_workspace_path_error_maps_to_path_conflict(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Symlink-escape / traversal defense (section 7.3 decision 2): a resolved
    # path outside the workspace root is PATH_CONFLICT, non-retryable, and
    # never reaches git.
    def raiser(*args: object, **kwargs: object) -> Path:
        raise WorkspacePathError("resolved repository path escapes the workspace root")

    monkeypatch.setattr(repository_clone, "resolve_repo_path", raiser)
    with session_factory() as session:
        row = _seed(session)
        repo_id = row.id
        runner = ScriptedRunner()
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    item = result.results[0]
    assert item.error.code == "PATH_CONFLICT"
    assert item.error.retryable is False
    assert runner.call_count == 0


def test_diverged_update_maps_to_merge_diverged(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # Update branch: fetch OK, merge --ff-only fails (diverged) ->
    # MERGE_DIVERGED. A failed item reports local_path null even though the
    # row carries a stored value (contract: success only), and the stored
    # value is untouched.
    target = tmp_path / "workspace" / "octocat" / "hello-world"
    target.mkdir(parents=True)
    with session_factory() as session:
        row = _seed(session, local_path="octocat/hello-world")
        repo_id = row.id
        runner = ScriptedRunner(
            [_ok(), _fail(stderr="fatal: Not possible to fast-forward, aborting.")]
        )
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)

    item = result.results[0]
    assert item.status == "FAILED"
    assert item.operation == "update"
    assert item.local_path is None
    assert item.error.code == "MERGE_DIVERGED"
    assert item.error.retryable is False

    with session_factory() as session:
        assert session.get(Repository, repo_id).local_path == "octocat/hello-world"


# --- Persistence (per-item commit) -------------------------------------------


def test_per_item_commit_keeps_earlier_progress_on_mid_batch_failure(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # P1-1 per-item commit convention: a mid-batch failure keeps earlier
    # successes persisted; the failed item changes nothing; result order
    # matches request order.
    with session_factory() as session:
        first = _seed(session, full_name="alpha/one", external_id="1")
        second = _seed(session, full_name="beta/two", external_id="2")
        third = _seed(session, full_name="gamma/three", external_id="3")
        ids = [first.id, second.id, third.id]
        runner = ScriptedRunner(
            [
                _ok(),  # alpha/one -> clone succeeds
                _fail(stderr="fatal: unrecognized failure"),  # beta/two -> UNKNOWN
                _ok(),  # gamma/three -> clone succeeds
            ]
        )
        result = run_clone_batch(session, _settings(tmp_path), ids, runner=runner)

    assert [item.repository_id for item in result.results] == ids
    assert result.succeeded == 2
    assert result.failed == 1
    assert [item.status for item in result.results] == [
        "SUCCEEDED",
        "FAILED",
        "SUCCEEDED",
    ]

    with session_factory() as session:
        persisted = {
            row.full_name: row.local_path
            for row in session.scalars(
                select(Repository).order_by(Repository.full_name)
            )
        }
    assert persisted == {
        "alpha/one": "alpha/one",
        "beta/two": None,  # failed item: no local_path change
        "gamma/three": "gamma/three",
    }


def test_update_success_with_unchanged_path_is_a_no_op(
    tmp_path: Path, session_factory: sessionmaker[Session]
) -> None:
    # Persistence mirrors the upsert convention: an unchanged local_path is
    # a no-op (no empty transaction); the item still reports SUCCEEDED.
    target = tmp_path / "workspace" / "octocat" / "hello-world"
    target.mkdir(parents=True)
    with session_factory() as session:
        row = _seed(session, local_path="octocat/hello-world")
        repo_id = row.id
        runner = ScriptedRunner([_ok(), _ok()])
        result = run_clone_batch(session, _settings(tmp_path), [repo_id], runner=runner)
        assert result.results[0].status == "SUCCEEDED"
        assert row.local_path == "octocat/hello-world"  # unchanged, still set


# --- Real-git integration (synthetic local fixture only) ---------------------
#
# Same safety pattern as the P2-1 integration tests: a synthetic repository
# created in tmp_path — never a user or analyzed repository; no network, no
# token, no repository code execution (AGENTS.md safety rules). The service's
# ``build_clone_url`` is redirected to the local fixture so the clone stays
# offline; URL construction itself is pinned by P2-1 and asserted in the unit
# layer above. ``git init -b main`` requires git >= 2.28.


def _git(cwd: Path | None, *args: str) -> GitResult:
    """Run a git command through the P2-1 runner; fail the test on error."""
    result = run_git(list(args), cwd=cwd)
    assert result.exit_code == 0, result.stderr
    return result


def _commit(cwd: Path, message: str) -> None:
    """Stage everything and commit in a fixture repo (deterministic identity)."""
    _git(cwd, "add", "-A")
    _git(
        cwd,
        "-c",
        "user.name=RepoLens Fixture",
        "-c",
        "user.email=fixture@example.com",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "-m",
        message,
    )


def _make_upstream(tmp_path: Path) -> Path:
    """Synthetic local repository with one commit on 'main'."""
    upstream = tmp_path / "upstream"
    _git(None, "init", "-b", "main", str(upstream))
    (upstream / "README.md").write_text("# fixture\n", encoding="utf-8")
    _commit(upstream, "initial commit")
    return upstream


def _redirect_clone_url(monkeypatch: pytest.MonkeyPatch, upstream: Path) -> None:
    """Point the service's build_clone_url at the local fixture (offline)."""
    monkeypatch.setattr(
        repository_clone, "build_clone_url", lambda owner, name: str(upstream)
    )


def test_integration_clone_then_update_roundtrip(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Clone success -> local_path persisted; re-call -> update (fetch +
    # ff-only merge); a duplicate request for the same repository is routed
    # to update, never re-cloned (section 7.3 decision 5).
    upstream = _make_upstream(tmp_path)
    _redirect_clone_url(monkeypatch, upstream)
    with session_factory() as session:
        row = _seed(session)
        repo_id = row.id

    settings = _settings(tmp_path)

    # First call: clone.
    with session_factory() as session:
        result1 = run_clone_batch(session, settings, [repo_id])
    item1 = result1.results[0]
    assert item1.status == "SUCCEEDED"
    assert item1.operation == "clone"
    assert item1.local_path == "octocat/hello-world"

    clone_dir = tmp_path / "workspace" / "octocat" / "hello-world"
    assert (clone_dir / ".git").is_dir()
    assert (clone_dir / "README.md").read_text(encoding="utf-8") == "# fixture\n"
    with session_factory() as session:
        assert session.get(Repository, repo_id).local_path == "octocat/hello-world"

    # Sentinel: a file inside the clone survives the update untouched —
    # proves the second call did not re-clone (which git would refuse on a
    # non-empty directory).
    sentinel = clone_dir / "sentinel.txt"
    sentinel.write_text("keep me", encoding="utf-8")

    # Advance the upstream; the clone catches up via fetch + ff-only merge.
    (upstream / "README.md").write_text("# fixture\nsecond line\n", encoding="utf-8")
    _commit(upstream, "second commit")

    # Second call: update.
    with session_factory() as session:
        result2 = run_clone_batch(session, settings, [repo_id])
    item2 = result2.results[0]
    assert item2.status == "SUCCEEDED"
    assert item2.operation == "update"
    assert item2.local_path == "octocat/hello-world"
    assert "second line" in (clone_dir / "README.md").read_text(encoding="utf-8")
    assert sentinel.exists()  # duplicate clone prevented

    # The update is idempotent: a third call re-fetches and stays SUCCEEDED
    # (nothing new to merge).
    with session_factory() as session:
        result3 = run_clone_batch(session, settings, [repo_id])
    assert result3.results[0].status == "SUCCEEDED"
    assert result3.results[0].operation == "update"


def test_integration_clone_empty_repository_succeeds(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Pinned edge case: an empty repository (no commits) clones with a git
    # warning and exit 0 -> SUCCEEDED.
    empty = tmp_path / "empty-upstream"
    _git(None, "init", "-b", "main", str(empty))
    _redirect_clone_url(monkeypatch, empty)
    with session_factory() as session:
        row = _seed(session)
        repo_id = row.id

    with session_factory() as session:
        result = run_clone_batch(session, _settings(tmp_path), [repo_id])

    item = result.results[0]
    assert item.status == "SUCCEEDED"
    assert item.operation == "clone"
    assert item.local_path == "octocat/hello-world"
    clone_dir = tmp_path / "workspace" / "octocat" / "hello-world"
    assert (clone_dir / ".git").is_dir()
    with session_factory() as session:
        assert session.get(Repository, repo_id).local_path == "octocat/hello-world"


def test_integration_diverged_update_maps_to_merge_diverged(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Pinned edge case: merge --ff-only fails on diverged history ->
    # MERGE_DIVERGED (real git, not a fixture).
    upstream = _make_upstream(tmp_path)
    _redirect_clone_url(monkeypatch, upstream)
    with session_factory() as session:
        row = _seed(session)
        repo_id = row.id

    settings = _settings(tmp_path)
    with session_factory() as session:
        first = run_clone_batch(session, settings, [repo_id])
    assert first.results[0].status == "SUCCEEDED"

    # Diverge: a local commit in the clone + a different upstream commit.
    clone_dir = tmp_path / "workspace" / "octocat" / "hello-world"
    (clone_dir / "local.txt").write_text("local", encoding="utf-8")
    _commit(clone_dir, "local commit")
    (upstream / "README.md").write_text(
        "# fixture\nupstream change\n", encoding="utf-8"
    )
    _commit(upstream, "upstream commit")

    with session_factory() as session:
        result = run_clone_batch(session, settings, [repo_id])

    item = result.results[0]
    assert item.status == "FAILED"
    assert item.operation == "update"
    assert item.local_path is None
    assert item.error.code == "MERGE_DIVERGED"
    assert item.error.retryable is False
