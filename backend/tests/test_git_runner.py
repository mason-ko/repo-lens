"""Git runner tests (Phase 2-1).

Two layers (task spec):
- Pure unit tests with an injected fake executor: argument-array-only
  dispatch, env construction (token only when requested,
  ``GIT_TERMINAL_PROMPT=0`` always), scrubbing, truncation, and the timeout
  and git-missing paths.
- Real-git integration tests against a synthetic local fixture repository in
  ``tmp_path``: local file-path clone, fetch, ff-only merge. No network, no
  token, no repository code execution (AGENTS.md safety rules).
"""

import os
import subprocess
from pathlib import Path

import pytest

from app.infrastructure.git import (
    CLONE_TIMEOUT_SECONDS,
    FETCH_TIMEOUT_SECONDS,
    GitNotFoundError,
    GitResult,
    GitRunnerError,
    run_git,
)
from app.infrastructure.git.runner import MAX_OUTPUT_CHARS

# Synthetic value only - never a real token (ARCHITECTURE section 10).
FAKE_TOKEN = "ghp_test-token-abcdef0123456789"


class RecordingExecutor:
    """Fake ``subprocess.run``: records the call, returns/raises a canned outcome."""

    def __init__(
        self,
        result: subprocess.CompletedProcess[str] | None = None,
        raises: Exception | None = None,
    ) -> None:
        self.result = result
        self.raises = raises
        self.calls: list[tuple[list[str], dict[str, object]]] = []

    def __call__(
        self, args: list[str], **kwargs: object
    ) -> subprocess.CompletedProcess[str]:
        self.calls.append((args, kwargs))
        if self.raises is not None:
            raise self.raises
        assert self.result is not None, "executor misconfigured: no result or raises"
        return self.result

    @property
    def last_args(self) -> list[str]:
        return self.calls[-1][0]

    @property
    def last_kwargs(self) -> dict[str, object]:
        return self.calls[-1][1]


def make_result(
    returncode: int, stdout: str = "", stderr: str = ""
) -> subprocess.CompletedProcess[str]:
    """A canned ``CompletedProcess`` for the fake executor."""
    return subprocess.CompletedProcess(
        ["git"], returncode, stdout=stdout, stderr=stderr
    )


def _clear_git_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove git env vars the ambient environment might already set."""
    for key in (
        "GIT_CONFIG_COUNT",
        "GIT_CONFIG_KEY_0",
        "GIT_CONFIG_VALUE_0",
        "GIT_TERMINAL_PROMPT",
    ):
        monkeypatch.delenv(key, raising=False)


# --- Pure unit tests (fake executor) ---------------------------------------


def test_timeout_constants_match_contract() -> None:
    # PROJECT_CONTEXT 7.3 decision 7: module constants, not config keys.
    assert CLONE_TIMEOUT_SECONDS == 300
    assert FETCH_TIMEOUT_SECONDS == 120


def test_git_not_found_is_a_runner_error() -> None:
    assert issubclass(GitNotFoundError, GitRunnerError)


def test_arguments_reach_executor_as_array_with_shell_disabled() -> None:
    executor = RecordingExecutor(result=make_result(0))

    run_git(["clone", "https://github.com/owner/repo.git"], executor=executor)

    args, kwargs = executor.calls[0]
    assert isinstance(args, list)
    assert all(isinstance(arg, str) for arg in args)
    # The runner prepends the git executable: callers pass subcommand args
    # only, so args[0] is always "git" (the spawned program, not "clone").
    assert args == ["git", "clone", "https://github.com/owner/repo.git"]
    assert kwargs["shell"] is False
    assert kwargs["capture_output"] is True
    assert kwargs["text"] is True
    assert kwargs["check"] is False


def test_subprocess_call_decodes_as_utf8_with_replace_safety_net() -> None:
    # Regression (P3-3 worker decision 6): git emits UTF-8, but ``text=True``
    # with no ``encoding`` decodes with the host locale codepage (cp949 on
    # this machine) — a non-ASCII subject crashes the reader thread and the
    # empty stdout becomes a false "no recent commits" fact. ``encoding=
    # "utf-8"`` decodes git's actual output; ``errors="replace"`` keeps
    # legacy-encoding bytes from raising UnicodeDecodeError into callers
    # (P2-3 classification): substitution, never a crash.
    executor = RecordingExecutor(result=make_result(0))

    run_git(["log", "--format=%s"], executor=executor)

    assert executor.last_kwargs["text"] is True
    assert executor.last_kwargs["encoding"] == "utf-8"
    assert executor.last_kwargs["errors"] == "replace"


def test_command_string_is_rejected_before_execution() -> None:
    executor = RecordingExecutor(result=make_result(0))

    with pytest.raises(GitRunnerError):
        run_git("clone https://github.com/owner/repo.git", executor=executor)

    # The executor is never reached: the string never becomes a process call.
    assert executor.calls == []


def test_env_is_os_environ_copy_with_terminal_prompt_always_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REPOLENS_ENV_PROBE", "inherited")
    _clear_git_env_vars(monkeypatch)
    executor = RecordingExecutor(result=make_result(0))

    run_git(["status"], executor=executor)

    env = executor.last_kwargs["env"]
    assert env is not os.environ  # a copy, not the live mapping
    assert env["REPOLENS_ENV_PROBE"] == "inherited"  # os.environ copied
    assert env["GIT_TERMINAL_PROMPT"] == "0"  # always, even without a token


def test_env_omits_token_config_when_no_token_requested(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_git_env_vars(monkeypatch)
    executor = RecordingExecutor(result=make_result(0))

    run_git(["clone", "https://github.com/owner/public.git"], executor=executor)

    env = executor.last_kwargs["env"]
    assert "GIT_CONFIG_COUNT" not in env
    assert "GIT_CONFIG_KEY_0" not in env
    assert "GIT_CONFIG_VALUE_0" not in env


def test_env_injects_token_via_config_vars_only_when_requested(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_git_env_vars(monkeypatch)
    executor = RecordingExecutor(result=make_result(0))

    run_git(
        ["clone", "https://github.com/owner/private.git"],
        token=FAKE_TOKEN,
        executor=executor,
    )

    env = executor.last_kwargs["env"]
    assert env["GIT_TERMINAL_PROMPT"] == "0"
    assert env["GIT_CONFIG_COUNT"] == "1"
    assert env["GIT_CONFIG_KEY_0"] == "http.extraheader"
    assert env["GIT_CONFIG_VALUE_0"] == f"Authorization: Bearer {FAKE_TOKEN}"


def test_token_never_appears_in_argv() -> None:
    executor = RecordingExecutor(result=make_result(0))

    run_git(
        ["clone", "https://github.com/owner/private.git"],
        token=FAKE_TOKEN,
        executor=executor,
    )

    args = executor.last_args
    assert FAKE_TOKEN not in " ".join(args)
    # The URL argument stays intact - the token rides in env, not argv.
    assert args[:2] == ["git", "clone"]
    assert args[2] == "https://github.com/owner/private.git"


def test_cwd_and_timeout_are_forwarded(tmp_path: Path) -> None:
    executor = RecordingExecutor(result=make_result(0))

    run_git(["status"], cwd=tmp_path, timeout=7, executor=executor)

    kwargs = executor.last_kwargs
    assert kwargs["cwd"] == tmp_path
    assert kwargs["timeout"] == 7


def test_output_is_scrubbed_when_stdout_or_stderr_contains_token() -> None:
    executor = RecordingExecutor(
        result=make_result(
            1,
            stdout=f"echo {FAKE_TOKEN}",
            stderr=f"remote: rejected token {FAKE_TOKEN}",
        )
    )

    result = run_git(["fetch"], token=FAKE_TOKEN, executor=executor)

    assert result.stdout == "echo ***"
    assert result.stderr == "remote: rejected token ***"
    assert FAKE_TOKEN not in result.stdout
    assert FAKE_TOKEN not in result.stderr


def test_scrubbing_skipped_for_empty_token(monkeypatch: pytest.MonkeyPatch) -> None:
    # str.replace("", "***") would insert markers between every character:
    # a falsy token must not scrub and must not inject config env vars.
    _clear_git_env_vars(monkeypatch)
    executor = RecordingExecutor(result=make_result(0, stdout="plain output"))

    result = run_git(["status"], token="", executor=executor)

    assert result.stdout == "plain output"
    assert "GIT_CONFIG_COUNT" not in executor.last_kwargs["env"]


def test_output_truncated_at_64k() -> None:
    big = "x" * (MAX_OUTPUT_CHARS + 10_000)
    executor = RecordingExecutor(result=make_result(0, stdout=big))

    result = run_git(["status"], executor=executor)

    assert len(result.stdout) == MAX_OUTPUT_CHARS
    assert result.stdout == big[:MAX_OUTPUT_CHARS]


def test_token_straddling_truncation_boundary_is_fully_scrubbed() -> None:
    # Scrubbing runs before truncation: a token starting just inside the
    # 64 KiB boundary must be fully replaced, never partially leaked.
    prefix = "x" * (MAX_OUTPUT_CHARS - 5)
    text = prefix + FAKE_TOKEN
    assert len(text) > MAX_OUTPUT_CHARS  # straddles the boundary

    executor = RecordingExecutor(result=make_result(0, stdout=text))

    result = run_git(["status"], token=FAKE_TOKEN, executor=executor)

    assert result.stdout.endswith("***")  # token fully replaced, not cut
    assert FAKE_TOKEN[:4] not in result.stdout  # no truncated-prefix leak
    assert len(result.stdout) == MAX_OUTPUT_CHARS - 2


def test_timeout_returns_timed_out_result_with_scrubbed_partial_output() -> None:
    executor = RecordingExecutor(
        raises=subprocess.TimeoutExpired(
            cmd=["git", "clone"],
            timeout=1,
            output=f"partial {FAKE_TOKEN}",
            stderr="partial error output",
        )
    )

    result = run_git(
        ["clone", "https://github.com/owner/private.git"],
        token=FAKE_TOKEN,
        timeout=1,
        executor=executor,
    )

    assert result.timed_out is True
    assert result.exit_code is None  # killed process: no exit code exists
    assert result.stdout == "partial ***"  # partial output is scrubbed too
    assert result.stderr == "partial error output"
    assert FAKE_TOKEN not in result.stdout


def test_missing_git_binary_raises_not_found() -> None:
    executor = RecordingExecutor(
        raises=FileNotFoundError(2, "No such file or directory")
    )

    with pytest.raises(GitNotFoundError):
        run_git(["status"], executor=executor)


def test_nonzero_exit_returns_result_without_raising() -> None:
    executor = RecordingExecutor(
        result=make_result(128, stderr="fatal: repository not found")
    )

    result = run_git(["fetch", "origin"], executor=executor)

    assert result.exit_code == 128
    assert result.timed_out is False
    assert result.stderr == "fatal: repository not found"


def test_git_result_shape() -> None:
    executor = RecordingExecutor(result=make_result(0, stdout="out", stderr="err"))

    result = run_git(["status"], executor=executor)

    assert isinstance(result, GitResult)
    assert result.exit_code == 0
    assert result.stdout == "out"
    assert result.stderr == "err"
    assert result.timed_out is False


# --- Real-git integration (synthetic local fixture only) -------------------
#
# The fixture is a synthetic repository created in tmp_path - never a user or
# analyzed repository; no network, no token, no repository code execution
# (AGENTS.md safety rules). ``git init -b main`` requires git >= 2.28
# (observed on this machine: 2.52.0.windows.1).


def git_commit(cwd: Path, message: str) -> None:
    """Stage everything and commit in a fixture repo (deterministic identity)."""
    add = run_git(["add", "-A"], cwd=cwd)
    assert add.exit_code == 0, add.stderr
    commit = run_git(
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
        cwd=cwd,
    )
    assert commit.exit_code == 0, commit.stderr


def make_source_repo(tmp_path: Path) -> Path:
    """Create a synthetic local git repository with one commit on 'main'."""
    source = tmp_path / "source"
    init = run_git(["init", "-b", "main", str(source)])
    assert init.exit_code == 0, init.stderr
    (source / "README.md").write_text("# fixture repository\n", encoding="utf-8")
    git_commit(source, "initial commit")
    return source


def test_local_clone_fetch_ff_only_merge_roundtrip(tmp_path: Path) -> None:
    source = make_source_repo(tmp_path)
    clone_dir = tmp_path / "workspace" / "owner" / "repo"
    clone_dir.parent.mkdir(parents=True)

    # Local file-path clone: no network, no token (anonymous local transport).
    clone = run_git(["clone", str(source), str(clone_dir)])
    assert clone.exit_code == 0, clone.stderr
    assert clone.timed_out is False
    assert (clone_dir / "README.md").exists()

    # GitResult shape: int exit code, str outputs, not timed out.
    assert isinstance(clone.exit_code, int)
    assert isinstance(clone.stdout, str)
    assert isinstance(clone.stderr, str)

    # Advance the source; the clone must catch up via fetch + ff-only merge.
    (source / "README.md").write_text(
        "# fixture repository\nsecond line\n", encoding="utf-8"
    )
    git_commit(source, "second commit")

    fetch = run_git(["fetch", "origin"], cwd=clone_dir)
    assert fetch.exit_code == 0, fetch.stderr

    merge = run_git(["merge", "--ff-only", "origin/main"], cwd=clone_dir)
    assert merge.exit_code == 0, merge.stderr

    assert "second line" in (clone_dir / "README.md").read_text(encoding="utf-8")


def test_clone_of_missing_local_path_returns_failure_result(tmp_path: Path) -> None:
    # Git failures surface as GitResult (classification data for P2-3), not as
    # exceptions; only timeout and git-missing are special paths.
    missing = tmp_path / "does-not-exist"

    result = run_git(["clone", str(missing), str(tmp_path / "target")])

    assert result.exit_code is not None and result.exit_code != 0
    assert result.timed_out is False
    assert result.stderr  # git explains the failure


def test_non_ascii_commit_subject_roundtrips_through_log(tmp_path: Path) -> None:
    # Regression (P3-3 worker decision 6): the runner decoded git's UTF-8
    # output with the host locale codepage (cp949 here) — the reader thread
    # crashed and stdout came back empty, so a repository full of non-ASCII
    # subjects reported zero commits. An ASCII-only fixture cannot catch
    # this; the Korean subject must come back byte-exact from ``git log``.
    source = tmp_path / "korean"
    init = run_git(["init", "-b", "main", str(source)])
    assert init.exit_code == 0, init.stderr
    (source / "README.md").write_text("# fixture repository\n", encoding="utf-8")
    git_commit(source, "초기 커밋 가나다")

    log = run_git(["log", "--format=%s"], cwd=source)

    assert log.exit_code == 0, log.stderr
    assert log.timed_out is False
    assert log.stdout.strip() == "초기 커밋 가나다"


def test_invalid_utf8_commit_bytes_are_replaced_not_raised(tmp_path: Path) -> None:
    # ``errors="replace"`` safety net: commit objects may carry arbitrary
    # bytes. ``git commit -F`` cannot deliver them on this git for Windows
    # build (observed: a raw 0xE9 message byte is re-encoded to UTF-8 C3 A9
    # at commit time), so the fixture builds the commit object directly with
    # ``hash-object`` plumbing — byte-exact, no message processing. The
    # runner must return substituted output (U+FFFD) instead of raising
    # UnicodeDecodeError: a strict decode would crash P2-3 classification.
    source = tmp_path / "invalid-bytes"
    init = run_git(["init", "-b", "main", str(source)])
    assert init.exit_code == 0, init.stderr
    (source / "README.md").write_text("# fixture repository\n", encoding="utf-8")
    git_commit(source, "base commit")

    tree = run_git(["rev-parse", "HEAD^{tree}"], cwd=source)
    parent = run_git(["rev-parse", "HEAD"], cwd=source)
    assert tree.exit_code == 0, tree.stderr
    assert parent.exit_code == 0, parent.stderr
    object_bytes = (
        f"tree {tree.stdout.strip()}\n"
        f"parent {parent.stdout.strip()}\n"
        "author RepoLens Fixture <fixture@example.com> 1798364664 +0900\n"
        "committer RepoLens Fixture <fixture@example.com> 1798364664 +0900\n"
        "\n"
    ).encode("ascii") + b"latin-1 \xe9 byte subject\n"
    object_file = tmp_path / "commit-object.txt"
    object_file.write_bytes(object_bytes)

    stored = run_git(
        ["hash-object", "-w", "-t", "commit", str(object_file)], cwd=source
    )
    assert stored.exit_code == 0, stored.stderr
    update = run_git(
        ["update-ref", "refs/heads/main", stored.stdout.strip()], cwd=source
    )
    assert update.exit_code == 0, update.stderr

    log = run_git(["log", "-1", "--format=%s"], cwd=source)

    assert log.exit_code == 0, log.stderr
    assert "\ufffd" in log.stdout  # the invalid byte is replaced, never raised
    assert "latin-1" in log.stdout  # the surrounding ASCII survives intact
