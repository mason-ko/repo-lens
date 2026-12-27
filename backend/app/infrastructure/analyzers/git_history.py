"""Git history collection (Phase 3-3, task 9; PROJECT_CONTEXT 7.4 decision 5).

Read-only git history facts collected through the Phase 2-1 runner
(``run_git``, ``cwd`` = the repository path). The collector executes no
repository code and opens no network: every command is a bounded, read-only
ref/object query.

Commands used (the complete set — pinned by tests/test_git_history.py):

- ``rev-parse --verify HEAD`` — HEAD sha (validated 40 hex at this
  collection point; a malformed sha never reaches ``AnalysisRun.commit_sha``,
  P3-1 inheritance note / PROJECT_CONTEXT 7.4 decision 11).
- ``rev-parse --is-inside-work-tree`` — disambiguation only, run when HEAD
  does not resolve: distinguishes an empty repository (unborn HEAD) from a
  path that is not a git repository at all.
- ``symbolic-ref --short HEAD`` — current branch; a non-zero exit with a
  resolved HEAD is the detached-HEAD state (recorded deterministically as
  ``{"state": "DETACHED"}``).
- ``rev-list --count HEAD`` — total commit count (single number).
- ``log --max-count=20 --format=%H%x1f%aI%x1f%s%x1e`` — bounded recent
  commits (sha / ISO-8601 author date / subject; unit-separated fields,
  record-separated lines).

Availability discipline (decision 3): empty repository (0 commits) → all git
facts ``NOT_APPLICABLE`` (the decision's example), not an error; missing git
binary (``GitNotFoundError``) → all git facts ``UNKNOWN`` — a failure is
never a negative fact. Per-fact isolation (decision 6): once HEAD resolves,
each command's failure degrades only its own fact (``UNKNOWN`` + recorded
error kind); the HEAD-resolution step gates the whole stage because nothing
downstream is determinable without it.

Hook safety judgment (task-required record): no ``-c core.hooksPath=``
invalidation is passed. Git executes repository hooks only during lifecycle
operations (commit, checkout, merge, push, receive); ``rev-parse``,
``symbolic-ref``, ``rev-list`` and ``log`` are read-only ref/object queries
with no hook surface, the ``--format`` output carries no diff (so no
textconv/diff drivers from repository config or ``.gitattributes``), captured
pipe output never invokes a pager, and no network operation means no
credential helper. The empty ``core.hooksPath=`` variant was tested
empirically harmless but adds no protection for these commands and has
ambiguous cross-platform null-device semantics, so it is deliberately not
used.

Output decoding (worker decision record): git always emits UTF-8, but the
Phase 2-1 runner captures output with ``text=True`` and no explicit
``encoding``, so ``subprocess`` decodes with the host locale's preferred
codepage (``cp949`` on this development machine). A commit subject or branch
name containing non-ASCII characters then crashes the reader thread and
returns an empty ``stdout`` — which would silently become a false "no recent
commits" fact. The Phase 2-1 runner is a no-contact path, so the collector
binds ``run_git``'s documented ``executor`` injection point to a wrapper that
forces ``encoding="utf-8"`` + ``errors="replace"``. Only the decode codec
changes; the runner's safety guarantees (argument-array dispatch with no
shell, environment construction, timeout handling, output scrubbing,
``GitNotFoundError`` signalling) are fully preserved. ``errors="replace"`` is
a legacy-encoding safety net, never a crash. Recorded for the Coordinator:
the Phase 2-1 runner itself should decode git output as UTF-8.
"""

import re
import subprocess
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any, Final

from app.infrastructure.analyzers.facts import (
    ERROR_GIT_COMMAND_FAILED,
    ERROR_GIT_INVALID_HEAD_SHA,
    ERROR_GIT_MALFORMED_OUTPUT,
    ERROR_GIT_NOT_A_REPOSITORY,
    ERROR_GIT_NOT_FOUND,
    ERROR_GIT_TIMEOUT,
    ERROR_UNEXPECTED,
    GIT_HISTORY_SOURCE,
    NOT_APPLICABLE,
    PRESENT,
    UNKNOWN,
    FactCandidate,
    error_entry,
    unknown_value,
)
from app.infrastructure.git import GitNotFoundError, GitResult, run_git

# Local bounded-command timeout (task spec: module constant, passed explicitly
# to the runner — never the default None). Pinned by tests/test_git_history.py.
GIT_HISTORY_TIMEOUT_SECONDS: Final = 30

# Bounded recent-commit output (task spec: log --max-count=20).
GIT_RECENT_COMMITS_LIMIT: Final = 20

# ``log`` field/record separators: unit separator (0x1f) between fields,
# record separator (0x1e) after each commit. Control characters cannot occur
# in a sha or an ISO date; a subject containing one degrades to
# ``malformed_git_output`` (UNKNOWN) rather than a mis-parse.
_FIELD_SEPARATOR: Final = "\x1f"
_RECORD_SEPARATOR: Final = "\x1e"
_LOG_FORMAT: Final = (
    f"--format=%H{_FIELD_SEPARATOR}%aI{_FIELD_SEPARATOR}%s{_RECORD_SEPARATOR}"
)

# commit_sha format validation at the collection point (40 lowercase hex).
_SHA_40_HEX: Final = re.compile(r"^[0-9a-f]{40}$")

# The pinned read-only command set (worker decision record: every command the
# collector may issue). Pinned by tests/test_git_history.py.
READ_ONLY_COMMANDS: Final[frozenset[tuple[str, ...]]] = frozenset(
    {
        ("rev-parse", "--verify", "HEAD"),
        ("rev-parse", "--is-inside-work-tree"),
        ("symbolic-ref", "--short", "HEAD"),
        ("rev-list", "--count", "HEAD"),
        ("log", f"--max-count={GIT_RECENT_COMMITS_LIMIT}", _LOG_FORMAT),
    }
)

# Pinned git fact keys.
GIT_HEAD_SHA_FACT_KEY: Final = "git.head_sha"
GIT_BRANCH_FACT_KEY: Final = "git.branch"
GIT_COMMIT_COUNT_FACT_KEY: Final = "git.commit_count"
GIT_RECENT_COMMITS_FACT_KEY: Final = "git.recent_commits"

GIT_FACT_KEYS: Final[tuple[str, ...]] = (
    GIT_HEAD_SHA_FACT_KEY,
    GIT_BRANCH_FACT_KEY,
    GIT_COMMIT_COUNT_FACT_KEY,
    GIT_RECENT_COMMITS_FACT_KEY,
)

# The runner callable shape (``run_git`` or a test fake with the same call).
GitRunner = Callable[..., GitResult]

_EMPTY_REPOSITORY_REASON: Final = "empty_repository"
_DETACHED_STATE: Final = "DETACHED"


def _utf8_executor(
    command: list[str], **kwargs: Any
) -> subprocess.CompletedProcess[str]:
    """``subprocess.run`` wrapper forcing UTF-8 decoding of git output.

    The Phase 2-1 runner captures with ``text=True`` but passes no
    ``encoding``, so ``subprocess`` decodes with the host locale codepage
    (``cp949`` here). Git emits UTF-8, so a non-ASCII commit subject or
    branch name crashes the reader thread and returns an empty ``stdout`` —
    a false "no recent commits" fact. Forcing ``encoding="utf-8"`` +
    ``errors="replace"`` decodes git's actual output honestly (``replace``
    is a legacy-encoding safety net, never a crash). Only the decode codec
    changes; the runner's argv/env/timeout/scrubbing/``GitNotFoundError``
    safety is fully preserved — ``check`` is forwarded explicitly so the
    runner's ``check=False`` (a non-zero exit is returned as a result, never
    raised; detached-HEAD ``symbolic-ref`` relies on it) stays intact. See
    the module docstring's decode judgment.
    """
    check = kwargs.pop("check", False)
    kwargs["encoding"] = "utf-8"
    kwargs["errors"] = "replace"
    return subprocess.run(command, check=check, **kwargs)


def _default_runner(
    args: list[str],
    *,
    cwd: str | Path | None = None,
    timeout: float | None = None,
) -> GitResult:
    """Production runner: Phase 2-1 ``run_git`` bound to the UTF-8 executor.

    Tests inject their own fake ``runner`` and override this default, so the
    executor is not visible to (or asserted by) the runner-contract tests.
    """
    return run_git(args, cwd=cwd, timeout=timeout, executor=_utf8_executor)


class _GitStageError(Exception):
    """Internal signal: a git collection failure with a recorded error entry."""

    def __init__(self, error: dict) -> None:
        self.error = error
        super().__init__(str(error.get("kind", "git_failure")))


def _call(runner: GitRunner, repo_path: Path, args: list[str]) -> GitResult:
    """One read-only runner invocation; raises ``_GitStageError`` on failure.

    ``GIT_HISTORY_TIMEOUT_SECONDS`` is always passed explicitly (never the
    runner default). A timeout and a non-zero exit are both collection
    failures (``UNKNOWN`` inputs), never negative facts.
    """
    result = runner(args, cwd=repo_path, timeout=GIT_HISTORY_TIMEOUT_SECONDS)
    if result.timed_out:
        raise _GitStageError(error_entry(ERROR_GIT_TIMEOUT))
    if result.exit_code != 0:
        raise _GitStageError(error_entry(ERROR_GIT_COMMAND_FAILED))
    return result


def _is_iso_date(value: str) -> bool:
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return False
    return True


def _parse_recent_commits(stdout: str) -> list[dict]:
    """Parse bounded ``log`` output; any malformed record is a failure.

    A malformed line (wrong field count, non-hex sha, non-ISO date) degrades
    the whole ``git.recent_commits`` fact to ``UNKNOWN`` — git output is
    trusted only when it validates, and a failure is never dropped silently.
    """
    commits: list[dict] = []
    for fragment in stdout.split(_RECORD_SEPARATOR):
        # git emits "<record>\x1e\n" per commit: every fragment after the
        # first carries the previous record's terminating newline as a
        # leading "\n", and the final fragment is just "\n". Newlines can
        # only be record terminators here (sha/date are fixed, subject is a
        # single line), so stripping both ends is exact.
        record = fragment.strip("\n")
        if not record.strip():
            continue
        parts = record.split(_FIELD_SEPARATOR, 2)
        if len(parts) != 3:
            raise _GitStageError(error_entry(ERROR_GIT_MALFORMED_OUTPUT))
        sha, date, subject = parts
        if not _SHA_40_HEX.match(sha) or not _is_iso_date(date):
            raise _GitStageError(error_entry(ERROR_GIT_MALFORMED_OUTPUT))
        commits.append({"sha": sha, "date": date, "subject": subject})
    return commits


def _git_facts_unknown(error: dict) -> list[FactCandidate]:
    """All four git facts as ``UNKNOWN`` sharing one recorded error.

    ``unknown_value`` is called per fact so no two facts alias the same
    ``value`` dict (FactCandidate is frozen, but its value is mutable).
    """
    return [
        FactCandidate(
            category="git",
            fact_key=fact_key,
            value=unknown_value(error),
            availability=UNKNOWN,
            source_type=GIT_HISTORY_SOURCE,
        )
        for fact_key in GIT_FACT_KEYS
    ]


def _git_facts_not_applicable() -> list[FactCandidate]:
    """All four git facts as ``NOT_APPLICABLE`` (empty repository)."""
    return [
        FactCandidate(
            category="git",
            fact_key=fact_key,
            value={"reason": _EMPTY_REPOSITORY_REASON},
            availability=NOT_APPLICABLE,
            source_type=GIT_HISTORY_SOURCE,
        )
        for fact_key in GIT_FACT_KEYS
    ]


def _collect(repo_path: Path, runner: GitRunner) -> list[FactCandidate]:
    # --- HEAD resolution (gates the stage) ---------------------------------
    head_raw = runner(
        ["rev-parse", "--verify", "HEAD"],
        cwd=repo_path,
        timeout=GIT_HISTORY_TIMEOUT_SECONDS,
    )
    if head_raw.timed_out:
        raise _GitStageError(error_entry(ERROR_GIT_TIMEOUT))
    if head_raw.exit_code != 0:
        # Disambiguate: empty repository (unborn HEAD) vs not a repository.
        inside = runner(
            ["rev-parse", "--is-inside-work-tree"],
            cwd=repo_path,
            timeout=GIT_HISTORY_TIMEOUT_SECONDS,
        )
        if inside.timed_out:
            raise _GitStageError(error_entry(ERROR_GIT_TIMEOUT))
        if inside.exit_code != 0 or inside.stdout.strip() != "true":
            raise _GitStageError(error_entry(ERROR_GIT_NOT_A_REPOSITORY))
        # Empty repository: git facts are NOT_APPLICABLE (decision 3 example),
        # not an error.
        return _git_facts_not_applicable()

    head_sha = head_raw.stdout.strip()
    head_valid = bool(_SHA_40_HEX.match(head_sha))

    # --- branch (per-fact isolation) ---------------------------------------
    branch_raw = runner(
        ["symbolic-ref", "--short", "HEAD"],
        cwd=repo_path,
        timeout=GIT_HISTORY_TIMEOUT_SECONDS,
    )
    if branch_raw.timed_out:
        branch_fact = FactCandidate(
            category="git",
            fact_key=GIT_BRANCH_FACT_KEY,
            value=unknown_value(error_entry(ERROR_GIT_TIMEOUT)),
            availability=UNKNOWN,
            source_type=GIT_HISTORY_SOURCE,
        )
    elif branch_raw.exit_code == 0:
        branch_name = branch_raw.stdout.strip()
        if branch_name:
            branch_fact = FactCandidate(
                category="git",
                fact_key=GIT_BRANCH_FACT_KEY,
                value={"name": branch_name},
                availability=PRESENT,
                source_type=GIT_HISTORY_SOURCE,
            )
        else:
            branch_fact = FactCandidate(
                category="git",
                fact_key=GIT_BRANCH_FACT_KEY,
                value=unknown_value(error_entry(ERROR_GIT_MALFORMED_OUTPUT)),
                availability=UNKNOWN,
                source_type=GIT_HISTORY_SOURCE,
            )
    else:
        # HEAD resolves but is not a symbolic ref: detached HEAD (git's
        # semantics). The state is recorded deterministically on the fact.
        branch_fact = FactCandidate(
            category="git",
            fact_key=GIT_BRANCH_FACT_KEY,
            value={"state": _DETACHED_STATE},
            availability=PRESENT,
            source_type=GIT_HISTORY_SOURCE,
        )

    # --- head sha fact ------------------------------------------------------
    if head_valid:
        head_fact = FactCandidate(
            category="git",
            fact_key=GIT_HEAD_SHA_FACT_KEY,
            value={"sha": head_sha},
            availability=PRESENT,
            source_type=GIT_HISTORY_SOURCE,
        )
    else:
        # An invalid sha is never passed downstream (P3-1 note / decision 11).
        head_fact = FactCandidate(
            category="git",
            fact_key=GIT_HEAD_SHA_FACT_KEY,
            value=unknown_value(error_entry(ERROR_GIT_INVALID_HEAD_SHA)),
            availability=UNKNOWN,
            source_type=GIT_HISTORY_SOURCE,
        )

    # --- commit count (per-fact isolation) ----------------------------------
    try:
        count_result = _call(runner, repo_path, ["rev-list", "--count", "HEAD"])
        count_text = count_result.stdout.strip()
        if count_text.isdigit():
            count_fact = FactCandidate(
                category="git",
                fact_key=GIT_COMMIT_COUNT_FACT_KEY,
                value={"count": int(count_text)},
                availability=PRESENT,
                source_type=GIT_HISTORY_SOURCE,
            )
        else:
            raise _GitStageError(error_entry(ERROR_GIT_MALFORMED_OUTPUT))
    except _GitStageError as stage_error:
        count_fact = FactCandidate(
            category="git",
            fact_key=GIT_COMMIT_COUNT_FACT_KEY,
            value=unknown_value(stage_error.error),
            availability=UNKNOWN,
            source_type=GIT_HISTORY_SOURCE,
        )

    # --- recent commits (per-fact isolation) --------------------------------
    try:
        log_result = _call(
            runner,
            repo_path,
            ["log", f"--max-count={GIT_RECENT_COMMITS_LIMIT}", _LOG_FORMAT],
        )
        commits = _parse_recent_commits(log_result.stdout)
        commits_fact = FactCandidate(
            category="git",
            fact_key=GIT_RECENT_COMMITS_FACT_KEY,
            value={"commits": commits},
            availability=PRESENT,
            source_type=GIT_HISTORY_SOURCE,
        )
    except _GitStageError as stage_error:
        commits_fact = FactCandidate(
            category="git",
            fact_key=GIT_RECENT_COMMITS_FACT_KEY,
            value=unknown_value(stage_error.error),
            availability=UNKNOWN,
            source_type=GIT_HISTORY_SOURCE,
        )

    return [head_fact, branch_fact, count_fact, commits_fact]


def collect_git_history(
    repo_path: Path, *, runner: GitRunner = _default_runner
) -> list[FactCandidate]:
    """Collect the git history facts for ``repo_path``; never raises.

    ``repo_path`` is trusted (workspace-boundary validation is the caller's —
    P3-4); the Phase 2-1 runner is still used for every command (argument
    arrays, ``shell=False``, explicit timeout). ``runner`` is injectable for
    deterministic tests (fake runner / ``GitNotFoundError`` injection).

    Failure mapping: ``GitNotFoundError`` → all four facts ``UNKNOWN``
    (``git_not_found``); a path that is not a git repository → all four
    ``UNKNOWN`` (``not_a_repository``); an empty repository → all four
    ``NOT_APPLICABLE``; any other single-command failure degrades only its
    own fact (decision 6 per-fact discipline).
    """
    try:
        return _collect(repo_path, runner)
    except GitNotFoundError:
        return _git_facts_unknown(error_entry(ERROR_GIT_NOT_FOUND))
    except _GitStageError as stage_error:
        return _git_facts_unknown(stage_error.error)
    except Exception:  # noqa: BLE001 - isolation contract: never raise
        return _git_facts_unknown(error_entry(ERROR_UNEXPECTED))
