"""Deterministic comparison policy tests (Phase 8-2, wave tasks 1-3).

Covers the R-82.4 scenario matrix for ``compare_runs``: dimension score
arithmetic (Jaccard shared/union, the min/max directory profile, the
sub-signal mean), the exact half-up rounding ruling (12.5 -> 13, the exact
57.5 boundary, the float-flip contrast, the banker's-rounding contrast),
the 0-100 range fast-fail, the PRESENT-only set rule (ABSENT/UNKNOWN/
NOT_APPLICABLE never join a set), the four skip reason codes verbatim
(``no_present_facts`` / ``no_citable_evidence`` / ``unparseable_values`` /
``no_usable_signals``) with the no-row-recorded partition, the NULL-is-not-
zero discipline (a computed zero-overlap result keeps score 0; a skip has
no result at all), truncated/unparseable honest disclosure, the evidence
citation rules (VALID filter, run/repository attribution rejection, the
per-run cap, the coverage-first/newest priority), package-name
normalization (PEP 503 lists vs lowercased npm keys), determinism, the
frozen struct shapes, the generated relation-type vocabulary, and the
input-contract fast-fails (multi-run side; empty input is an honest skip,
not a ValueError).

Pure module tests - no database, no LLM (the P6-3 policy-test convention):
the policy is a deterministic function over in-memory ``RepositoryFact`` /
``Evidence`` domain instances (persisted shape, no session). Private
helper imports follow the test_context_builder / test_decision_api
precedent.
"""

import json
import math
import uuid
from dataclasses import FrozenInstanceError
from datetime import datetime
from fractions import Fraction

import pytest

from app.application.comparison import (
    SKIP_NO_CITABLE_EVIDENCE,
    SKIP_NO_PRESENT_FACTS,
    SKIP_NO_USABLE_SIGNALS,
    SKIP_UNPARSEABLE_VALUES,
    ComparisonDimensionResult,
    ComparisonSkip,
    SubSignalReport,
    compare_runs,
)
from app.application.comparison.policy import _score_from_ratios
from app.domain.analysis.models import RepositoryFact
from app.domain.evidence.models import Evidence

# Fixed ids for in-memory rows (the policy reads them for attribution and
# citation only; the persisted shape requires the FK fields to be filled).
_RUN_A = uuid.UUID(int=1)
_RUN_B = uuid.UUID(int=2)
_REPO_A = uuid.UUID(int=10)
_REPO_B = uuid.UUID(int=11)

# The pinned generation vocabulary of this wave (R-82.1): PURPOSE_SIMILARITY
# is P8-3 LLM scope and POSSIBLE_DUPLICATE is a P8-4 derived rule - neither
# is ever produced here.
_GENERATED_TYPES = frozenset({"TECH_STACK_SIMILARITY", "STRUCTURE_SIMILARITY"})
_DEFERRED_TYPES = frozenset({"PURPOSE_SIMILARITY", "POSSIBLE_DUPLICATE"})


def _fact(
    run_id: uuid.UUID,
    category: str,
    fact_key: str,
    value: dict,
    availability: str = "PRESENT",
    source_type: str = "STATIC_ANALYSIS",
) -> RepositoryFact:
    """One in-memory RepositoryFact row (persisted shape, JSON value text)."""
    return RepositoryFact(
        analysis_run_id=run_id,
        category=category,
        fact_key=fact_key,
        value_json=json.dumps(value),
        availability=availability,
        source_type=source_type,
    )


def _fact_raw(
    run_id: uuid.UUID,
    category: str,
    fact_key: str,
    raw_value: str,
    availability: str = "PRESENT",
) -> RepositoryFact:
    """One fact row with a raw (possibly unparseable) ``value_json``."""
    return RepositoryFact(
        analysis_run_id=run_id,
        category=category,
        fact_key=fact_key,
        value_json=raw_value,
        availability=availability,
        source_type="STATIC_ANALYSIS",
    )


def _evidence(
    run_id: uuid.UUID,
    category: str,
    id_int: int,
    repository_id: uuid.UUID = _REPO_A,
    observation: str = "observation",
    validity: str = "VALID",
    collected_at: datetime | None = None,
) -> Evidence:
    """One in-memory Evidence row (persisted shape, explicit id)."""
    return Evidence(
        id=uuid.UUID(int=id_int),
        analysis_run_id=run_id,
        repository_id=repository_id,
        category=category,
        source_type="STATIC_ANALYSIS",
        observation=observation,
        validity_status=validity,
        collected_at=collected_at,
    )


def _lang_fact(
    run_id: uuid.UUID, language: str, *, truncated: bool = False, **kwargs
) -> RepositoryFact:
    """One ``languages.<lang>`` PRESENT fact (analyzer value shape)."""
    return _fact(
        run_id,
        "languages",
        f"languages.{language}",
        {"files": 1, "code_bytes": 10, "truncated": truncated},
        **kwargs,
    )


def _dep_fact(
    run_id: uuid.UUID, ecosystem: str, packages: list[str], *, truncated: bool = False
) -> RepositoryFact:
    """One ``dependencies.<ecosystem>`` PRESENT fact (pyproject shape)."""
    return _fact(
        run_id,
        "dependencies",
        f"dependencies.{ecosystem}",
        {
            "dependencies": packages,
            "total_count": len(packages),
            "truncated": truncated,
        },
    )


def _symlinks_fact(
    run_id: uuid.UUID, paths: list[str], *, truncated: bool = False
) -> RepositoryFact:
    """One ``structure.symlinks`` PRESENT fact (analyzer value shape)."""
    return _fact(
        run_id,
        "structure",
        "structure.symlinks",
        {"count": len(paths), "paths": paths, "truncated": truncated},
    )


def _directories_fact(
    run_id: uuid.UUID, count: int, empty: int, *, truncated: bool = False
) -> RepositoryFact:
    """One ``structure.directories`` PRESENT fact (analyzer value shape)."""
    return _fact(
        run_id,
        "structure",
        "structure.directories",
        {"count": count, "empty_count": empty, "truncated": truncated},
    )


def _tech_facts_a() -> list[RepositoryFact]:
    """A standard run-A tech-stack side: python+go languages, one pyproject."""
    return [
        _lang_fact(_RUN_A, "python"),
        _lang_fact(_RUN_A, "go"),
        _dep_fact(_RUN_A, "pyproject", ["fastapi>=1.0"]),
    ]


def _tech_evidence() -> tuple[list[Evidence], list[Evidence]]:
    """Citable evidence for both dimensions on both sides (ids 11-13 / 21-23)."""
    return (
        [
            _evidence(_RUN_A, "languages", 11),
            _evidence(_RUN_A, "dependencies", 12),
            _evidence(_RUN_A, "structure", 13),
        ],
        [
            _evidence(_RUN_B, "languages", 21),
            _evidence(_RUN_B, "dependencies", 22),
            _evidence(_RUN_B, "structure", 23),
        ],
    )


def _compare(
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
) -> tuple[dict[str, ComparisonDimensionResult], dict[str, ComparisonSkip]]:
    """``compare_runs`` keyed by relation type (skip codes stay verbatim)."""
    results, skips = compare_runs(facts_a, facts_b, evidence_a, evidence_b)
    return (
        {result.relation_type: result for result in results},
        {skip.relation_type: skip for skip in skips},
    )


# --- dimension 1 arithmetic (R-82.2 TECH_STACK) -----------------------------------


def test_identical_stacks_score_100() -> None:
    # Identical language sets and identical manifest fact keys -> both
    # sub-signals at Jaccard 1 -> mean 1 -> 100. Package names normalize
    # (fastapi>=1.0 / fastapi==1.0 -> "fastapi").
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _lang_fact(_RUN_B, "go"),
        _dep_fact(_RUN_B, "pyproject", ["fastapi==1.0"]),
        _symlinks_fact(_RUN_B, ["a"]),
        _directories_fact(_RUN_B, 100, 10),
    ]
    facts_a = [
        *_tech_facts_a(),
        _symlinks_fact(_RUN_A, ["a"]),
        _directories_fact(_RUN_A, 100, 10),
    ]
    evidence_a, evidence_b = _tech_evidence()
    by_type, skips = _compare(facts_a, facts_b, evidence_a, evidence_b)
    # Both dimensions compute (identical structure facts too) -> no skips.
    assert skips == {}
    tech = by_type["TECH_STACK_SIMILARITY"]
    assert tech.score == 100
    assert [signal.name for signal in tech.sub_signals] == ["languages", "dependencies"]
    assert tech.sub_signals[0].shared_members == ("go", "python")
    assert tech.sub_signals[1].shared_members == ("fastapi",)
    assert "Languages: 2 shared of 2 union (Jaccard 1.00)" in tech.explanation


def test_tech_stack_mean_of_two_signals() -> None:
    # Languages 1/2 + dependencies 0/2 -> mean 1/4 -> 25. The dependencies
    # line reports the shared/differing package counts (FR-08-style
    # honesty: counts in the explanation, names in the struct).
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _dep_fact(_RUN_B, "requirements", ["flask==2.0"]),
    ]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(_tech_facts_a(), facts_b, evidence_a, evidence_b)
    tech = by_type["TECH_STACK_SIMILARITY"]
    assert tech.score == 25
    assert (
        "Dependencies: 0 shared of 2 manifest fact keys (Jaccard 0.00); "
        "packages: 0 shared, 1 only in run A, 1 only in run B (totals: 1, 1)."
        in tech.explanation
    )


def test_single_available_signal_stands_alone() -> None:
    # No dependencies facts on either side -> the languages signal stands
    # alone (the ruling: one available signal scores the dimension).
    facts_a = [_lang_fact(_RUN_A, "python"), _lang_fact(_RUN_A, "go")]
    facts_b = [_lang_fact(_RUN_B, "python")]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    tech = by_type["TECH_STACK_SIMILARITY"]
    assert tech.score == 50
    assert [signal.name for signal in tech.sub_signals] == ["languages"]
    assert "mean of 1 available sub-signal(s)" in tech.explanation


def test_half_up_rounding_through_public_api() -> None:
    # 1 shared of 8 union -> Jaccard 1/8 -> 12.5 -> half-up 13. Python
    # round() (banker's) would give 12 - the ruling pins half-up.
    facts_a = [_lang_fact(_RUN_A, f"lang{index}") for index in range(8)]
    facts_b = [_lang_fact(_RUN_B, "lang7")]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    assert by_type["TECH_STACK_SIMILARITY"].score == 13


@pytest.mark.parametrize(
    ("ratio", "expected"),
    [
        (Fraction(1, 8), 13),  # 12.5 half-up (banker's would give 12)
        (Fraction(23, 40), 58),  # exact 57.5 - the float path gives 57
        (Fraction(3, 8), 38),  # 37.5
        (Fraction(1, 3), 33),  # 33.33...
        (Fraction(0, 5), 0),
        (Fraction(5, 5), 100),
        ([Fraction(1, 3), Fraction(1, 2)], 42),  # mean 5/12 -> 41.67
    ],
)
def test_score_rounding_boundaries(ratio, expected) -> None:
    ratios = ratio if isinstance(ratio, list) else [ratio]
    assert _score_from_ratios(ratios) == expected


def test_bankers_and_float_contrasts() -> None:
    # The ruling's empirical basis (worker decision 1): round() is
    # half-to-even, and binary floats flip the exact .5 boundary.
    assert round(12.5) == 12  # banker's - the policy must not use it
    assert math.floor(100 * (23 / 40) + 0.5) == 57  # float path is wrong
    assert _score_from_ratios([Fraction(1, 8)]) == 13
    assert _score_from_ratios([Fraction(23, 40)]) == 58


def test_score_range_fast_fail() -> None:
    # Handoff (3): the 0-100 range is validated with a ValueError
    # fast-fail - never clamped. Unreachable from the public API (the
    # ratios are bounded), so the injection goes through the helper.
    with pytest.raises(ValueError, match="out of range"):
        _score_from_ratios([Fraction(2)])
    with pytest.raises(ValueError, match="out of range"):
        _score_from_ratios([Fraction(-1, 2)])
    with pytest.raises(ValueError, match="at least one sub-signal"):
        _score_from_ratios([])


# --- dimension 2 arithmetic (R-82.2 STRUCTURE) ------------------------------------


def test_structure_identical_score_100() -> None:
    facts_a = [
        _symlinks_fact(_RUN_A, ["a", "b"]),
        _directories_fact(_RUN_A, 100, 10),
    ]
    facts_b = [
        _symlinks_fact(_RUN_B, ["b", "a"]),
        _directories_fact(_RUN_B, 100, 10),
    ]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    structure = by_type["STRUCTURE_SIMILARITY"]
    assert structure.score == 100
    assert [signal.name for signal in structure.sub_signals] == [
        "symlinks",
        "directories",
    ]
    # A counts signal carries no members (worker decision 7).
    assert structure.sub_signals[1].shared_members == ()


def test_structure_mean_of_two_signals() -> None:
    # Symlinks 1/3 + directories min/max 120/240 = 1/2 -> mean 5/12 -> 42.
    facts_a = [
        _symlinks_fact(_RUN_A, ["a", "b"]),
        _directories_fact(_RUN_A, 120, 15),
    ]
    facts_b = [
        _symlinks_fact(_RUN_B, ["b", "c"]),
        _directories_fact(_RUN_B, 240, 30),
    ]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    structure = by_type["STRUCTURE_SIMILARITY"]
    assert structure.score == 42
    assert "Directories: counts 120 vs 240 (ratio 0.50); empty: 15 vs 30." in (
        structure.explanation
    )


def test_structure_directories_ratio_is_min_over_max() -> None:
    # The ruling's scale ratio is symmetric: 200 vs 120 and 120 vs 200
    # give the same 0.60.
    evidence_a, evidence_b = _tech_evidence()
    facts_a = [_directories_fact(_RUN_A, 200, 20)]
    facts_b = [_directories_fact(_RUN_B, 120, 12)]
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    assert by_type["STRUCTURE_SIMILARITY"].score == 60
    facts_a = [_directories_fact(_RUN_A, 120, 12)]
    facts_b = [_directories_fact(_RUN_B, 200, 20)]
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    assert by_type["STRUCTURE_SIMILARITY"].score == 60


# --- the PRESENT-only set rule (R-82.2) -------------------------------------------


def test_present_only_set_rule() -> None:
    # Only PRESENT facts join a set: ABSENT (definite absence) is not a
    # stack member, UNKNOWN is uncertainty, NOT_APPLICABLE is non-collection
    # (missing data is not a negative fact). Run A: python PRESENT + go
    # ABSENT + rust UNKNOWN + c NOT_APPLICABLE; run B: python PRESENT + go
    # UNKNOWN -> both sets are {python} -> Jaccard 1 -> 100. If any other
    # availability joined, the score would differ.
    facts_a = [
        _lang_fact(_RUN_A, "python"),
        _lang_fact(_RUN_A, "go", availability="ABSENT"),
        _lang_fact(_RUN_A, "rust", availability="UNKNOWN"),
        _lang_fact(_RUN_A, "c", availability="NOT_APPLICABLE"),
    ]
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _lang_fact(_RUN_B, "go", availability="UNKNOWN"),
    ]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    assert by_type["TECH_STACK_SIMILARITY"].score == 100


# --- the skip taxonomy (R-82.2 worker decision 2 - verbatim reason codes) ---------


def test_skip_no_present_facts() -> None:
    # No PRESENT fact in the dimension's categories on either run -> skip
    # (the row is not recorded - the honest deferral state). ABSENT and
    # UNKNOWN rows do not count as present facts.
    facts_a = [_lang_fact(_RUN_A, "python", availability="ABSENT")]
    facts_b = [_lang_fact(_RUN_B, "go", availability="UNKNOWN")]
    evidence_a, evidence_b = _tech_evidence()
    results, skips = compare_runs(facts_a, facts_b, evidence_a, evidence_b)
    assert results == []
    assert {skip.relation_type: skip.reason for skip in skips} == {
        "TECH_STACK_SIMILARITY": SKIP_NO_PRESENT_FACTS,
        "STRUCTURE_SIMILARITY": SKIP_NO_PRESENT_FACTS,
    }
    # The reason strings are the pinned vocabulary, verbatim.
    assert SKIP_NO_PRESENT_FACTS == "no_present_facts"


def test_skip_no_citable_evidence() -> None:
    # PRESENT facts exist but zero citable evidence rows across both runs
    # -> skip (an evidence-less claim is an FR-08 violation). Two
    # constructions: no rows at all, and rows that are all STALE (the
    # VALID-only filter leaves nothing citable).
    facts_a = _tech_facts_a()
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _lang_fact(_RUN_B, "go"),
        _dep_fact(_RUN_B, "pyproject", ["fastapi==1.0"]),
    ]
    _, skips_empty = _compare(facts_a, facts_b, [], [])
    assert skips_empty["TECH_STACK_SIMILARITY"].reason == SKIP_NO_CITABLE_EVIDENCE
    stale_a = [
        _evidence(_RUN_A, "languages", 11, validity="STALE"),
        _evidence(_RUN_A, "dependencies", 12, validity="UNAVAILABLE"),
    ]
    stale_b = [_evidence(_RUN_B, "languages", 21, validity="STALE")]
    _, skips_stale = _compare(facts_a, facts_b, stale_a, stale_b)
    assert skips_stale["TECH_STACK_SIMILARITY"].reason == SKIP_NO_CITABLE_EVIDENCE
    assert SKIP_NO_CITABLE_EVIDENCE == "no_citable_evidence"


def test_skip_no_usable_signals_tech() -> None:
    # Facts exist and evidence is citable, but no sub-signal is
    # structurally available: run B's only language fact is ABSENT (its
    # set is empty - worker decision 3) and there are no dependencies
    # facts -> both signals unavailable -> skip.
    facts_a = [_lang_fact(_RUN_A, "python")]
    facts_b = [_lang_fact(_RUN_B, "python", availability="ABSENT")]
    evidence_a, evidence_b = _tech_evidence()
    results_by_type, skips_by_type = _compare(facts_a, facts_b, evidence_a, evidence_b)
    assert skips_by_type["TECH_STACK_SIMILARITY"].reason == SKIP_NO_USABLE_SIGNALS
    assert SKIP_NO_USABLE_SIGNALS == "no_usable_signals"
    # The empty-side rule is not a zero-overlap result: no result exists.
    assert "TECH_STACK_SIMILARITY" not in results_by_type


def test_skip_no_usable_signals_structure() -> None:
    # Structure facts exist and are usable, but both signals are
    # structurally unavailable: empty symlink paths on both sides (an
    # empty set is not a signal) and zero directory counts on both sides.
    facts_a = [
        _symlinks_fact(_RUN_A, []),
        _directories_fact(_RUN_A, 0, 0),
    ]
    facts_b = [
        _symlinks_fact(_RUN_B, []),
        _directories_fact(_RUN_B, 0, 0),
    ]
    evidence_a, evidence_b = _tech_evidence()
    _, skips_by_type = _compare(facts_a, facts_b, evidence_a, evidence_b)
    assert skips_by_type["STRUCTURE_SIMILARITY"].reason == SKIP_NO_USABLE_SIGNALS


def test_skip_unparseable_values() -> None:
    # At least one PRESENT fact existed but none is usable (value_json
    # fails to parse) -> skip. Never silently ignored.
    facts_a = [_fact_raw(_RUN_A, "languages", "languages.python", "not json{")]
    facts_b = [_fact_raw(_RUN_B, "languages", "languages.python", '{"broken": ')]
    evidence_a, evidence_b = _tech_evidence()
    _, skips_by_type = _compare(facts_a, facts_b, evidence_a, evidence_b)
    assert skips_by_type["TECH_STACK_SIMILARITY"].reason == SKIP_UNPARSEABLE_VALUES
    assert SKIP_UNPARSEABLE_VALUES == "unparseable_values"


@pytest.mark.parametrize(
    "raw_value",
    [
        "not json",
        '"a string"',  # parses, but not a JSON object
        "[1, 2]",  # parses, but not a JSON object
        "null",  # parses, but not a JSON object
        "42",  # parses, but not a JSON object
        '{"truncated": ',  # truncated object text
    ],
)
def test_unparseable_value_shapes(raw_value: str) -> None:
    # The parse-failure rule covers invalid JSON and non-object parses
    # alike (the fact value contract is a JSON object - worker decision 4).
    facts_a = [_fact_raw(_RUN_A, "languages", "languages.python", raw_value)]
    facts_b = [_fact_raw(_RUN_B, "languages", "languages.python", raw_value)]
    evidence_a, evidence_b = _tech_evidence()
    _, skips_by_type = _compare(facts_a, facts_b, evidence_a, evidence_b)
    assert skips_by_type["TECH_STACK_SIMILARITY"].reason == SKIP_UNPARSEABLE_VALUES


def test_results_and_skips_partition_dimensions() -> None:
    # A dimension appears in exactly one list; the skipped dimension has
    # no result object anywhere (NULL/deferred is never a zero score -
    # the P7-6 discipline). Tech-stack computes; structure has no facts.
    evidence_a, evidence_b = _tech_evidence()
    results, skips = compare_runs(
        _tech_facts_a(),
        [
            _lang_fact(_RUN_B, "python"),
            _lang_fact(_RUN_B, "go"),
            _dep_fact(_RUN_B, "pyproject", ["fastapi==1.0"]),
        ],
        evidence_a,
        evidence_b,
    )
    assert [result.relation_type for result in results] == ["TECH_STACK_SIMILARITY"]
    assert [skip.relation_type for skip in skips] == ["STRUCTURE_SIMILARITY"]
    assert skips[0].reason == SKIP_NO_PRESENT_FACTS
    # Pinned dimension order: TECH_STACK first, STRUCTURE second.
    assert len(results) + len(skips) == 2


def test_zero_overlap_scores_zero_not_skip() -> None:
    # The NULL-is-not-zero discipline: a computed zero-overlap comparison
    # keeps a result with score 0 (the overlap was measured), while a
    # skip has no result at all. Languages {python} vs {go}, single signal.
    facts_a = [_lang_fact(_RUN_A, "python")]
    facts_b = [_lang_fact(_RUN_B, "go")]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    tech = by_type["TECH_STACK_SIMILARITY"]
    assert isinstance(tech, ComparisonDimensionResult)
    assert tech.score == 0
    assert tech.sub_signals[0].shared_members == ()


# --- honest disclosure (R-82.2 common rules) --------------------------------------


def test_truncated_disclosed_in_explanation() -> None:
    # The truncated flag never alters the ratio (set membership is
    # binary) but is disclosed: a truncated scan makes counts lower
    # bounds. Both sides have {python} -> score stays 100.
    facts_a = [_lang_fact(_RUN_A, "python", truncated=True)]
    facts_b = [_lang_fact(_RUN_B, "python")]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    tech = by_type["TECH_STACK_SIMILARITY"]
    assert tech.score == 100
    assert (
        "Scanner truncation (counts are lower bounds): languages.python (run A)."
        in tech.explanation
    )


def test_unparseable_partial_disclosed_and_excluded() -> None:
    # One unusable fact among usable ones: the dimension still computes,
    # the broken fact is excluded from the sets, and the exclusion is
    # disclosed (never silently ignored - the analysis.py:204 precedent).
    facts_a = [
        _lang_fact(_RUN_A, "python"),
        _fact_raw(_RUN_A, "languages", "languages.broken", "oops"),
    ]
    facts_b = [_lang_fact(_RUN_B, "python")]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    tech = by_type["TECH_STACK_SIMILARITY"]
    assert tech.score == 100  # {python} vs {python} - the broken fact excluded
    assert (
        "Unusable values (excluded from signals): languages.broken (run A)."
        in tech.explanation
    )


def test_structure_tier2_shape_unusable() -> None:
    # Tier-2 shape discipline: a parsed dict whose signal-relevant key is
    # malformed (paths not a list of str) makes the fact unusable - the
    # symlinks signal loses run A's side, the directories signal still
    # computes, and the exclusion is disclosed.
    facts_a = [
        _fact(
            _RUN_A,
            "structure",
            "structure.symlinks",
            {"count": 1, "paths": "nope", "truncated": False},
        ),
        _directories_fact(_RUN_A, 100, 10),
    ]
    facts_b = [
        _symlinks_fact(_RUN_B, ["a"]),
        _directories_fact(_RUN_B, 100, 10),
    ]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    structure = by_type["STRUCTURE_SIMILARITY"]
    assert structure.score == 100  # directories 100 vs 100 -> ratio 1
    assert [signal.name for signal in structure.sub_signals] == ["directories"]
    assert (
        "Unusable values (excluded from signals): structure.symlinks (run A)."
        in structure.explanation
    )


# --- evidence citation (R-82.3, handoff (4)) --------------------------------------


def test_evidence_run_mismatch_rejected() -> None:
    # A side-A evidence row carrying run B's id cannot be shown to belong
    # to this side's run -> rejected (run attribution), excluded from the
    # citation, and the rejection is disclosed. The VALID run-A row and
    # both run-B rows are still cited.
    facts_a = _tech_facts_a()
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _lang_fact(_RUN_B, "go"),
        _dep_fact(_RUN_B, "pyproject", ["fastapi==1.0"]),
    ]
    evidence_a = [
        _evidence(_RUN_A, "languages", 11),
        _evidence(_RUN_B, "languages", 12),  # wrong run for side A
    ]
    evidence_b = [_evidence(_RUN_B, "languages", 21)]
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    tech = by_type["TECH_STACK_SIMILARITY"]
    cited = {str(uuid.UUID(int=n)) for n in (11, 21)}
    assert set(tech.evidence_ids) == cited
    assert "Rejected: 1 run attribution." in tech.explanation


def test_evidence_repository_inconsistency_rejects_side() -> None:
    # The side's attributed rows point at two repositories -> the
    # attribution is untrustworthy and the whole side is rejected
    # (repository inconsistency); run B's consistent side is still cited.
    facts_a = _tech_facts_a()
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _lang_fact(_RUN_B, "go"),
        _dep_fact(_RUN_B, "pyproject", ["fastapi==1.0"]),
    ]
    evidence_a = [
        _evidence(_RUN_A, "languages", 11),
        _evidence(_RUN_A, "languages", 12, repository_id=_REPO_B),
    ]
    evidence_b = [_evidence(_RUN_B, "languages", 21)]
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    tech = by_type["TECH_STACK_SIMILARITY"]
    assert set(tech.evidence_ids) == {str(uuid.UUID(int=21))}
    assert "Rejected: 2 repository inconsistency." in tech.explanation


def test_validity_filter_stale_excluded_silently() -> None:
    # STALE/UNAVAILABLE rows are a policy filter (the ruling), not an
    # attribution anomaly: excluded from the citation, not counted as a
    # rejection, and no rejection clause in the explanation.
    facts_a = _tech_facts_a()
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _lang_fact(_RUN_B, "go"),
        _dep_fact(_RUN_B, "pyproject", ["fastapi==1.0"]),
    ]
    evidence_a = [
        _evidence(_RUN_A, "languages", 11),
        _evidence(_RUN_A, "languages", 13, validity="STALE"),
    ]
    evidence_b = [_evidence(_RUN_B, "languages", 21)]
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    tech = by_type["TECH_STACK_SIMILARITY"]
    assert set(tech.evidence_ids) == {str(uuid.UUID(int=11)), str(uuid.UUID(int=21))}
    assert "Rejected" not in tech.explanation


def test_citation_cap_per_run() -> None:
    # The per-run cap (20) bounds the citation: 25 rows per run -> at
    # most 20 cited per run (40 total). Run A ids 1000-1024, run B
    # ids 2000-2024 (the UUID ints identify the side).
    facts_a = [
        _symlinks_fact(_RUN_A, ["a"]),
        _directories_fact(_RUN_A, 100, 10),
    ]
    facts_b = [
        _symlinks_fact(_RUN_B, ["a"]),
        _directories_fact(_RUN_B, 100, 10),
    ]
    evidence_a = [
        _evidence(_RUN_A, "structure", 1000 + index, collected_at=datetime(2026, 1, 1))
        for index in range(25)
    ]
    evidence_b = [
        _evidence(_RUN_B, "structure", 2000 + index, collected_at=datetime(2026, 1, 1))
        for index in range(25)
    ]
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    structure = by_type["STRUCTURE_SIMILARITY"]
    cited_ints = {
        int(evidence_id.replace("-", ""), 16) for evidence_id in structure.evidence_ids
    }
    assert len(cited_ints & set(range(1000, 1025))) <= 20
    assert len(cited_ints & set(range(2000, 2025))) <= 20
    assert len(structure.evidence_ids) <= 40


def test_citation_priority_coverage_first_then_newest() -> None:
    # The overflow ruling: coverage-grounding rows (the pinned issuance
    # observation prefix) survive the cap over newer non-coverage rows;
    # among the rest, newest first, id ascending as the tie-break.
    facts_a = [
        _symlinks_fact(_RUN_A, ["a"]),
        _directories_fact(_RUN_A, 100, 10),
    ]
    facts_b = [_symlinks_fact(_RUN_B, ["a"])]
    coverage = _evidence(
        _RUN_A,
        "structure",
        1,
        observation=(
            "coverage grounding: category 'structure' has 2 "
            "PRESENT/ABSENT fact(s) (scan covered 1 file(s))"
        ),
        collected_at=datetime(2020, 1, 1),
    )
    newer = [
        _evidence(
            _RUN_A,
            "structure",
            100 + index,
            collected_at=datetime(2026, 1, 1 + index),
        )
        for index in range(20)
    ]
    evidence_b = [_evidence(_RUN_B, "structure", 200)]
    by_type, _ = _compare(facts_a, facts_b, [coverage, *newer], evidence_b)
    structure = by_type["STRUCTURE_SIMILARITY"]
    cited = set(structure.evidence_ids)
    coverage_id = str(uuid.UUID(int=1))
    oldest_non_coverage = str(uuid.UUID(int=100))  # collected_at 2026-1-1
    assert coverage_id in cited  # coverage first, despite being oldest
    assert oldest_non_coverage not in cited  # the oldest non-coverage drops
    assert len(cited) == 21  # 20 from run A (cap) + 1 from run B


def test_evidence_ids_sorted_strings() -> None:
    # Cited ids are the rows' ids as sorted strings (P5-4/P6-3 sorted-union
    # precedent) - out-of-order issuance still yields a sorted tuple.
    facts_a = _tech_facts_a()
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _lang_fact(_RUN_B, "go"),
        _dep_fact(_RUN_B, "pyproject", ["fastapi==1.0"]),
    ]
    evidence_a = [_evidence(_RUN_A, "languages", 55)]
    evidence_b = [_evidence(_RUN_B, "languages", 33)]
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    tech = by_type["TECH_STACK_SIMILARITY"]
    assert tech.evidence_ids == (
        str(uuid.UUID(int=33)),
        str(uuid.UUID(int=55)),
    )
    assert all(isinstance(evidence_id, str) for evidence_id in tech.evidence_ids)


# --- contract shapes (R-82.1) ------------------------------------------------------


def test_determinism() -> None:
    # The same input values always produce the same outcome - fresh row
    # instances with equal fields yield equal frozen results.
    facts_a = _tech_facts_a()
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _lang_fact(_RUN_B, "go"),
        _dep_fact(_RUN_B, "pyproject", ["fastapi==1.0"]),
    ]
    evidence_a, evidence_b = _tech_evidence()
    first_results, first_skips = compare_runs(facts_a, facts_b, evidence_a, evidence_b)
    second_results, second_skips = compare_runs(
        _tech_facts_a(),
        [
            _lang_fact(_RUN_B, "python"),
            _lang_fact(_RUN_B, "go"),
            _dep_fact(_RUN_B, "pyproject", ["fastapi==1.0"]),
        ],
        *_tech_evidence(),
    )
    assert first_results == second_results
    assert first_skips == second_skips


def test_frozen_struct_shapes() -> None:
    # The P6-2 pinned-vocabulary precedent: frozen + slots structs.
    result = ComparisonDimensionResult(
        relation_type="TECH_STACK_SIMILARITY",
        score=50,
        explanation="x",
        evidence_ids=(),
        sub_signals=(),
    )
    skip = ComparisonSkip(relation_type="STRUCTURE_SIMILARITY", reason="r")
    signal = SubSignalReport(name="languages", ratio=0.5, shared_members=())
    with pytest.raises(FrozenInstanceError):
        result.score = 51
    with pytest.raises(FrozenInstanceError):
        skip.reason = "other"
    with pytest.raises(FrozenInstanceError):
        signal.name = "symlinks"


def test_generated_relation_types_only() -> None:
    # This wave generates only TECH_STACK_SIMILARITY + STRUCTURE_SIMILARITY
    # (R-82.1); PURPOSE_SIMILARITY (P8-3 LLM) and POSSIBLE_DUPLICATE
    # (P8-4 derived) are never produced.
    facts_a = [
        *_tech_facts_a(),
        _symlinks_fact(_RUN_A, ["a"]),
        _directories_fact(_RUN_A, 100, 10),
    ]
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _lang_fact(_RUN_B, "go"),
        _dep_fact(_RUN_B, "pyproject", ["fastapi==1.0"]),
        _symlinks_fact(_RUN_B, ["a"]),
        _directories_fact(_RUN_B, 100, 10),
    ]
    evidence_a, evidence_b = _tech_evidence()
    results, skips = compare_runs(facts_a, facts_b, evidence_a, evidence_b)
    produced = {outcome.relation_type for outcome in [*results, *skips]}
    assert produced == _GENERATED_TYPES
    assert produced.isdisjoint(_DEFERRED_TYPES)
    # Both results validated against the domain vocabulary.
    assert {result.relation_type for result in results} == _GENERATED_TYPES


def test_package_name_normalization() -> None:
    # Worker decision 5: list-shaped values normalize PEP 508 names
    # (version specifiers/extras cut, PEP 503 collapse, lowercase); a
    # leading run-less entry falls back to the whole entry; npm mapping
    # keys are lowercased as-is (scopes preserved).
    facts_a = [
        _lang_fact(_RUN_A, "python"),
        _dep_fact(
            _RUN_A,
            "pyproject",
            ["Django[bcrypt]>=4.0", "zope.interface==6.0", "@org/Widget"],
        ),
    ]
    facts_b = [
        _lang_fact(_RUN_B, "python"),
        _fact(
            _RUN_B,
            "dependencies",
            "dependencies.package_json",
            {
                "dependencies": {"@org/widget": "^1.0", "Django": "^4.0"},
                "total_count": 2,
                "truncated": False,
            },
        ),
    ]
    evidence_a, evidence_b = _tech_evidence()
    by_type, _ = _compare(facts_a, facts_b, evidence_a, evidence_b)
    tech = by_type["TECH_STACK_SIMILARITY"]
    dependencies_signal = next(
        signal for signal in tech.sub_signals if signal.name == "dependencies"
    )
    assert dependencies_signal.shared_members == ("@org/widget", "django")
    assert "1 only in run A" in tech.explanation  # zope-interface


# --- input-contract fast-fails (worker decision 6) --------------------------------


def test_run_anchor_multi_run_fast_fail() -> None:
    # One side = one run: facts spanning two run ids fast-fail with the
    # received ids quoted (rule-2 message discipline).
    facts_a = [
        _lang_fact(_RUN_A, "python"),
        _lang_fact(_RUN_B, "go"),  # wrong run for side A
    ]
    facts_b = [_lang_fact(_RUN_B, "python")]
    evidence_a, evidence_b = _tech_evidence()
    with pytest.raises(ValueError, match="span multiple runs"):
        compare_runs(facts_a, facts_b, evidence_a, evidence_b)


def test_empty_input_is_honest_skip() -> None:
    # Unlike the R-P6 recommendation precondition, comparison's skip
    # taxonomy makes empty input a first-class honest state: both
    # dimensions defer with no_present_facts - no ValueError.
    results, skips = compare_runs([], [], [], [])
    assert results == []
    assert {skip.relation_type: skip.reason for skip in skips} == {
        "TECH_STACK_SIMILARITY": SKIP_NO_PRESENT_FACTS,
        "STRUCTURE_SIMILARITY": SKIP_NO_PRESENT_FACTS,
    }
