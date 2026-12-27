"""Evidence service (Phase 4-3): run-scoped lookup + validity re-check.

Implements DEVELOPMENT_PLAN Phase 4 tasks 7-8 under PROJECT_CONTEXT 7.5
decisions 7/10 (the analysis trigger API stays deferred to Phase 7 — 7.4
decision 1 carries over):

- :func:`lookup_run_evidence` — ``GET /analysis-runs/{run_id}/evidence``.
  The run scope is mandatory (DATA_MODEL :127 — evidence never mixes
  across analysis runs; the API-level defense of the task contract).
  An unknown or malformed ``run_id`` returns ``None``; the route maps it
  to 404 (decision 4: ids are opaque, the 404 is the defense). Filters
  and pagination pass through to the P4-1 ``list_evidence`` helper — the
  helper is a deliberate pass-through and request-input validation
  belongs to the API layer (pydantic, P4-1 handover note).
- :func:`validate_evidence` — ``POST /evidence/{evidence_id}/validate``.
  The decision 7 validity lifecycle re-check, owned by this module.

Re-check rules (7.5 decision 7 — the validate API re-reads the source):

- **FILE / MANIFEST**: the ``source_path`` (repository-root-relative
  POSIX) is re-read over the run's repository workspace path — resolved
  through P2 ``resolve_repo_path`` (boundary validation, decision 6
  discipline) — and its sha256 is compared against the issuance
  ``content_hash``: match -> ``VALID``, differ -> ``STALE``, file
  missing/unreadable -> ``UNAVAILABLE``. A missing precondition
  (no ``source_path``, no ``content_hash`` recorded at issuance, or an
  unsafe stored path) maintains the current state with a reason — a
  verdict is never invented (AGENTS.md: missing data is not a negative
  fact).
- **GIT_HISTORY** — worker decision: **option (a)**, the read-only
  ``git cat-file -e <sha>`` object-existence re-confirmation through the
  P2-1 runner (rationale in the Phase 4-3 report): option (b) (directory
  existence only) cannot distinguish an existing repository from one
  where the cited commit was garbage-collected, so it verifies less than
  the evidence claims. Object exists -> ``VALID``; a well-formed sha
  whose object is absent -> ``UNAVAILABLE``; the repository workspace
  unavailable -> ``UNAVAILABLE`` (the git source is deterministically
  gone — consistent with the FILE rule); no usable sha recorded, or the
  check could not run at all (git missing, timeout, unexpected error) ->
  state maintained with a reason. The commit sha is read from
  ``locator_json["commit_sha"]`` (recorded convention — the P4-2 issuers
  must record it there for the re-check to be possible; DATA_MODEL :78
  allows JSON-structure locators, and the 7.5 decision 8 line-range rule
  does not apply to it).
- **GITHUB_METADATA / STATIC_ANALYSIS**: no independent source file —
  after the row existence is re-confirmed (the 404 gate), the state is
  maintained and the response carries the reason (not subject to
  re-check).

Write discipline (decision 10): the only write is the ``validity_status``
transition, through the P4-1 ``set_validity_status`` helper (per-call
commit — one validate commits only its own row). GitHub writes remain
forbidden in the MVP; Evidence content is immutable. Transitions are
unrestricted (decision 7 — P4-1 decision 6): a re-check that recomputes
the current status writes it back (same-state re-set allowed) without
error.

Isolation + determinism (task contract): every re-check failure mode
maps to a deterministic outcome — never a 500. An unexpected exception
inside the re-check or the write is logged (evidence id + status only —
never repository content, tokens, or paths, AGENTS.md safety) and mapped
to "state maintained + reason" (the P3-3 isolation-contract precedent:
``collect_git_history`` never raises). Logs carry ids/statuses only.

Worker decisions recorded for the Coordinator (AGENTS.md rule 7 —
smallest reasonable choices, adjustable on objection; full rationale in
the Phase 4-3 report):

1. **Opaque id passthrough**: ``run_id``/``evidence_id`` are plain
   strings; a malformed value is treated exactly like an unknown id
   (``None`` -> route 404). No format enforcement anywhere (decision 4).
2. **Envelope ``count``**: the total rows matching the run scope +
   filters before ``offset``/``limit`` (the pagination signal); the
   P1 ``{"items", "count"}`` shape is mirrored, semantics adapted.
3. **Repo/workspace unavailable -> ``UNAVAILABLE``** for FILE/MANIFEST
   and GIT_HISTORY alike (the source is deterministically gone; the
   directory check needs no git), with one fixed reason.
4. **Unsafe stored ``source_path``** (absolute/drive/UNC, backslash,
   NUL, empty/``.``/``..`` segments, or a resolved target outside the
   repo root — symlink escape): state maintained with a fixed reason,
   fail-closed, no verdict invented (ARCHITECTURE section 10).
5. **404 detail is a fixed plain message** (no code vocabulary invented —
   contract codes exist only where pinned, P1 convention).
6. **Workspace-root resolution duplicates the P2-3 private helper**
   (4 lines) instead of importing it — P3-4 decision 7 precedent
   (``repository_clone.py``/``analysis_orchestration.py`` are no-contact
   paths and the helper is private).
7. **GIT_HISTORY sha locator key** ``commit_sha`` in ``locator_json``
   (recorded convention; a coordination point with the parallel P4-2
   issuers — flagged in the Phase 4-3 report).
8. **Git re-check timeout** is this module's own constant (30s — the
   P3-3 read-only-query scale); the P3-3 ``git_history.py`` constants are
   no-contact here.
"""

import hashlib
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Final
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.application.services.evidence_persistence import (
    list_evidence,
    set_validity_status,
)
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.git import (
    GitNotFoundError,
    InvalidSegmentError,
    WorkspacePathError,
    resolve_repo_path,
    run_git,
)

logger = logging.getLogger(__name__)

# backend/app/application/services/evidence_service.py -> parents[4] is the
# repository root (same derivation convention as repository_clone.py /
# analysis_orchestration.py; worker decision 6).
_REPO_ROOT = Path(__file__).resolve().parents[4]

# commit sha format (40 lowercase hex) — this module's own read-only
# constant (worker decision 8: the P3-3 ``git_history.py`` constants are
# no-contact here); the same pinned 40-hex discipline as the collector's
# validation at its collection point.
_SHA_40_HEX: Final = re.compile(r"^[0-9a-f]{40}$")

# Read-only git re-check timeout (module constant, passed explicitly to
# the runner — never the default None; P3-3 scale for a bounded
# ref/object query). Worker decision 8.
EVIDENCE_GIT_RECHECK_TIMEOUT_SECONDS: Final = 30

# ``locator_json`` key carrying the commit sha of a GIT_HISTORY evidence
# row (worker decision 7 — recorded convention; the P4-2 issuers record
# one GIT_HISTORY evidence per commit with the sha here).
GIT_EVIDENCE_SHA_LOCATOR_KEY: Final = "commit_sha"

# --- fixed reason vocabulary (7.5 decision 7 lifecycle outcomes; fixed
# text only — no repository content, no tokens, no paths; AGENTS.md
# safety). Reasons explain the outcome, never the data. -------------
_REASON_HASH_MATCH: Final = "content hash matches the source file"
_REASON_HASH_MISMATCH: Final = "content differs from the issuance hash"
_REASON_SOURCE_UNAVAILABLE: Final = "source file missing or unreadable"
_REASON_REPO_UNAVAILABLE: Final = "repository workspace unavailable"
_REASON_NO_SOURCE_PATH: Final = "re-check not possible: no source path recorded"
_REASON_UNSAFE_SOURCE_PATH: Final = (
    "re-check not possible: the recorded source path is not usable"
)
_REASON_NO_CONTENT_HASH: Final = (
    "re-check not possible: no content hash recorded at issuance"
)
_REASON_NO_COMMIT_SHA: Final = "re-check not possible: no valid commit sha recorded"
_REASON_COMMIT_EXISTS: Final = "commit object exists in the repository"
_REASON_COMMIT_MISSING: Final = "commit object missing from the repository"
_REASON_GIT_CHECK_FAILED: Final = (
    "re-check not possible: the git re-check could not be completed"
)
_REASON_NOT_SUBJECT: Final = (
    "source type has no independent source file; not subject to re-check"
)
_REASON_UNEXPECTED: Final = "re-check could not be completed due to an unexpected error"

# Source types subject to the FILE/MANIFEST re-read + hash compare.
_FILE_LIKE_SOURCE_TYPES: Final = ("FILE", "MANIFEST")
_GIT_HISTORY_SOURCE_TYPE: Final = "GIT_HISTORY"


@dataclass(frozen=True)
class EvidenceLookupResult:
    """One lookup page: the rows plus the pre-pagination match total.

    ``count`` is the total matching the run scope + filters BEFORE
    ``offset``/``limit`` (worker decision 2 — the pagination signal);
    ``items`` follows the helper's deterministic ``(collected_at, id)``
    ordering.
    """

    items: list[Evidence]
    count: int


@dataclass(frozen=True)
class EvidenceValidateResult:
    """One validate outcome: the post-check state plus the fixed reason.

    ``validity_status`` is the state after the re-check — a maintained
    state is returned unchanged (no write happened). ``reason`` is fixed
    vocabulary (never repository content — AGENTS.md safety).
    """

    evidence_id: str
    validity_status: str
    reason: str


def _parse_uuid(value: str) -> UUID | None:
    """Parse an opaque id string; ``None`` when it is not a UUID.

    Ids are opaque passthrough (7.5 decision 4 — no format enforcement at
    the route); a malformed value is treated exactly like an unknown id
    and the caller maps it to 404.
    """
    try:
        return UUID(value)
    except (ValueError, TypeError):
        return None


def _get_run(session: Session, run_id: str) -> AnalysisRun | None:
    """The analysis run addressed by an opaque id string, or ``None``."""
    parsed = _parse_uuid(run_id)
    if parsed is None:
        return None
    return session.get(AnalysisRun, parsed)


def _resolve_workspace_root(settings: Settings) -> Path:
    """Resolve the managed workspace root (worker decision 6: the P2-3
    private helper duplicated rather than imported — relative paths are
    anchored to the repository root, P3-4 decision 7 precedent)."""
    workspace = Path(settings.repository_workspace)
    if not workspace.is_absolute():
        workspace = _REPO_ROOT / workspace
    return workspace.resolve()


def _resolve_evidence_repo_path(
    session: Session, settings: Settings, evidence: Evidence
) -> Path | None:
    """Resolve the run's repository workspace path with boundary validation.

    ``run -> repository.local_path -> P2 ``resolve_repo_path````,
    mirroring the P3-4 discipline (worker decision record): the two
    segments are re-validated and the containment re-checked on every
    use (7.5 decision 6). ``None`` when the run or repository row is
    missing, the repository has no local clone, the stored path has the
    wrong segment count, the boundary check fails (traversal/symlink
    escape — untrusted input fails closed, ARCHITECTURE section 10), or
    the resolved directory is gone. The caller maps ``None`` to a
    deterministic outcome (worker decision 3), never an exception.
    """
    run = session.get(AnalysisRun, evidence.analysis_run_id)
    if run is None:
        return None
    repository = session.get(Repository, run.repository_id)
    if repository is None or repository.local_path is None:
        return None
    segments = repository.local_path.split("/")
    if len(segments) != 2:
        return None
    try:
        repo_path = resolve_repo_path(_resolve_workspace_root(settings), *segments)
    except (InvalidSegmentError, WorkspacePathError):
        return None
    if not repo_path.is_dir():
        return None
    return repo_path


def _resolve_source_target(repo_path: Path, source_path: str) -> Path | None:
    """Join a repository-relative POSIX ``source_path`` onto the repo root.

    ``source_path`` is untrusted stored data (issuer contract:
    repository-root-relative POSIX, 7.5 decision 6). Rejected: empty,
    backslashes, NUL, absolute or drive forms (a ``:``-containing
    segment), and empty/``.``/``..`` segments; the resolved target must
    stay inside the (already realpath'd) repo root, so a symlink pointing
    outside the repository can never become a read target (ARCHITECTURE
    section 10; AGENTS.md safety — symlinks outside the boundary are
    never followed). ``None`` (worker decision 4) = unsafe/unusable path:
    the caller maintains the state with a reason, fail-closed, without
    inventing a verdict.
    """
    if not source_path or "\\" in source_path or "\x00" in source_path:
        return None
    segments = source_path.split("/")
    if any(seg in ("", ".", "..") or ":" in seg for seg in segments):
        return None
    candidate = repo_path.joinpath(*segments)
    try:
        resolved = candidate.resolve()
    except OSError:
        return None
    if not resolved.is_relative_to(repo_path):
        return None
    return resolved


def _recheck_file_like(
    session: Session, settings: Settings, evidence: Evidence
) -> tuple[str | None, str]:
    """FILE/MANIFEST re-check (7.5 decision 7): re-read the source and
    compare its sha256 against the issuance ``content_hash``.

    Returns ``(status, reason)``; ``status is None`` means "maintain the
    current state" (a missing precondition — never a fabricated verdict):
    no ``source_path``, no ``content_hash`` recorded at issuance, or an
    unsafe stored path. Deterministic outcomes: hash match -> ``VALID``,
    mismatch -> ``STALE``, file missing/unreadable -> ``UNAVAILABLE``,
    repository workspace unavailable -> ``UNAVAILABLE`` (worker decision
    3).
    """
    if evidence.source_path is None:
        return None, _REASON_NO_SOURCE_PATH
    if evidence.content_hash is None:
        return None, _REASON_NO_CONTENT_HASH
    repo_path = _resolve_evidence_repo_path(session, settings, evidence)
    if repo_path is None:
        return "UNAVAILABLE", _REASON_REPO_UNAVAILABLE
    target = _resolve_source_target(repo_path, evidence.source_path)
    if target is None:
        return None, _REASON_UNSAFE_SOURCE_PATH
    try:
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
    except OSError:
        # Missing, unreadable, or a directory at the source path: the
        # source is unavailable (decision 7 — never a negative fact).
        return "UNAVAILABLE", _REASON_SOURCE_UNAVAILABLE
    if digest == evidence.content_hash:
        return "VALID", _REASON_HASH_MATCH
    return "STALE", _REASON_HASH_MISMATCH


def _extract_commit_sha(evidence: Evidence) -> str | None:
    """The GIT_HISTORY evidence's commit sha from ``locator_json``.

    Worker decision 7 (recorded convention): the sha lives under
    ``commit_sha`` in the locator. ``None`` when the locator is absent or
    not a dict, the key is missing, the value is not a string, or it is
    not 40 lowercase hex — a malformed sha is never passed to git as an
    argument (the collector validates at its collection point; this is
    the same defensive re-check, P3-4 decision 6 pattern).
    """
    locator = evidence.locator_json
    if not isinstance(locator, dict):
        return None
    sha = locator.get(GIT_EVIDENCE_SHA_LOCATOR_KEY)
    if not isinstance(sha, str) or not _SHA_40_HEX.match(sha):
        return None
    return sha


def _recheck_git_history(
    session: Session, settings: Settings, evidence: Evidence
) -> tuple[str | None, str]:
    """GIT_HISTORY re-check — worker decision: option (a), the read-only
    ``git cat-file -e <sha>`` object-existence re-confirmation through
    the P2-1 runner (argument array, ``shell=False``, explicit timeout;
    rationale in the Phase 4-3 report).

    Deterministic outcomes: the object exists (exit 0) -> ``VALID``; a
    well-formed sha whose object is absent (non-zero exit) ->
    ``UNAVAILABLE``; the repository workspace unavailable ->
    ``UNAVAILABLE`` (worker decision 3 — the git source is
    deterministically gone, consistent with the FILE rule); no usable
    sha recorded -> state maintained with a reason; the check could not
    run at all (git binary missing, timeout) -> state maintained with a
    reason (an undetermined check is not a verdict).
    """
    sha = _extract_commit_sha(evidence)
    if sha is None:
        return None, _REASON_NO_COMMIT_SHA
    repo_path = _resolve_evidence_repo_path(session, settings, evidence)
    if repo_path is None:
        return "UNAVAILABLE", _REASON_REPO_UNAVAILABLE
    try:
        result = run_git(
            ["cat-file", "-e", sha],
            cwd=repo_path,
            timeout=EVIDENCE_GIT_RECHECK_TIMEOUT_SECONDS,
        )
    except (GitNotFoundError, OSError):
        # The check could not run (git binary missing / process failure):
        # maintain the state — never a fabricated verdict.
        return None, _REASON_GIT_CHECK_FAILED
    if result.timed_out:
        return None, _REASON_GIT_CHECK_FAILED
    if result.exit_code == 0:
        return "VALID", _REASON_COMMIT_EXISTS
    return "UNAVAILABLE", _REASON_COMMIT_MISSING


def lookup_run_evidence(
    session: Session,
    *,
    run_id: str,
    category: str | None = None,
    source_type: str | None = None,
    offset: int = 0,
    limit: int = 100,
) -> EvidenceLookupResult | None:
    """Run-scoped evidence lookup for ``GET /analysis-runs/{run_id}/evidence``.

    ``None`` = the run id is unknown or malformed -> the route maps it to
    404 (worker decision 1; DATA_MODEL :127 run scoping — the API-level
    defense against evidence mixing across runs). Filters and pagination
    pass through to the P4-1 ``list_evidence`` helper (the deterministic
    ``(collected_at, id)`` ordering is preserved; request-input
    validation — filter subsets, ``limit`` 1..200, ``offset`` >= 0 —
    belongs to the API layer, P4-1 handover note). ``count`` is the total
    rows matching the run scope + filters before ``offset``/``limit``
    (worker decision 2).
    """
    run = _get_run(session, run_id)
    if run is None:
        return None
    items = list_evidence(
        session,
        analysis_run_id=run.id,
        category=category,
        source_type=source_type,
        offset=offset,
        limit=limit,
    )
    stmt = (
        select(func.count())
        .select_from(Evidence)
        .where(Evidence.analysis_run_id == run.id)
    )
    if category is not None:
        stmt = stmt.where(Evidence.category == category)
    if source_type is not None:
        stmt = stmt.where(Evidence.source_type == source_type)
    total = session.scalar(stmt) or 0
    return EvidenceLookupResult(items=items, count=total)


def validate_evidence(
    session: Session, settings: Settings, evidence_id: str
) -> EvidenceValidateResult | None:
    """Re-check one evidence row's validity (7.5 decision 7 lifecycle).

    ``None`` = the evidence id is unknown or malformed -> the route maps
    it to 404 (decision 4; the P4-1 handover maps the persistence
    helper's unknown-id failure to 404 at the API layer — this service
    resolves the row first and only writes a computed transition through
    ``set_validity_status``).

    Per source type: FILE/MANIFEST re-read + sha256 compare; GIT_HISTORY
    read-only object re-confirmation (option (a) — see
    ``_recheck_git_history``); GITHUB_METADATA/STATIC_ANALYSIS have no
    independent source file — after the row existence is re-confirmed
    (this gate), the state is maintained and the reason says so (not
    subject to re-check).

    Isolation + determinism (task contract): an unexpected exception in
    the re-check or the write never escapes as a 500 — it is logged
    (evidence id + status only; never repository content, tokens, or
    paths — AGENTS.md safety) and mapped to "state maintained + reason"
    (P3-3 isolation-contract precedent). Each validate commits only its
    own row's transition (per-call commit — other rows/runs are
    unaffected).
    """
    parsed = _parse_uuid(evidence_id)
    evidence = None if parsed is None else session.get(Evidence, parsed)
    if evidence is None:
        return None

    current = evidence.validity_status
    try:
        if evidence.source_type in _FILE_LIKE_SOURCE_TYPES:
            status, reason = _recheck_file_like(session, settings, evidence)
        elif evidence.source_type == _GIT_HISTORY_SOURCE_TYPE:
            status, reason = _recheck_git_history(session, settings, evidence)
        else:
            # GITHUB_METADATA / STATIC_ANALYSIS: no independent source
            # file — not subject to re-check (row existence confirmed).
            status, reason = None, _REASON_NOT_SUBJECT
        if status is not None:
            # The only write (decision 10): the validity_status
            # transition. Same-state re-set is allowed (decision 7) and
            # written back — one write path, no branch on equality.
            set_validity_status(session, evidence.id, status)
    except Exception:  # noqa: BLE001 — isolation contract: never raise (P3-3)
        logger.warning(
            "evidence validate: unexpected re-check error: "
            "evidence_id=%s validity_status=%s",
            evidence.id,
            current,
        )
        status, reason = None, _REASON_UNEXPECTED

    return EvidenceValidateResult(
        evidence_id=str(evidence.id),
        validity_status=status if status is not None else current,
        reason=reason,
    )
