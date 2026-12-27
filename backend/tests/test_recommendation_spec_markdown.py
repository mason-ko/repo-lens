"""Improvement spec Markdown generation tests (Phase 6-6).

Covers the P6-6 spec test matrix for ``generate_improvement_spec_markdown``:
the six FR-11 sections in canonical order + header/metadata, the IMPROVE-only
guard across the other five categories (R-M3), the empty-evaluations
ValueError, the target boundary (59 in / 60 out — R-M4), deferred criteria as
information-isolation items (goal + missing_information quote, absent from the
weak list), the weak-row evidence union + score list (R-M5), the prohibition
boilerplate + limitations reflection, the measurable 기대 결과/완료 조건,
determinism (R-M7), the ``reasoning`` non-citation discipline (R-M6), and the
R-M4 no-targets ValueError vs. 보류-centered spec branches.

Pure module tests — no database, no LLM: the generator is a deterministic
function over in-memory ``Evaluation``/``Recommendation`` rows (P5-5/P6-1
persisted shape; mirrors the P6-3 test helper convention).
"""

import uuid

import pytest

from app.application.recommendation import generate_improvement_spec_markdown
from app.domain.evaluation.models import Evaluation
from app.domain.recommendation.models import Recommendation

# Fixed run id for in-memory rows (the persisted shape requires the FK field
# filled — the P6-3 test helper precedent).
_RUN_ID = uuid.UUID(int=1)

# R-M5 fixed boilerplate (금지 사항) — mirrored literally (not imported from
# the module private constant) so the test proves the full ruling text is
# emitted (the full text is also recorded in the P6-6 report).
_PROHIBITION_ITEMS = (
    "저장소의 스크립트나 바이너리를 실행하지 않습니다.",
    "이 명시 범위의 외부 파일을 수정하지 않습니다.",
    "Git 히스토리 재작성, Force push, 삭제 등 파괴적 작업을 수행하지 않습니다.",
    "사용자 승인 전 신규 의존성 추가를 금지합니다.",
)

# FR-11 (:169-174) canonical heading names, in document order.
_FR11_HEADINGS = (
    "## 개선 목표",
    "## 관련 근거",
    "## 작업 범위",
    "## 금지 사항",
    "## 기대 결과",
    "## 완료 조건",
)


def _row(
    criterion: str,
    score: int | None,
    *,
    evidence_ids: tuple[str, ...] = ("e1",),
    limitations: tuple[str, ...] = (),
    missing: tuple[str, ...] = (),
    reasoning: str = "test",
) -> Evaluation:
    """One in-memory Evaluation row (P5-5 persisted shape, no session)."""
    return Evaluation(
        analysis_run_id=_RUN_ID,
        criterion=criterion,
        score=score,
        reasoning=reasoning,
        confidence_label="HIGH",
        evidence_ids_json=list(evidence_ids),
        limitations_json=list(limitations),
        missing_information_json=list(missing),
    )


def _recommendation(category: str = "IMPROVE") -> Recommendation:
    """One in-memory recommendation row (P6-1 persisted shape, no session)."""
    return Recommendation(
        analysis_run_id=_RUN_ID,
        recommended_category=category,
        summary="IMPROVE derived from mean score 45.0 over 2 scored criteria.",
        rationale="Gate check: no NEEDS_REVIEW gate fired.",
        overall_confidence="MEDIUM",
        evidence_ids_json=["e1"],
        limitations_json=[],
    )


def _generate(rows: list[Evaluation], *, category: str = "IMPROVE") -> str:
    """Generate with the standard in-memory recommendation row."""
    return generate_improvement_spec_markdown(
        repository_full_name="acme/widgets",
        recommendation=_recommendation(category),
        evaluations=rows,
    )


def _section(spec: str, heading: str) -> str:
    """The document text between ``heading`` and the next ``##`` heading."""
    after_heading = spec.split(heading, 1)[1]
    return after_heading.split("\n## ", 1)[0]


def test_six_fr11_sections_in_order_with_header_and_metadata() -> None:
    rows = [
        _row("purpose_clarity", 40, evidence_ids=("e1", "e2")),
        _row("documentation", 70, evidence_ids=("e3",)),
    ]
    spec = _generate(rows)

    # Header (R-M5).
    assert spec.startswith("# 개선 작업 명세서 — acme/widgets")

    # FR-11 (:169-174): the six canonical headings, each exactly once, in order.
    positions = []
    for heading in _FR11_HEADINGS:
        assert spec.count(heading) == 1
        positions.append(spec.index(heading))
    assert positions == sorted(positions)

    # Metadata block (R-M5): source, run id, category, confidence, warning.
    assert "- 생성 출처: RepoLens 결정적 정책" in spec
    assert f"- 분석 run id: {_RUN_ID}" in spec
    assert "- 추천 카테고리: IMPROVE" in spec
    assert "- overall confidence: MEDIUM" in spec
    assert "- 생성 경고: AI 파생 초안 — 사용자 검토 필요" in spec
    assert "RepoLens는 코드를 수정하지 않으며" in spec
    assert "복사·전달하기 위한 것이다" in spec


@pytest.mark.parametrize(
    "category",
    ["PIN_CANDIDATE", "KEEP", "ARCHIVE_CANDIDATE", "DELETE_CANDIDATE", "NEEDS_REVIEW"],
)
def test_non_improve_categories_rejected(category: str) -> None:
    # R-M3: Flow D is 개선 추천 저장소 전용 — generation refused elsewhere
    # (the NEEDS_REVIEW refusal is :170-consistent: the spec only stands on
    # sufficiently grounded improvement targets).
    with pytest.raises(ValueError, match="IMPROVE"):
        _generate([_row("purpose_clarity", 40)], category=category)


def test_empty_evaluations_rejected() -> None:
    # R-M3: P6-3/P6-4 precondition precedent.
    with pytest.raises(ValueError, match="at least one evaluation row"):
        generate_improvement_spec_markdown(
            repository_full_name="acme/widgets",
            recommendation=_recommendation(),
            evaluations=[],
        )


@pytest.mark.parametrize(("score", "listed"), [(59, True), (60, False)])
def test_target_boundary_59_listed_60_not(score: int, listed: bool) -> None:
    # R-M4 boundary: < 60 is a weak target; exactly 60 is not. A second weak
    # row keeps the spec generatable in both cases (no targets -> ValueError).
    rows = [
        _row("purpose_clarity", score),
        _row("documentation", 30),
    ]
    goals = _section(_generate(rows), "## 개선 목표")
    if listed:
        assert "purpose_clarity" in goals
        assert "현재 score 59" in goals
    else:
        assert "purpose_clarity" not in goals


def test_deferred_criterion_is_isolation_item_with_missing_quote() -> None:
    rows = [
        _row("purpose_clarity", 40, evidence_ids=("e1",)),
        _row(
            "documentation",
            None,
            evidence_ids=("e2",),
            missing=("CI 설정 파일 미확인", "런타임 검증 수단 없음"),
        ),
    ]
    spec = _generate(rows)

    # 목표: 보류 해소 항목 + missing_information 인용 (R-M4).
    goals = _section(spec, "## 개선 목표")
    assert "documentation" in goals
    assert "정보 보류 해소" in goals
    assert "CI 설정 파일 미확인" in goals
    assert "런타임 검증 수단 없음" in goals

    # 약점 목록 미포함: 관련 근거 score 목록 + 작업 범위 약점 목록 (R-M4).
    evidence = _section(spec, "## 관련 근거")
    assert "documentation" not in evidence
    # Worker decision 2: the deferred row's evidence id is not unioned in.
    assert "e2" not in evidence
    scope = _section(spec, "## 작업 범위")
    weak_line = next(
        line for line in scope.splitlines() if line.startswith("- 약점 criterion 목록")
    )
    assert "documentation" not in weak_line


def test_evidence_union_and_score_list_from_weak_rows() -> None:
    rows = [
        _row("purpose_clarity", 40, evidence_ids=("e3", "e1")),
        _row("technical_depth", 55, evidence_ids=("e2", "e3")),
        _row("documentation", 80, evidence_ids=("e9",)),  # fine row: excluded
    ]
    evidence = _section(_generate(rows), "## 관련 근거")
    # sorted(set) union of the weak rows (P6-3 determinism precedent).
    assert "e1, e2, e3" in evidence
    assert "e9" not in evidence
    # Score list: weak criteria only, DEFAULT_PROFILE order.
    purpose_pos = evidence.index("purpose_clarity: 40")
    depth_pos = evidence.index("technical_depth: 55")
    assert purpose_pos < depth_pos
    assert "documentation: 80" not in evidence


def test_prohibition_boilerplate_and_limitations_reflected() -> None:
    rows = [
        _row("purpose_clarity", 40, limitations=("정적 분석 한정",)),
        _row("documentation", None, limitations=("README 없음",)),
    ]
    spec = _generate(rows)

    prohibitions = _section(spec, "## 금지 사항")
    # R-M5 boilerplate 전문 (ruling wording) — all four items.
    for item in _PROHIBITION_ITEMS:
        assert item in prohibitions
    # Row limitations reflected (target-row union — worker decision 1).
    assert "정적 분석 한정" in prohibitions
    assert "README 없음" in prohibitions
    # The same stored limitations also appear in 작업 범위 (decision 1).
    scope = _section(spec, "## 작업 범위")
    assert "정적 분석 한정" in scope
    assert "README 없음" in scope


def test_expected_results_and_completion_conditions_measurable() -> None:
    rows = [
        _row("purpose_clarity", 40),
        _row("documentation", 50),
        _row("technical_depth", 90),  # fine row: excluded
    ]
    spec = _generate(rows)

    expected = _section(spec, "## 기대 결과")
    assert "60 이상으로 상승" in expected
    assert "purpose_clarity" in expected
    assert "documentation" in expected
    assert "현재 40" in expected
    assert "technical_depth" not in expected

    completion = _section(spec, "## 완료 조건")
    assert "재평가 시 각 개선 target criterion의 score가 60 이상일 것" in completion
    # Criterion enumeration (profile order).
    assert "(purpose_clarity, documentation)" in completion
    assert "technical_depth" not in completion


def test_determinism_same_input_same_output() -> None:
    rows = [
        _row("documentation", None, missing=("CI 없음",)),
        _row("purpose_clarity", 40, limitations=("한계 A",)),
        _row("technical_depth", 55, evidence_ids=("e7",)),
    ]
    first = _generate(rows)
    second = _generate(rows)
    assert first == second
    # R-M7: the caller's row order must not matter (profile-ordered lists).
    assert first == _generate(list(reversed(rows)))


def test_llm_reasoning_never_cited() -> None:
    marker = "REASONING-MARKER-9f3a2b"
    rows = [
        _row("purpose_clarity", 40, reasoning=marker),
        _row("documentation", None, reasoning=marker, missing=("CI 없음",)),
    ]
    spec = _generate(rows)
    # R-M6: row-derived values only — the LLM reasoning text never appears.
    assert marker not in spec


def test_no_targets_and_no_deferred_raises() -> None:
    # R-M4: all criteria >= 60 and none deferred -> no spec.
    rows = [
        _row("purpose_clarity", 80),
        _row("documentation", 60),  # boundary: 60 is not weak
    ]
    with pytest.raises(ValueError, match="no improvement targets"):
        _generate(rows)


def test_deferred_only_generates_hold_centered_spec() -> None:
    # R-M4: no weak targets but deferred items -> 보류 해소-centered spec.
    rows = [
        _row("purpose_clarity", 85),
        _row("documentation", None, missing=("CI 설정 파일 미확인",)),
    ]
    spec = _generate(rows)

    # All six FR-11 headings still present.
    for heading in _FR11_HEADINGS:
        assert heading in spec

    goals = _section(spec, "## 개선 목표")
    assert "정보 보류 해소" in goals
    assert "CI 설정 파일 미확인" in goals
    assert "purpose_clarity" not in goals

    completion = _section(spec, "## 완료 조건")
    assert "보류 항목이 해소되어 재평가에서 score가 부여되었을 것" in completion
    # Worker decision 4: the weak-target clause is omitted (no weak targets).
    assert "각 개선 target criterion" not in completion

    expected = _section(spec, "## 기대 결과")
    assert "보류 항목(documentation) 해소" in expected
