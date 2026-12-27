"""Deterministic comparison policy (Phase 8-2, wave tasks 1-3).

DEVELOPMENT_PLAN Phase 8 tasks 1-3 (:203-221): the tech-stack comparison
(task 1), the dependency comparison (task 2), and the directory-structure
comparison (task 3) as a **deterministic pure policy** - the P6-3
recommendation-policy precedent (a pure function over persisted domain rows;
no LLM call, no database access, no persistence, no logging - ARCHITECTURE
section 5 "avoid unnecessary LLM calls"; the P8-2 wave keeps LLM semantics
out (P8-3) and persistence out (P8-4)).

Product context: PRD FR-08 (:141-147 - tech-stack and dependency comparison,
directory-structure comparison, evidence linked to every comparison claim,
"do not judge duplicate merely because the same language or framework is
used") and Flow C (PRD :51-55). The dimension algorithms and the honest-skip
taxonomy below materialize the Phase 8 completion criterion "comparisons
with insufficient analysis information are deferred" (DEVELOPMENT_PLAN - a
skip records no row; NULL/deferred is never zero, DATA_MODEL :102/:147 score
discipline).

Purity contract (R-82.1 - import-grep verifiable):

- inputs are the two runs' **persisted domain rows** - ``RepositoryFact``
  (``value_json`` is the persisted JSON text, parsed here) and ``Evidence``
  (the P6-3 ``derive_recommendation`` input convention measured on disk:
  in-memory domain instances, no session);
- imports: stdlib + ``app.domain.comparison`` (own-domain constants - the
  P8-1 handoff) + ``app.domain.analysis.models`` / ``app.domain.evidence.models``
  (type annotations only - the P6-3 cross-domain model-import precedent);
- zero LLM / database / persistence / logging imports (the recommendation
  layer-separation precedent). ``RELATION_TYPES`` membership is enforced via
  the domain validator; this wave generates only ``TECH_STACK_SIMILARITY``
  and ``STRUCTURE_SIMILARITY`` (``PURPOSE_SIMILARITY`` is P8-3 LLM scope,
  ``POSSIBLE_DUPLICATE`` is a P8-4 derived rule - never produced here).

Coordinator rulings materialized here (R-82.2/R-82.3 - owner-review grade;
recorded in the P8-2 implementer report; do not change without Coordinator
approval):

- **R-82.2 common signal rules**: only ``PRESENT`` facts are set members
  (``ABSENT`` is a definite absence, not a stack member; ``UNKNOWN`` is
  uncertainty - missing data is not a negative fact, DATA_MODEL semantics /
  AGENTS.md Evidence rules). ``truncated`` flags never alter a ratio (set
  membership is binary) but are disclosed in the explanation (a truncated
  scan makes the counts lower bounds - honest disclosure, R-S discipline).
  A ``value_json`` that fails to parse (or parses to a non-object) makes the
  fact unusable: excluded from the signals and disclosed (the analysis.py
  :204 unparseable precedent - never silently ignored). Scores are
  ``round(100 x ratio)`` integers validated to 0-100 with a ValueError
  fast-fail (handoff (3) - no clamping). No grounding signal -> no score
  (skip): a skipped dimension has **no result at all** - NULL/skip is not 0
  (the P7-6 discipline); a computed zero-overlap result keeps score 0.
- **R-82.2 dimension 1 (TECH_STACK_SIMILARITY)**: sub-signal A = Jaccard
  over ``languages.*`` PRESENT fact-key sets; sub-signal B = Jaccard over
  ``dependencies.*`` PRESENT fact-key sets. Dimension score = the mean of
  the available sub-signals x 100, rounded; one available signal stands
  alone; both unavailable -> skip. Weights (files/code_bytes) are rejected
  by the ruling - the MVP is set overlap only; the explanation reports the
  shared-language and shared/differing-package counts.
- **R-82.2 dimension 2 (STRUCTURE_SIMILARITY)**: sub-signal A = Jaccard
  over ``structure.symlinks`` path sets (a signal only when both sides'
  paths are non-empty - an empty set is not a signal); sub-signal B = the
  directory-profile scale ratio ``min/max`` over ``structure.directories``
  counts (a signal only when both counts are > 0). Same mean/alone/skip
  rule. The explanation reports the shared-symlink count, both sides'
  directory counts + ratio, and the truncated flags.
- **R-82.3 evidence citation (FR-08)**: citation candidates are the
  dimension's categories' Evidence rows from each run (TECH_STACK =
  ``languages`` + ``dependencies``, STRUCTURE = ``structure``); only
  ``validity_status == "VALID"`` rows are cited (STALE/UNAVAILABLE are a
  policy filter, not an attribution anomaly); attribution is verified
  before citing (handoff (4) - the ``issue_evidence`` consistency-guard
  precedent, evidence_persistence.py:93 / DATA_MODEL :85): the row's run id
  must match the side's fact-derived run anchor, and the side's attributed
  rows must all point at one repository (more than one -> the whole side is
  rejected as untrustworthy attribution). Per-run citation cap
  ``_CITATION_CAP_PER_RUN`` with the priority ruling: coverage-grounding
  rows first, then newest first, then id ascending (deterministic tie-break).
  Zero citable rows across both runs -> dimension skip
  (``no_citable_evidence``) - an evidence-less claim is an FR-08 violation.

Worker decisions recorded for the Coordinator (AGENTS.md rule 7 - smallest
reasonable choices, adjustable on objection; full rationale in the P8-2
implementer report):

1. **Rounding is exact half-up, not Python ``round()`` and not float.**
   ``round()`` is banker's rounding (``round(12.5) == 12``), and binary
   floats flip exact ``.5`` boundaries depending on the denominator
   (measured: ``100 * (23/40)`` evaluates to 57.49999999999999... -> 57,
   while the exact 57.5 must round half-up to 58). ``_score_from_ratios``
   therefore computes the mean in ``fractions.Fraction`` (exact rational
   arithmetic) and takes ``floor(100 x mean + 1/2)`` - deterministic and
   boundary-exact. Display decimals in the explanation are informational
   only (``:.2f``); the score never uses them.
2. **Skip reason vocabulary** (P8-4 consumes the strings verbatim):
   ``no_present_facts`` / ``no_citable_evidence`` / ``unparseable_values`` /
   ``no_usable_signals``. Check order per dimension: (1) no PRESENT facts in
   the dimension's categories across both runs, (2) no citable evidence rows
   across both runs, (3) at least one PRESENT fact existed but none is
   usable, (4) usable facts exist but no sub-signal is structurally
   available. A skip carries only ``relation_type`` + ``reason`` (the
   R-82.2 pinned shape); per-fact detail is disclosed in the explanation
   when the dimension produces a result.
3. **Sub-signal availability needs both sides.** A Jaccard/profile signal
   with an empty side would encode "no data" as "zero overlap" - a negative
   fact fabricated from missing data (AGENTS.md: missing data is not a
   negative fact; the spec's own "an empty set is not a signal" rule for
   symlinks states the principle). A signal is available only when both
   sides contribute members (symlinks: non-empty paths; directories: both
   counts > 0; languages/dependencies: at least one usable PRESENT fact).
4. **Tier-2 shape discipline.** Beyond the JSON-object parse, the signal
   consuming keys are validated: ``structure.symlinks`` ``paths`` must be a
   list of str; ``structure.directories`` ``count``/``empty_count`` must be
   ints (bool rejected). A malformed key makes the fact unusable (excluded +
   disclosed) - never silently reinterpreted. ``languages.*``/``dependencies.*``
   facts carry their signal in the fact key, so tier 1 (dict parse) is their
   whole contract; the ``truncated`` flag is read as ``is True`` (never
   validated - an absent/false flag simply means no truncation signal).
5. **Package-name extraction is best-effort and type-driven.** ``dependencies.*``
   fact values differ per manifest parser (measured: manifests.py
   ``_aggregate``/``_apply_listing_cap``): list-shaped keys (``dependencies``
   for pyproject, ``requirements``, ``install_requires``) hold PEP 508
   requirement strings - normalized PEP 503 (leading ``[A-Za-z0-9._-]`` run,
   ``[-_.]+`` collapsed to ``-``, lowercased; an empty leading run falls back
   to the whole trimmed entry); dict-shaped keys (``dependencies``/
   ``devDependencies``/``peerDependencies`` for package.json) hold npm names
   - lowercased as-is (PEP 503 collapsing would mangle ``@scope/name``).
   ``optional_dependencies`` (pyproject extras: dict of lists) is included
   (the analyzer's ``total_count`` counts them). Unknown/malformed shapes
   contribute zero packages without disclosure - the fact-key Jaccard signal
   is unaffected (recorded limitation).
6. **Empty input is an honest skip, not a ValueError.** Unlike the R-P6
   recommendation precondition (the P6-4 orchestration never reaches the
   policy with an empty input), comparison's skip taxonomy makes
   insufficient information a first-class honest state: empty fact lists
   produce ``no_present_facts`` skips. The only fast-fail on the input
   contract is a side whose facts span more than one run id (one side = one
   run; the message quotes the received ids - rule-2 discipline).
7. **Sub-signal names are the pinned vocabulary** ``languages`` /
   ``dependencies`` / ``symlinks`` / ``directories`` (the spec's sub-signal
   labels); ``SubSignalReport.ratio`` is a float for consumers while the
   score stays exact (decision 1). ``shared_members`` carries the reusable
   P8-4 signal: shared language names / shared normalized package names /
   shared symlink paths (empty for directories - a counts signal).
8. **Explanation templates are deterministic English ASCII** (the P6-3
   template precedent); data-derived tokens (language names, fact keys,
   package names, symlink paths) pass through verbatim as facts - the
   templates themselves never transform repository content.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from fractions import Fraction
from math import floor
from typing import Any, Final
from uuid import UUID

from app.domain.analysis.models import RepositoryFact
from app.domain.comparison.models import validate_relation_type
from app.domain.evidence.models import Evidence

# --- pinned fact-key vocabulary (restated, not imported) -----------------------
# Mirrors the evidence_issuance / evaluation-context restatement precedent:
# the originals are pinned by the orchestration/detector tests, so a drift
# fails there; importing from ``app.application.services`` would drag a
# session/logging-carrying module into a pure policy module.
_PRESENT: Final = "PRESENT"

_STRUCTURE_DIRECTORIES_FACT_KEY: Final = "structure.directories"
_STRUCTURE_SYMLINKS_FACT_KEY: Final = "structure.symlinks"
_LANGUAGE_FACT_KEY_PREFIX: Final = "languages."

# --- dimension configuration (R-82.2) ------------------------------------------

_TECH_STACK_RELATION_TYPE: Final = "TECH_STACK_SIMILARITY"
_STRUCTURE_RELATION_TYPE: Final = "STRUCTURE_SIMILARITY"

_TECH_STACK_CATEGORIES: Final[frozenset[str]] = frozenset({"languages", "dependencies"})
_STRUCTURE_CATEGORIES: Final[frozenset[str]] = frozenset({"structure"})

# --- skip reason codes (R-82.2 worker decision 2 - P8-4 consumes verbatim) -----

SKIP_NO_PRESENT_FACTS: Final = "no_present_facts"
SKIP_NO_CITABLE_EVIDENCE: Final = "no_citable_evidence"
SKIP_UNPARSEABLE_VALUES: Final = "unparseable_values"
SKIP_NO_USABLE_SIGNALS: Final = "no_usable_signals"

# --- evidence citation (R-82.3) --------------------------------------------------

# Per-run citation cap. Measured natural counts per run per dimension:
# TECH_STACK = one STATIC_ANALYSIS aggregate per languages fact (one per
# detected language - uncapped but naturally small) + one coverage-grounding
# row for dependencies; STRUCTURE = one GITHUB_METADATA row (category
# "structure", issuance worker decision 1) + two aggregates + symlink FILE
# samples bounded at FILE_SAMPLE_LIMIT = 20 -> worst case 23. The cap binds
# only in the STRUCTURE worst case and pathological language counts.
_CITATION_CAP_PER_RUN: Final = 20

# Pinned issuance-template prefix (evidence_issuance ``_issue_coverage_grounding``:
# ``coverage grounding: category '<cat>' has ...``). The policy reads it as
# data for the citation-priority ruling; a template drift would silently
# lower the priority (recorded limitation - the prefix is pinned by the
# Phase 4-2 tests).
_COVERAGE_GROUNDING_PREFIX: Final = "coverage grounding:"

# --- dependency package extraction (worker decision 5) --------------------------

# PEP 503 normalization: the leading run of PEP 508 name characters, then
# collapse ``[-_.]+`` runs to ``-`` and lowercase. Dict-shaped (npm) keys are
# lowercased as-is - PEP 503 collapsing would mangle ``@scope/name``.
_PEP508_NAME_RUN: Final = re.compile(r"[A-Za-z0-9._-]*")
_PEP503_SEPARATOR_RUN: Final = re.compile(r"[-_.]+")

# Keys whose fact-value payloads carry declared packages (the union of the
# list-shaped and mapping-shaped keys; the shape decides the extraction).
_DEP_PAYLOAD_KEYS: Final = (
    "dependencies",
    "requirements",
    "install_requires",
    "devDependencies",
    "peerDependencies",
)
_OPTIONAL_DEPENDENCIES_KEY: Final = "optional_dependencies"


# --- result structs (R-82.1/R-82.2) ----------------------------------------------


@dataclass(frozen=True, slots=True)
class SubSignalReport:
    """One available sub-signal of a dimension result (worker decision 7).

    ``ratio`` is a float for consumers (the score stays exact - decision 1);
    ``shared_members`` carries the reusable P8-4 signal: shared language
    names / shared normalized package names / shared symlink paths, sorted
    (empty for directories - a counts signal whose values live in the
    explanation).
    """

    name: str
    ratio: float
    shared_members: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ComparisonDimensionResult:
    """One computed comparison dimension, before persistence (P8-4).

    ``score`` is the validated 0-100 integer (fast-fail, no clamping);
    ``explanation`` is the deterministic ASCII template text (DATA_MODEL
    :148 NOT NULL - the row's existence is the fact that the comparison
    ran); ``evidence_ids`` are the cited rows' ids as sorted strings (FR-08
    - every comparison claim links evidence; the JSON column shape is
    P8-4's); ``sub_signals`` holds the available sub-signals in the pinned
    dimension order. A skipped dimension produces **no** result - a skip is
    not a zero score.
    """

    relation_type: str
    score: int
    explanation: str
    evidence_ids: tuple[str, ...]
    sub_signals: tuple[SubSignalReport, ...]


@dataclass(frozen=True, slots=True)
class ComparisonSkip:
    """One deferred dimension (R-82.2 skip taxonomy - the honest state).

    ``reason`` is one of the pinned reason-code constants above (verbatim -
    P8-4 consumes them). A skip records no row: insufficient information is
    a deferral, never a zero (DATA_MODEL :102/:147; DEVELOPMENT_PLAN
    completion criterion "comparisons with insufficient analysis
    information are deferred").
    """

    relation_type: str
    reason: str


# --- fact-side helpers ------------------------------------------------------------


def _present_facts(
    facts: Sequence[RepositoryFact], categories: frozenset[str]
) -> list[RepositoryFact]:
    """The side's ``PRESENT`` facts in the dimension's categories.

    The R-82.2 PRESENT-only rule: ``ABSENT`` (definite absence), ``UNKNOWN``
    (uncertainty) and ``NOT_APPLICABLE`` rows never become set members.
    """
    return [
        row
        for row in facts
        if row.category in categories and row.availability == _PRESENT
    ]


def _parse_side(
    rows: Sequence[RepositoryFact],
) -> tuple[list[tuple[RepositoryFact, dict[str, Any]]], list[str]]:
    """Tier-1 parse one side's PRESENT rows (worker decision 4).

    Returns ``(usable (row, value) pairs, unusable fact keys)`` - a row
    whose ``value_json`` fails to parse or parses to a non-object is
    unusable: excluded from the signals, disclosed by the callers (never
    silently ignored).
    """
    usable: list[tuple[RepositoryFact, dict[str, Any]]] = []
    unusable: list[str] = []
    for row in rows:
        value = _parse_value_json(row.value_json)
        if value is None:
            unusable.append(row.fact_key)
        else:
            usable.append((row, value))
    return usable, unusable


def _parse_value_json(raw: str) -> dict[str, Any] | None:
    """The fact's persisted ``value_json`` parsed to a JSON object, else ``None``.

    A parse failure (invalid JSON) or a non-object parse (a JSON string /
    array / number - the fact value contract is a JSON object) both make the
    fact unusable: the caller excludes it from the signals and discloses it
    (the analysis.py:204 unparseable precedent - never silently ignored; the
    policy cannot log, so the explanation is the disclosure channel).
    """
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def _is_count(value: Any) -> bool:
    """True for a real int (bool rejected - ``isinstance(True, int)``)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _structure_side(
    rows: Sequence[RepositoryFact],
) -> tuple[set[str], int | None, int | None, list[str], list[str]]:
    """One side's structure payloads in a single tier-1 + tier-2 pass.

    Returns ``(paths, count, empty_count, truncated_keys, unusable_keys)``.
    Tier-2 shape discipline (worker decision 4): ``structure.symlinks``
    ``paths`` must be a list of str; ``structure.directories``
    ``count``/``empty_count`` must be ints - a malformed key makes the fact
    unusable (excluded + disclosed). ``count`` and ``empty_count`` are
    assigned together, so a non-None ``count`` implies a non-None
    ``empty_count``. Structure keys outside the two signal-consuming keys
    are ignored (production carries exactly those two).
    """
    paths: set[str] = set()
    count: int | None = None
    empty: int | None = None
    truncated: list[str] = []
    unusable: list[str] = []
    for row in rows:
        value = _parse_value_json(row.value_json)
        if value is None:
            unusable.append(row.fact_key)
            continue
        if row.fact_key == _STRUCTURE_SYMLINKS_FACT_KEY:
            raw_paths = value.get("paths")
            if not (
                isinstance(raw_paths, list)
                and all(isinstance(item, str) for item in raw_paths)
            ):
                unusable.append(row.fact_key)
                continue
            paths = set(raw_paths)
        elif row.fact_key == _STRUCTURE_DIRECTORIES_FACT_KEY:
            raw_count = value.get("count")
            raw_empty = value.get("empty_count")
            if not (_is_count(raw_count) and _is_count(raw_empty)):
                unusable.append(row.fact_key)
                continue
            count = raw_count
            empty = raw_empty
        else:
            continue
        if value.get("truncated") is True:
            truncated.append(row.fact_key)
    return paths, count, empty, truncated, unusable


# --- dependency package extraction (worker decision 5) ---------------------------


def _requirement_name(entry: str) -> str:
    """Normalize one PEP 508 requirement string to a package-name token.

    The leading ``[A-Za-z0-9._-]`` run is the name (``fastapi>=0.100`` ->
    ``fastapi``; ``Django[bcrypt]`` -> ``django``); an empty leading run
    falls back to the whole trimmed entry (e.g. a scoped npm name pasted
    into a list). PEP 503 normalization then collapses ``[-_.]+`` runs and
    lowercases.
    """
    name = _PEP508_NAME_RUN.match(entry).group(0)
    if not name:
        name = entry.strip()
    return _PEP503_SEPARATOR_RUN.sub("-", name).lower()


def _dependency_packages(value: dict[str, Any]) -> set[str]:
    """Best-effort declared-package names from one ``dependencies.*`` value.

    Type-driven over the known payload keys: list-shaped values hold PEP 508
    requirement strings (extracted + normalized); dict-shaped values hold
    npm names (keys, lowercased as-is). ``optional_dependencies`` (pyproject
    extras) is a dict of requirement lists and is included. Unknown or
    malformed shapes contribute zero packages without disclosure - the
    fact-key Jaccard signal is unaffected (recorded limitation).
    """
    packages: set[str] = set()
    for key in _DEP_PAYLOAD_KEYS:
        item = value.get(key)
        if isinstance(item, list):
            for entry in item:
                if isinstance(entry, str):
                    name = _requirement_name(entry)
                    if name:
                        packages.add(name)
        elif isinstance(item, dict):
            for name in item:
                if isinstance(name, str):
                    packages.add(name.lower())
    optional = value.get(_OPTIONAL_DEPENDENCIES_KEY)
    if isinstance(optional, dict):
        for group in optional.values():
            if isinstance(group, list):
                for entry in group:
                    if isinstance(entry, str):
                        name = _requirement_name(entry)
                        if name:
                            packages.add(name)
    return packages


# --- score computation (R-82.2 worker decision 1) ---------------------------------


def _score_from_ratios(ratios: list[Fraction]) -> int:
    """``round(100 x mean(ratios))`` as an exact half-up integer, 0-100.

    Exact rational arithmetic (``Fraction``) + ``floor(x + 1/2)``: Python
    ``round()`` is banker's rounding (``round(12.5) == 12``) and binary
    floats flip exact ``.5`` boundaries (measured: ``100 * (23/40)`` is
    57.49999999999999... -> 57, while the exact 57.5 must give 58). The
    0-100 range check is a defensive fast-fail (handoff (3)): the ratios are
    bounded by construction (Jaccard / min-max in [0, 1]), so the check is
    unreachable from the public API - a violation raises ValueError, never
    clamps. The empty-list guard is likewise defensive (callers skip before
    calling with no available signal).
    """
    if not ratios:
        raise ValueError("score computation requires at least one sub-signal")
    mean = sum(ratios, Fraction(0)) / len(ratios)
    score = floor(100 * mean + Fraction(1, 2))
    if not 0 <= score <= 100:
        raise ValueError(f"similarity score out of range: {score} (expected 0-100)")
    return score


# --- run anchor + evidence citation (R-82.3, handoff (4)) ------------------------


def _run_anchor(facts: Sequence[RepositoryFact]) -> UUID | None:
    """The side's fact-derived run id; ``None`` when the side carries no facts.

    Fast-fails when one side's facts span more than one run id (caller
    contract: one side = one run); the message quotes the received ids
    (rule-2 discipline). A ``None`` anchor (empty side) makes the side's
    evidence rows unattributable - ``_citable_evidence`` rejects them all.
    """
    ids = {row.analysis_run_id for row in facts}
    if len(ids) > 1:
        raise ValueError(f"comparison side facts span multiple runs: {sorted(ids)}")
    return next(iter(ids)) if ids else None


def _citation_priority(row: Evidence) -> tuple[int, timedelta, UUID]:
    """Citation priority order (R-82.3 ruling): coverage grounding first,
    then newest first, then id ascending (deterministic tie-break).

    ``datetime.max - collected_at`` inverts the timestamp into an ascending
    key (newest first); a missing ``collected_at`` (never in persisted form)
    sorts as oldest. The coverage-grounding identification reads the pinned
    issuance observation prefix (recorded limitation).
    """
    collected = row.collected_at or datetime.min
    inverted = datetime.max - collected
    coverage_rank = 0 if row.observation.startswith(_COVERAGE_GROUNDING_PREFIX) else 1
    return (coverage_rank, inverted, row.id)


def _citable_evidence(
    rows: Sequence[Evidence],
    anchor: UUID | None,
    categories: frozenset[str],
) -> tuple[list[Evidence], int, int]:
    """One side's citable evidence rows + the rejection counts.

    Returns ``(cited, run_attribution_rejected, repository_rejected)``.
    Filter order (recorded): category candidates -> run attribution (a
    missing anchor or a mismatched run id rejects - the row cannot be shown
    to belong to this side's run) -> repository consistency (the attributed
    rows pointing at more than one repository are all rejected - the
    attribution is untrustworthy; DATA_MODEL :85 / the ``issue_evidence``
    guard precedent) -> the ``VALID``-only filter (a policy filter, not an
    attribution anomaly - STALE/UNAVAILABLE are not counted as rejections)
    -> priority sort -> the per-run cap.
    """
    candidates = [row for row in rows if row.category in categories]
    if anchor is None:
        # No fact-derived run anchor: no row can be attributed to this side's
        # run - all rejected as unattributable (honest; the caller discloses).
        return [], len(candidates), 0
    run_matched = [row for row in candidates if row.analysis_run_id == anchor]
    run_rejected = len(candidates) - len(run_matched)
    repo_ids = {row.repository_id for row in run_matched}
    if len(repo_ids) > 1:
        # Untrustworthy attribution: the side's rows point at more than one
        # repository - none is safely citable (worker-recorded ruling).
        return [], run_rejected, len(run_matched)
    valid = [row for row in run_matched if row.validity_status == "VALID"]
    valid.sort(key=_citation_priority)
    return valid[:_CITATION_CAP_PER_RUN], run_rejected, 0


def _dimension_evidence(
    evidence_a: Sequence[Evidence],
    evidence_b: Sequence[Evidence],
    anchor_a: UUID | None,
    anchor_b: UUID | None,
    categories: frozenset[str],
) -> tuple[list[Evidence], list[Evidence], int, int]:
    """Both sides' citable rows + the summed rejection counts (one dimension)."""
    cited_a, run_rejected_a, repo_rejected_a = _citable_evidence(
        evidence_a, anchor_a, categories
    )
    cited_b, run_rejected_b, repo_rejected_b = _citable_evidence(
        evidence_b, anchor_b, categories
    )
    return (
        cited_a,
        cited_b,
        run_rejected_a + run_rejected_b,
        repo_rejected_a + repo_rejected_b,
    )


# --- explanation assembly (R-82.2 worker decision 8 - ASCII templates) -----------


def _score_line(score: int, available_count: int) -> str:
    return (
        f"Similarity {score}/100 - mean of {available_count} available "
        f"sub-signal(s), half-up rounded."
    )


def _disclosure_items(keys_a: list[str], keys_b: list[str]) -> list[str]:
    """Side-tagged deterministic disclosure list (``key (run A)`` / ``(run B)``)."""
    return [f"{key} (run A)" for key in sorted(keys_a)] + [
        f"{key} (run B)" for key in sorted(keys_b)
    ]


def _explanation_tail(
    *,
    truncated_a: list[str],
    truncated_b: list[str],
    unusable_a: list[str],
    unusable_b: list[str],
    cited_a: int,
    cited_b: int,
    run_rejected: int,
    repo_rejected: int,
) -> list[str]:
    """The evidence + honest-disclosure lines shared by both dimensions.

    The rejection clause appears only when rows were actually rejected
    (attribution anomalies - the VALID filter is a policy filter, not an
    anomaly); the truncation line discloses lower-bound counts; the
    unusable-values line discloses parse/shape exclusions (never silent).
    """
    lines = [
        f"Evidence: {cited_a + cited_b} cited (run A: {cited_a}, run B: {cited_b})."
    ]
    rejection_parts = []
    if run_rejected:
        rejection_parts.append(f"{run_rejected} run attribution")
    if repo_rejected:
        rejection_parts.append(f"{repo_rejected} repository inconsistency")
    if rejection_parts:
        lines[-1] += f" Rejected: {', '.join(rejection_parts)}."
    truncated = _disclosure_items(truncated_a, truncated_b)
    if truncated:
        lines.append(
            f"Scanner truncation (counts are lower bounds): {', '.join(truncated)}."
        )
    unusable = _disclosure_items(unusable_a, unusable_b)
    if unusable:
        lines.append(f"Unusable values (excluded from signals): {', '.join(unusable)}.")
    return lines


def _result(
    *,
    relation_type: str,
    score: int,
    signal_lines: list[str],
    fractions_count: int,
    tail: list[str],
    cited_a: list[Evidence],
    cited_b: list[Evidence],
    sub_signals: list[SubSignalReport],
) -> ComparisonDimensionResult:
    """Assemble one dimension result (validated type, sorted evidence ids)."""
    explanation = "\n".join(
        [
            _score_line(score, fractions_count),
            *signal_lines,
            *tail,
        ]
    )
    return ComparisonDimensionResult(
        relation_type=validate_relation_type(relation_type),
        score=score,
        explanation=explanation,
        evidence_ids=tuple(sorted(str(row.id) for row in [*cited_a, *cited_b])),
        sub_signals=tuple(sub_signals),
    )


# --- dimension 1: TECH_STACK_SIMILARITY (R-82.2, tasks 1+2) ----------------------


def _tech_stack_dimension(
    facts_a: Sequence[RepositoryFact],
    facts_b: Sequence[RepositoryFact],
    evidence_a: Sequence[Evidence],
    evidence_b: Sequence[Evidence],
    anchor_a: UUID | None,
    anchor_b: UUID | None,
) -> ComparisonDimensionResult | ComparisonSkip:
    """Tech-stack + dependency comparison (sub-signal mean, R-82.2).

    Sub-signal A: Jaccard over ``languages.*`` PRESENT fact-key sets.
    Sub-signal B: Jaccard over ``dependencies.*`` PRESENT fact-key sets; the
    reusable P8-4 signal (shared normalized package names) and the shared/
    differing package counts ride along (worker decision 5). Both signals
    unavailable -> skip (the row is not recorded).
    """
    present_a = _present_facts(facts_a, _TECH_STACK_CATEGORIES)
    present_b = _present_facts(facts_b, _TECH_STACK_CATEGORIES)
    if not present_a and not present_b:
        return ComparisonSkip(
            relation_type=_TECH_STACK_RELATION_TYPE,
            reason=SKIP_NO_PRESENT_FACTS,
        )

    cited_a, cited_b, run_rejected, repo_rejected = _dimension_evidence(
        evidence_a, evidence_b, anchor_a, anchor_b, _TECH_STACK_CATEGORIES
    )
    if not cited_a and not cited_b:
        return ComparisonSkip(
            relation_type=_TECH_STACK_RELATION_TYPE,
            reason=SKIP_NO_CITABLE_EVIDENCE,
        )

    usable_a, unusable_a = _parse_side(present_a)
    usable_b, unusable_b = _parse_side(present_b)
    if not usable_a and not usable_b:
        return ComparisonSkip(
            relation_type=_TECH_STACK_RELATION_TYPE,
            reason=SKIP_UNPARSEABLE_VALUES,
        )

    # Sub-signal A: languages (PRESENT fact keys - the PRESENT-only rule).
    lang_a = {
        row.fact_key.removeprefix(_LANGUAGE_FACT_KEY_PREFIX)
        for row, _ in usable_a
        if row.category == "languages"
    }
    lang_b = {
        row.fact_key.removeprefix(_LANGUAGE_FACT_KEY_PREFIX)
        for row, _ in usable_b
        if row.category == "languages"
    }
    # Sub-signal B: dependencies fact keys + best-effort package names.
    dep_keys_a = {row.fact_key for row, _ in usable_a if row.category == "dependencies"}
    dep_keys_b = {row.fact_key for row, _ in usable_b if row.category == "dependencies"}
    packages_a: set[str] = set()
    for row, value in usable_a:
        if row.category == "dependencies":
            packages_a |= _dependency_packages(value)
    packages_b: set[str] = set()
    for row, value in usable_b:
        if row.category == "dependencies":
            packages_b |= _dependency_packages(value)

    truncated_a = sorted(
        {row.fact_key for row, value in usable_a if value.get("truncated") is True}
    )
    truncated_b = sorted(
        {row.fact_key for row, value in usable_b if value.get("truncated") is True}
    )

    fractions: list[Fraction] = []
    sub_signals: list[SubSignalReport] = []
    signal_lines: list[str] = []

    if lang_a and lang_b:
        shared = sorted(lang_a & lang_b)
        union = lang_a | lang_b
        ratio = Fraction(len(shared), len(union))
        fractions.append(ratio)
        sub_signals.append(
            SubSignalReport(
                name="languages", ratio=float(ratio), shared_members=tuple(shared)
            )
        )
        names = ", ".join(shared) if shared else "none"
        signal_lines.append(
            f"Languages: {len(shared)} shared of {len(union)} union "
            f"(Jaccard {float(ratio):.2f}); shared: {names}."
        )
    if dep_keys_a and dep_keys_b:
        shared_keys = sorted(dep_keys_a & dep_keys_b)
        union_keys = dep_keys_a | dep_keys_b
        ratio = Fraction(len(shared_keys), len(union_keys))
        fractions.append(ratio)
        shared_packages = sorted(packages_a & packages_b)
        only_a = packages_a - packages_b
        only_b = packages_b - packages_a
        sub_signals.append(
            SubSignalReport(
                name="dependencies",
                ratio=float(ratio),
                shared_members=tuple(shared_packages),
            )
        )
        signal_lines.append(
            f"Dependencies: {len(shared_keys)} shared of {len(union_keys)} "
            f"manifest fact keys (Jaccard {float(ratio):.2f}); packages: "
            f"{len(shared_packages)} shared, {len(only_a)} only in run A, "
            f"{len(only_b)} only in run B (totals: {len(packages_a)}, "
            f"{len(packages_b)})."
        )

    if not fractions:
        return ComparisonSkip(
            relation_type=_TECH_STACK_RELATION_TYPE,
            reason=SKIP_NO_USABLE_SIGNALS,
        )

    score = _score_from_ratios(fractions)
    return _result(
        relation_type=_TECH_STACK_RELATION_TYPE,
        score=score,
        signal_lines=signal_lines,
        fractions_count=len(fractions),
        tail=_explanation_tail(
            truncated_a=truncated_a,
            truncated_b=truncated_b,
            unusable_a=unusable_a,
            unusable_b=unusable_b,
            cited_a=len(cited_a),
            cited_b=len(cited_b),
            run_rejected=run_rejected,
            repo_rejected=repo_rejected,
        ),
        cited_a=cited_a,
        cited_b=cited_b,
        sub_signals=sub_signals,
    )


# --- dimension 2: STRUCTURE_SIMILARITY (R-82.2, task 3) --------------------------


def _structure_dimension(
    facts_a: Sequence[RepositoryFact],
    facts_b: Sequence[RepositoryFact],
    evidence_a: Sequence[Evidence],
    evidence_b: Sequence[Evidence],
    anchor_a: UUID | None,
    anchor_b: UUID | None,
) -> ComparisonDimensionResult | ComparisonSkip:
    """Directory-structure comparison (sub-signal mean, R-82.2).

    Sub-signal A: Jaccard over ``structure.symlinks`` path sets (a signal
    only when both sides' paths are non-empty - an empty set is not a
    signal). Sub-signal B: the directory-profile scale ratio ``min/max``
    over ``structure.directories`` counts (a signal only when both counts
    are > 0). Tier-2 shape discipline (worker decision 4) applies to both
    facts. Both signals unavailable -> skip (the row is not recorded).
    """
    present_a = _present_facts(facts_a, _STRUCTURE_CATEGORIES)
    present_b = _present_facts(facts_b, _STRUCTURE_CATEGORIES)
    if not present_a and not present_b:
        return ComparisonSkip(
            relation_type=_STRUCTURE_RELATION_TYPE,
            reason=SKIP_NO_PRESENT_FACTS,
        )

    cited_a, cited_b, run_rejected, repo_rejected = _dimension_evidence(
        evidence_a, evidence_b, anchor_a, anchor_b, _STRUCTURE_CATEGORIES
    )
    if not cited_a and not cited_b:
        return ComparisonSkip(
            relation_type=_STRUCTURE_RELATION_TYPE,
            reason=SKIP_NO_CITABLE_EVIDENCE,
        )

    paths_a, count_a, empty_a, truncated_a, unusable_a = _structure_side(present_a)
    paths_b, count_b, empty_b, truncated_b, unusable_b = _structure_side(present_b)
    if (
        not paths_a
        and not paths_b
        and count_a is None
        and count_b is None
        and (unusable_a or unusable_b)
    ):
        # Every signal-consuming PRESENT structure fact was unusable
        # (tier-1 parse or tier-2 shape) - nothing could ground a signal.
        return ComparisonSkip(
            relation_type=_STRUCTURE_RELATION_TYPE,
            reason=SKIP_UNPARSEABLE_VALUES,
        )

    fractions: list[Fraction] = []
    sub_signals: list[SubSignalReport] = []
    signal_lines: list[str] = []

    if paths_a and paths_b:
        shared = sorted(paths_a & paths_b)
        union = paths_a | paths_b
        ratio = Fraction(len(shared), len(union))
        fractions.append(ratio)
        sub_signals.append(
            SubSignalReport(
                name="symlinks", ratio=float(ratio), shared_members=tuple(shared)
            )
        )
        signal_lines.append(
            f"Symlinks: {len(shared)} shared of {len(union)} union "
            f"(Jaccard {float(ratio):.2f}); paths: {len(paths_a)} in run A, "
            f"{len(paths_b)} in run B."
        )
    if count_a is not None and count_b is not None and count_a > 0 and count_b > 0:
        ratio = Fraction(min(count_a, count_b), max(count_a, count_b))
        fractions.append(ratio)
        sub_signals.append(
            SubSignalReport(name="directories", ratio=float(ratio), shared_members=())
        )
        signal_lines.append(
            f"Directories: counts {count_a} vs {count_b} "
            f"(ratio {float(ratio):.2f}); empty: {empty_a} vs {empty_b}."
        )

    if not fractions:
        return ComparisonSkip(
            relation_type=_STRUCTURE_RELATION_TYPE,
            reason=SKIP_NO_USABLE_SIGNALS,
        )

    score = _score_from_ratios(fractions)
    return _result(
        relation_type=_STRUCTURE_RELATION_TYPE,
        score=score,
        signal_lines=signal_lines,
        fractions_count=len(fractions),
        tail=_explanation_tail(
            truncated_a=truncated_a,
            truncated_b=truncated_b,
            unusable_a=unusable_a,
            unusable_b=unusable_b,
            cited_a=len(cited_a),
            cited_b=len(cited_b),
            run_rejected=run_rejected,
            repo_rejected=repo_rejected,
        ),
        cited_a=cited_a,
        cited_b=cited_b,
        sub_signals=sub_signals,
    )


# --- public entry point ----------------------------------------------------------


def compare_runs(
    facts_a: Sequence[RepositoryFact],
    facts_b: Sequence[RepositoryFact],
    evidence_a: Sequence[Evidence],
    evidence_b: Sequence[Evidence],
) -> tuple[list[ComparisonDimensionResult], list[ComparisonSkip]]:
    """Compare two runs' persisted fact + evidence rows (pure policy).

    Deterministic: the same input rows always produce the same outcome
    (sorted unions, pinned dimension order, fixed templates). No LLM call,
    no database access, no persistence, no logging (R-82.1 purity contract).

    Args:
        facts_a / facts_b: one side's ``RepositoryFact`` rows (persisted
            form; ``value_json`` is JSON text). All rows on one side must
            share a single ``analysis_run_id`` (ValueError otherwise -
            worker decision 6); an empty side is an honest no-data state,
            not an error.
        evidence_a / evidence_b: the corresponding side's ``Evidence`` rows
            (persisted form - server-side ids and ``collected_at`` set).

    Returns:
        ``(results, skips)`` - the computed dimensions (pinned order:
        TECH_STACK_SIMILARITY, then STRUCTURE_SIMILARITY) and the deferred
        dimensions (each with a pinned reason code). A dimension appears in
        exactly one list; a skip records no row (NULL/deferred is never 0).

    Raises:
        ValueError: a side's facts span multiple run ids (caller contract -
            worker decision 6). Insufficient information is **not** an
            error: it is a skip (honest deferral - worker decision 2).
    """
    anchor_a = _run_anchor(facts_a)
    anchor_b = _run_anchor(facts_b)
    results: list[ComparisonDimensionResult] = []
    skips: list[ComparisonSkip] = []
    for builder in (_tech_stack_dimension, _structure_dimension):
        outcome = builder(facts_a, facts_b, evidence_a, evidence_b, anchor_a, anchor_b)
        if isinstance(outcome, ComparisonSkip):
            skips.append(outcome)
        else:
            results.append(outcome)
    return results, skips


__all__ = [
    "SKIP_NO_CITABLE_EVIDENCE",
    "SKIP_NO_PRESENT_FACTS",
    "SKIP_NO_USABLE_SIGNALS",
    "SKIP_UNPARSEABLE_VALUES",
    "ComparisonDimensionResult",
    "ComparisonSkip",
    "SubSignalReport",
    "compare_runs",
]
