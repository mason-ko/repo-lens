"""Deterministic evidence issuance for analysis runs (Phase 4-2).

Implements the issuance side of the "Facts + Evidence Persistence" pipeline
stage (docs/ARCHITECTURE.md :149; docs/PROJECT_CONTEXT.md section 7.5
decision 5): ``issue_run_evidence`` runs inside ``run_analysis`` immediately
after fact persistence and before the run finish, turning the assembled
``FactCandidate`` list plus the repository row into deterministic
``Evidence`` rows across the five source types (section 7.5 decisions
2/3/8/9). The validity re-check and lookup APIs are Phase 4-3 scope — this
module issues, it never re-validates.

Issuance mapping (section 7.5 decision 3/8/9; the pinned table in the
Phase 4-2 report):

- ``documentation``/``testing``/``ci`` (PRESENT) -> one ``FILE`` evidence per
  path in the fact value, bounded at ``FILE_SAMPLE_LIMIT`` per fact.
  ``structure.symlinks`` paths additionally get ``FILE`` samples (the
  "(+structure 샘플)" row) — a link is recorded, never followed, so a
  symlink sample carries no excerpt and no content hash.
- ``manifest`` (PRESENT) -> one ``MANIFEST`` evidence per path; the paired
  ``dependencies`` fact's summary is **merged into the manifest evidence's
  observation** instead of issuing a duplicate row for the same path
  (section 7.5 decision recorded in the report). ``MANIFEST`` locator line
  ranges are derived **only where deterministic at issuance** — a
  ``requirements.txt`` dependency-line scan and a ``pyproject.toml``
  ``[project]`` dependencies-block line search; every other manifest type
  (and any undeterminable case) gets ``locator=None``. Line numbers are
  never invented (AGENTS.md).
- ``git`` (``git.recent_commits`` PRESENT) -> one ``GIT_HISTORY`` evidence
  per commit (bounded at ``GIT_RECENT_COMMITS_LIMIT``), fixed observation
  ``"commit <sha8> <date> <subject>"`` (subject cut at
  ``GIT_SUBJECT_MAX_CHARS``), ``source_path``/``content_hash`` None, and a
  machine-readable ``locator`` recording the commit sha
  (``{"commit_sha": <40-hex>}`` — the recorded convention the P4-3 validator
  reads for its ``cat-file -e`` re-check; the collector validates the sha at
  its collection point, so issuance records it verbatim — P4-4 adjustment).
- ``structure``/``languages``/``size`` (PRESENT) -> one ``STATIC_ANALYSIS``
  aggregate evidence per fact with a summary observation (counts/totals),
  ``source_path``/``content_hash``/locator None.
- the repository row -> one ``GITHUB_METADATA`` evidence summarizing the
  analysis-time row fields (``full_name``/``visibility``/``default_branch``),
  issued first (section 7.5 decision 9 "task 3 Metadata 근거").

Content policy for ``FILE``/``MANIFEST`` grounding (section 7.5 decisions
7/8): the issuer reads the file's raw bytes **at issuance**; ``content_hash``
is the sha256 hex of those bytes. A file unreadable at issuance (lost after
the scan, etc.) yields ``content_hash=None`` + ``excerpt=None`` and the
observation records the read failure — a hash is never invented, and the
Evidence is still issued. Content that fails UTF-8 decoding (binary /
non-UTF-8) yields ``excerpt=None`` + ``content_hash=None`` with the reason
recorded (the task spec pins "해시는 None" for the decode-failure case). An
``excerpt`` over ``EVIDENCE_EXCERPT_MAX_BYTES`` (2 KiB, P4-1 constant) is cut
and the ``TRUNCATION_MARK`` appended — truncation is marked, never silent;
the persistence-side fast-fail cap stays as a backstop.

Coverage guarantee (section 7.5 decision 3 — completion criterion :124
"모든 주요 Fact에 출처가 연결됨"): every category that carries
``PRESENT``/``ABSENT`` facts ends with at least one Evidence row in the same
run and category. Facts that produce no path/commit-level grounding of their
own (an ``ABSENT`` determination has no path; git ``head``/``branch``/
``commit_count`` facts produce no row when no commits are issued;
``dependencies`` grounding is merged into the manifest row) are covered by a
per-category ``STATIC_ANALYSIS`` coverage-grounding row. ``UNKNOWN`` (by
design, e.g. an existence-only ecosystem) and ``NOT_APPLICABLE`` (e.g. an
empty repository) facts carry **no** grounding obligation — that absence is
honest non-collection, not a failure (section 7.4 decision 3); this rule is
fixed for the Phase 4-4 validation contract.

Isolation (section 7.4 decision 6 per-fact discipline, issuance version): an
exception inside the issuer never breaks the run — it is logged as a
warning, issuance stops (partial issuance is allowed; per-call commits in
``issue_evidence`` keep earlier rows), and the run status is unaffected. A
transaction-poisoning DB error is rolled back before the stop so the caller's
``finish_analysis_run`` still commits. ``EVIDENCE_MAX_PER_RUN`` (section 7.5
decision 9) stops issuance with a warning when reached — never a silent
truncation; natural counts stay far below it.

Path discipline (section 7.5 decision 6): ``source_path`` is a
repository-root-relative POSIX string (the P3-2 ``ScanResult`` contract —
reused verbatim, never re-derived); issuance runs on the single path the
orchestration fixed (no re-resolution). Symlink/junction targets never
become sources (the scanner already excludes them from ``ScanResult``).
``issue_evidence``'s consistency guard (``analysis_run.repository_id`` ==
``repository_id``, DATA_MODEL :85) and constant fast-fails are consumed as-is;
the issuer passes ``run.repository_id``.

Worker decisions recorded for the Coordinator (AGENTS.md rule 7 — smallest
reasonable choices, adjustable on objection; full rationale in the Phase 4-2
report):

1. **``GITHUB_METADATA`` evidence category.** ``Evidence.category`` is
   validated against the nine ``FACT_CATEGORIES`` (P4-1) and no category
   corresponds to "repository metadata". The metadata row is assigned
   ``GITHUB_METADATA_CATEGORY`` and is **excluded from every category's
   coverage computation** (it is run-level context, not a fact-category
   grounding), so the choice cannot mask or satisfy a coverage obligation.
   Flagged for Coordinator ruling — a dedicated category would need a schema
   decision (7.5 decision 2 forbids additions for now).
2. **Coverage is category-level.** Decision 3 validates "≥1 Evidence row in
   the same run and category" per PRESENT/ABSENT fact, and the Evidence model
   carries no ``fact_key`` (the flagged DATA_MODEL gap). The issuer therefore
   guarantees coverage per category (one coverage-grounding row per category
   that would otherwise be empty), not per fact. Per-fact ABSENT grounding is
   a possible refinement but more rows for the same guarantee.
3. **``FILE_SAMPLE_LIMIT = 20``** per fact mirrors the P3-3
   ``MAX_TEST_SAMPLE_PATHS`` cap (the testing fact value already caps
   ``sample_paths`` at 20); documentation/ci paths beyond the cap are not
   sampled (the fact value keeps every path). ``structure.symlinks`` samples
   use the same cap (decision 9 "top-N samples").
4. **Subject cut is unmarked.** ``GIT_SUBJECT_MAX_CHARS = 100`` cuts the
   subject with no truncation mark: the observation is a bounded record, not
   a content excerpt (decision 8's "marked, never silent" rule targets
   excerpts). Git subjects are conventionally short.
5. **Dependencies merge is type-level.** The paired ``dependencies`` fact's
   ``total_count`` is aggregated across every matched file of the manifest
   type; for the common single-path manifest it is exact, for a multi-path
   type the same type-level count is merged into each path's row.
6. **The ``scan`` argument grounds the coverage rows.** The issuer reads file
   content fresh at issuance (decision 7) and does not trust the scan-time
   classification; ``scan`` is consumed for the coverage-grounding observation
   (the scan scope an ABSENT determination rests on) and is part of the
   pinned entry-point signature.
"""

import hashlib
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Final

from sqlalchemy.orm import Session

from app.application.services.evidence_persistence import issue_evidence
from app.domain.analysis.models import AnalysisRun
from app.domain.evidence.models import EVIDENCE_EXCERPT_MAX_BYTES, Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.analyzers.facts import FactCandidate
from app.infrastructure.analyzers.git_history import (
    GIT_RECENT_COMMITS_FACT_KEY,
    GIT_RECENT_COMMITS_LIMIT,
)
from app.infrastructure.analyzers.manifests import MANIFEST_DEFINITIONS
from app.infrastructure.analyzers.scanner import ScanResult

logger = logging.getLogger(__name__)

# --- pinned issuance constants (section 7.5 decisions 8/9) --------------------

# Per-run issuance cap (decision 9): reaching it stops issuance with a
# warning — never a silent truncation. Natural counts stay far below.
EVIDENCE_MAX_PER_RUN: Final = 500

# Per-fact path-sample cap for FILE grounding. Mirrors the P3-3
# MAX_TEST_SAMPLE_PATHS cap ("test-file samples <=20 mirroring P3-3");
# worker decision 3.
FILE_SAMPLE_LIMIT: Final = 20

# Git commit-subject bound in observations (worker decision 4: unmarked cut).
GIT_SUBJECT_MAX_CHARS: Final = 100

# Excerpt truncation mark (decision 8 — truncation is marked, never silent).
# The mark vocabulary is this module's free choice, pinned by tests.
TRUNCATION_MARK: Final = "…[truncated]"

# Category carried by the GITHUB_METADATA evidence row (worker decision 1 —
# no metadata category exists among the nine FACT_CATEGORIES; excluded from
# coverage computation; flagged for Coordinator ruling).
GITHUB_METADATA_CATEGORY: Final = "structure"

# --- source-type / availability literals (evidence + fact side) --------------

_FILE_SOURCE: Final = "FILE"
_MANIFEST_SOURCE: Final = "MANIFEST"
_GIT_HISTORY_SOURCE: Final = "GIT_HISTORY"
_STATIC_ANALYSIS_SOURCE: Final = "STATIC_ANALYSIS"
_GITHUB_METADATA_SOURCE: Final = "GITHUB_METADATA"

_PRESENT: Final = "PRESENT"
_ABSENT: Final = "ABSENT"

# Orchestration-pinned fact keys for the STATIC_ANALYSIS aggregate
# categories (mirrors analysis_orchestration's constants — imported from
# there would be a circular import, so the pinned strings are restated).
_STRUCTURE_DIRECTORIES_FACT_KEY: Final = "structure.directories"
_STRUCTURE_SYMLINKS_FACT_KEY: Final = "structure.symlinks"
_LANGUAGES_FACT_KEY_PREFIX: Final = "languages."
_SIZE_TOTAL_FILES_FACT_KEY: Final = "size.total_files"
_SIZE_TOTAL_BYTES_FACT_KEY: Final = "size.total_bytes"
_SIZE_BINARY_FILES_FACT_KEY: Final = "size.binary_files"
_SIZE_OVERSIZED_FILES_FACT_KEY: Final = "size.oversized_files"

# Manifest fact key -> paired dependency fact key / baseline parser name
# (MANIFEST_DEFINITIONS is the pinned source; the pairing is deterministic).
_DEPENDENCY_KEY_BY_MANIFEST: Final[dict[str, str]] = {
    definition.manifest_fact_key: definition.dependency_fact_key
    for definition in MANIFEST_DEFINITIONS
}
_PARSER_BY_MANIFEST: Final[dict[str, str | None]] = {
    definition.manifest_fact_key: definition.parser
    for definition in MANIFEST_DEFINITIONS
}


class _CapReached(Exception):
    """Internal signal: ``EVIDENCE_MAX_PER_RUN`` hit; issuance stops.

    The warning is logged where the cap is detected; this only unwinds the
    nested issuance loops. It is caught separately from the generic
    isolation handler so a cap stop never triggers a rollback (the session
    is clean — the cap is checked before any DB touch).
    """


@dataclass
class _Issuance:
    """Mutable issuance state threaded through the per-category helpers."""

    session: Session
    run: AnalysisRun
    repository: Repository
    repo_path: Path
    scan: ScanResult
    facts: list[FactCandidate]
    fact_lookup: dict[tuple[str, str], FactCandidate] = field(default_factory=dict)
    issued: list[Evidence] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.fact_lookup = {(fact.category, fact.fact_key): fact for fact in self.facts}


# --- one issuance call (cap-guarded) ------------------------------------------


def _issue(
    issuance: _Issuance,
    *,
    category: str,
    source_type: str,
    observation: str,
    source_path: str | None = None,
    locator: dict[str, Any] | None = None,
    excerpt: str | None = None,
    content_hash: str | None = None,
) -> None:
    """Issue one evidence row through the P4-1 helper, cap-guarded.

    Raises ``_CapReached`` (after a warning) when ``EVIDENCE_MAX_PER_RUN`` is
    already reached — the row is not attempted, so the session stays clean.
    """
    if len(issuance.issued) >= EVIDENCE_MAX_PER_RUN:
        logger.warning(
            "evidence issuance cap reached: run_id=%s cap=%d",
            issuance.run.id,
            EVIDENCE_MAX_PER_RUN,
        )
        raise _CapReached()
    issuance.issued.append(
        issue_evidence(
            issuance.session,
            analysis_run=issuance.run,
            repository_id=issuance.run.repository_id,
            category=category,
            source_type=source_type,
            observation=observation,
            source_path=source_path,
            locator=locator,
            excerpt=excerpt,
            content_hash=content_hash,
        )
    )


# --- content policy (FILE / MANIFEST) -----------------------------------------


def _is_safe_rel_path(rel_path: str) -> bool:
    """``True`` when a scanner-produced relative POSIX path cannot escape.

    Defense in depth (mirrors the manifest detector's check): ``ScanResult``
    paths are root-relative by contract, but a stray absolute path or ``..``
    segment must never reach the filesystem during issuance.
    """
    pure = PurePosixPath(rel_path)
    return not pure.is_absolute() and ".." not in pure.parts


def _truncate_excerpt(text: str) -> str:
    """Cut ``text`` to the 2 KiB excerpt cap, marking the truncation.

    The result is always ``<= EVIDENCE_EXCERPT_MAX_BYTES`` UTF-8 bytes: when
    the text exceeds the cap, the cut lands on a character boundary (a
    partial trailing multi-byte sequence is dropped) and ``TRUNCATION_MARK``
    is appended so the truncation is never silent (decision 8).
    """
    data = text.encode("utf-8")
    if len(data) <= EVIDENCE_EXCERPT_MAX_BYTES:
        return text
    mark = TRUNCATION_MARK.encode("utf-8")
    budget = EVIDENCE_EXCERPT_MAX_BYTES - len(mark)
    cut = data[:budget].decode("utf-8", errors="ignore")
    return cut + TRUNCATION_MARK


def _content_fields(
    issuance: _Issuance, rel_path: str
) -> tuple[str | None, str | None, str | None, str]:
    """Read one grounding file at issuance (a single read per path).

    Returns ``(content_hash, excerpt, text, suffix)`` where ``text`` is the
    decoded UTF-8 text (``None`` on any failure — used for manifest locator
    derivation) and ``suffix`` is appended to the observation and records any
    content failure (empty on success). Policy (decisions 7/8):

    - unreadable at issuance -> ``(None, None, None, "; content unreadable at issuance")``
    - not UTF-8 decodable -> ``(None, None, None, "; content not UTF-8 decodable")``
      (the task spec pins ``content_hash=None`` for the decode-failure case)
    - readable text -> ``(sha256 hex, truncated excerpt, text, "")``
    """
    if not _is_safe_rel_path(rel_path):
        # Contract violation (a fact value carrying an unsafe path): never
        # touch the filesystem; record the failure honestly.
        return None, None, None, "; path rejected as unsafe"
    try:
        raw = (issuance.repo_path / rel_path).read_bytes()
    except OSError:
        return None, None, None, "; content unreadable at issuance"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None, None, None, "; content not UTF-8 decodable"
    return hashlib.sha256(raw).hexdigest(), _truncate_excerpt(text), text, ""


# --- locator derivation (MANIFEST only, deterministic derivation) -------------


def _requirements_locator(text: str) -> dict[str, int] | None:
    """Line range of requirements.txt dependency declarations.

    Mirrors the parser's rule: a line counts when its ``#``-stripped,
    stripped text is non-empty. The locator is the 1-based inclusive range
    covering the first and last such line; ``None`` when the file declares
    no dependency line (line numbers are never invented).
    """
    numbers: list[int] = []
    for index, raw_line in enumerate(text.splitlines(), start=1):
        if raw_line.split("#", 1)[0].strip():
            numbers.append(index)
    if not numbers:
        return None
    return {"line_start": min(numbers), "line_end": max(numbers)}


# The ``dependencies`` key line inside ``[project]`` (exact key, so
# ``optional-dependencies`` / ``dynamic`` / ``dependenciesfoo`` never collide).
_PYPROJECT_DEPENDENCIES_KEY: Final = re.compile(r"^dependencies\s*=")


def _pyproject_locator(text: str) -> dict[str, int] | None:
    """Line range of the ``[project]`` ``dependencies`` block (deterministic).

    Finds the ``[project]`` section, then the ``dependencies =`` key line
    (matched precisely), and returns the 1-based inclusive range from that
    line to the list's closing ``]`` (same line for an inline list). ``None``
    when the key or its block cannot be located — never a guessed range.
    """
    lines = text.splitlines()
    in_project = False
    for index, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_project = stripped == "[project]"
            continue
        if not in_project or not _PYPROJECT_DEPENDENCIES_KEY.match(stripped):
            continue
        # The dependencies key line: an inline list closes on the same line;
        # a multi-line list closes at the first subsequent line starting ']'.
        if "[" not in stripped:
            return None
        if "]" in stripped:
            return {"line_start": index, "line_end": index}
        for end in range(index + 1, len(lines) + 1):
            if lines[end - 1].strip().startswith("]"):
                return {"line_start": index, "line_end": end}
        return None
    return None


def _manifest_locator(parser_name: str | None, text: str | None) -> dict | None:
    """Deterministic manifest locator, or ``None`` (decision 8).

    Only ``requirements`` (line scan) and ``pyproject`` (``[project]``
    dependencies block) are pinned for derivation; every other manifest type
    and any undecodable/unreadable file yields ``None`` — line numbers are
    never invented.
    """
    if text is None:
        return None
    if parser_name == "requirements":
        return _requirements_locator(text)
    if parser_name == "pyproject":
        return _pyproject_locator(text)
    return None


# --- per-category issuance -----------------------------------------------------


def _github_metadata_observation(repository: Repository) -> str:
    """Fixed observation summarizing the analysis-time repository row."""
    default_branch = repository.default_branch or "(none)"
    return (
        f"repository metadata: full_name={repository.full_name}; "
        f"visibility={repository.visibility}; default_branch={default_branch}"
    )


def _issue_github_metadata(issuance: _Issuance) -> None:
    _issue(
        issuance,
        category=GITHUB_METADATA_CATEGORY,
        source_type=_GITHUB_METADATA_SOURCE,
        observation=_github_metadata_observation(issuance.repository),
    )


def _aggregate_observation(fact: FactCandidate) -> str:
    """Fixed summary observation for a STATIC_ANALYSIS aggregate fact."""
    value = fact.value
    category = fact.category
    if category == "structure":
        if fact.fact_key == _STRUCTURE_DIRECTORIES_FACT_KEY:
            return (
                f"directories: {value.get('count')} (empty: {value.get('empty_count')})"
            )
        if fact.fact_key == _STRUCTURE_SYMLINKS_FACT_KEY:
            return f"symlinks: {value.get('count')}"
    if category == "languages":
        language = fact.fact_key.removeprefix(_LANGUAGES_FACT_KEY_PREFIX)
        return (
            f"language {language}: {value.get('files')} files, "
            f"{value.get('code_bytes')} code bytes"
        )
    if category == "size":
        if fact.fact_key == _SIZE_TOTAL_FILES_FACT_KEY:
            return f"total files: {value.get('count')}"
        if fact.fact_key == _SIZE_TOTAL_BYTES_FACT_KEY:
            return f"total bytes: {value.get('bytes')}"
        if fact.fact_key == _SIZE_BINARY_FILES_FACT_KEY:
            return f"binary files: {value.get('count')}"
        if fact.fact_key == _SIZE_OVERSIZED_FILES_FACT_KEY:
            return f"oversized files: {value.get('count')}"
    return f"aggregate summary: {fact.fact_key}"


def _issue_aggregate(issuance: _Issuance, fact: FactCandidate) -> None:
    """One STATIC_ANALYSIS aggregate evidence per PRESENT aggregate fact."""
    _issue(
        issuance,
        category=fact.category,
        source_type=_STATIC_ANALYSIS_SOURCE,
        observation=_aggregate_observation(fact),
    )


def _dependency_summary(issuance: _Issuance, manifest_fact_key: str) -> str:
    """Merged dependencies observation fragment for a manifest row.

    Empty when the paired ``dependencies`` fact is missing, not PRESENT, or
    carries no ``total_count`` (the merge is best-effort; the manifest row is
    still issued — worker decision 5 records the type-level scope).
    """
    dependency_key = _DEPENDENCY_KEY_BY_MANIFEST.get(manifest_fact_key)
    if dependency_key is None:
        return ""
    dependency = issuance.fact_lookup.get(("dependencies", dependency_key))
    if dependency is None or dependency.availability != _PRESENT:
        return ""
    total_count = dependency.value.get("total_count")
    if not isinstance(total_count, int):
        return ""
    return f"; dependencies: {total_count} declared"


def _issue_manifest_fact(issuance: _Issuance, fact: FactCandidate) -> None:
    """One MANIFEST evidence per manifest path (dependency summary merged)."""
    if fact.availability != _PRESENT:
        return
    paths = fact.value.get("paths")
    if not isinstance(paths, list):
        return
    parser_name = _PARSER_BY_MANIFEST.get(fact.fact_key)
    summary = _dependency_summary(issuance, fact.fact_key)
    for rel_path in paths[:FILE_SAMPLE_LIMIT]:
        content_hash, excerpt, text, text_suffix = _content_fields(issuance, rel_path)
        # The locator is derived from the same single read's decoded text
        # (None when unreadable/undecodable — never an invented range).
        locator = _manifest_locator(parser_name, text)
        observation = f"manifest present: {rel_path}{summary}{text_suffix}"
        _issue(
            issuance,
            category=fact.category,
            source_type=_MANIFEST_SOURCE,
            observation=observation,
            source_path=rel_path,
            locator=locator,
            excerpt=excerpt,
            content_hash=content_hash,
        )


def _issue_file_path_fact(issuance: _Issuance, fact: FactCandidate) -> None:
    """One FILE evidence per path for documentation/testing/ci PRESENT facts."""
    if fact.availability != _PRESENT:
        return
    if fact.category == "testing":
        paths = fact.value.get("sample_paths")
    else:
        paths = fact.value.get("paths")
    if not isinstance(paths, list):
        return
    for rel_path in paths[:FILE_SAMPLE_LIMIT]:
        content_hash, excerpt, _text, suffix = _content_fields(issuance, rel_path)
        observation = f"file present: {rel_path}{suffix}"
        _issue(
            issuance,
            category=fact.category,
            source_type=_FILE_SOURCE,
            observation=observation,
            source_path=rel_path,
            excerpt=excerpt,
            content_hash=content_hash,
        )


def _issue_structure_fact(issuance: _Issuance, fact: FactCandidate) -> None:
    """STATIC_ANALYSIS aggregate + (for symlinks) bounded FILE link samples."""
    if fact.availability != _PRESENT:
        return
    _issue_aggregate(issuance, fact)
    if fact.fact_key != _STRUCTURE_SYMLINKS_FACT_KEY:
        return
    paths = fact.value.get("paths")
    if not isinstance(paths, list):
        return
    for rel_path in paths[:FILE_SAMPLE_LIMIT]:
        # A link is recorded, never followed (scanner discipline): the sample
        # carries no excerpt and no content hash — reading through the link
        # could leave the repository boundary.
        _issue(
            issuance,
            category=fact.category,
            source_type=_FILE_SOURCE,
            observation=f"symlink recorded: {rel_path} (link not followed)",
            source_path=rel_path,
        )


def _issue_git_fact(issuance: _Issuance, fact: FactCandidate) -> None:
    """One GIT_HISTORY evidence per commit from the recent-commits fact."""
    if fact.fact_key != GIT_RECENT_COMMITS_FACT_KEY:
        return
    if fact.availability != _PRESENT:
        return
    commits = fact.value.get("commits")
    if not isinstance(commits, list):
        return
    # The bound applies to *issued rows*, not the raw list: malformed entries
    # are skipped without consuming budget (the collector already bounds the
    # well-formed list at GIT_RECENT_COMMITS_LIMIT; this is defense in depth).
    issued_for_fact = 0
    for commit in commits:
        if issued_for_fact >= GIT_RECENT_COMMITS_LIMIT:
            break
        if not isinstance(commit, dict):
            continue
        sha = commit.get("sha")
        date = commit.get("date")
        subject = commit.get("subject")
        if not isinstance(sha, str) or not isinstance(date, str):
            continue
        if not isinstance(subject, str):
            continue
        observation = f"commit {sha[:8]} {date} {subject[:GIT_SUBJECT_MAX_CHARS]}"
        _issue(
            issuance,
            category=fact.category,
            source_type=_GIT_HISTORY_SOURCE,
            observation=observation,
            # Machine-readable locator for the P4-3 validator's re-check
            # (recorded convention: ``locator_json["commit_sha"]``, 40-hex).
            # The collector validates the sha at its collection point, so the
            # value is recorded verbatim (no re-validation at issuance — P4-4
            # adjustment). The observation keeps the 8-char human-readable
            # summary; locator and observation serve different consumers.
            locator={"commit_sha": sha},
        )
        issued_for_fact += 1


def _issue_for_fact(issuance: _Issuance, fact: FactCandidate) -> None:
    """Dispatch one fact to its category's issuance policy (the mapping table)."""
    category = fact.category
    if category == "manifest":
        _issue_manifest_fact(issuance, fact)
    elif category == "dependencies":
        # Merged into the paired manifest evidence (no separate row — the
        # duplicate-avoidance decision recorded in the report).
        return
    elif category in ("documentation", "testing", "ci"):
        _issue_file_path_fact(issuance, fact)
    elif category == "structure":
        _issue_structure_fact(issuance, fact)
    elif category in ("languages", "size"):
        _issue_aggregate(issuance, fact)
    elif category == "git":
        _issue_git_fact(issuance, fact)
    # An unknown category cannot reach here (FACT_CATEGORIES is closed and
    # FactCandidate validates at construction); nothing is issued for it.


def _issue_coverage_grounding(issuance: _Issuance) -> None:
    """One STATIC_ANALYSIS coverage row per uncovered obligation category.

    Decision 3 (completion criterion :124): every category carrying
    PRESENT/ABSENT facts ends with >=1 Evidence row in the same run and
    category. A category whose facts produced no path/commit-level grounding
    (all-ABSENT determinations; git head/branch/count without issued commits;
    dependencies merged into the manifest row) receives one coverage-grounding
    row. ``UNKNOWN``/``NOT_APPLICABLE`` facts carry no obligation. The
    GITHUB_METADATA row is excluded — it is run-level context, not a
    fact-category grounding (worker decision 1).
    """
    obligation = {
        fact.category
        for fact in issuance.facts
        if fact.availability in (_PRESENT, _ABSENT)
    }
    covered = {
        evidence.category
        for evidence in issuance.issued
        if evidence.source_type != _GITHUB_METADATA_SOURCE
    }
    for category in sorted(obligation - covered):
        count = sum(
            1
            for fact in issuance.facts
            if fact.category == category and fact.availability in (_PRESENT, _ABSENT)
        )
        _issue(
            issuance,
            category=category,
            source_type=_STATIC_ANALYSIS_SOURCE,
            observation=(
                f"coverage grounding: category '{category}' has {count} "
                f"PRESENT/ABSENT fact(s) without finer-grained grounding "
                f"(scan covered {issuance.scan.total_files} file(s))"
            ),
        )


def _run_issuance(issuance: _Issuance) -> None:
    """Deterministic issuance order: metadata -> per-fact -> coverage."""
    _issue_github_metadata(issuance)
    for fact in issuance.facts:
        _issue_for_fact(issuance, fact)
    _issue_coverage_grounding(issuance)


# --- public entry point --------------------------------------------------------


def issue_run_evidence(
    session: Session,
    *,
    run: AnalysisRun,
    repository: Repository,
    repo_path: Path,
    scan: ScanResult,
    facts: list[FactCandidate],
) -> list[Evidence]:
    """Issue the deterministic evidence grounding for one analysis run.

    Called by ``run_analysis`` after fact persistence and before the run
    finish (section 7.5 decision 5 — the "Facts + Evidence Persistence"
    stage). Returns the list of issued ``Evidence`` rows (possibly partial).

    A FAILED run never reaches this function (the orchestration failure
    paths return before fact persistence), so it issues zero evidence; a
    PARTIALLY_SUCCEEDED run issues whatever grounding is available. An
    exception inside the issuer never breaks the run: it is logged, issuance
    stops (partial issuance kept via per-call commits), the session is rolled
    back (a DB error must not poison the caller's finish), and the return
    value is whatever was issued before the failure.
    """
    issuance = _Issuance(
        session=session,
        run=run,
        repository=repository,
        repo_path=repo_path,
        scan=scan,
        facts=facts,
    )
    try:
        _run_issuance(issuance)
    except _CapReached:
        # Warning already logged; the session is clean (cap checked before
        # any DB touch) — no rollback needed.
        pass
    except Exception:
        logger.warning(
            "evidence issuance halted: run_id=%s reason=issuance_error",
            run.id,
            exc_info=True,
        )
        try:
            session.rollback()
        except Exception:
            logger.warning(
                "evidence issuance rollback failed: run_id=%s", run.id, exc_info=True
            )
    return issuance.issued
