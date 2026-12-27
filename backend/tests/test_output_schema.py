"""Pydantic evaluation output schema tests (Phase 5-3).

Covers the design-contract test list for the LLM output schema
(DEVELOPMENT_PLAN Phase 5 task 6; ARCHITECTURE.md section 6): normal
parsing, ``score=None`` (deferred judgement), score range enforcement
(0-100), empty criterion/reasoning/evidence_ids rejection, the
``confidence_label`` vocabulary, optional-list defaults, and
``EvaluationResult`` parsing.

Pure schema tests — no database, no LLM: the models validate plain Python
values exactly as they would a parsed LLM JSON payload.
"""

import pytest
from pydantic import ValidationError

from app.application.evaluation.schemas import EvaluationCriterion, EvaluationResult

# A synthetic Evidence ID (uuid4-shaped) for schema-level tests; reference
# validation against real rows is covered in test_evidence_validation.py.
EVIDENCE_ID = "11111111-1111-4111-8111-111111111111"


def _criterion_payload(**overrides: object) -> dict:
    """A valid criterion payload; ``overrides`` replaces any field."""
    payload: dict[str, object] = {
        "criterion": "technical_depth",
        "score": 82,
        "reasoning": "The code is well-structured with clear naming.",
        "evidence_ids": [EVIDENCE_ID],
        "confidence_label": "high",
    }
    payload.update(overrides)
    return payload


def test_valid_criterion_parses_all_fields() -> None:
    criterion = EvaluationCriterion(
        **_criterion_payload(
            limitations=["repository snapshot only"],
            missing_information=["no CI configuration observed"],
        )
    )
    assert criterion.criterion == "technical_depth"
    assert criterion.score == 82
    assert criterion.reasoning == "The code is well-structured with clear naming."
    assert criterion.evidence_ids == [EVIDENCE_ID]
    assert criterion.confidence_label == "high"
    assert criterion.limitations == ["repository snapshot only"]
    assert criterion.missing_information == ["no CI configuration observed"]


def test_score_none_allowed_for_deferred_judgement() -> None:
    # None expresses "judgement deferred" (insufficient evidence) — the score
    # is omitted, never fabricated (ARCHITECTURE.md section 6).
    criterion = EvaluationCriterion(**_criterion_payload(score=None))
    assert criterion.score is None


@pytest.mark.parametrize("score", [101, -1])
def test_score_out_of_range_rejected(score: int) -> None:
    with pytest.raises(ValidationError):
        EvaluationCriterion(**_criterion_payload(score=score))


@pytest.mark.parametrize("score", [0, 100])
def test_score_boundaries_accepted(score: int) -> None:
    criterion = EvaluationCriterion(**_criterion_payload(score=score))
    assert criterion.score == score


@pytest.mark.parametrize("value", ["", "   "])
def test_empty_criterion_rejected(value: str) -> None:
    with pytest.raises(ValidationError):
        EvaluationCriterion(**_criterion_payload(criterion=value))


@pytest.mark.parametrize("value", ["", "   "])
def test_empty_reasoning_rejected(value: str) -> None:
    with pytest.raises(ValidationError):
        EvaluationCriterion(**_criterion_payload(reasoning=value))


def test_empty_evidence_ids_rejected() -> None:
    # An evaluation without grounded evidence is rejected (no unevidenced
    # claims — ARCHITECTURE.md section 6 Evidence-ID reference rule).
    with pytest.raises(ValidationError):
        EvaluationCriterion(**_criterion_payload(evidence_ids=[]))


@pytest.mark.parametrize("label", ["high", "medium", "low"])
def test_confidence_label_accepts_vocabulary(label: str) -> None:
    criterion = EvaluationCriterion(**_criterion_payload(confidence_label=label))
    assert criterion.confidence_label == label


@pytest.mark.parametrize("label", ["very_high", "HIGH", "unknown"])
def test_confidence_label_rejects_outside_vocabulary(label: str) -> None:
    with pytest.raises(ValidationError):
        EvaluationCriterion(**_criterion_payload(confidence_label=label))


def test_optional_lists_default_to_empty() -> None:
    criterion = EvaluationCriterion(**_criterion_payload())
    assert criterion.limitations == []
    assert criterion.missing_information == []


def test_evaluation_result_parses_multiple_criteria() -> None:
    result = EvaluationResult(
        evaluations=[
            _criterion_payload(criterion="technical_depth"),
            _criterion_payload(
                criterion="documentation", score=None, confidence_label="low"
            ),
        ]
    )
    assert len(result.evaluations) == 2
    assert [item.criterion for item in result.evaluations] == [
        "technical_depth",
        "documentation",
    ]
    assert result.evaluations[1].score is None


def test_empty_evaluations_rejected() -> None:
    with pytest.raises(ValidationError):
        EvaluationResult(evaluations=[])
