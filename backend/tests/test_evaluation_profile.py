"""Evaluation profile vocabulary tests (Phase 6-2).

Covers the P6-2 spec list for ``app.domain.evaluation.profile``: the
``DEFAULT_PROFILE`` ten criteria pin the PRD FR-05 평가 영역 list exactly
(docs/PRD.md :103-112 — ids are the stable English snake_case identifiers,
labels the PRD-original Korean spelling, never re-translated), the ids are
unique and mirror ``PROFILE_CRITERION_IDS``, ``validate_criterion_id``
accepts the ten registered ids (return value == input) and fast-fails with
``ValueError`` on non-members (Korean label / case variant / typo /
whitespace / empty string — the P6-1 ``validate_recommended_category``
test style), and both dataclasses are frozen (mutation attempts fail).

Pure module tests — no database, no LLM: the profile is a vocabulary
constant. The rule-2 pipeline check (``validate_evaluation_result``
rejecting unregistered criteria) is covered in test_evidence_validation.py.
"""

from dataclasses import FrozenInstanceError

import pytest

from app.domain.evaluation.profile import (
    DEFAULT_PROFILE,
    PROFILE_CRITERION_IDS,
    validate_criterion_id,
)

# docs/PRD.md FR-05 평가 영역 1-10 (:103-112) — (criterion_id, label) pairs
# in PRD order, exact spelling. The literal list is the drift guard: a
# change to the profile constant must fail here, not silently propagate.
EXPECTED_CRITERIA: list[tuple[str, str]] = [
    ("purpose_clarity", "프로젝트 목적의 명확성"),
    ("implementation_completeness", "구현 완성도"),
    ("technical_depth", "기술적 깊이"),
    ("architecture_structure", "아키텍처 및 코드 구조"),
    ("documentation", "문서화 수준"),
    ("testing_verification", "테스트 및 검증 수준"),
    ("originality_differentiation", "독창성 및 차별성"),
    ("reusability", "재활용 가능성"),
    ("portfolio_value", "포트폴리오 가치"),
    ("maintenance_necessity", "유지 필요성"),
]


def test_default_profile_pins_prd_fr05_vocabulary() -> None:
    # The ten criteria, PRD order 1-10, ids and labels with exact spelling.
    assert DEFAULT_PROFILE.name == "default"
    assert len(DEFAULT_PROFILE.criteria) == 10
    assert [
        (spec.criterion_id, spec.label) for spec in DEFAULT_PROFILE.criteria
    ] == EXPECTED_CRITERIA


def test_profile_criterion_ids_unique_and_exported() -> None:
    ids = [spec.criterion_id for spec in DEFAULT_PROFILE.criteria]
    assert len(set(ids)) == 10  # uniqueness — stable identifiers
    expected_ids = frozenset(criterion_id for criterion_id, _ in EXPECTED_CRITERIA)
    assert PROFILE_CRITERION_IDS == expected_ids
    assert len(PROFILE_CRITERION_IDS) == 10


def test_validate_criterion_id_accepts_all_profile_ids() -> None:
    # Return value == input (the P6-1 ``-> str`` validator convention).
    for criterion_id, _label in EXPECTED_CRITERIA:
        assert validate_criterion_id(criterion_id) == criterion_id


def test_validate_criterion_id_rejects_unknown_values() -> None:
    # Strict exact match: no label matching, no case folding, no strip,
    # no near-string tolerance (the domain-layer fast-fail; the rule-2
    # server check in validation.py strips before matching — recorded
    # difference by design).
    with pytest.raises(ValueError):
        validate_criterion_id("프로젝트 목적의 명확성")  # Korean label
    with pytest.raises(ValueError):
        validate_criterion_id("구현 완성도")  # Korean label
    with pytest.raises(ValueError):
        validate_criterion_id("Purpose_Clarity")  # case variant
    with pytest.raises(ValueError):
        validate_criterion_id("PURPOSE_CLARITY")  # case variant
    with pytest.raises(ValueError):
        validate_criterion_id("purpose_clearity")  # typo
    with pytest.raises(ValueError):
        validate_criterion_id(" technical_depth ")  # whitespace
    with pytest.raises(ValueError):
        validate_criterion_id("")  # empty
    with pytest.raises(ValueError):
        validate_criterion_id("code_quality")  # pre-P6-2 free-form sample


def test_profile_dataclasses_are_frozen() -> None:
    # Frozen vocabulary: attribute mutation attempts on either dataclass
    # fail (FrozenInstanceError — a subclass of AttributeError).
    spec = DEFAULT_PROFILE.criteria[0]
    with pytest.raises(FrozenInstanceError):
        spec.criterion_id = "mutated"
    with pytest.raises(FrozenInstanceError):
        DEFAULT_PROFILE.name = "mutated"
    with pytest.raises(FrozenInstanceError):
        DEFAULT_PROFILE.criteria = ()
