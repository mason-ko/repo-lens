"""Repository clone orchestration (Phase 2-3).

Wires the Phase 2-1 git primitives into the ARCHITECTURE.md section 5
"Local Repository Manager" stage: each selected repository is cloned into the
managed workspace (or updated in place when it was cloned before), the
workspace-relative path is persisted on success, and the outcome is returned
per item. Execution is synchronous and request-scoped (PROJECT_CONTEXT.md
section 7.3 decision 1 — no queue, no new entities; the §8 job-state machinery
is deferred to the Phase 3 analysis pipeline).

Contract (pinned identically in the P2-2 frontend module and the P2-3 spec):
``POST /repositories/clone`` with 1-100 ids returns per-item
``SUCCEEDED``/``FAILED`` results. Partial failure is 200 with per-item FAILED
entries; unknown ids are per-item ``NOT_FOUND`` (never a request-level 404);
request-level errors (empty array, more than 100 ids, malformed uuid) are 422
via the pydantic ``CloneRequest`` schema.

Conventions recorded for the Coordinator (AGENTS.md rule 7 — decisions with
no prior convention; smallest reasonable choice, adjustable on objection):

- **Per-item isolation.** Every item is processed inside its own try/except:
  the typed git/path errors map to their pinned codes; any *unexpected*
  exception (e.g. an OS error while creating the workspace directory, a
  database error while persisting) is logged, the session is rolled back, and
  the item is reported ``UNKNOWN`` — one bad item never breaks the batch
  contract (200 + per-item FAILED).
- **Classification order and matching.** Whitelist patterns are matched
  case-insensitively (git messages mix case, e.g. "Could not resolve host");
  first match wins in the order DIRECTORY_NOT_EMPTY, AUTH_FAILED, NETWORK,
  MERGE_DIVERGED, else UNKNOWN. AUTH_FAILED is checked *before* NETWORK so
  the pinned ``403``/``access denied`` patterns stay reachable: git wraps HTTP
  403 responses in "unable to access ... returned error: 403", and a
  NETWORK-first order would swallow them. DNS/refused/RPC/timed-out messages
  contain no auth pattern, so they still classify as NETWORK.
- **Retryable table (section 7.3 decision 8).** ``NETWORK``/``TIMEOUT``/
  ``AUTH_FAILED`` -> ``true``; every other code -> ``false``. The
  token-not-configured pre-check also reports ``AUTH_FAILED`` with
  ``retryable=true``: decision 8's ``false`` list does not include
  ``AUTH_FAILED``, and retrying after setting ``GITHUB_TOKEN`` can succeed.
- **Messages.** Git-classified failures carry a truncated first-line summary
  of the runner-scrubbed stderr (the runner already scrubs tokens; the full
  raw output is never echoed). Pre-check and exception codes carry fixed
  messages; ``TIMEOUT`` carries a fixed message (partial output of a killed
  process is noise).
- **Workspace root.** ``settings.repository_workspace``; relative paths are
  anchored to the repository root (same convention as the SQLite URL
  resolution in ``app.infrastructure.database.session`` — the location never
  depends on the process working directory).
- **``local_path`` is the "previously cloned" flag; the directory is derived
  from the current ``full_name`` segments.** ``resolve_repo_path`` re-validates
  the segments and re-checks containment on every use (section 7.3 decision 6
  "resolve and re-validate on every use"). A rename on GitHub therefore routes
  the next update to the new ``owner/name`` directory.
- **Persistence mirrors the upsert timestamp convention**: ``updated_at`` is
  refreshed only when ``local_path`` actually changes; an unchanged path is a
  no-op (no empty transaction). Each persisted item commits on its own (P1-1
  per-item convention), so a mid-batch failure keeps earlier progress. Failed
  items never change ``local_path``.
- **``default_branch`` is validated only where it becomes a git argument**
  (the update merge — section 7.3 decision 3). ``null``/empty -> fetch-only
  update (pinned edge case); any other value must pass ``validate_segment``
  before ``origin/<branch>`` is built.
- **Duplicate ids in one request are processed in order** — the second
  occurrence sees the first's committed ``local_path`` and routes to update.
  No de-duplication is invented.
- **Test seams.** ``runner`` injects the git callable (default: the P2-1
  ``run_git``, resolved at call time so tests may also monkeypatch the module
  attribute). Routing, pre-checks, and classification are exercised without
  any subprocess; the real-git integration tests redirect ``build_clone_url``
  to a local fixture repository so no network is involved.
"""

import logging
from collections.abc import Callable
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas.repositories import (
    CloneErrorCodeLiteral,
    CloneItemError,
    CloneItemResult,
    CloneOperationLiteral,
    CloneResult,
)
from app.core.config import Settings
from app.domain.repositories.models import Repository, utc_now_naive
from app.infrastructure.git import (
    CLONE_TIMEOUT_SECONDS,
    FETCH_TIMEOUT_SECONDS,
    GitNotFoundError,
    GitResult,
    InvalidSegmentError,
    WorkspacePathError,
    build_clone_url,
    resolve_repo_path,
    run_git,
    validate_segment,
)

logger = logging.getLogger(__name__)

# backend/app/application/services/repository_clone.py -> parents[4] is the
# repository root (same derivation convention as infrastructure/database/session.py).
_REPO_ROOT = Path(__file__).resolve().parents[4]

# The git callable this service consumes: ``run_git``'s shape (argument list,
# ``cwd``/``token``/``timeout`` keyword arguments). Injected in tests; defaults
# to the P2-1 runner.
GitRunner = Callable[..., GitResult]

# --- error codes (section 7.3 enum; module constants per the task) ---------
_NOT_FOUND = "NOT_FOUND"
_AUTH_FAILED = "AUTH_FAILED"
_GIT_NOT_FOUND = "GIT_NOT_FOUND"
_TIMEOUT = "TIMEOUT"
_NETWORK = "NETWORK"
_PATH_CONFLICT = "PATH_CONFLICT"
_DIRECTORY_NOT_EMPTY = "DIRECTORY_NOT_EMPTY"
_MERGE_DIVERGED = "MERGE_DIVERGED"
_INVALID_NAME = "INVALID_NAME"
_UNKNOWN = "UNKNOWN"

# Retryable codes (section 7.3 decision 8); every other code is false.
_RETRYABLE_CODES = frozenset({_NETWORK, _TIMEOUT, _AUTH_FAILED})

# --- stderr classification patterns (whitelist; matched case-insensitively) -
# Each constant carries the code it matches to (task requirement). The rules
# are checked in order; the first rule with any match wins.
_DIRECTORY_NOT_EMPTY_PATTERNS = (
    # git clone into an existing non-empty directory (second defense after
    # the service's own routing — section 7.3 decision 5).
    "already exists and is not an empty directory",
)
_AUTH_FAILED_PATTERNS = (
    # credentials rejected / forbidden. Checked before NETWORK so the pinned
    # "403"/"access denied" patterns stay reachable (see module docstring).
    "authentication failed",
    "invalid username or token",
    "access denied",
    "403",
)
_NETWORK_PATTERNS = (
    # DNS / connectivity / transport failures. Includes a non-zero exit whose
    # stderr mentions "timed out"; a killed process is TIMEOUT instead.
    "could not resolve host",
    "unable to access",
    "connection refused",
    "rpc failed",
    "timed out",
)
_MERGE_DIVERGED_PATTERNS = (
    # the update merge could not fast-forward (diverged history / conflict).
    "not possible to fast-forward",
    "have diverged",
    "conflict",
)

_CLASSIFICATION_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (_DIRECTORY_NOT_EMPTY, _DIRECTORY_NOT_EMPTY_PATTERNS),
    (_AUTH_FAILED, _AUTH_FAILED_PATTERNS),
    (_NETWORK, _NETWORK_PATTERNS),
    (_MERGE_DIVERGED, _MERGE_DIVERGED_PATTERNS),
)

# Cap for the stderr summary carried in failure messages (the task allows
# truncation; the full raw output is never echoed).
_STDERR_SUMMARY_CHARS = 200

# --- fixed messages (no token, no untrusted value echoing) ------------------
_MSG_NOT_FOUND = "repository not found"
_MSG_INVALID_FULL_NAME = "repository full_name is not in 'owner/name' form"
_MSG_INVALID_SEGMENT = "repository path segment contains invalid characters"
_MSG_INVALID_BRANCH = "default branch contains invalid characters"
# P1-2 connector convention for the not-configured pre-check.
_MSG_TOKEN_NOT_CONFIGURED = "GITHUB_TOKEN is not configured"
_MSG_GIT_NOT_FOUND = "git executable not found"
_MSG_PATH_CONFLICT = "resolved repository path escapes the workspace root"
_MSG_TIMEOUT = "git operation timed out"
_MSG_UNKNOWN = "git operation failed"

# Fallback messages when a git-classified failure carries empty stderr.
_FALLBACK_MESSAGES: dict[str, str] = {
    _DIRECTORY_NOT_EMPTY: "clone destination directory already exists and is not empty",
    _AUTH_FAILED: "git authentication failed",
    _NETWORK: "git could not reach the remote",
    _MERGE_DIVERGED: "update merge could not fast-forward",
    _UNKNOWN: _MSG_UNKNOWN,
}


def _resolve_workspace_root(settings: Settings) -> Path:
    """Resolve the managed workspace root (see the module docstring)."""
    workspace = Path(settings.repository_workspace)
    if not workspace.is_absolute():
        workspace = _REPO_ROOT / workspace
    return workspace.resolve()


def _stderr_summary(stderr: str) -> str:
    """First line of scrubbed stderr, truncated — the failure message summary."""
    text = stderr.strip()
    if not text:
        return ""
    first_line = text.splitlines()[0].strip()
    if len(first_line) > _STDERR_SUMMARY_CHARS:
        return first_line[:_STDERR_SUMMARY_CHARS].rstrip() + "..."
    return first_line


def _classify_git_failure(stderr: str) -> str:
    """Map git stderr onto the pinned enum (whitelist; fallback UNKNOWN)."""
    lowered = stderr.lower()
    for code, patterns in _CLASSIFICATION_RULES:
        if any(pattern in lowered for pattern in patterns):
            return code
    return _UNKNOWN


def _succeeded(result: GitResult) -> bool:
    """A git invocation succeeded: not timed out and exit code 0."""
    return not result.timed_out and result.exit_code == 0


def _failed_item(
    repository_id: UUID,
    operation: CloneOperationLiteral,
    code: CloneErrorCodeLiteral,
    message: str,
) -> CloneItemResult:
    """A FAILED item: ``local_path`` is always null (contract: success only)."""
    return CloneItemResult(
        repository_id=repository_id,
        status="FAILED",
        operation=operation,
        local_path=None,
        error=CloneItemError(
            code=code, message=message, retryable=code in _RETRYABLE_CODES
        ),
    )


def _persist_local_path(session: Session, row: Repository, local_path: str) -> None:
    """Persist the workspace-relative path of a successful item.

    Per-item commit (P1-1 convention): each success commits on its own, so a
    mid-batch failure keeps earlier progress. Mirrors the upsert timestamp
    convention: ``updated_at`` is refreshed only when the value changes; an
    unchanged path is a no-op (no empty transaction).
    """
    if row.local_path == local_path:
        return
    row.local_path = local_path
    row.updated_at = utc_now_naive()
    session.commit()


def _run_operation(
    run: GitRunner,
    operation: CloneOperationLiteral,
    *,
    owner: str,
    name: str,
    target: Path,
    workspace_root: Path,
    merge_branch: str | None,
    token: str | None,
) -> GitResult | None:
    """Run the git commands for one item; return the first failure, else None.

    clone: create the workspace/owner directories (this service owns them,
    after ``resolve_repo_path``'s containment check), then
    ``git clone <built-url> <target>`` with ``CLONE_TIMEOUT_SECONDS``. The URL
    is built from validated segments only — the API-provided ``clone_url`` is
    never passed to git (section 7.3 decision 3).

    update: ``git fetch --prune origin`` then — when ``merge_branch`` is set —
    ``git merge --ff-only origin/<branch>``, both with
    ``FETCH_TIMEOUT_SECONDS``. ``merge_branch=None`` (default_branch
    null/empty) means fetch-only, still SUCCEEDED (pinned edge case).
    """
    if operation == "clone":
        target.parent.mkdir(parents=True, exist_ok=True)
        url = build_clone_url(owner, name)
        result = run(
            ["clone", url, str(target)],
            cwd=workspace_root,
            token=token,
            timeout=CLONE_TIMEOUT_SECONDS,
        )
        return None if _succeeded(result) else result

    fetch = run(
        ["fetch", "--prune", "origin"],
        cwd=target,
        token=token,
        timeout=FETCH_TIMEOUT_SECONDS,
    )
    if not _succeeded(fetch):
        return fetch
    if merge_branch is None:
        return None
    merge = run(
        ["merge", "--ff-only", f"origin/{merge_branch}"],
        cwd=target,
        token=token,
        timeout=FETCH_TIMEOUT_SECONDS,
    )
    return None if _succeeded(merge) else merge


def _process_item(
    session: Session,
    settings: Settings,
    workspace_root: Path,
    repository_id: UUID,
    run: GitRunner,
) -> tuple[CloneItemResult, bool]:
    """Process one repository id; return ``(item, succeeded)``.

    Follows the task's behavior contract in order: entity lookup -> segment
    composition -> routing (clone vs update) -> default_branch validation
    (update only) -> auth pre-check -> git operations -> persistence.
    """
    row = session.scalar(select(Repository).where(Repository.id == repository_id))
    if row is None:
        # Batch semantics: unknown ids are per-item FAILED, never a 404.
        return _failed_item(repository_id, "clone", _NOT_FOUND, _MSG_NOT_FOUND), False

    # Segments: exactly two, each a valid workspace segment (decision 2).
    segments = row.full_name.split("/")
    if len(segments) != 2:
        return (
            _failed_item(repository_id, "clone", _INVALID_NAME, _MSG_INVALID_FULL_NAME),
            False,
        )
    owner, name = segments
    try:
        validate_segment(owner)
        validate_segment(name)
    except InvalidSegmentError:
        return (
            _failed_item(repository_id, "clone", _INVALID_NAME, _MSG_INVALID_SEGMENT),
            False,
        )

    # Resolve (containment-checked) and route: update only when a path is
    # stored and the directory exists; otherwise clone (decision 5).
    try:
        target = resolve_repo_path(workspace_root, owner, name)
    except WorkspacePathError:
        return (
            _failed_item(repository_id, "clone", _PATH_CONFLICT, _MSG_PATH_CONFLICT),
            False,
        )
    operation: CloneOperationLiteral = (
        "update" if row.local_path is not None and target.is_dir() else "clone"
    )

    # default_branch becomes a git argument only in the update merge
    # (decision 3): null/empty -> fetch-only; otherwise it must pass
    # validate_segment before origin/<branch> is built.
    merge_branch: str | None = None
    if operation == "update":
        branch = row.default_branch
        if branch is not None and branch != "":
            try:
                merge_branch = validate_segment(branch)
            except InvalidSegmentError:
                return (
                    _failed_item(
                        repository_id, operation, _INVALID_NAME, _MSG_INVALID_BRANCH
                    ),
                    False,
                )

    # Auth (decision 4): PRIVATE -> the settings token; a blank token is a
    # per-item pre-check without any subprocess. PUBLIC -> anonymous.
    token: str | None = None
    if row.visibility == "PRIVATE":
        token = settings.github_token
        if not token.strip():
            return (
                _failed_item(
                    repository_id, operation, _AUTH_FAILED, _MSG_TOKEN_NOT_CONFIGURED
                ),
                False,
            )

    # Git phase + persistence, isolated per item (see module docstring).
    local_path = f"{owner}/{name}"
    try:
        failure = _run_operation(
            run,
            operation,
            owner=owner,
            name=name,
            target=target,
            workspace_root=workspace_root,
            merge_branch=merge_branch,
            token=token,
        )
        if failure is not None:
            if failure.timed_out:
                return (
                    _failed_item(repository_id, operation, _TIMEOUT, _MSG_TIMEOUT),
                    False,
                )
            code = _classify_git_failure(failure.stderr)
            message = _stderr_summary(failure.stderr) or _FALLBACK_MESSAGES[code]
            return _failed_item(repository_id, operation, code, message), False
        _persist_local_path(session, row, local_path)
        return (
            CloneItemResult(
                repository_id=repository_id,
                status="SUCCEEDED",
                operation=operation,
                local_path=local_path,
                error=None,
            ),
            True,
        )
    except GitNotFoundError:
        return (
            _failed_item(repository_id, operation, _GIT_NOT_FOUND, _MSG_GIT_NOT_FOUND),
            False,
        )
    except Exception:
        # Unexpected (OS/database/bug): keep the batch contract — log, roll
        # back, report UNKNOWN. The token never reaches the log (the runner
        # scrubs git output; this line carries only the id and the traceback).
        logger.warning(
            "clone item failed unexpectedly: repository_id=%s",
            repository_id,
            exc_info=True,
        )
        session.rollback()
        return _failed_item(repository_id, operation, _UNKNOWN, _MSG_UNKNOWN), False


def run_clone_batch(
    session: Session,
    settings: Settings,
    repository_ids: list[UUID],
    *,
    runner: GitRunner | None = None,
) -> CloneResult:
    """Clone or update each requested repository, synchronously, in order.

    Executes the section 7.3 decision 1 synchronous batch: one result per id
    in request order (partial failure is 200 + per-item FAILED; unknown ids
    are per-item ``NOT_FOUND``, never a request-level 404). Each success
    commits its own ``local_path`` (P1-1 convention), so a mid-batch failure
    keeps earlier progress. ``runner`` injects the git callable for tests
    (default: the P2-1 ``run_git``, resolved at call time).
    """
    run = runner if runner is not None else run_git
    workspace_root = _resolve_workspace_root(settings)

    results: list[CloneItemResult] = []
    succeeded = 0
    failed = 0
    for repository_id in repository_ids:
        item, ok = _process_item(session, settings, workspace_root, repository_id, run)
        results.append(item)
        if ok:
            succeeded += 1
        else:
            failed += 1
    return CloneResult(results=results, succeeded=succeeded, failed=failed)
