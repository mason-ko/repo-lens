"""Comparison result validation: pair-aware Evidence references (Phase 8-3).

Server-side validation that a purpose-similarity judgement cites Evidence
IDs that actually exist in the grounding given to the LLM and belong to the
side they are attributed to - the evaluation pipeline's three-fold reference
check (``evaluation/validation.py`` :62-105 - existence + Repository +
AnalysisRun isolation) adapted to a comparison pair (R-83.4):

- **Existence (anti-forgery).** The cited ID must be in the union of both
  sides' grounding sets (documentation-category VALID rows - the R-83.4
  grounding ruling). An ID that is not in the union can never resolve to a
  real grounding row and is rejected; malformed strings are rejected the
  same way (evaluation mirror).
- **Side attribution (anti cross-side / cross-run).** The row's ``run_id``
  must belong to the side it is presented in and its ``repository_id`` must
  be consistent with that side's repository. The side's run anchor is
  derived from the side's facts (the P8-2 ``_run_anchor`` precedent - one
  side = one run; the caller fast-fails multi-run sides before reaching
  here); a side without facts has no anchor and its rows are unattributable
  (honest rejection - missing data is not a negative fact).

Forged / cross-side / cross-run citations reject the **whole result** (the
whole-result rejection convention - evaluation :133-139: a partially valid
result is never accepted).

Side-anchor derivation note (worker decision, P8-2 decision 11 precedent):
the minimal verifiable form is used - the side's repository comes from the
``Repository`` rows the caller passes (a direct check, stronger than P8-2's
within-side repository consistency, which facts-only inputs forced) and the
side's run anchor comes from the side's facts. The **full-form** run to
repository cross-validation (``AnalysisRun.repository_id`` ==
``Evidence.repository_id``, DATA_MODEL :85) needs ``AnalysisRun`` rows -
outside this module's input contract; handed to P8-4 (orchestration holds
the run rows).

ID normalization note (evaluation mirror): the LLM supplies Evidence IDs as
JSON strings while the domain model carries ``uuid.UUID`` ids; the lookup
maps are keyed by ``str(row.id)`` so string references match persisted UUID
ids. Messages quote the received value (rule-2 message discipline -
evaluation :117-118 mirror).

Scope note: the relation type is **not** validated here - it is never LLM
output (fixed ``PURPOSE_RELATION_TYPE`` constant, R-83.4; the schema carries
no relation-type field). rule-5 relevance (whether a cited Evidence is
relevant to the claim) stays out of scope, as in the evaluation pipeline.
"""

from collections.abc import Sequence
from uuid import UUID

from app.application.comparison.schemas import PurposeSimilarityResult
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository

# Side labels - the context's per-item ``side`` field vocabulary (context.py
# mirror; the labels are data-channel conventions, never LLM output).
SIDE_A = "a"
SIDE_B = "b"


class ComparisonEvidenceValidationError(Exception):
    """Evidence ID reference validation failed (pair-adapted)."""


def _check_side_attribution(
    evidence_id: str,
    row: Evidence,
    side: str,
    anchor: UUID | None,
    repository: Repository,
) -> str | None:
    """One side's attribution check; ``None`` when it holds, else the reason.

    Check order mirrors the evaluation reference check (repository first,
    then run): the row's ``repository_id`` must be the side's repository,
    and its ``analysis_run_id`` must be the side's fact-derived run anchor
    (``None`` anchor = the side carries no facts = unattributable).
    """
    if row.repository_id != repository.id:
        return (
            f"side {side} is repository {repository.id}, "
            f"but evidence '{evidence_id}' belongs to repository "
            f"{row.repository_id}"
        )
    if anchor is None:
        return (
            f"side {side} has no run anchor (its facts are empty), so "
            f"evidence '{evidence_id}' cannot be attributed to its run"
        )
    if row.analysis_run_id != anchor:
        return (
            f"side {side}'s run is {anchor}, but evidence '{evidence_id}' "
            f"belongs to analysis run {row.analysis_run_id}"
        )
    return None


def validate_purpose_result(
    result: PurposeSimilarityResult,
    grounding_a: Sequence[Evidence],
    grounding_b: Sequence[Evidence],
    anchor_a: UUID | None,
    anchor_b: UUID | None,
    repository_a: Repository,
    repository_b: Repository,
) -> None:
    """Validate every Evidence reference of one purpose-similarity result.

    For each cited ID: existence in the union of both sides' grounding
    sets, then side attribution (run anchor + repository consistency) for
    the side(s) the row appears in. One violation anywhere rejects the
    whole result (the established whole-result rejection convention).

    Args:
        result: the parsed LLM output to validate.
        grounding_a / grounding_b: one side's citable grounding set (the
            same sets the context presented - R-83.4 ruling).
        anchor_a / anchor_b: the sides' fact-derived run anchors (``None``
            when a side carries no facts - its rows are unattributable).
        repository_a / repository_b: the sides' ``Repository`` rows (the
            repository-consistency reference).

    Raises:
        ComparisonEvidenceValidationError: when a cited ID does not exist
            in the grounding union, or fails side attribution for every
            side it appears in.
    """
    lookup_a = {str(row.id): row for row in grounding_a}
    lookup_b = {str(row.id): row for row in grounding_b}

    for evidence_id in result.evidence_ids:
        sides: list[tuple[str, Evidence, UUID | None, Repository]] = []
        if evidence_id in lookup_a:
            sides.append((SIDE_A, lookup_a[evidence_id], anchor_a, repository_a))
        if evidence_id in lookup_b:
            sides.append((SIDE_B, lookup_b[evidence_id], anchor_b, repository_b))

        if not sides:
            raise ComparisonEvidenceValidationError(
                f"Evidence ID '{evidence_id}' does not exist in the "
                f"comparison grounding (neither side)"
            )

        # Side attribution: the citation is legitimate when it holds for
        # at least one side the row appears in (a pathological caller that
        # placed one row in both buckets cites real grounding - honest
        # acceptance; every containing side failing is a rejection).
        reasons = [
            reason
            for side, row, anchor, repository in sides
            if (
                reason := _check_side_attribution(
                    evidence_id, row, side, anchor, repository
                )
            )
            is not None
        ]
        if len(reasons) == len(sides):
            raise ComparisonEvidenceValidationError(
                f"Evidence '{evidence_id}' does not belong to either "
                f"comparison side: {'; '.join(reasons)}"
            )


__all__ = [
    "SIDE_A",
    "SIDE_B",
    "ComparisonEvidenceValidationError",
    "validate_purpose_result",
]
