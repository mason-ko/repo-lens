"""Git history collection tests (Phase 3-3, task 9; PROJECT_CONTEXT 7.4
decision 5).

Two layers (P2-1/P2-3 integration convention):
- Real-git integration against synthetic local fixture repositories in
  ``tmp_path``: head sha (40 hex), branch, detached HEAD, empty repository,
  commit count, bounded recent commits. No network, no token, no repository
  code execution (AGENTS.md safety rules).
- Pure unit tests with a scripted fake runner: ``GitNotFoundError``,
  timeouts, malformed output, the read-only command set, and the explicit
  timeout/cwd/no-token runner contract.
"""

import re
from pathlib import Path

import pytest

from app.infrastructure.analyzers.git_history import (
    GIT_FACT_KEYS,
    GIT_HISTORY_TIMEOUT_SECONDS,
    GIT_RECENT_COMMITS_LIMIT,
    READ_ONLY_COMMANDS,
    collect_git_history,
)
from app.infrastructure.git import GitNotFoundError, GitResult, run_git

_SHA_40_HEX = re.compile(r"^[0-9a-f]{40}$")
VALID_SHA = "b" * 40
VALID_DATE = "2026-12-27T00:00:00+00:00"


def gr(exit_code=0, stdout="", stderr="", timed_out=False) -> GitResult:
    return GitResult(
        exit_code=exit_code, stdout=stdout, stderr=stderr, timed_out=timed_out
    )


def log_output(sha: str = VALID_SHA, date: str = VALID_DATE, subject: str = "c") -> str:
    """One well-formed ``log`` record (field/record separated, newline term)."""
    return f"{sha}\x1f{date}\x1f{subject}\x1e\n"


def facts_by_key(facts) -> dict:
    return {fact.fact_key: fact for fact in facts}


class ScriptedRunner:
    """Fake runner returning canned ``GitResult`` per git subcommand.

    Records every ``(args, kwargs)`` call so tests can assert the runner
    contract (explicit timeout, cwd, no token) and the read-only command set.
    """

    def __init__(
        self,
        *,
        head=None,
        inside=None,
        branch=None,
        count=None,
        log=None,
        raises: Exception | None = None,
    ) -> None:
        self.script = {
            "head": head,
            "inside": inside,
            "branch": branch,
            "count": count,
            "log": log,
        }
        self.raises = raises
        self.calls: list[tuple[list[str], dict]] = []

    def __call__(self, args, **kwargs):
        self.calls.append((list(args), kwargs))
        if self.raises is not None:
            raise self.raises
        cmd = args[0]
        if cmd == "rev-parse":
            key = "inside" if "--is-inside-work-tree" in args else "head"
        elif cmd == "symbolic-ref":
            key = "branch"
        elif cmd == "rev-list":
            key = "count"
        elif cmd == "log":
            key = "log"
        else:
            return gr(exit_code=128, stderr=f"unexpected command: {args}")
        result = self.script.get(key)
        if result is None:
            return gr(exit_code=128, stderr=f"no script for {key}")
        return result

    @property
    def all_args(self) -> list[list[str]]:
        return [args for args, _ in self.calls]


# --- real-git fixture helpers (P2-1/P2-3 convention) -------------------------


def _git(cwd: Path, *args: str) -> GitResult:
    result = run_git(list(args), cwd=cwd)
    assert result.exit_code == 0, result.stderr
    return result


def make_repo(tmp_path: Path, n_commits: int = 3, branch: str = "main") -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", branch, ".")
    for i in range(n_commits):
        (repo / f"f{i}.txt").write_text(str(i), encoding="utf-8")
        _git(repo, "add", "-A")
        _git(
            repo,
            "-c",
            "user.name=RepoLens Fixture",
            "-c",
            "user.email=fixture@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-m",
            f"commit {i}",
        )
    return repo


# --- constant pinning --------------------------------------------------------


def test_constants_match_contract() -> None:
    assert GIT_HISTORY_TIMEOUT_SECONDS == 30
    assert GIT_RECENT_COMMITS_LIMIT == 20
    assert GIT_FACT_KEYS == (
        "git.head_sha",
        "git.branch",
        "git.commit_count",
        "git.recent_commits",
    )


# --- real-git integration ----------------------------------------------------


def test_three_commit_repo_all_facts_present(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, n_commits=3)
    facts = facts_by_key(collect_git_history(repo))

    head = facts["git.head_sha"]
    assert head.availability == "PRESENT"
    assert head.source_type == "GIT_HISTORY"
    assert _SHA_40_HEX.match(head.value["sha"]), head.value["sha"]

    branch = facts["git.branch"]
    assert branch.availability == "PRESENT"
    assert branch.value == {"name": "main"}

    count = facts["git.commit_count"]
    assert count.availability == "PRESENT"
    assert count.value == {"count": 3}

    commits = facts["git.recent_commits"]
    assert commits.availability == "PRESENT"
    assert len(commits.value["commits"]) == 3
    for entry in commits.value["commits"]:
        assert _SHA_40_HEX.match(entry["sha"])
        assert set(entry) == {"sha", "date", "subject"}


def test_recent_commits_bounded_at_20(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, n_commits=25)
    facts = facts_by_key(collect_git_history(repo))

    assert facts["git.commit_count"].value == {"count": 25}
    commits = facts["git.recent_commits"]
    assert commits.availability == "PRESENT"
    assert len(commits.value["commits"]) == GIT_RECENT_COMMITS_LIMIT
    # Newest first (git log default order): the last commit is "commit 24".
    assert commits.value["commits"][0]["subject"] == "commit 24"


def test_non_ascii_commit_subject_decodes_utf8(tmp_path: Path) -> None:
    # The Phase 2-1 runner captures output with ``text=True`` and no explicit
    # ``encoding``, so subprocess decodes with the host locale codepage
    # (cp949 here). git emits UTF-8, so a non-ASCII commit subject crashes the
    # reader thread and returns an empty stdout -- a false "no recent commits"
    # fact. The collector binds the runner's ``executor`` to force UTF-8
    # decoding; this pins the fix against a real git repo (P2-1/P2-3
    # convention). See the git_history module docstring's decode judgment.
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main", ".")
    # Korean + em dash: non-ASCII, stored by git as UTF-8 bytes. ``-q`` keeps
    # the setup commit's stdout empty so the runner's own cp949 reader does not
    # crash during fixture creation (the crash is harmless but noisy).
    subject = "한글 커밋 — 대시보드"
    _git(
        repo,
        "-c",
        "user.name=RepoLens Fixture",
        "-c",
        "user.email=fixture@example.com",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "i18n.commitEncoding=UTF-8",
        "commit",
        "--allow-empty",
        "-q",
        "-m",
        subject,
    )
    facts = facts_by_key(collect_git_history(repo))

    commits = facts["git.recent_commits"]
    assert commits.availability == "PRESENT"
    assert len(commits.value["commits"]) == 1
    # The subject round-trips exactly: git stored it as UTF-8 and the collector
    # decoded it as UTF-8 -- not the locale codepage (garbled), not empty.
    assert commits.value["commits"][0]["subject"] == subject


def test_empty_repository_is_not_aplicable(tmp_path: Path) -> None:
    repo = tmp_path / "empty"
    repo.mkdir()
    _git(repo, "init", "-b", "main", ".")
    facts = facts_by_key(collect_git_history(repo))

    for key in GIT_FACT_KEYS:
        assert facts[key].availability == "NOT_APPLICABLE", key
        assert facts[key].value == {"reason": "empty_repository"}, key


def test_detached_head_records_state(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, n_commits=3)
    _git(repo, "checkout", "--detach", "HEAD")
    facts = facts_by_key(collect_git_history(repo))

    branch = facts["git.branch"]
    assert branch.availability == "PRESENT"
    assert branch.value == {"state": "DETACHED"}
    # HEAD still resolves; the other facts are unaffected.
    assert facts["git.head_sha"].availability == "PRESENT"
    assert facts["git.commit_count"].value == {"count": 3}
    assert facts["git.recent_commits"].availability == "PRESENT"


def test_head_sha_is_validated_40_hex(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, n_commits=1)
    sha = collect_git_history(repo)
    head = facts_by_key(sha)["git.head_sha"]

    # The collector validates at the generation point (P3-1 note / decision
    # 11): a real git sha is 40 lowercase hex.
    assert head.value["sha"] == head.value["sha"].lower()
    assert len(head.value["sha"]) == 40


# --- fake-runner unit tests --------------------------------------------------


def test_git_not_found_yields_all_unknown(tmp_path: Path) -> None:
    runner = ScriptedRunner(raises=GitNotFoundError("git executable not found"))
    facts = facts_by_key(collect_git_history(tmp_path, runner=runner))

    for key in GIT_FACT_KEYS:
        assert facts[key].availability == "UNKNOWN", key
        assert facts[key].value["errors"][0]["kind"] == "git_not_found", key
    # A missing binary is never a negative fact (decision 3).
    assert all(facts[key].availability != "ABSENT" for key in GIT_FACT_KEYS)


def test_head_timeout_gates_stage_to_unknown(tmp_path: Path) -> None:
    runner = ScriptedRunner(
        head=gr(exit_code=None, stdout="", stderr="", timed_out=True)
    )
    facts = facts_by_key(collect_git_history(tmp_path, runner=runner))

    for key in GIT_FACT_KEYS:
        assert facts[key].availability == "UNKNOWN", key
        assert facts[key].value["errors"][0]["kind"] == "git_timeout", key


def test_not_a_repository_is_unknown(tmp_path: Path) -> None:
    runner = ScriptedRunner(
        head=gr(exit_code=128, stderr="fatal: not a git repository"),
        inside=gr(exit_code=128, stderr="fatal: not a git repository"),
    )
    facts = facts_by_key(collect_git_history(tmp_path, runner=runner))

    for key in GIT_FACT_KEYS:
        assert facts[key].availability == "UNKNOWN", key
        assert facts[key].value["errors"][0]["kind"] == "not_a_repository", key


def test_empty_repository_disambiguation_via_fake_runner(tmp_path: Path) -> None:
    runner = ScriptedRunner(
        head=gr(exit_code=128, stderr="fatal: Needed a single revision"),
        inside=gr(exit_code=0, stdout="true\n"),
    )
    facts = facts_by_key(collect_git_history(tmp_path, runner=runner))

    for key in GIT_FACT_KEYS:
        assert facts[key].availability == "NOT_APPLICABLE", key


def test_invalid_head_sha_degrades_only_head_fact(tmp_path: Path) -> None:
    # Per-fact isolation: a malformed HEAD sha does not poison the others.
    runner = ScriptedRunner(
        head=gr(exit_code=0, stdout="not-a-sha\n"),
        branch=gr(exit_code=0, stdout="main\n"),
        count=gr(exit_code=0, stdout="3\n"),
        log=gr(exit_code=0, stdout=log_output()),
    )
    facts = facts_by_key(collect_git_history(tmp_path, runner=runner))

    head = facts["git.head_sha"]
    assert head.availability == "UNKNOWN"
    assert head.value["errors"][0]["kind"] == "invalid_head_sha"
    assert facts["git.branch"].availability == "PRESENT"
    assert facts["git.commit_count"].availability == "PRESENT"
    assert facts["git.recent_commits"].availability == "PRESENT"


def test_malformed_log_degrades_only_recent_commits(tmp_path: Path) -> None:
    runner = ScriptedRunner(
        head=gr(exit_code=0, stdout=VALID_SHA + "\n"),
        branch=gr(exit_code=0, stdout="main\n"),
        count=gr(exit_code=0, stdout="1\n"),
        log=gr(exit_code=0, stdout="garbage without separators\n"),
    )
    facts = facts_by_key(collect_git_history(tmp_path, runner=runner))

    commits = facts["git.recent_commits"]
    assert commits.availability == "UNKNOWN"
    assert commits.value["errors"][0]["kind"] == "malformed_git_output"
    assert facts["git.head_sha"].availability == "PRESENT"
    assert facts["git.commit_count"].availability == "PRESENT"


def test_malformed_commit_count_degrades_only_count(tmp_path: Path) -> None:
    runner = ScriptedRunner(
        head=gr(exit_code=0, stdout=VALID_SHA + "\n"),
        branch=gr(exit_code=0, stdout="main\n"),
        count=gr(exit_code=0, stdout="not-a-number\n"),
        log=gr(exit_code=0, stdout=log_output()),
    )
    facts = facts_by_key(collect_git_history(tmp_path, runner=runner))

    count = facts["git.commit_count"]
    assert count.availability == "UNKNOWN"
    assert count.value["errors"][0]["kind"] == "malformed_git_output"
    assert facts["git.recent_commits"].availability == "PRESENT"


def test_count_command_failure_degrades_only_count(tmp_path: Path) -> None:
    runner = ScriptedRunner(
        head=gr(exit_code=0, stdout=VALID_SHA + "\n"),
        branch=gr(exit_code=0, stdout="main\n"),
        count=gr(exit_code=128, stderr="fatal: ambiguous argument"),
        log=gr(exit_code=0, stdout=log_output()),
    )
    facts = facts_by_key(collect_git_history(tmp_path, runner=runner))

    count = facts["git.commit_count"]
    assert count.availability == "UNKNOWN"
    assert count.value["errors"][0]["kind"] == "git_command_failed"
    assert facts["git.recent_commits"].availability == "PRESENT"


def test_detached_head_via_fake_runner(tmp_path: Path) -> None:
    runner = ScriptedRunner(
        head=gr(exit_code=0, stdout=VALID_SHA + "\n"),
        branch=gr(exit_code=128, stderr="fatal: ref HEAD is not a symbolic ref"),
        count=gr(exit_code=0, stdout="2\n"),
        log=gr(exit_code=0, stdout=log_output()),
    )
    facts = facts_by_key(collect_git_history(tmp_path, runner=runner))

    assert facts["git.branch"].value == {"state": "DETACHED"}
    assert facts["git.branch"].availability == "PRESENT"


# --- runner contract ----------------------------------------------------------


def test_runner_receives_explicit_timeout_cwd_and_no_token(tmp_path: Path) -> None:
    runner = ScriptedRunner(
        head=gr(exit_code=0, stdout=VALID_SHA + "\n"),
        branch=gr(exit_code=0, stdout="main\n"),
        count=gr(exit_code=0, stdout="1\n"),
        log=gr(exit_code=0, stdout=log_output()),
    )
    collect_git_history(tmp_path, runner=runner)

    assert runner.calls, "no git commands were issued"
    for args, kwargs in runner.calls:
        # Explicit timeout (never the runner default None) — decision 5.
        assert kwargs["timeout"] == GIT_HISTORY_TIMEOUT_SECONDS
        # cwd is the repository path the caller passed.
        assert kwargs["cwd"] == tmp_path
        # No token is ever requested for local read-only history.
        assert "token" not in kwargs


def test_only_read_only_commands_are_issued(tmp_path: Path) -> None:
    runner = ScriptedRunner(
        head=gr(exit_code=0, stdout=VALID_SHA + "\n"),
        branch=gr(exit_code=0, stdout="main\n"),
        count=gr(exit_code=0, stdout="1\n"),
        log=gr(exit_code=0, stdout=log_output()),
    )
    collect_git_history(tmp_path, runner=runner)

    issued = {tuple(args) for args in runner.all_args}
    # Every issued command is in the pinned read-only set (no execution, no
    # network, no repository-code surface).
    assert issued <= set(READ_ONLY_COMMANDS), issued - set(READ_ONLY_COMMANDS)
    assert issued, "no git commands were issued"


def test_empty_repo_issues_minimal_command_set(tmp_path: Path) -> None:
    runner = ScriptedRunner(
        head=gr(exit_code=128, stderr="fatal: Needed a single revision"),
        inside=gr(exit_code=0, stdout="true\n"),
    )
    collect_git_history(tmp_path, runner=runner)

    # Empty repo: HEAD resolution + disambiguation only (no branch/count/log).
    issued = [tuple(args) for args in runner.all_args]
    assert issued == [
        ("rev-parse", "--verify", "HEAD"),
        ("rev-parse", "--is-inside-work-tree"),
    ]


@pytest.mark.parametrize(
    "command",
    sorted(READ_ONLY_COMMANDS),
    ids=[c[0] + ":" + c[1] for c in sorted(READ_ONLY_COMMANDS)],
)
def test_read_only_command_set_pinned(command: tuple[str, ...]) -> None:
    # The complete command set is pinned: rev-parse (verify / inside-work-tree),
    # symbolic-ref, rev-list --count, log --max-count. No write/network/execute
    # subcommand appears (decision 5: read-only history collection).
    assert command[0] in {"rev-parse", "symbolic-ref", "rev-list", "log"}
