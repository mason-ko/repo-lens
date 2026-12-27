"""Recommendation classification policy tests (Phase 6-3).

Covers the P6-3 spec scenario matrix for ``derive_recommendation``:
tier boundaries (exactly 80/60/40 and one below), the three NEEDS_REVIEW
gates in order (pending ratio 1/3, score conflict, LOW confidence),
DELETE_CANDIDATE unreachability across the whole sweep, confidence
levels (HIGH/LOW/MEDIUM), deterministic sorted unions, the empty-input
ValueError (R-P6), summary/rationale traceability (including the
DEFAULT_PROFILE-ordered score list), determinism, and the frozen /
constant-validated draft shape. Plus one defensive test for the R3
input contract (``missing_information_json=None`` behaves as empty).

Pure module tests — no database, no LLM: the policy is a deterministic
function over in-memory ``Evaluation`` rows (P5-5 persisted shape).
"""

import uuid
from dataclasses import FrozenInstanceError

import pytest

from app.application.recommendation import RecommendationDraft, derive_recommendation
from app.domain.evaluation.models import Evaluation
from app.domain.evaluation.profile import DEFAULT_PROFILE
from app.domain.recommendation.models import (
    RECOMMENDATION_CONFIDENCE_LABELS,
    RECOMMENDED_CATEGORIES,
)

# Fixed run id for in-memory rows (the policy never reads it — the P5-5
# persisted shape requires the FK field to be filled).
_RUN_ID = uuid.UUID(int=1)

# Ten distinct evidence ids: keeps the R-P4 evidence-quantity signal
# out of the way in tier/gate tests ("evidence sufficient" construction).
_STRONG_EVIDENCE = tuple(f"e{index}" for index in range(10))

# Three distinct evidence ids: the R-P4 neutral band (3-9 unique) — the
# evidence-quantity signal stays 0 in MEDIUM-confidence constructions.
_NEUTRAL_EVIDENCE = ("e1", "e2", "e3")

# Profile criterion ids (order 1-10) for realistic row criteria.
_PROFILE_IDS = [spec.criterion_id for spec in DEFAULT_PROFILE.criteria]


def _row(
    criterion: str,
    score: int | None,
    *,
    confidence: str = "HIGH",
    evidence_ids: tuple[str, ...] = ("e1",),
    limitations: tuple[str, ...] = (),
    missing: tuple[str, ...] = (),
) -> Evaluation:
    """One in-memory Evaluation row (P5-5 persisted shape, no session)."""
    return Evaluation(
        analysis_run_id=_RUN_ID,
        criterion=criterion,
        score=score,
        reasoning="test",
        confidence_label=confidence,
        evidence_ids_json=list(evidence_ids),
        limitations_json=list(limitations),
        missing_information_json=list(missing),
    )


def _strong_row(score: int) -> Evaluation:
    """One scored row with sufficient evidence (gates clear, tier only)."""
    return _row("purpose_clarity", score, evidence_ids=_STRONG_EVIDENCE)


def _strong_draft(score: int) -> RecommendationDraft:
    """One-row draft with sufficient evidence (gates clear, tier only)."""
    return derive_recommendation([_strong_row(score)])


@pytest.mark.parametrize(
    ("scores", "expected_category"),
    [
        ([80], "PIN_CANDIDATE"),
        ([79], "KEEP"),
        ([90, 70], "PIN_CANDIDATE"),  # mean exactly 80
        ([60], "KEEP"),
        ([70, 50], "KEEP"),  # mean exactly 60
        ([59], "IMPROVE"),
        ([50, 30], "IMPROVE"),  # mean exactly 40
        ([40], "IMPROVE"),
        ([39], "ARCHIVE_CANDIDATE"),
    ],
)
def test_tier_boundary_scores_map_to_categories(
    scores: list[int], expected_category: str
) -> None:
    # R-P3 tier thresholds: a mean of exactly 80/60/40 lands on the
    # higher category, one below on the next. Gates must not fire:
    # pending 0, no conflict (never >= 2 on both sides), strong evidence.
    rows = [
        _row(_PROFILE_IDS[index], score, evidence_ids=_STRONG_EVIDENCE)
        for index, score in enumerate(scores)
    ]
    draft = derive_recommendation(rows)
    assert draft.recommended_category == expected_category


def test_gate_one_fires_at_pending_ratio_one_third() -> None:
    # n=3 with 1 pending: ratio exactly 1/3 -> gate 1 -> NEEDS_REVIEW.
    rows = [
        _row("purpose_clarity", 70, evidence_ids=_STRONG_EVIDENCE),
        _row("technical_depth", 70, evidence_ids=_STRONG_EVIDENCE),
        _row("documentation", None, evidence_ids=_STRONG_EVIDENCE),
    ]
    draft = derive_recommendation(rows)
    assert draft.recommended_category == "NEEDS_REVIEW"
    assert draft.summary == (
        "NEEDS_REVIEW: 1 of 3 criteria deferred (pending ratio 0.33 >= 1/3)"
    )
    assert "Gate check: gate 1 fired" in draft.rationale


def test_gate_one_not_fired_below_one_third_proceeds_to_tier() -> None:
    # n=4 with 1 pending: ratio 0.25 < 1/3 -> tier proceeds (mean 70 -> KEEP).
    # Neutral evidence band (3 unique) + no LOW labels -> total +1 -> MEDIUM.
    rows = [
        _row("purpose_clarity", 70, evidence_ids=_NEUTRAL_EVIDENCE),
        _row("technical_depth", 70, evidence_ids=_NEUTRAL_EVIDENCE),
        _row("documentation", 70, evidence_ids=_NEUTRAL_EVIDENCE),
        _row("reusability", None, evidence_ids=_NEUTRAL_EVIDENCE),
    ]
    draft = derive_recommendation(rows)
    assert draft.recommended_category == "KEEP"
    assert draft.overall_confidence == "MEDIUM"


def test_all_pending_needs_review_without_division_error() -> None:
    # scored empty: gate 1 fires first (ratio 1); mean_score is never
    # computed (the R-P3 aggregation note — no ZeroDivisionError).
    rows = [
        _row("purpose_clarity", None, evidence_ids=_STRONG_EVIDENCE),
        _row("technical_depth", None, evidence_ids=_STRONG_EVIDENCE),
    ]
    draft = derive_recommendation(rows)
    assert draft.recommended_category == "NEEDS_REVIEW"
    assert "no scored criteria" in draft.rationale


def test_gate_two_score_conflict_overrides_midrange_mean() -> None:
    # 2 scores >= 80 and 2 scores <= 40: judgement conflict -> NEEDS_REVIEW
    # even though the mean (57.5) would tier as IMPROVE.
    rows = [
        _row("purpose_clarity", 90, evidence_ids=_STRONG_EVIDENCE),
        _row("technical_depth", 85, evidence_ids=_STRONG_EVIDENCE),
        _row("documentation", 30, evidence_ids=_STRONG_EVIDENCE),
        _row("reusability", 25, evidence_ids=_STRONG_EVIDENCE),
    ]
    draft = derive_recommendation(rows)
    assert draft.recommended_category == "NEEDS_REVIEW"
    assert draft.summary == (
        "NEEDS_REVIEW: judgement conflict (2 scores >= 80, 2 scores <= 40)"
    )
    assert "Gate check: gate 2 fired" in draft.rationale


def test_gate_three_low_confidence_overrides_score_tier() -> None:
    # Weak signal combination (unique evidence < 3, missing information in
    # >= n/2 rows) -> confidence LOW -> gate 3 -> NEEDS_REVIEW regardless
    # of the score tier (mean 80 would be PIN_CANDIDATE).
    rows = [
        _row("purpose_clarity", 80, evidence_ids=("e1",), missing=("no changelog",)),
        _row("technical_depth", 80, evidence_ids=("e1",)),
    ]
    draft = derive_recommendation(rows)
    assert draft.overall_confidence == "LOW"
    assert draft.recommended_category == "NEEDS_REVIEW"
    assert "Gate check: gate 3 fired" in draft.rationale


def test_delete_candidate_never_produced_across_sweep() -> None:
    # R-P3: single-run policy never yields DELETE_CANDIDATE — sweep every
    # producible category and all three gate paths.
    row_sets = [
        [_strong_row(80)],  # PIN_CANDIDATE
        [_strong_row(60)],  # KEEP
        [_strong_row(50)],  # IMPROVE
        [_strong_row(39)],  # ARCHIVE_CANDIDATE
        [  # gate 1: pending ratio 1/2
            _row("purpose_clarity", 70, evidence_ids=_STRONG_EVIDENCE),
            _row("technical_depth", None, evidence_ids=_STRONG_EVIDENCE),
        ],
        [  # gate 2: score conflict
            _row("purpose_clarity", 90, evidence_ids=_STRONG_EVIDENCE),
            _row("technical_depth", 85, evidence_ids=_STRONG_EVIDENCE),
            _row("documentation", 30, evidence_ids=_STRONG_EVIDENCE),
            _row("reusability", 20, evidence_ids=_STRONG_EVIDENCE),
        ],
        [  # gate 3: LOW confidence (weak evidence + missing information)
            _row("purpose_clarity", 80, evidence_ids=("e1",), missing=("m",)),
            _row("technical_depth", 80, evidence_ids=("e1",)),
        ],
    ]
    categories = set()
    for rows in row_sets:
        draft = derive_recommendation(rows)
        assert draft.recommended_category != "DELETE_CANDIDATE"
        assert draft.recommended_category in RECOMMENDED_CATEGORIES
        categories.add(draft.recommended_category)
    # The sweep covers five of the six categories — all but DELETE_CANDIDATE.
    assert categories == {
        "PIN_CANDIDATE",
        "KEEP",
        "IMPROVE",
        "ARCHIVE_CANDIDATE",
        "NEEDS_REVIEW",
    }


def test_confidence_levels_high_low_medium() -> None:
    # HIGH: total >= +2 (strong evidence, complete information, no LOW labels).
    high_rows = [_row("purpose_clarity", 90, evidence_ids=_STRONG_EVIDENCE)]
    assert derive_recommendation(high_rows).overall_confidence == "HIGH"

    # LOW: total <= -1 (weak evidence + missing information in >= n/2 rows
    # + LOW label ratio >= 1/3; no conflict — only 1 score on each side).
    low_rows = [
        _row(
            "purpose_clarity",
            80,
            evidence_ids=("e1",),
            missing=("m1",),
        ),
        _row("technical_depth", 30, confidence="LOW", evidence_ids=("e1",)),
    ]
    assert derive_recommendation(low_rows).overall_confidence == "LOW"

    # MEDIUM: total 0 (neutral evidence + weak completeness + strong labels).
    medium_rows = [
        _row(
            "purpose_clarity",
            70,
            evidence_ids=("e1", "e2", "e3"),
            missing=("m",),
        ),
        _row("technical_depth", 60, evidence_ids=("e1", "e2", "e3")),
    ]
    assert derive_recommendation(medium_rows).overall_confidence == "MEDIUM"


def test_evidence_and_limitation_unions_are_deterministic() -> None:
    # Overlapping evidence/limitations across interleaved rows: the draft
    # carries the sorted(set(...)) union (P5-4 precedent).
    rows = [
        _row(
            "purpose_clarity",
            70,
            evidence_ids=("e2", "e1"),
            limitations=("lim-b",),
        ),
        _row(
            "technical_depth",
            70,
            evidence_ids=("e1", "e3"),
            limitations=("lim-a",),
        ),
        _row("documentation", 70, evidence_ids=("e2",)),
    ]
    draft = derive_recommendation(rows)
    assert draft.evidence_ids == ("e1", "e2", "e3")
    assert draft.limitations == ("lim-a", "lim-b")
    # Independent recomputation agrees; no duplicates survive.
    assert draft.evidence_ids == tuple(sorted({"e1", "e2", "e3"}))
    assert len(draft.evidence_ids) == len(set(draft.evidence_ids))


def test_empty_input_raises_value_error() -> None:
    # R-P6: caller precondition (P6-4 skips grounding-less runs earlier).
    with pytest.raises(
        ValueError, match="derive_recommendation requires at least one evaluation row"
    ):
        derive_recommendation([])


def test_summary_and_rationale_are_traceable() -> None:
    # Input rows in shuffled (non-profile) order; the score list must still
    # come out in DEFAULT_PROFILE order (R-P5 item c). Neutral evidence band
    # -> total +1 -> MEDIUM (summary carries the confidence).
    rows = [
        _row("reusability", 70, evidence_ids=_NEUTRAL_EVIDENCE),
        _row("documentation", None, evidence_ids=_NEUTRAL_EVIDENCE),
        _row("technical_depth", 70, evidence_ids=_NEUTRAL_EVIDENCE),
        _row("purpose_clarity", 70, evidence_ids=_NEUTRAL_EVIDENCE),
    ]
    draft = derive_recommendation(rows)
    # Non-empty after strip (R-P5 defensive contract).
    assert draft.summary.strip()
    assert draft.rationale.strip()
    # Summary: category, mean, counts, confidence.
    assert draft.summary == (
        "KEEP derived from mean score 70.0 over 3 scored criteria "
        "(1 deferred); overall confidence MEDIUM."
    )
    # Rationale: gate check, tier math, confidence signals.
    assert "Gate check: no NEEDS_REVIEW gate fired." in draft.rationale
    assert "mean score 70.0" in draft.rationale
    assert "Confidence signals:" in draft.rationale
    # Per-criterion scores in DEFAULT_PROFILE order (0, 2, 4, 7).
    score_lines = [
        line for line in draft.rationale.splitlines() if line.startswith("- ")
    ]
    assert [line.split(":")[0][2:] for line in score_lines] == [
        "purpose_clarity",
        "technical_depth",
        "documentation",
        "reusability",
    ]

    # Gate case: the fired gate and its values appear in summary/rationale.
    gate_rows = [
        _row("purpose_clarity", 70, evidence_ids=_STRONG_EVIDENCE),
        _row("technical_depth", 70, evidence_ids=_STRONG_EVIDENCE),
        _row("documentation", None, evidence_ids=_STRONG_EVIDENCE),
    ]
    gate_draft = derive_recommendation(gate_rows)
    assert gate_draft.summary == (
        "NEEDS_REVIEW: 1 of 3 criteria deferred (pending ratio 0.33 >= 1/3)"
    )
    assert "Gate check: gate 1 fired - 1 of 3 criteria deferred" in gate_draft.rationale


def test_same_input_produces_identical_draft() -> None:
    # Determinism: two derivations of the same rows are equal, field by field.
    rows = [
        _row(
            "purpose_clarity",
            70,
            evidence_ids=("e2", "e1"),
            limitations=("lim-b",),
        ),
        _row("technical_depth", None, evidence_ids=("e1",), missing=("m",)),
        _row(
            "documentation",
            55,
            evidence_ids=("e1", "e3"),
            limitations=("lim-a",),
        ),
    ]
    first = derive_recommendation(rows)
    second = derive_recommendation(rows)
    assert isinstance(first, RecommendationDraft)
    assert first == second
    assert first.recommended_category == second.recommended_category
    assert first.summary == second.summary
    assert first.rationale == second.rationale
    assert first.overall_confidence == second.overall_confidence
    assert first.evidence_ids == second.evidence_ids
    assert first.limitations == second.limitations


def test_draft_validates_constants_and_is_frozen() -> None:
    # By construction: derived values are members of the domain constants
    # (the validators fast-fail otherwise — R-P5).
    drafts = [
        _strong_draft(80),  # PIN_CANDIDATE
        _strong_draft(60),  # KEEP
        _strong_draft(50),  # IMPROVE
        _strong_draft(39),  # ARCHIVE_CANDIDATE
        derive_recommendation(  # NEEDS_REVIEW (gate 1)
            [
                _row("purpose_clarity", 70, evidence_ids=_STRONG_EVIDENCE),
                _row("technical_depth", None, evidence_ids=_STRONG_EVIDENCE),
            ]
        ),
    ]
    for draft in drafts:
        assert draft.recommended_category in RECOMMENDED_CATEGORIES
        assert draft.overall_confidence in RECOMMENDATION_CONFIDENCE_LABELS
    # Frozen: attribute mutation fails (FrozenInstanceError — P6-2 precedent).
    draft = drafts[0]
    with pytest.raises(FrozenInstanceError):
        draft.recommended_category = "KEEP"
    with pytest.raises(FrozenInstanceError):
        draft.summary = "mutated"


def test_missing_information_none_treated_as_empty() -> None:
    # R3 input contract: missing_information_json=None behaves as [].
    none_row = _row("purpose_clarity", 90, evidence_ids=_STRONG_EVIDENCE)
    none_row.missing_information_json = None
    empty_row = _row("purpose_clarity", 90, evidence_ids=_STRONG_EVIDENCE)
    # Same scores/evidence: None must not change the completeness signal.
    assert derive_recommendation([none_row]) == derive_recommendation([empty_row])
