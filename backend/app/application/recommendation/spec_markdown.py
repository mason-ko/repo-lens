"""Improvement spec Markdown generation (Phase 6-6).

DEVELOPMENT_PLAN Phase 6 task 7 (:166): "개선 작업 명세서 Markdown 생성".
MVP success criterion PRD :198 (item 9): "개선 작업 명세서를 생성할 수 있다".
FR-11 (docs/PRD.md :168-175) pins the six canonical section headings
(개선 목표 / 관련 근거 / 작업 범위 / 금지 사항 / 기대 결과 / 완료 조건)
this module generates.

Position in the pipeline: a user-artifact generation step on top of the
P6-3 policy output — the caller (P6-4 persistence / Phase 7 UI) loads the
``Recommendation`` row and its ``Evaluation`` rows and passes them here.
Flow D (docs/PRD.md :57-62): the user picks an IMPROVE-recommended
repository, the system generates the spec, the user copies it to an
external coding Agent — **RepoLens 자체는 코드를 수정하지 않습니다**
(:61-62). Hence this module is a pure string generator: no file writing
(display/copy/save is Phase 7 UI responsibility — R-M1), no database,
no LLM calls, no ``Settings`` (R-M3).

Coordinator rulings materialized here (P6-6 spec — ruling constants are
recorded for the PROJECT_CONTEXT section 7.7 checkpoint and owner review;
do not change them without Coordinator approval):

- **R-M1 — pure generation function, no file writing.**
  ``generate_improvement_spec_markdown(...) -> str`` returns the Markdown
  text. Display/copy/save is Phase 7 UI responsibility (Flow D "사용자가
  복사" — no demonstrated need for disk-write infrastructure, AGENTS).
- **R-M2 — module placement.** ``application/recommendation/spec_markdown.py``
  — the user-artifact generation layer beside ``derive_recommendation``
  (P6-3 package export convention mirror).
- **R-M3 — signature and IMPROVE-only guard.**
  ``recommendation.recommended_category != "IMPROVE"`` raises ``ValueError``
  (Flow D is "개선 추천 저장소" only — PIN/KEEP/ARCHIVE/DELETE/NEEDS_REVIEW
  are refused; the NEEDS_REVIEW refusal is :170-consistent — the spec only
  stands on improvement targets with sufficient grounding). Empty
  ``evaluations`` raises ``ValueError`` (P6-3/P6-4 precondition precedent).
  Pure function — no DB access, no LLM calls.
- **R-M4 — improvement target selection.** Weak criterion:
  ``score is not None and score < 60`` — the local constant
  ``_IMPROVE_TARGET_BELOW = 60`` shares the policy tier's ``_TIER_KEEP_MIN
  = 60`` lower-bound criterion (the policy private constant is NOT imported
  — the criterion origin is recorded here). Deferred criterion:
  ``score is None`` — not an improvement target but a separate-list
  **information isolation item** (no score assigned yet, so an improvement
  goal cannot stand — :162-consistent; ``missing_information_json`` content
  is also quoted in that item — stored limitation data). No targets at all:
  information isolation items present -> "보류 해소"-centered spec; absent
  -> ``ValueError("no improvement targets")``.
- **R-M5 — document structure.** Korean body (FR-11 heading names are
  canonical) + metadata block (generation source / analysis run id /
  recommendation category / overall confidence / generation warning —
  Flow D :61-62 boundary propagation).
- **R-M6 — content discipline.** Row-derived values only — score /
  category / constants / evidence id / label / limitations /
  missing_information text. The LLM ``reasoning`` text is **never cited**
  (P6-3 discipline mirror — judgement interpretation already lives in the
  policy output). No invented facts beyond the boilerplate prohibition
  wording.
- **R-M7 — determinism.** Same input -> same output (criterion lists follow
  ``DEFAULT_PROFILE`` order — P6-3 sort precedent; criteria outside the
  profile fall back to alphabetical). Korean body + criterion_id keeps the
  English identifiers.

Worker decisions recorded here (for the P6-6 report):

1. **Row scope for 작업 범위/금지 사항 limitations and missing_information**:
   the ``limitations_json`` / ``missing_information_json`` sorted-set unions
   cover **target rows** (weak + deferred) — fine rows (score >= 60) define
   no work and are excluded. A deferred row's missing_information is quoted
   both in 개선 목표 (R-M4 item quote, row-order verbatim) and in 작업 범위
   (sorted-set inventory) — two framings of the same stored data.
2. **관련 근거 is strictly weak-row scope** (R-M5 wording: "약점 criterion
   row들이 인용한 evidence_ids 합집합"): in a 보류-centered spec (no weak
   rows) the section states 없음 — deferred-row evidence ids are NOT unioned
   in (their evidence concerns missing information, quoted via
   missing_information in the goal/scope sections). Phase 7 UI can enrich
   via the Evidence Explorer.
3. **Criterion label display**: 개선 목표/기대 결과 lines use
   ``criterion_id (label)``; the 관련 근거 score list and 완료 조건
   enumeration use bare ``criterion_id`` (compact inventory). Criteria
   outside DEFAULT_PROFILE carry no label — bare id (no invention).
4. **Empty sub-blocks are omitted**: an empty limitations/missing union
   omits its sub-block (the six FR-11 headings always exist; no "없음"
   placeholder is invented for them). 완료 조건's weak-target clause is
   omitted when there are no weak targets (a 보류-centered spec carries
   only the 보류-resolution clause).
5. **보류 clause in 기대 결과/완료 조건**: when deferred rows exist, the
   resolution clause ("보류 항목 ... 재평가에서 score가 부여...") appears in
   both sections — mirroring the 개선 목표 보류-resolution goal (R-M5's
   기대 결과 wording is weak-criterion-specific; the 보류 clause is its
   counterpart, consistent with the R-M4 보류-centered branch).
"""

from collections.abc import Sequence

from app.domain.evaluation.models import Evaluation
from app.domain.evaluation.profile import DEFAULT_PROFILE
from app.domain.recommendation.models import Recommendation

# Ruling constants (R-M4 — Coordinator-fixed values; changing this requires
# Coordinator approval, see the module docstring). Shares the criterion with
# the policy tier's ``_TIER_KEEP_MIN = 60`` lower bound
# (application/recommendation/policy.py) — the policy private constant is NOT
# imported (R-M4); the criterion origin is recorded here.
_IMPROVE_TARGET_BELOW = 60

# DEFAULT_PROFILE order for the deterministic criterion lists (R-M7 — P6-3
# ``_criterion_sort_key`` precedent; criteria outside the profile sort
# alphabetically after the profiled ones).
_CRITERION_ORDER: dict[str, int] = {
    spec.criterion_id: index for index, spec in enumerate(DEFAULT_PROFILE.criteria)
}

# PRD-original Korean labels (DEFAULT_PROFILE — exact spelling, never
# re-translated; worker decision 3 display).
_LABEL_BY_CRITERION: dict[str, str] = {
    spec.criterion_id: spec.label for spec in DEFAULT_PROFILE.criteria
}

# R-M5 fixed boilerplate (금지 사항 — ruling wording; the full text is
# recorded in the P6-6 report): guardrails propagating the Flow D "자체 코드
# 수정 없음" boundary (:61-62) to the external coding Agent.
_PROHIBITION_ITEMS: tuple[str, ...] = (
    "저장소의 스크립트나 바이너리를 실행하지 않습니다.",
    "이 명시 범위의 외부 파일을 수정하지 않습니다.",
    "Git 히스토리 재작성, Force push, 삭제 등 파괴적 작업을 수행하지 않습니다.",
    "사용자 승인 전 신규 의존성 추가를 금지합니다.",
)

# R-M5 generation warning (Flow D :61-62 boundary — ruling wording).
_GENERATION_WARNING = (
    "AI 파생 초안 — 사용자 검토 필요; RepoLens는 코드를 수정하지 않으며, "
    "이 문서는 외부 코딩 Agent에 사용자가 복사·전달하기 위한 것이다"
)


def _criterion_sort_key(row: Evaluation) -> tuple[int, str]:
    """DEFAULT_PROFILE order; non-profile criteria sort after, alphabetically."""
    return (_CRITERION_ORDER.get(row.criterion, len(_CRITERION_ORDER)), row.criterion)


def _criterion_display(row: Evaluation) -> str:
    """``criterion_id (label)`` for profile criteria; bare id otherwise."""
    label = _LABEL_BY_CRITERION.get(row.criterion)
    if label is None:
        return row.criterion
    return f"{row.criterion} ({label})"


def generate_improvement_spec_markdown(
    *,
    repository_full_name: str,
    recommendation: Recommendation,
    evaluations: Sequence[Evaluation],
) -> str:
    """Generate the FR-11 improvement spec Markdown for an IMPROVE run.

    Pure string generator (R-M1/R-M3): no file writing, no DB, no LLM — the
    caller loads the rows and renders/displays/copies the result (Phase 7
    UI). Deterministic (R-M7): the same input rows always produce the same
    Markdown (profile-ordered criterion lists, sorted-set unions, fixed
    templates); row-derived values only (R-M6 — ``reasoning`` never cited).

    Args:
        repository_full_name: the repository full name for the header
            (``owner/name`` — display string, caller-supplied).
        recommendation: the persisted ``Recommendation`` row (P6-1 shape).
            Must carry ``recommended_category == "IMPROVE"`` (R-M3 guard).
        evaluations: the run's ``Evaluation`` rows (P5-5 persisted form).
            Must not be empty (R-M3 — P6-3/P6-4 precondition precedent).

    Returns:
        The Markdown document text (Korean body, FR-11 section order).

    Raises:
        ValueError: the category is not ``IMPROVE`` (Flow D is
            improvement-repository only), ``evaluations`` is empty, or no
            improvement targets exist and no information-isolation (deferred)
            items either (R-M4 — "no improvement targets").
    """
    if recommendation.recommended_category != "IMPROVE":
        raise ValueError(
            "generate_improvement_spec_markdown is limited to IMPROVE "
            "recommendations (Flow D is for improvement-recommended "
            f"repositories only); got {recommendation.recommended_category!r}"
        )
    if not evaluations:
        raise ValueError(
            "generate_improvement_spec_markdown requires at least one evaluation row"
        )

    ordered_rows = sorted(evaluations, key=_criterion_sort_key)
    weak_rows = [
        row
        for row in ordered_rows
        if row.score is not None and row.score < _IMPROVE_TARGET_BELOW
    ]
    deferred_rows = [row for row in ordered_rows if row.score is None]
    target_rows = weak_rows + deferred_rows

    if not weak_rows and not deferred_rows:
        raise ValueError(
            "no improvement targets: every criterion is scored and at least "
            f"{_IMPROVE_TARGET_BELOW}, and none is deferred"
        )

    # Worker decision 1: target-row (weak + deferred) unions; sorted sets
    # (P6-3 determinism precedent).
    limitations = sorted(
        {limitation for row in target_rows for limitation in row.limitations_json}
    )
    missing_items = sorted(
        {item for row in target_rows for item in (row.missing_information_json or ())}
    )

    lines: list[str] = []

    # --- Header + metadata block (R-M5) ---
    lines.append(f"# 개선 작업 명세서 — {repository_full_name}")
    lines.append("")
    lines.append("- 생성 출처: RepoLens 결정적 정책")
    lines.append(f"- 분석 run id: {recommendation.analysis_run_id}")
    lines.append(f"- 추천 카테고리: {recommendation.recommended_category}")
    lines.append(f"- overall confidence: {recommendation.overall_confidence}")
    lines.append(f"- 생성 경고: {_GENERATION_WARNING}")

    # --- 개선 목표 (R-M5: weak goals + 보류 해소 goals) ---
    lines.append("")
    lines.append("## 개선 목표")
    lines.append("")
    for row in weak_rows:
        lines.append(
            f"- {_criterion_display(row)}: 현재 score {row.score} — "
            f"{_IMPROVE_TARGET_BELOW} 이상 상승 방향"
        )
    for row in deferred_rows:
        lines.append(
            f"- {_criterion_display(row)}: 정보 보류 해소 — 재평가에서 근거 확보 방향"
        )
        # R-M4: the stored missing_information content is quoted in the item.
        for item in row.missing_information_json or ():
            lines.append(f"  - 결측 정보: {item}")

    # --- 관련 근거 (R-M5: weak-row evidence union + score list) ---
    lines.append("")
    lines.append("## 관련 근거")
    lines.append("")
    evidence_ids = sorted(
        {evidence_id for row in weak_rows for evidence_id in row.evidence_ids_json}
    )
    if evidence_ids:
        lines.append(
            f"- 근거 id (약점 criterion 인용 합집합): {', '.join(evidence_ids)}"
        )
    else:
        # Worker decision 2: no weak rows -> nothing to cite (보류-centered).
        lines.append("- 근거 id (약점 criterion 인용 합집합): 없음")
    if weak_rows:
        lines.append("- 약점 criterion score:")
        for row in weak_rows:
            lines.append(f"  - {row.criterion}: {row.score}")
    else:
        lines.append("- 약점 criterion score: 없음")

    # --- 작업 범위 (R-M5: weak list + limitations + missing items) ---
    lines.append("")
    lines.append("## 작업 범위")
    lines.append("")
    if weak_rows:
        weak_ids = ", ".join(row.criterion for row in weak_rows)
        lines.append(f"- 약점 criterion 목록: {weak_ids}")
    else:
        lines.append("- 약점 criterion 목록: 없음")
    if limitations:
        lines.append("- 평가에 기록된 limitation:")
        for limitation in limitations:
            lines.append(f"  - {limitation}")
    if missing_items:
        lines.append("- 결측 정보 항목:")
        for item in missing_items:
            lines.append(f"  - {item}")

    # --- 금지 사항 (R-M5: fixed boilerplate + limitations continued) ---
    lines.append("")
    lines.append("## 금지 사항")
    lines.append("")
    for item in _PROHIBITION_ITEMS:
        lines.append(f"- {item}")
    if limitations:
        lines.append("- 평가에 기록된 limitation (작업 시 계속 반영):")
        for limitation in limitations:
            lines.append(f"  - {limitation}")

    # --- 기대 결과 (R-M5: measurable >= target, per criterion) ---
    lines.append("")
    lines.append("## 기대 결과")
    lines.append("")
    for row in weak_rows:
        lines.append(
            f"- {_criterion_display(row)}: score가 "
            f"{_IMPROVE_TARGET_BELOW} 이상으로 상승 (현재 {row.score})."
        )
    if deferred_rows:
        # Worker decision 5: the 보류 counterpart of the weak-criterion clause.
        deferred_ids = ", ".join(row.criterion for row in deferred_rows)
        lines.append(
            f"- 보류 항목({deferred_ids}) 해소 — 재평가에서 score가 부여될 것."
        )

    # --- 완료 조건 (R-M5: deterministic, measurable) ---
    lines.append("")
    lines.append("## 완료 조건")
    lines.append("")
    if weak_rows:
        # Worker decision 4: omitted in a 보류-centered spec (no weak targets).
        weak_ids = ", ".join(row.criterion for row in weak_rows)
        lines.append(
            f"- 재평가 시 각 개선 target criterion의 score가 "
            f"{_IMPROVE_TARGET_BELOW} 이상일 것 ({weak_ids})."
        )
    if deferred_rows:
        lines.append("- 보류 항목이 해소되어 재평가에서 score가 부여되었을 것.")

    return "\n".join(lines) + "\n"


__all__ = [
    "generate_improvement_spec_markdown",
]
