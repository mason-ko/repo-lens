"""Analysis orchestration service (Phase 3-4, PROJECT_CONTEXT 7.4 decision 5).

Wires the Phase 3 collectors into one synchronous analysis execution
(``run_analysis``): workspace-boundary resolution of the repository's local
clone, a single path-fixed tree scan, the P3-3 detectors, fact assembly
(structure/languages/size from ``ScanResult`` plus the detectors'
``FactCandidate``s), ``commit_sha`` extraction, per-call-commit fact
persistence, and the terminal run status. No new API endpoint (7.4 decision
1 — the trigger API/UI arrives with Phase 7); no repository code is executed;
the only external surface is the read-only git runner.

Lifecycle (spec §실행 수명주기): repository lookup -> ``RUNNING`` run
creation (P3-1 handover: ``finish_analysis_run`` transitions only from
``RUNNING``) -> boundary resolution (this module's responsibility — P3-3
handover note; never clones) -> scan -> detectors -> assembly ->
``commit_sha`` -> fact persistence -> evidence issuance (Phase 4-2, 7.5
decision 5 — the "Facts + Evidence Persistence" single stage) -> terminal
status -> re-fetch and return. The path is resolved and validated **once**
and every stage uses the same value (TOCTOU discipline — P3-3 risk note:
scan/detectors/git history must see one snapshot; issuance reuses the same
fixed path — 7.5 decision 6).

Status mapping (spec §Status 매핑; the criterion is "collection error /
limit / failure present", never "UNKNOWN present"):

- ``FAILED``: analysis could not start (no local clone / boundary validation
  failure / scan root error) — ``error_summary`` required, ``commit_sha``
  stays ``None`` (decision 9 no-clone FAILED shape, decision 11 nullable).
- ``PARTIALLY_SUCCEEDED``: analysis completed with one or more collection
  errors — recorded scan errors, the file-count limit reached
  (``truncated``), or any fact carrying recorded errors (parse failures, git
  collection failures, truncated-scan absence downgrades). ``error_summary``
  required (7.4 decision 6: summary on failure/partial).
- ``SUCCEEDED``: completed with zero collection errors.
- By-design ``UNKNOWN``/``NOT_APPLICABLE`` never downgrade: existence-only
  ecosystem dependencies (decision 2) and empty-repository git facts
  (decision 3) carry no recorded errors and are complete information, not
  failures.

Worker decisions recorded for the Coordinator (AGENTS.md rule 7 — smallest
reasonable choices, adjustable on objection; full rationale in the P3-4
report):

1. **Missing repository row raises ``AnalysisRepositoryNotFoundError``** —
   no ``NotFoundError`` type exists in the codebase; P2-3's not-found
   convention is a per-item batch *result* (no run can be keyed to a missing
   row — FK), so a typed ``LookupError`` subclass with P2-3's fixed message
   is the smallest consistent choice. The Phase 7 API maps it to 404.
2. **``local_path`` is the path source** (spec: "repository row's
   ``local_path`` -> P2 ``resolve_repo_path``"), read literally: its two
   segments are re-validated and containment re-checked on every use (7.3
   decision 6 discipline). P2-3 derives the clone directory from ``full_name``
   for clone/update routing; a GitHub rename between clone and analysis would
   diverge the two — recorded as a risk.
3. **``truncated`` is reflected in every assembled fact's value** (spec
   mandates it for size facts; applied uniformly to structure/languages for
   consistency — a truncated walk makes every statistic partial, decision 4)
   and ``truncated`` is a PARTIALLY_SUCCEEDED trigger (a limit, per the
   criterion "collection error / limit / failure").
4. **Duplicate ``(category, fact_key)`` during assembly: first-wins, the
   later duplicate dropped with a warning** — detector and orchestration
   categories are disjoint by construction, so a collision can only be a
   programming error; the earlier (detector) fact wins and the run continues.
5. **Unexpected exceptions become FAILED runs** (log with traceback, roll
   back, finish FAILED) rather than propagating — keeps the append-only run
   history honest (no zombie ``RUNNING`` rows). Critical-failure-as-FAILED-run
   is the spec's stated preference.
6. **Defensive 40-hex re-check of the head sha before it reaches the run
   column** (spec: "an abnormal sha never passes through") — the collector is
   the authoritative validator (P3-1 decision 9), the re-check is cheap
   defense-in-depth mirroring its pinned pattern.
7. **Workspace-root resolution duplicates P2-3's private helper** (4 lines)
   instead of importing it — ``repository_clone.py`` is a no-contact path and
   the helper is private; the convention (relative paths anchored to the
   repository root) is preserved.
8. **No ``runner`` injection parameter** — the spec pins the entry-point
   signature; unit tests use the established module-attribute monkeypatch
   seam (P3-3 pattern) instead of P2-3's runner parameter.
"""

import logging
import re
import time
from pathlib import Path
from typing import Final
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.services.analysis_persistence import (
    create_analysis_run,
    finish_analysis_run,
    upsert_fact,
)
from app.application.services.evidence_issuance import issue_run_evidence
from app.core.config import Settings
from app.domain.analysis.models import AnalysisRun
from app.domain.repositories.models import Repository
from app.infrastructure.analyzers import (
    FactCandidate,
    ScanResult,
    collect_git_history,
    detect_ci,
    detect_documentation,
    detect_manifests,
    detect_testing,
    scan_repository,
)
from app.infrastructure.analyzers.git_history import GIT_HEAD_SHA_FACT_KEY
from app.infrastructure.git import (
    InvalidSegmentError,
    WorkspacePathError,
    resolve_repo_path,
)

logger = logging.getLogger(__name__)

# backend/app/application/services/analysis_orchestration.py -> parents[4] is
# the repository root (same derivation convention as repository_clone.py).
_REPO_ROOT = Path(__file__).resolve().parents[4]

# --- fixed failure messages (no repository content, no token echoing; P2-3
# convention: messages carry fixed text, details live in the errors structures)
_MSG_REPOSITORY_NOT_FOUND = "repository not found"
_MSG_NO_LOCAL_CLONE = (
    "no local clone available; clone the repository into the managed "
    "workspace before analysis"
)
_MSG_BOUNDARY_VALIDATION = "workspace boundary validation failed"
_MSG_SCAN_ROOT = "scan root is not a usable directory"
_MSG_UNEXPECTED = "analysis failed unexpectedly"

# --- failure reason codes (logged on the failure paths; fixed vocabulary) ---
_REASON_NO_LOCAL_CLONE: Final = "no_local_clone"
_REASON_BOUNDARY_VALIDATION: Final = "boundary_validation_failed"
_REASON_SCAN_ROOT: Final = "scan_root_error"
_REASON_UNEXPECTED: Final = "unexpected_error"

# Availability/source literals for the orchestration-assembled facts,
# mirroring the P3-1 domain constants (validated by ``upsert_fact``).
_PRESENT: Final = "PRESENT"
_STATIC_ANALYSIS_SOURCE: Final = "STATIC_ANALYSIS"

# --- pinned fact-key vocabulary for the orchestration-assembled categories
# (P3-3 convention: fixed module constants, deterministic order). The
# detector categories (manifest/dependencies/documentation/testing/ci/git)
# keep their own pinned keys; the two vocabularies are disjoint.
STRUCTURE_DIRECTORIES_FACT_KEY: Final = "structure.directories"
STRUCTURE_SYMLINKS_FACT_KEY: Final = "structure.symlinks"
LANGUAGE_FACT_KEY_PREFIX: Final = "languages."
SIZE_TOTAL_FILES_FACT_KEY: Final = "size.total_files"
SIZE_TOTAL_BYTES_FACT_KEY: Final = "size.total_bytes"
SIZE_BINARY_FILES_FACT_KEY: Final = "size.binary_files"
SIZE_OVERSIZED_FILES_FACT_KEY: Final = "size.oversized_files"

# Deterministic assembly order of the orchestration categories.
STRUCTURE_FACT_KEYS: Final[tuple[str, ...]] = (
    STRUCTURE_DIRECTORIES_FACT_KEY,
    STRUCTURE_SYMLINKS_FACT_KEY,
)
SIZE_FACT_KEYS: Final[tuple[str, ...]] = (
    SIZE_TOTAL_FILES_FACT_KEY,
    SIZE_TOTAL_BYTES_FACT_KEY,
    SIZE_BINARY_FILES_FACT_KEY,
    SIZE_OVERSIZED_FILES_FACT_KEY,
)

# commit_sha format (40 lowercase hex) — mirrors the git collector's pinned
# pattern (P3-3); the collector validates at the collection point, this is
# the defensive re-check that keeps an abnormal sha out of the run column.
_SHA_40_HEX: Final = re.compile(r"^[0-9a-f]{40}$")


class AnalysisRepositoryNotFoundError(LookupError):
    """The repository row does not exist (no run can be keyed to it).

    Raised before run creation — a missing repository cannot be recorded as a
    FAILED run (the run's ``repository_id`` is a foreign key). P2-3's
    not-found convention is a per-item batch result; this single-run service
    has no result envelope, so the smallest consistent choice is a typed
    exception (worker decision 1). The Phase 7 API maps it to 404.
    """


class _AnalysisFailure(Exception):
    """Internal signal: an expected FAILED path with a fixed reason/summary.

    Raised by boundary resolution; caught inside ``_analyze`` (control flow,
    never propagates to the caller).
    """

    def __init__(self, reason: str, summary: str) -> None:
        self.reason = reason
        self.summary = summary
        super().__init__(reason)


def _resolve_workspace_root(settings: Settings) -> Path:
    """Resolve the managed workspace root (P2-3 convention: relative paths
    are anchored to the repository root, so the location never depends on the
    process working directory; worker decision 7)."""
    workspace = Path(settings.repository_workspace)
    if not workspace.is_absolute():
        workspace = _REPO_ROOT / workspace
    return workspace.resolve()


def _resolve_analysis_root(settings: Settings, row: Repository) -> Path:
    """Resolve and boundary-validate the repository's local clone path.

    The workspace-boundary validation is this module's responsibility (P3-3
    handover note): ``local_path`` is the "previously cloned" record; its two
    segments are re-validated and the containment re-checked through P2
    ``resolve_repo_path`` on every use (7.3 decision 6 discipline). The
    returned path is fixed once and shared by every stage (TOCTOU).

    Raises:
        _AnalysisFailure: no local clone (``local_path`` null or the resolved
            directory missing/not a directory) or boundary validation failure
            (invalid segment / workspace escape) — never scans.
    """
    local_path = row.local_path
    if local_path is None:
        raise _AnalysisFailure(_REASON_NO_LOCAL_CLONE, _MSG_NO_LOCAL_CLONE)
    segments = local_path.split("/")
    if len(segments) != 2:
        raise _AnalysisFailure(_REASON_BOUNDARY_VALIDATION, _MSG_BOUNDARY_VALIDATION)
    try:
        repo_path = resolve_repo_path(_resolve_workspace_root(settings), *segments)
    except (InvalidSegmentError, WorkspacePathError):
        # The stored path is untrusted input like any other: traversal and
        # escape attempts fail closed (ARCHITECTURE section 10).
        raise _AnalysisFailure(
            _REASON_BOUNDARY_VALIDATION, _MSG_BOUNDARY_VALIDATION
        ) from None
    if not repo_path.is_dir():
        # local_path recorded but the directory is gone (or is not a
        # directory) — the decision 9 no-clone FAILED shape.
        raise _AnalysisFailure(_REASON_NO_LOCAL_CLONE, _MSG_NO_LOCAL_CLONE)
    return repo_path


def _extract_commit_sha(facts: list[FactCandidate]) -> str | None:
    """The run's ``commit_sha``: only the validated (``PRESENT``) 40-hex head.

    ``UNKNOWN``/``NOT_APPLICABLE``/missing head fact -> ``None`` (decision 11
    nullable). The collector validates the sha format at the collection
    point; the defensive re-check here implements the spec's "an abnormal sha
    never passes through to the run column" (worker decision 6).
    """
    for fact in facts:
        if fact.category == "git" and fact.fact_key == GIT_HEAD_SHA_FACT_KEY:
            if fact.availability != _PRESENT:
                return None
            sha = fact.value.get("sha")
            if isinstance(sha, str) and _SHA_40_HEX.match(sha):
                return sha
            # Contract violation (PRESENT but malformed): never passed through.
            logger.warning(
                "head sha fact is PRESENT but malformed; commit_sha left null"
            )
            return None
    return None


def _scan_facts(scan: ScanResult) -> list[FactCandidate]:
    """Orchestration-assembled structure/languages/size facts from ``ScanResult``.

    Ratios are never computed (7.4: the scanner/collectors carry counts only;
    the PRD FR-03 language share is derived from the counts at the Phase 5
    evaluation). The ``truncated`` flag is reflected in every assembled fact's
    value (worker decision 3): a truncated walk makes every statistic partial.
    Deterministic order: structure (pinned key order), languages (sorted
    language keys), size (pinned key order).
    """
    truncated = scan.truncated
    facts: list[FactCandidate] = []

    facts.append(
        FactCandidate(
            category="structure",
            fact_key=STRUCTURE_DIRECTORIES_FACT_KEY,
            value={
                "count": scan.directories_count,
                "empty_count": scan.empty_directories_count,
                "truncated": truncated,
            },
            availability=_PRESENT,
            source_type=_STATIC_ANALYSIS_SOURCE,
        )
    )
    facts.append(
        FactCandidate(
            category="structure",
            fact_key=STRUCTURE_SYMLINKS_FACT_KEY,
            value={
                "count": len(scan.symlinks),
                "paths": sorted(record.path for record in scan.symlinks),
                "truncated": truncated,
            },
            availability=_PRESENT,
            source_type=_STATIC_ANALYSIS_SOURCE,
        )
    )
    for language in sorted(scan.language_counts):
        stat = scan.language_counts[language]
        facts.append(
            FactCandidate(
                category="languages",
                fact_key=f"{LANGUAGE_FACT_KEY_PREFIX}{language}",
                value={
                    "files": stat.files,
                    "code_bytes": stat.code_bytes,
                    "truncated": truncated,
                },
                availability=_PRESENT,
                source_type=_STATIC_ANALYSIS_SOURCE,
            )
        )
    facts.append(
        FactCandidate(
            category="size",
            fact_key=SIZE_TOTAL_FILES_FACT_KEY,
            value={"count": scan.total_files, "truncated": truncated},
            availability=_PRESENT,
            source_type=_STATIC_ANALYSIS_SOURCE,
        )
    )
    facts.append(
        FactCandidate(
            category="size",
            fact_key=SIZE_TOTAL_BYTES_FACT_KEY,
            value={"bytes": scan.total_bytes, "truncated": truncated},
            availability=_PRESENT,
            source_type=_STATIC_ANALYSIS_SOURCE,
        )
    )
    facts.append(
        FactCandidate(
            category="size",
            fact_key=SIZE_BINARY_FILES_FACT_KEY,
            value={"count": scan.binary_count, "truncated": truncated},
            availability=_PRESENT,
            source_type=_STATIC_ANALYSIS_SOURCE,
        )
    )
    facts.append(
        FactCandidate(
            category="size",
            fact_key=SIZE_OVERSIZED_FILES_FACT_KEY,
            value={"count": scan.oversized_count, "truncated": truncated},
            availability=_PRESENT,
            source_type=_STATIC_ANALYSIS_SOURCE,
        )
    )
    return facts


def _assemble_facts(
    scan: ScanResult, detector_facts: list[FactCandidate]
) -> list[FactCandidate]:
    """Deterministic fact assembly with duplicate prevention.

    Order: detector facts in the fixed pipeline order (manifests,
    documentation, testing, ci, git — each in its pinned internal order),
    then orchestration facts (structure, languages, size). A duplicate
    ``(category, fact_key)`` is dropped first-wins with a warning (worker
    decision 4): the categories are disjoint by construction, so a collision
    can only be a programming error — the earlier fact wins and the run
    continues (the spec forbids upserting the same key twice).
    """
    facts: list[FactCandidate] = []
    seen: set[tuple[str, str]] = set()
    for fact in [*detector_facts, *_scan_facts(scan)]:
        key = (fact.category, fact.fact_key)
        if key in seen:
            logger.warning(
                "duplicate fact key dropped during assembly: category=%s fact_key=%s",
                fact.category,
                fact.fact_key,
            )
            continue
        seen.add(key)
        facts.append(fact)
    return facts


def _collection_error_kinds(
    scan: ScanResult, facts: list[FactCandidate]
) -> tuple[bool, list[str]]:
    """Whether the run completed with collection errors, and their kinds.

    Triggers (spec §Status 매핑; the criterion is "collection error / limit /
    failure present", never "UNKNOWN present"): recorded scan errors, the
    file-count limit reached (``truncated`` — worker decision 3), and any
    fact carrying a recorded error (parse failures, git collection failures,
    truncated-scan absence downgrades, merge conflicts). By-design
    ``UNKNOWN``/``NOT_APPLICABLE`` (existence-only ecosystems, empty
    repository) carry no errors and never downgrade (decisions 2-3).
    """
    kinds: list[str] = []
    if scan.errors:
        kinds.append("scan_errors")
    if scan.truncated:
        kinds.append("scan_truncated")
    for fact in facts:
        errors = fact.value.get("errors")
        if isinstance(errors, list):
            for error in errors:
                kind = error.get("kind") if isinstance(error, dict) else None
                if isinstance(kind, str) and kind not in kinds:
                    kinds.append(kind)
    return bool(kinds), kinds


def _partial_summary(kinds: list[str]) -> str:
    """Fixed-vocabulary ``error_summary`` for a partial run (no content)."""
    return "collection errors recorded: " + ", ".join(kinds)


def _analyze(
    session: Session, run: AnalysisRun, row: Repository, settings: Settings
) -> tuple[str, str | None]:
    """Run the analysis pipeline; return ``(status, error_summary)``.

    Expected FAILED paths (boundary resolution, scan root) are control flow
    here; unexpected exceptions are handled by the caller (``run_analysis``).
    The resolved path is fixed once and shared by every stage.
    """
    try:
        repo_path = _resolve_analysis_root(settings, row)
    except _AnalysisFailure as failure:
        logger.warning(
            "analysis run failed: run_id=%s reason=%s", run.id, failure.reason
        )
        return "FAILED", failure.summary

    try:
        scan = scan_repository(repo_path)
    except (FileNotFoundError, NotADirectoryError):
        # The boundary check above passed; the root vanished in between (the
        # TOCTOU window) — a scan root error is a FAILED path (spec).
        logger.warning(
            "analysis run failed: run_id=%s reason=%s", run.id, _REASON_SCAN_ROOT
        )
        return "FAILED", _MSG_SCAN_ROOT

    # Detectors: pure collectors that never raise (isolation contract, P3-3);
    # the same fixed repo_path keeps every stage on one snapshot.
    detector_facts: list[FactCandidate] = [
        *detect_manifests(repo_path, scan),
        *detect_documentation(repo_path, scan),
        *detect_testing(repo_path, scan),
        *detect_ci(repo_path, scan),
        *collect_git_history(repo_path),
    ]

    # Fact assembly (duplicate prevention; deterministic order).
    facts = _assemble_facts(scan, detector_facts)

    # commit_sha: only the validated head sha (decision 11 nullable).
    commit_sha = _extract_commit_sha(facts)
    if commit_sha is not None:
        run.commit_sha = commit_sha

    # Persist facts (per-call commit — P3-1 helper convention).
    for fact in facts:
        upsert_fact(
            session,
            run.id,
            fact.category,
            fact.fact_key,
            fact.value,
            fact.availability,
            fact.source_type,
        )
    logger.info("analysis facts collected: run_id=%s count=%d", run.id, len(facts))

    # Evidence issuance (7.5 decision 5 — the "Facts + Evidence Persistence"
    # single stage, ARCHITECTURE :149): issued on the path fixed once above,
    # immediately after fact persistence. The FAILED paths returned earlier
    # (zero evidence); PARTIALLY_SUCCEEDED issues available grounding. The
    # issuer's isolation contract guarantees this never alters the run status.
    issued = issue_run_evidence(
        session, run=run, repository=row, repo_path=repo_path, scan=scan, facts=facts
    )
    logger.info("evidence issued: run_id=%s count=%d", run.id, len(issued))

    has_errors, kinds = _collection_error_kinds(scan, facts)
    if has_errors:
        return "PARTIALLY_SUCCEEDED", _partial_summary(kinds)
    return "SUCCEEDED", None


def run_analysis(
    session: Session, settings: Settings, repository_id: UUID
) -> AnalysisRun:
    """Synchronously analyze one repository and return the completed run.

    Lifecycle: repository lookup -> ``RUNNING`` run creation (P3-1 handover:
    ``finish_analysis_run`` transitions only from ``RUNNING``) -> workspace
    boundary resolution (this module's responsibility; never clones — "clone
    first" is the caller's/Phase 7 API responsibility) -> single path-fixed
    scan -> detectors -> fact assembly -> ``commit_sha`` -> per-call-commit
    fact persistence -> evidence issuance (Phase 4-2) -> terminal status ->
    re-fetch and return.

    Critical failures are recorded as ``FAILED`` runs with a fixed
    ``error_summary`` (decision 9 shape; ``commit_sha`` stays ``None``) rather
    than raised exceptions — except a missing repository row, which cannot be
    keyed to a run and raises ``AnalysisRepositoryNotFoundError`` (worker
    decision 1). Re-triggering creates a new run (append-only history, 7.4
    decision 6). Logs carry lifecycle boundaries only — never repository
    content, tokens, or authorization headers (7.4 decision 6; AGENTS.md
    safety).
    """
    row = session.scalar(select(Repository).where(Repository.id == repository_id))
    if row is None:
        raise AnalysisRepositoryNotFoundError(_MSG_REPOSITORY_NOT_FOUND)

    started = time.monotonic()
    run = create_analysis_run(session, repository_id, status="RUNNING")
    run_id = run.id
    logger.info(
        "analysis run started: run_id=%s repository_id=%s", run.id, repository_id
    )

    try:
        status, error_summary = _analyze(session, run, row, settings)
    except Exception:
        # Worker decision 5: unexpected crash — keep the append-only run
        # history honest (no zombie RUNNING rows): log (run id only, no
        # repository content), roll back, finish FAILED.
        logger.warning(
            "analysis failed unexpectedly: run_id=%s reason=%s",
            run_id,
            _REASON_UNEXPECTED,
            exc_info=True,
        )
        session.rollback()
        status, error_summary = "FAILED", _MSG_UNEXPECTED
    finish_analysis_run(session, run, status, error_summary=error_summary)
    logger.info(
        "analysis run finished: run_id=%s status=%s duration_seconds=%.3f",
        run_id,
        status,
        time.monotonic() - started,
    )
    # Step 9: return the completed run, re-fetched from the database (spec
    # step 9). ``refresh`` reloads the committed state onto the instance so
    # the returned object stays safe to use after the caller's session closes.
    result = session.get(AnalysisRun, run_id)
    session.refresh(result)
    return result
