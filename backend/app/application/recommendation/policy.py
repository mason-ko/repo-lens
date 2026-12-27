"""Recommendation classification policy (Phase 6-3).

DEVELOPMENT_PLAN Phase 6 tasks 1-3 (:160-162): the recommendation
classification policy, the score/confidence separation, and the
conservative delete-candidate rule. Completion criteria :169 (every
recommendation carries rationale and grounding) and :170 (NEEDS_REVIEW
on insufficient information) are satisfied at policy level here;
persistence-level enforcement is P6-4.

Position in the pipeline (docs/ARCHITECTURE.md section 5, :131-196):
Recommendation Generation is an independent step between Evidence
Reference Validation and Human Review & Decision. The Recommendation
Service (:188-192) generates recommendations from evaluation results
and policy, treats deletion candidates conservatively, and returns
``NEEDS_REVIEW`` when grounding is insufficient or contradictory.

Coordinator rulings materialized here (P6-3 spec — the ruling constants
are recorded for the PROJECT_CONTEXT section 7.7 checkpoint and owner
review; do not change them without Coordinator approval):

- **R-P1 — deterministic policy engine, no additional LLM calls.**
  Section 5 runs a single LLM stage (:185, avoid unnecessary LLM
  calls); a recommendation is a deterministic function over the
  evaluation rows (the LLM-interpretation artifacts). FR-06's "AI
  recommendation" axis is the user decision — evaluation is AI output,
  so the derived recommendation is an AI recommendation too.
- **R-P2 — pure policy module.** No database access, no LLM calls, no
  ``Settings``: ``derive_recommendation`` is a pure function over the
  P5-5 persisted ``Evaluation`` rows (testability + section 5 stage
  separation). ``reasoning`` is received as input but never re-cited
  as fact in the output templates — only criterion/score derived
  values are used (LLM text is not a source of factual claims).
  ``grade`` is ignored (always NULL in the MVP — R4).
- **R-P3 — classification thresholds.** NEEDS_REVIEW gates fire in
  order, any one suffices (:170): (1) pending ratio >= 1/3 (meaningful
  information loss), (2) score conflict (>= 2 scores >= 80 and >= 2
  scores <= 40 — judgement conflict), (3) overall confidence LOW
  (R-P4 — insufficient grounding). After the gates, the tier on
  ``mean_score``: >= 80 ``PIN_CANDIDATE``, >= 60 ``KEEP``, >= 40
  ``IMPROVE``, < 40 ``ARCHIVE_CANDIDATE``.
- **DELETE_CANDIDATE is unreachable by design (R-P3 — task 3
  conservative policy).** FR-06's "multiple strong grounds" for
  duplication/needlessness cannot be established from a single
  repository evaluation (duplication/needlessness is the FR-08
  comparison scope — outside the MVP). This policy never produces
  ``DELETE_CANDIDATE``; the user decision (P6-5) remains the path to
  ``DELETE_CANDIDATE`` — the FR-06 separation of AI recommendation
  and user decision complements this conservativeness.
- **R-P4 — overall confidence (FR-07 — the LLM self-reported label
  alone must not be the sole basis).** Four weighted signals: evidence
  quantity (unique evidence ids >= 10 is +1, < 3 is -1, 3-9 neutral),
  information completeness (no pending and no missing information is
  +1, pending ratio >= 1/3 or >= n/2 rows carrying missing information
  is -1), label consistency (no LOW labels is +1, LOW ratio >= 1/3 is
  -1), score consistency (the gate-2 conflict condition is -1). Total
  >= +2 is ``HIGH``, <= -1 is ``LOW``, otherwise ``MEDIUM``. The LLM
  self-output ``confidence_label`` is reflected only as one signal
  (label consistency) — never as the sole basis (FR-07 :139). The
  FR-07 "source quality" signal is outside the MVP scope (Evaluation
  rows carry no source-quality information; recorded for the section
  7.7 checkpoint as a follow-up candidate).
- **R-P6 — input precondition.** Empty ``evaluations`` raises
  ``ValueError`` (caller precondition — the P5-4 empty-evidence
  precedent). P6-4 orchestration skips a run without grounding
  honestly (the P5-5 ``no_evidence`` precedent) and never reaches this
  policy.
- **R-P7 — rule-5 (evidence relevance) stays deferred.** The
  criterion <-> fact-category affinity mapping has no PRD basis
  (AGENTS.md rule 6 — never invent); a meaningless formal check would
  be validation theater. Second deferral — recorded for the section
  7.7 checkpoint and exposed in the owner report.

Input contract: P5-5 persisted ``Evaluation`` rows — ``confidence_label``
is uppercased (``HIGH``/``MEDIUM``/``LOW`` — the save path uppercases);
``missing_information_json`` may be ``None`` (R3) and is treated as an
empty list. Output assembly (R-P5): deterministic English templates
(ASCII — recorded worker decision); ``evidence_ids``/``limitations``
are sorted unions (P5-4 precedent); the per-criterion score list
follows ``DEFAULT_PROFILE`` order (criteria outside the profile sort
alphabetically after — recorded worker decision).
"""

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.evaluation.models import Evaluation
from app.domain.evaluation.profile import DEFAULT_PROFILE
from app.domain.recommendation.models import (
    validate_recommendation_confidence,
    validate_recommended_category,
)

# Ruling constants (R-P3/R-P4 — Coordinator-fixed values; changing any
# of them requires Coordinator approval, see the module docstring).
_TIER_PIN_MIN = 80
_TIER_KEEP_MIN = 60
_TIER_IMPROVE_MIN = 40
_PENDING_RATIO_MIN = 1 / 3
_CONFLICT_HIGH_MIN = 80
_CONFLICT_LOW_MAX = 40
_CONFLICT_MIN_COUNT = 2
_EVIDENCE_STRONG_AT = 10  # unique evidence ids >= 10 -> +1
_EVIDENCE_WEAK_BELOW = 3  # unique evidence ids < 3 -> -1 (3-9 neutral)
_CONFIDENCE_HIGH_MIN = 2  # signal total >= +2 -> HIGH
_CONFIDENCE_LOW_MAX = -1  # signal total <= -1 -> LOW

# DEFAULT_PROFILE order for the deterministic per-criterion score list
# (R-P5 item c). Criteria outside the profile sort alphabetically after
# the profiled ones (recorded worker decision).
_CRITERION_ORDER: dict[str, int] = {
    spec.criterion_id: index for index, spec in enumerate(DEFAULT_PROFILE.criteria)
}

# R-P5 item (e): the deletion-conservatism policy note. Included when
# the derived category is NEEDS_REVIEW or ARCHIVE_CANDIDATE — the
# categories where a reader would ask why not DELETE_CANDIDATE
# (recorded worker decision).
_DELETE_POLICY_NOTE = (
    "Policy note: DELETE_CANDIDATE is never produced by single-run policy - "
    "deletion candidacy requires multiple strong grounds (FR-08 comparison "
    "scope, outside the MVP); users may still record DELETE_CANDIDATE as "
    "their own decision (P6-5)."
)


@dataclass(frozen=True, slots=True)
class RecommendationDraft:
    """One derived recommendation, before persistence (R-P2).

    A pure data holder — saving is P6-4 (the UNIQUE 0..1 pre-check and
    the non-empty rationale/grounding enforcement live there). Field
    order mirrors the P6-3 spec; ``evidence_ids``/``limitations`` are
    sorted-union tuples (deterministic — P5-4 precedent). Frozen
    (``frozen=True, slots=True`` — the P6-2 pinned-vocabulary precedent).
    """

    recommended_category: str
    summary: str
    rationale: str
    overall_confidence: str
    evidence_ids: tuple[str, ...]
    limitations: tuple[str, ...]


def _criterion_sort_key(row: Evaluation) -> tuple[int, str]:
    """DEFAULT_PROFILE order; non-profile criteria sort after, alphabetically."""
    return (_CRITERION_ORDER.get(row.criterion, len(_CRITERION_ORDER)), row.criterion)


def derive_recommendation(evaluations: Sequence[Evaluation]) -> RecommendationDraft:
    """Derive one recommendation draft from evaluation rows (pure policy).

    Deterministic: the same input rows always produce the same draft
    (sorted unions, profile-ordered score list, fixed templates). No
    fact beyond row-derived values enters the output; the LLM
    ``reasoning`` text is never re-cited (R-P2).

    Args:
        evaluations: the run's ``Evaluation`` rows (P5-5 persisted form).
            Must not be empty (R-P6 — caller precondition; P6-4 skips a
            run without grounding before reaching this policy).

    Returns:
        The :class:`RecommendationDraft` — category and confidence
        validated against the domain constants (fast-fail), summary and
        rationale non-empty after strip (defensive, R-P5).

    Raises:
        ValueError: ``evaluations`` is empty, or a derived summary or
            rationale is empty after strip (defensive — the fixed
            templates cannot produce this today).
    """
    if not evaluations:
        raise ValueError("derive_recommendation requires at least one evaluation row")

    n = len(evaluations)
    scored = [row.score for row in evaluations if row.score is not None]
    pending_count = n - len(scored)
    pending_ratio = pending_count / n
    # Not computed when nothing is scored — gate 1 always fires first in
    # that case (pending ratio is 1), so the tier never divides by zero.
    mean_score = sum(scored) / len(scored) if scored else None

    # R-P5: deterministic sorted unions across all rows.
    evidence_ids = sorted({eid for row in evaluations for eid in row.evidence_ids_json})
    limitations = sorted(
        {limitation for row in evaluations for limitation in row.limitations_json}
    )

    # --- R-P4 confidence signals (FR-07: quality stays separate from
    # confidence; the LLM self-reported label is one signal, not the basis) ---
    # Signal 1: evidence quantity.
    if len(evidence_ids) >= _EVIDENCE_STRONG_AT:
        evidence_signal = 1
    elif len(evidence_ids) < _EVIDENCE_WEAK_BELOW:
        evidence_signal = -1
    else:
        evidence_signal = 0

    # Signal 2: information completeness (None missing list = empty — R3).
    rows_with_missing = sum(1 for row in evaluations if row.missing_information_json)
    if pending_ratio == 0 and rows_with_missing == 0:
        completeness_signal = 1
    elif pending_ratio >= _PENDING_RATIO_MIN or rows_with_missing >= n / 2:
        completeness_signal = -1
    else:
        completeness_signal = 0

    # Signal 3: label consistency (persisted form: uppercased labels).
    low_label_count = sum(1 for row in evaluations if row.confidence_label == "LOW")
    if low_label_count == 0:
        label_signal = 1
    elif low_label_count / n >= _PENDING_RATIO_MIN:
        label_signal = -1
    else:
        label_signal = 0

    # Signal 4: score consistency (the gate-2 conflict condition).
    high_score_count = sum(1 for score in scored if score >= _CONFLICT_HIGH_MIN)
    low_score_count = sum(1 for score in scored if score <= _CONFLICT_LOW_MAX)
    conflict = (
        high_score_count >= _CONFLICT_MIN_COUNT
        and low_score_count >= _CONFLICT_MIN_COUNT
    )
    score_signal = -1 if conflict else 0

    confidence_total = (
        evidence_signal + completeness_signal + label_signal + score_signal
    )
    if confidence_total >= _CONFIDENCE_HIGH_MIN:
        overall_confidence = "HIGH"
    elif confidence_total <= _CONFIDENCE_LOW_MAX:
        overall_confidence = "LOW"
    else:
        overall_confidence = "MEDIUM"

    # --- R-P3 NEEDS_REVIEW gates (evaluated in order; the first fired wins) ---
    gate_index: int | None = None
    gate_reason: str | None = None
    if pending_ratio >= _PENDING_RATIO_MIN:
        gate_index = 1
        gate_reason = (
            f"{pending_count} of {n} criteria deferred "
            f"(pending ratio {pending_ratio:.2f} >= 1/3)"
        )
    elif conflict:
        gate_index = 2
        gate_reason = (
            f"judgement conflict ({high_score_count} scores >= 80, "
            f"{low_score_count} scores <= 40)"
        )
    elif overall_confidence == "LOW":
        gate_index = 3
        gate_reason = f"overall confidence LOW (signal total {confidence_total})"

    if gate_reason is not None:
        category = "NEEDS_REVIEW"
    elif mean_score >= _TIER_PIN_MIN:
        # mean_score is a float here: gate 1 not fired -> pending ratio
        # < 1/3 -> at least one scored row exists (R-P3 aggregation note).
        category = "PIN_CANDIDATE"
    elif mean_score >= _TIER_KEEP_MIN:
        category = "KEEP"
    elif mean_score >= _TIER_IMPROVE_MIN:
        category = "IMPROVE"
    else:
        category = "ARCHIVE_CANDIDATE"

    # --- R-P5 summary (one line) ---
    if gate_reason is not None:
        summary = f"NEEDS_REVIEW: {gate_reason}"
    else:
        summary = (
            f"{category} derived from mean score {mean_score:.1f} over "
            f"{len(scored)} scored criteria ({pending_count} deferred); "
            f"overall confidence {overall_confidence}."
        )

    # --- R-P5 rationale (multi-line; row-derived facts only) ---
    rationale_lines: list[str] = []

    # (a) the fired gate and its values (or the clean pass).
    if gate_index is not None and gate_reason is not None:
        rationale_lines.append(f"Gate check: gate {gate_index} fired - {gate_reason}.")
    else:
        rationale_lines.append("Gate check: no NEEDS_REVIEW gate fired.")

    # (b) tier computation / aggregates.
    if gate_reason is not None:
        aggregates = (
            f"mean score {mean_score:.1f} over {len(scored)} scored criteria, "
            f"{pending_count} deferred of {n}"
            if mean_score is not None
            else f"no scored criteria (all {pending_count} of {n} deferred)"
        )
        rationale_lines.append(
            f"Tier: not applied (NEEDS_REVIEW gate fired); {aggregates}."
        )
    else:
        rationale_lines.append(
            f"Tier: mean score {mean_score:.1f} over {len(scored)} scored "
            f"criteria ({pending_count} deferred of {n}); thresholds PIN >= 80, "
            f"KEEP >= 60, IMPROVE >= 40, else ARCHIVE_CANDIDATE -> {category}."
        )

    # (e) the deletion-conservatism note (worker decision: only where a
    # reader would ask why not DELETE_CANDIDATE).
    if category in ("NEEDS_REVIEW", "ARCHIVE_CANDIDATE"):
        rationale_lines.append(_DELETE_POLICY_NOTE)

    # (c) per-criterion score list (DEFAULT_PROFILE order — deterministic).
    rationale_lines.append("Scores:")
    for row in sorted(evaluations, key=_criterion_sort_key):
        if row.score is None:
            rationale_lines.append(f"- {row.criterion}: deferred")
        else:
            rationale_lines.append(f"- {row.criterion}: {row.score}")

    # (d) confidence signal breakdown (values and total).
    rationale_lines.append(
        f"Confidence signals: evidence quantity {evidence_signal:+d} "
        f"({len(evidence_ids)} unique evidence ids); information completeness "
        f"{completeness_signal:+d} ({pending_count} pending of {n}, "
        f"{rows_with_missing} rows with missing information); label consistency "
        f"{label_signal:+d} ({low_label_count} LOW labels of {n}); score "
        f"consistency {score_signal:+d} ({high_score_count} scores >= 80, "
        f"{low_score_count} scores <= 40); total {confidence_total:+d} "
        f"-> {overall_confidence}."
    )

    rationale = "\n".join(rationale_lines)

    # Defensive (R-P5): the fixed templates always produce non-empty text;
    # fast-fail if a future template change ever yields empty content.
    if not summary.strip() or not rationale.strip():
        raise ValueError("recommendation draft summary and rationale must be non-empty")

    return RecommendationDraft(
        recommended_category=validate_recommended_category(category),
        summary=summary,
        rationale=rationale,
        overall_confidence=validate_recommendation_confidence(overall_confidence),
        evidence_ids=tuple(evidence_ids),
        limitations=tuple(limitations),
    )


__all__ = [
    "RecommendationDraft",
    "derive_recommendation",
]
