"""Evaluation context builder + prompt tests (Phase 5-2, P6-2 update).

Covers the design-contract test list (normal context shape, the P6-2
``criteria`` section, evidence cap, fact-summary structure, per-category
fact cap, empty-evidence rejection, ISO timestamps, message building, JSON
serializability, ``PROMPT_VERSION``, limit constants) plus the Option A
honesty invariants the Coordinator ruling requires: uncollected fields are
omitted (never invented), an ``UNKNOWN`` fact yields ``None`` (never a
fabricated negative), an ``ABSENT`` fact yields its definitive negative,
and the evidence section excludes the ``excerpt`` (no source code in the
context — ARCHITECTURE section 10).

Domain rows are constructed in memory (no database session): the builder is
a pure function over model attributes, and ``value_json`` is set exactly as
``upsert_fact`` writes it (``json.dumps`` of the value).
"""

import json
import uuid
from datetime import datetime

import pytest

from app.application.evaluation import (
    EVALUATION_SYSTEM_PROMPT,
    MAX_EVIDENCE_ITEMS,
    MAX_FACTS_PER_CATEGORY,
    PROMPT_VERSION,
    build_evaluation_context,
    build_evaluation_messages,
)
from app.application.evaluation.context import _CI_PROVIDER_BY_EXACT_PATH
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.evaluation.profile import DEFAULT_PROFILE
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.analyzers.ci import CI_EXACT_PATHS
from app.infrastructure.llm.models import ChatMessage

# A fixed 40-hex sha and ISO timestamps for deterministic assertions.
SHA_A = "a" * 40
SHA_B = "b" * 40
CREATED_AT = datetime(2026, 1, 1, 12, 0, 0)
UPDATED_AT = datetime(2026, 6, 15, 8, 30, 0)
COMPLETED_AT = datetime(2026, 7, 1, 9, 45, 30)


def make_repository(**overrides: object) -> Repository:
    """A repository row with the fields the builder reads."""
    fields: dict[str, object] = {
        "id": uuid.uuid4(),
        "provider": "github",
        "full_name": "octocat/hello-world",
        "description": "My first repository",
        "visibility": "public",
        "default_branch": "main",
        "created_at": CREATED_AT,
        "updated_at": UPDATED_AT,
    }
    fields.update(overrides)
    return Repository(**fields)  # type: ignore[arg-type]


def make_analysis_run(**overrides: object) -> AnalysisRun:
    """An analysis run with the fields the builder reads."""
    fields: dict[str, object] = {
        "id": uuid.uuid4(),
        "commit_sha": SHA_A,
        "completed_at": COMPLETED_AT,
        "analyzer_version": "1.0.0",
    }
    fields.update(overrides)
    return AnalysisRun(**fields)  # type: ignore[arg-type]


def make_fact(
    category: str,
    fact_key: str,
    value: dict,
    availability: str = "PRESENT",
    source_type: str = "STATIC_ANALYSIS",
) -> RepositoryFact:
    """One fact row; ``value_json`` is serialized exactly as ``upsert_fact``."""
    return RepositoryFact(
        id=uuid.uuid4(),
        analysis_run_id=uuid.uuid4(),
        category=category,
        fact_key=fact_key,
        value_json=json.dumps(value),
        availability=availability,
        source_type=source_type,
        collected_at=COMPLETED_AT,
    )


def make_evidence(**overrides: object) -> Evidence:
    """One evidence row with the fields the builder reads."""
    fields: dict[str, object] = {
        "id": uuid.uuid4(),
        "analysis_run_id": uuid.uuid4(),
        "repository_id": uuid.uuid4(),
        "category": "structure",
        "source_type": "STATIC_ANALYSIS",
        "source_path": None,
        "locator_json": None,
        "observation": "directories: 10 (empty: 2)",
        "excerpt": "raw source code that must NOT reach the context",
        "content_hash": None,
        "collected_at": COMPLETED_AT,
        "validity_status": "VALID",
    }
    fields.update(overrides)
    return Evidence(**fields)  # type: ignore[arg-type]


def make_full_facts() -> list[RepositoryFact]:
    """A realistic PRESENT fact set spanning the nine categories."""
    return [
        make_fact(
            "structure",
            "structure.directories",
            {"count": 10, "empty_count": 2, "truncated": False},
        ),
        make_fact(
            "structure",
            "structure.symlinks",
            {"count": 1, "paths": ["link"], "truncated": False},
        ),
        make_fact("size", "size.total_files", {"count": 42, "truncated": False}),
        make_fact("size", "size.total_bytes", {"bytes": 12345, "truncated": False}),
        make_fact("size", "size.binary_files", {"count": 3, "truncated": False}),
        make_fact("size", "size.oversized_files", {"count": 0, "truncated": False}),
        make_fact(
            "languages",
            "languages.python",
            {"files": 20, "code_bytes": 5000, "truncated": False},
        ),
        make_fact(
            "languages",
            "languages.javascript",
            {"files": 15, "code_bytes": 3000, "truncated": False},
        ),
        make_fact("manifest", "manifest.pyproject", {"paths": ["pyproject.toml"]}),
        make_fact(
            "dependencies",
            "dependencies.pyproject",
            {
                "dependencies": ["requests", "flask", "click"],
                "optional_dependencies": {},
                "total_count": 3,
                "truncated": False,
            },
            source_type="MANIFEST",
        ),
        make_fact(
            "testing",
            "testing.files",
            {"count": 5, "sample_paths": ["tests/test_a.py", "tests/test_b.py"]},
            source_type="FILE",
        ),
        make_fact(
            "testing",
            "testing.directories",
            {"count": 1, "sample_paths": ["tests"]},
            source_type="FILE",
        ),
        make_fact(
            "documentation", "readme", {"paths": ["README.md"]}, source_type="FILE"
        ),
        make_fact(
            "documentation", "license", {"paths": ["LICENSE"]}, source_type="FILE"
        ),
        make_fact(
            "ci",
            "ci.config",
            {"paths": [".github/workflows/ci.yml"]},
            source_type="FILE",
        ),
        make_fact("git", "git.commit_count", {"count": 10}, source_type="GIT_HISTORY"),
        make_fact(
            "git",
            "git.recent_commits",
            {
                "commits": [
                    {
                        "sha": SHA_A,
                        "date": "2026-07-01T09:00:00+00:00",
                        "subject": "head",
                    },
                    {
                        "sha": SHA_B,
                        "date": "2026-06-30T09:00:00+00:00",
                        "subject": "prev",
                    },
                ]
            },
            source_type="GIT_HISTORY",
        ),
    ]


def make_context(**overrides: object) -> dict:
    """Build a context from the full fixture set (overrides forwarded)."""
    repository = overrides.get("repository") or make_repository()
    analysis_run = overrides.get("analysis_run") or make_analysis_run()
    facts = overrides.get("facts")
    facts = make_full_facts() if facts is None else facts
    evidence = overrides.get("evidence")
    evidence = [make_evidence() for _ in range(3)] if evidence is None else evidence
    return build_evaluation_context(repository, analysis_run, facts, evidence)


# --- contract test 1: normal context shape -----------------------------------


def test_context_top_level_shape() -> None:
    context = make_context()
    assert set(context) == {
        "repository",
        "analysis",
        "criteria",
        "facts_summary",
        "evidence",
        "limits",
    }
    assert set(context["repository"]) == {
        "full_name",
        "description",
        "visibility",
        "default_branch",
        "provider",
        "created_at",
        "updated_at",
    }
    assert set(context["analysis"]) == {
        "commit_sha",
        "completed_at",
        "analyzer_version",
    }
    assert set(context["facts_summary"]) == {
        "structure",
        "dependencies",
        "testing",
        "documentation",
        "ci",
        "git",
    }
    assert isinstance(context["evidence"], list)
    assert context["evidence"]  # the fixture supplies three rows
    assert context["repository"]["full_name"] == "octocat/hello-world"
    assert context["analysis"]["analyzer_version"] == "1.0.0"


# --- P6-2: criteria section (evaluation profile vocabulary) -------------------


def test_criteria_section_matches_default_profile() -> None:
    # The criteria section carries the evaluation profile vocabulary
    # (PRD FR-05) in DEFAULT_PROFILE order — one {"id", "label"} row per
    # criterion. The literal spelling is pinned by test_evaluation_profile;
    # this test verifies the context wiring (order + content mirror the
    # profile) and the row shape.
    criteria = make_context()["criteria"]
    assert isinstance(criteria, list)
    assert len(criteria) == 10
    assert all(set(row) == {"id", "label"} for row in criteria)
    assert [row["id"] for row in criteria] == [
        spec.criterion_id for spec in DEFAULT_PROFILE.criteria
    ]
    assert [row["label"] for row in criteria] == [
        spec.label for spec in DEFAULT_PROFILE.criteria
    ]


# --- contract test 2: evidence size cap --------------------------------------


def test_evidence_capped_at_max_items_id_ascending() -> None:
    evidence = [make_evidence() for _ in range(100)]
    context = make_context(evidence=evidence)
    included = context["evidence"]
    assert len(included) == MAX_EVIDENCE_ITEMS
    expected_ids = [str(e.id) for e in sorted(evidence, key=lambda item: item.id)]
    assert [row["id"] for row in included] == expected_ids[:MAX_EVIDENCE_ITEMS]


def test_evidence_sorted_by_id_ascending() -> None:
    evidence = [make_evidence() for _ in range(5)]
    context = make_context(evidence=evidence)
    ids = [row["id"] for row in context["evidence"]]
    # fixed-format UUID strings sort lexicographically in UUID order
    assert ids == sorted(ids)


# --- contract test 3: fact-summary structure ---------------------------------


def test_facts_summary_fields_present() -> None:
    summary = make_context()["facts_summary"]
    structure = summary["structure"]
    assert structure["total_files"] == 42
    assert structure["total_dirs"] == 10
    assert structure["languages"] == {"python": 20, "javascript": 15}
    dependencies = summary["dependencies"]
    assert dependencies["manifests"] == [
        {"type": "pyproject", "path": "pyproject.toml", "dependency_count": 3}
    ]
    assert dependencies["total_dependencies"] == 3
    testing = summary["testing"]
    assert testing["has_tests"] is True
    assert testing["test_file_count"] == 5
    documentation = summary["documentation"]
    assert documentation["has_readme"] is True
    assert documentation["has_license"] is True
    ci = summary["ci"]
    assert ci["has_ci"] is True
    assert ci["ci_providers"] == ["github"]
    assert ci["workflow_count"] == 1
    git = summary["git"]
    assert git["commit_count"] == 10
    assert git["last_commit"] == SHA_A


# --- contract test 4: per-category fact cap ----------------------------------


def test_languages_capped_with_extra_count() -> None:
    facts = [
        make_fact(
            "languages",
            f"languages.lang{index}",
            {"files": 15 - index, "code_bytes": index, "truncated": False},
        )
        for index in range(15)
    ]
    structure = make_context(facts=facts)["facts_summary"]["structure"]
    languages = structure["languages"]
    assert len(languages) == MAX_FACTS_PER_CATEGORY
    assert structure["languages_extra_count"] == 15 - MAX_FACTS_PER_CATEGORY
    # the top entries by file count are kept (lang0 has the most files)
    assert languages["lang0"] == 15
    assert "lang14" not in languages


# --- contract test 5: empty evidence rejected --------------------------------


def test_empty_evidence_raises() -> None:
    with pytest.raises(ValueError, match="cannot evaluate without evidence"):
        build_evaluation_context(make_repository(), make_analysis_run(), [], [])


# --- contract test 6: ISO timestamps -----------------------------------------


def test_timestamps_are_iso_8601() -> None:
    context = make_context()
    for value in (
        context["repository"]["created_at"],
        context["repository"]["updated_at"],
        context["analysis"]["completed_at"],
    ):
        assert isinstance(value, str)
        datetime.fromisoformat(value)  # raises if not ISO 8601
    assert context["repository"]["created_at"] == CREATED_AT.isoformat()
    assert context["analysis"]["completed_at"] == COMPLETED_AT.isoformat()


# --- contract test 7: prompt message building --------------------------------


def test_build_evaluation_messages_system_and_user() -> None:
    context = make_context()
    messages = build_evaluation_messages(context)
    assert len(messages) == 2
    assert all(isinstance(message, ChatMessage) for message in messages)
    assert [message.role for message in messages] == ["system", "user"]
    # the system prompt is the fixed constant (no context reaches it); the
    # user message carries the context as data (the full_name appears in the
    # serialized JSON embedded in the template)
    assert messages[0].content == EVALUATION_SYSTEM_PROMPT
    assert "octocat/hello-world" in messages[1].content
    assert json.dumps(context) in messages[1].content


# --- contract test 8: JSON serializability -----------------------------------


def test_context_is_json_serializable() -> None:
    context = make_context()
    assert json.dumps(context)  # no circular references / non-serializable values


# --- contract test 9: PROMPT_VERSION -----------------------------------------


def test_prompt_version() -> None:
    assert PROMPT_VERSION == "eval-v2"


# --- contract test 10: limit constants ---------------------------------------


def test_limit_constants() -> None:
    assert MAX_EVIDENCE_ITEMS == 50
    assert MAX_FACTS_PER_CATEGORY == 10
    limits = make_context()["limits"]
    assert limits == {
        "max_evidence_items": MAX_EVIDENCE_ITEMS,
        "max_facts_per_category": MAX_FACTS_PER_CATEGORY,
    }


# --- Option A honesty invariants ---------------------------------------------


def test_repository_omits_uncollected_fields() -> None:
    repository = make_context()["repository"]
    for field in ("language", "stars", "forks", "open_issues"):
        assert field not in repository


def test_git_summary_omits_first_commit_and_contributors() -> None:
    git = make_context()["facts_summary"]["git"]
    assert set(git) == {"commit_count", "last_commit"}


def test_testing_omits_test_frameworks() -> None:
    testing = make_context()["facts_summary"]["testing"]
    assert "test_frameworks" not in testing


def test_documentation_omits_has_docs_and_doc_files() -> None:
    documentation = make_context()["facts_summary"]["documentation"]
    assert set(documentation) == {"has_readme", "has_license"}


def test_unknown_fact_yields_none_not_negative() -> None:
    # an UNKNOWN testing fact is a collection failure, never "no tests"
    facts = [
        make_fact(
            "testing",
            "testing.files",
            {"errors": [{"kind": "scan_truncated"}]},
            availability="UNKNOWN",
        )
    ]
    testing = make_context(facts=facts)["facts_summary"]["testing"]
    assert testing["has_tests"] is None
    assert testing["test_file_count"] is None


def test_absent_fact_yields_definitive_negative() -> None:
    # an ABSENT testing fact is definitive non-existence (7.4 decision 3)
    facts = [
        make_fact(
            "testing",
            "testing.files",
            {"count": 0, "sample_paths": []},
            availability="ABSENT",
        )
    ]
    testing = make_context(facts=facts)["facts_summary"]["testing"]
    assert testing["has_tests"] is False
    assert testing["test_file_count"] == 0


def test_nullable_commit_sha_passes_through() -> None:
    run = make_analysis_run(commit_sha=None, completed_at=None)
    analysis = build_evaluation_context(make_repository(), run, [], [make_evidence()])
    assert analysis["analysis"]["commit_sha"] is None
    assert analysis["analysis"]["completed_at"] is None


def test_evidence_section_excludes_excerpt() -> None:
    # no source code in the context: the excerpt field is never included
    evidence = [
        make_evidence(
            source_path="src/app.py", locator_json={"line_start": 1, "line_end": 2}
        )
    ]
    row = make_context(evidence=evidence)["evidence"][0]
    assert set(row) == {
        "id",
        "category",
        "source_type",
        "source_path",
        "observation",
        "locator",
    }
    assert row["locator"] == {"line_start": 1, "line_end": 2}
    assert "raw source code" not in json.dumps(make_context(evidence=evidence))


def test_existence_only_manifest_dependency_count_unknown() -> None:
    facts = [
        make_fact(
            "manifest", "manifest.go_mod", {"paths": ["go.mod"]}, source_type="MANIFEST"
        ),
        make_fact(
            "dependencies",
            "dependencies.go",
            {"reason": "ecosystem not in initial support scope"},
            availability="UNKNOWN",
            source_type="MANIFEST",
        ),
    ]
    dependencies = make_context(facts=facts)["facts_summary"]["dependencies"]
    assert dependencies["manifests"] == [
        {"type": "go_mod", "path": "go.mod", "dependency_count": None}
    ]
    assert dependencies["total_dependencies"] is None


def test_ci_providers_derived_from_collected_paths() -> None:
    facts = [
        make_fact(
            "ci",
            "ci.config",
            {"paths": [".github/workflows/ci.yml", ".gitlab-ci.yml", "Jenkinsfile"]},
            source_type="FILE",
        )
    ]
    ci = make_context(facts=facts)["facts_summary"]["ci"]
    assert ci["has_ci"] is True
    assert ci["ci_providers"] == ["github", "gitlab", "jenkins"]
    assert ci["workflow_count"] == 1


def test_ci_provider_map_covers_analyzer_vocabulary() -> None:
    # drift guard: the grounded provider map covers the ci analyzer's pinned
    # exact-path vocabulary (GitHub workflows are matched by prefix, not here)
    assert set(_CI_PROVIDER_BY_EXACT_PATH) == set(CI_EXACT_PATHS)
