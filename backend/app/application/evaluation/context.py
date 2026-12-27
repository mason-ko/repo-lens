"""Evaluation context builder (Phase 5-2).

DEVELOPMENT_PLAN Phase 5 task 4. Turns repository metadata, the analysis
run, the collected static-analysis facts and the Evidence rows into the
*bounded-size structured JSON context* the LLM evaluates
(ARCHITECTURE.md section 6). This module is input-preparation
infrastructure only: the strict Pydantic output schema (task 6) and the
Evidence-ID reference validation (task 7) are later Phase 5 tasks.

Phase 6-2 addition: the ``criteria`` section carries the evaluation
profile vocabulary (``app.domain.evaluation.profile`` — PRD FR-05),
completing the ARCHITECTURE.md section 6 context input contract ("평가
기준 및 출력 스키마", :207). Existing sections, caps and ordering are
unchanged.

Coordinator Option A ruling (2026-12-27): the summaries are built strictly
from collected facts. Context fields that no Phase 3/4 analyzer collects are
*omitted* rather than invented (AGENTS.md — never invent a fact; missing
data is not a negative fact, PROJECT_CONTEXT 7.4 decision 3). Each omission
is recorded as a worker decision in the P5-2 implementer report.

Fact representation note: the design contract sketched ``facts: list[Fact]``
with a ``value`` field; the persisted domain model is ``RepositoryFact``
whose value lives in ``value_json`` (a JSON string written by ``upsert_fact``
via ``json.dumps``). This builder accepts ``RepositoryFact`` rows (what the
evaluation service loads from the database) and parses ``value_json``. The
server-written JSON is trusted; a parse failure is a data-integrity bug that
should surface, not be masked.

Security discipline (ARCHITECTURE.md section 10): the context carries
repository *metadata* and analyzer-generated *observation* summaries — never
raw source code or file content. The Evidence ``excerpt`` field (a file
excerpt) is deliberately excluded from the evidence section.
"""

import json
from collections.abc import Callable
from datetime import datetime
from typing import Any, Final

from app.application.evaluation.limits import MAX_EVIDENCE_ITEMS, MAX_FACTS_PER_CATEGORY
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.evaluation.profile import DEFAULT_PROFILE
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.analyzers.manifests import MANIFEST_DEFINITIONS

# --- pinned fact keys / literals ---------------------------------------------
# Restated here (rather than imported) so this module is a self-contained
# consumer of the Phase 3/4 fact vocabulary; the originals are pinned by the
# detector/orchestration tests, so a drift would fail those. Mirrors
# evidence_issuance's restatement precedent.
_PRESENT: Final = "PRESENT"
_ABSENT: Final = "ABSENT"

_STRUCTURE_DIRECTORIES_FACT_KEY: Final = "structure.directories"
_STRUCTURE_SYMLINKS_FACT_KEY: Final = "structure.symlinks"
_LANGUAGE_FACT_KEY_PREFIX: Final = "languages."
_SIZE_TOTAL_FILES_FACT_KEY: Final = "size.total_files"
_SIZE_TOTAL_BYTES_FACT_KEY: Final = "size.total_bytes"
_SIZE_BINARY_FILES_FACT_KEY: Final = "size.binary_files"
_SIZE_OVERSIZED_FILES_FACT_KEY: Final = "size.oversized_files"
_TESTING_FILES_FACT_KEY: Final = "testing.files"
_TESTING_DIRECTORIES_FACT_KEY: Final = "testing.directories"
_README_FACT_KEY: Final = "readme"
_LICENSE_FACT_KEY: Final = "license"
_CI_CONFIG_FACT_KEY: Final = "ci.config"
_GIT_COMMIT_COUNT_FACT_KEY: Final = "git.commit_count"
_GIT_RECENT_COMMITS_FACT_KEY: Final = "git.recent_commits"

# GitHub Actions workflow directory prefix (mirrors the ci analyzer's pinned
# constant); used to count workflows and identify the github provider.
_GITHUB_WORKFLOWS_PREFIX: Final = ".github/workflows/"

# CI config path -> provider name. Covers the ci analyzer's pinned
# CI_EXACT_PATHS vocabulary plus the GitHub Actions workflow prefix. This is
# grounded derivation (a fixed map over the collected ``ci.config`` paths),
# not an invented fact.
_CI_PROVIDER_BY_EXACT_PATH: Final[dict[str, str]] = {
    ".gitlab-ci.yml": "gitlab",
    "Jenkinsfile": "jenkins",
    ".circleci/config.yml": "circleci",
    "azure-pipelines.yml": "azure_pipelines",
    ".travis.yml": "travis",
    "bitbucket-pipelines.yml": "bitbucket",
}


def _iso(value: datetime | None) -> str | None:
    """ISO 8601 string for a naive-UTC timestamp; ``None`` stays ``None``."""
    return value.isoformat() if value is not None else None


def _fact_index(facts: list[RepositoryFact]) -> dict[tuple[str, str], RepositoryFact]:
    """``(category, fact_key) -> fact`` index.

    The ``(analysis_run_id, category, fact_key)`` unique constraint makes the
    keys disjoint within one run, so the index is lossless.
    """
    return {(fact.category, fact.fact_key): fact for fact in facts}


def _find(
    index: dict[tuple[str, str], RepositoryFact], category: str, fact_key: str
) -> RepositoryFact | None:
    return index.get((category, fact_key))


def _derive(fact: RepositoryFact | None, extract: Callable[[dict], Any]) -> Any:
    """Apply ``extract`` to a fact's parsed value when the fact is collected.

    Returns ``None`` for a missing fact or one whose availability is not a
    collected determination (``UNKNOWN`` / ``NOT_APPLICABLE``) — a collection
    failure or non-applicability is never turned into a negative fact
    (PROJECT_CONTEXT 7.4 decision 3). ``PRESENT`` and ``ABSENT`` facts both
    carry a meaningful value (``ABSENT`` is the definitive negative: count 0
    / empty paths), so ``extract`` runs for both.
    """
    if fact is None or fact.availability not in (_PRESENT, _ABSENT):
        return None
    return extract(json.loads(fact.value_json))


def _repository_section(repository: Repository) -> dict[str, Any]:
    """Repository metadata — only fields that exist on the ``Repository`` model.

    The design contract also listed ``language``, ``stars``, ``forks`` and
    ``open_issues``; none is a ``Repository`` column and the GitHub client
    never fetches them, so they are omitted (Option A — no invention).
    """
    return {
        "full_name": repository.full_name,
        "description": repository.description,
        "visibility": repository.visibility,
        "default_branch": repository.default_branch,
        "provider": repository.provider,
        "created_at": _iso(repository.created_at),
        "updated_at": _iso(repository.updated_at),
    }


def _analysis_section(analysis_run: AnalysisRun) -> dict[str, Any]:
    """Analysis-run provenance.

    ``commit_sha`` is nullable (PROJECT_CONTEXT 7.4 decision 11) and
    ``completed_at`` is null until the run finishes; both pass through as
    ``None`` rather than a fabricated value.
    """
    return {
        "commit_sha": analysis_run.commit_sha,
        "completed_at": _iso(analysis_run.completed_at),
        "analyzer_version": analysis_run.analyzer_version,
    }


def _criteria_section() -> list[dict[str, Any]]:
    """The evaluation criterion vocabulary (P6-2): ``{"id", "label"}`` rows.

    One row per ``DEFAULT_PROFILE`` criterion, in profile order (PRD FR-05
    1-10). The ARCHITECTURE.md section 6 context contract ("평가 기준 및
    출력 스키마", :207) requires the context to carry the evaluation
    criteria list; the fixed system prompt instructs the LLM to use
    exactly one of these ids per evaluation (rule-2 vocabulary — the
    server-side check lives in ``validation.py``, P6-2). The vocabulary is
    a product constant (``app.domain.evaluation.profile``), never
    repository input, so the section 10 discipline is unchanged.
    """
    return [
        {"id": spec.criterion_id, "label": spec.label}
        for spec in DEFAULT_PROFILE.criteria
    ]


def _evidence_section(evidence: list[Evidence]) -> list[dict[str, Any]]:
    """The Evidence list: ``id``-ascending, capped at ``MAX_EVIDENCE_ITEMS``.

    Only the contract fields are included (``id``, ``category``,
    ``source_type``, ``source_path``, ``observation``, ``locator``). The
    ``excerpt`` (a raw file excerpt) and ``content_hash`` are excluded — the
    context must not carry source code (ARCHITECTURE section 10). ``locator``
    is the model's ``locator_json``.
    """
    ordered = sorted(evidence, key=lambda item: item.id)
    return [
        {
            "id": str(item.id),
            "category": item.category,
            "source_type": item.source_type,
            "source_path": item.source_path,
            "observation": item.observation,
            "locator": item.locator_json,
        }
        for item in ordered[:MAX_EVIDENCE_ITEMS]
    ]


def _languages_mapping(facts: list[RepositoryFact]) -> tuple[dict[str, int], int]:
    """``(languages, extra_count)`` for the ``structure`` fold.

    One entry per ``PRESENT`` ``languages.<lang>`` fact (``files`` count).
    The mapping is the only summary structure that grows with
    repository-specific items, so it is capped at ``MAX_FACTS_PER_CATEGORY``
    — keeping the top entries by file count (descending, name as the
    deterministic tie-break); ``extra_count`` is the number of languages
    beyond the cap (0 when uncapped).
    """
    entries: list[tuple[str, int]] = []
    for fact in facts:
        if fact.category != "languages" or fact.availability != _PRESENT:
            continue
        language = fact.fact_key.removeprefix(_LANGUAGE_FACT_KEY_PREFIX)
        files = json.loads(fact.value_json).get("files")
        if isinstance(files, int):
            entries.append((language, files))
    entries.sort(key=lambda entry: (-entry[1], entry[0]))
    kept = entries[:MAX_FACTS_PER_CATEGORY]
    return dict(kept), len(entries) - len(kept)


def _structure_summary(
    index: dict[tuple[str, str], RepositoryFact], facts: list[RepositoryFact]
) -> dict[str, Any]:
    """``structure`` fold: the ``structure`` + ``languages`` + ``size`` categories.

    ``total_files``/``total_bytes``/``binary_files``/``oversized_files`` come
    from the ``size`` category and ``total_dirs``/``empty_dirs``/``symlinks``
    from ``structure``; ``languages`` folds the ``languages`` category (capped
    by ``MAX_FACTS_PER_CATEGORY``, with ``languages_extra_count`` for the rest).
    """
    languages, languages_extra = _languages_mapping(facts)
    return {
        "total_files": _derive(
            _find(index, "size", _SIZE_TOTAL_FILES_FACT_KEY), lambda v: v.get("count")
        ),
        "total_dirs": _derive(
            _find(index, "structure", _STRUCTURE_DIRECTORIES_FACT_KEY),
            lambda v: v.get("count"),
        ),
        "empty_dirs": _derive(
            _find(index, "structure", _STRUCTURE_DIRECTORIES_FACT_KEY),
            lambda v: v.get("empty_count"),
        ),
        "symlinks": _derive(
            _find(index, "structure", _STRUCTURE_SYMLINKS_FACT_KEY),
            lambda v: v.get("count"),
        ),
        "total_bytes": _derive(
            _find(index, "size", _SIZE_TOTAL_BYTES_FACT_KEY), lambda v: v.get("bytes")
        ),
        "binary_files": _derive(
            _find(index, "size", _SIZE_BINARY_FILES_FACT_KEY), lambda v: v.get("count")
        ),
        "oversized_files": _derive(
            _find(index, "size", _SIZE_OVERSIZED_FILES_FACT_KEY),
            lambda v: v.get("count"),
        ),
        "languages": languages,
        "languages_extra_count": languages_extra,
    }


def _dependencies_summary(
    index: dict[tuple[str, str], RepositoryFact], facts: list[RepositoryFact]
) -> dict[str, Any]:
    """``dependencies`` fold: the ``dependencies`` + ``manifest`` categories.

    One entry per ``PRESENT`` manifest fact (in the pinned
    ``MANIFEST_DEFINITIONS`` order): ``type`` is the manifest-type suffix,
    ``path`` the first matched manifest path, and ``dependency_count`` the
    paired dependency fact's ``total_count`` (the established derivation —
    ``evidence_issuance`` decision 5). An existence-only ecosystem (or any
    ``UNKNOWN`` dependency fact) has no ``total_count``, so its
    ``dependency_count`` is ``None``.

    ``total_dependencies`` is the exact sum only when every present manifest
    has a known count; otherwise ``None`` (a partial sum presented as a total
    would misread). With no present manifest it is ``0`` only when every
    manifest fact is definitively ``ABSENT``, else ``None``.
    """
    manifests: list[dict[str, Any]] = []
    for definition in MANIFEST_DEFINITIONS:
        manifest_fact = _find(index, "manifest", definition.manifest_fact_key)
        if manifest_fact is None or manifest_fact.availability != _PRESENT:
            continue
        paths = json.loads(manifest_fact.value_json).get("paths", [])
        dependency_fact = _find(index, "dependencies", definition.dependency_fact_key)
        if dependency_fact is not None and dependency_fact.availability == _PRESENT:
            dependency_count = json.loads(dependency_fact.value_json).get("total_count")
        else:
            dependency_count = None
        manifests.append(
            {
                "type": definition.manifest_fact_key.removeprefix("manifest."),
                "path": paths[0] if paths else None,
                "dependency_count": dependency_count,
            }
        )

    counts = [entry["dependency_count"] for entry in manifests]
    if manifests:
        total: int | None = sum(counts) if all(c is not None for c in counts) else None
    else:
        manifest_facts = [fact for fact in facts if fact.category == "manifest"]
        if manifest_facts and all(f.availability == _ABSENT for f in manifest_facts):
            total = 0
        else:
            total = None
    return {"manifests": manifests, "total_dependencies": total}


def _testing_summary(index: dict[tuple[str, str], RepositoryFact]) -> dict[str, Any]:
    """``testing`` category summary.

    ``test_frameworks`` (design contract) is omitted — no analyzer collects
    test frameworks (Option A). The counts and the bounded sample paths come
    from the ``testing.files`` / ``testing.directories`` facts.
    """
    files_fact = _find(index, "testing", _TESTING_FILES_FACT_KEY)
    directories_fact = _find(index, "testing", _TESTING_DIRECTORIES_FACT_KEY)
    return {
        "has_tests": _derive(files_fact, lambda v: v.get("count", 0) > 0),
        "test_file_count": _derive(files_fact, lambda v: v.get("count")),
        "test_dir_count": _derive(directories_fact, lambda v: v.get("count")),
        "sample_paths": _derive(files_fact, lambda v: v.get("sample_paths", [])),
    }


def _documentation_summary(
    index: dict[tuple[str, str], RepositoryFact],
) -> dict[str, Any]:
    """``documentation`` category summary.

    ``has_docs`` / ``doc_files`` (design contract) are omitted — the
    documentation analyzer detects only ``readme`` and ``license`` presence,
    with no docs-directory detection (Option A). ``has_license`` is included
    because the ``license`` fact is collected.
    """
    return {
        "has_readme": _derive(
            _find(index, "documentation", _README_FACT_KEY),
            lambda v: len(v.get("paths", [])) > 0,
        ),
        "has_license": _derive(
            _find(index, "documentation", _LICENSE_FACT_KEY),
            lambda v: len(v.get("paths", [])) > 0,
        ),
    }


def _provider_for_path(path: str) -> str | None:
    """The CI provider a collected config path belongs to (``None`` if unknown)."""
    if path.startswith(_GITHUB_WORKFLOWS_PREFIX):
        return "github"
    return _CI_PROVIDER_BY_EXACT_PATH.get(path)


def _ci_summary(index: dict[tuple[str, str], RepositoryFact]) -> dict[str, Any]:
    """``ci`` category summary, derived from the single ``ci.config`` fact.

    ``has_ci`` is the presence determination; ``ci_providers`` the distinct
    providers among the collected paths (grounded map, above); ``workflow_count``
    the number of GitHub Actions workflow paths. An ``UNKNOWN``/missing fact
    yields ``None`` for all three (never a fabricated negative).
    """
    ci_fact = _find(index, "ci", _CI_CONFIG_FACT_KEY)
    if ci_fact is None or ci_fact.availability not in (_PRESENT, _ABSENT):
        return {"has_ci": None, "ci_providers": None, "workflow_count": None}
    paths = json.loads(ci_fact.value_json).get("paths", [])
    providers = {
        provider
        for provider in (_provider_for_path(path) for path in paths)
        if provider is not None
    }
    return {
        "has_ci": len(paths) > 0,
        "ci_providers": sorted(providers),
        "workflow_count": sum(
            1 for path in paths if path.startswith(_GITHUB_WORKFLOWS_PREFIX)
        ),
    }


def _git_summary(index: dict[tuple[str, str], RepositoryFact]) -> dict[str, Any]:
    """``git`` category summary (the contract's ``git_history`` key).

    ``commit_count`` comes from the ``git.commit_count`` fact; ``last_commit``
    is the sha of the most recent collected commit (``git.recent_commits`` is
    ``git log`` output, newest first, so ``commits[0]`` is HEAD). ``first_commit``
    and ``contributors`` (design contract) are omitted — history collection is
    bounded to the 20 most recent commits (PROJECT_CONTEXT 7.4 decision 5) and
    the log format carries no author field, so neither is collectable (Option A).
    """
    commit_count = _derive(
        _find(index, "git", _GIT_COMMIT_COUNT_FACT_KEY), lambda v: v.get("count")
    )
    last_commit: str | None = None
    recent_fact = _find(index, "git", _GIT_RECENT_COMMITS_FACT_KEY)
    if recent_fact is not None and recent_fact.availability == _PRESENT:
        commits = json.loads(recent_fact.value_json).get("commits", [])
        if commits:
            last_commit = commits[0].get("sha")
    return {"commit_count": commit_count, "last_commit": last_commit}


def _facts_summary(
    index: dict[tuple[str, str], RepositoryFact], facts: list[RepositoryFact]
) -> dict[str, Any]:
    """The six-key ``facts_summary`` mapped from the nine real fact categories.

    ``structure`` <- structure + languages + size; ``dependencies`` <-
    dependencies + manifest; ``testing``, ``documentation``, ``ci`` and
    ``git`` map one-to-one (Coordinator Option A ruling).
    """
    return {
        "structure": _structure_summary(index, facts),
        "dependencies": _dependencies_summary(index, facts),
        "testing": _testing_summary(index),
        "documentation": _documentation_summary(index),
        "ci": _ci_summary(index),
        "git": _git_summary(index),
    }


def build_evaluation_context(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> dict[str, Any]:
    """Build the bounded structured JSON context for one evaluation.

    Args:
        repository: the repository row (metadata only — see
            :func:`_repository_section` for the omitted contract fields).
        analysis_run: the analysis run the facts/evidence belong to.
        facts: the run's ``RepositoryFact`` rows (``value_json`` is parsed).
        evidence: the run's ``Evidence`` rows.

    Returns:
        A dictionary with ``repository``, ``analysis``, ``criteria``,
        ``facts_summary``, ``evidence`` and ``limits`` blocks (design
        contract section 2; ``criteria`` added by P6-2 — the evaluation
        profile vocabulary the prompt instructs the LLM to choose from).

    Raises:
        ValueError: ``evidence`` is empty — an evaluation with no grounding
            evidence is not possible (design contract).
    """
    if not evidence:
        raise ValueError("cannot evaluate without evidence")
    index = _fact_index(facts)
    return {
        "repository": _repository_section(repository),
        "analysis": _analysis_section(analysis_run),
        "criteria": _criteria_section(),
        "facts_summary": _facts_summary(index, facts),
        "evidence": _evidence_section(evidence),
        "limits": {
            "max_evidence_items": MAX_EVIDENCE_ITEMS,
            "max_facts_per_category": MAX_FACTS_PER_CATEGORY,
        },
    }


__all__ = ["build_evaluation_context"]
