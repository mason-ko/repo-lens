"""Evaluation result validation tests: criterion vocabulary + Evidence references.

Covers the design-contract test list (DEVELOPMENT_PLAN Phase 5 task 7;
ARCHITECTURE.md section 6): valid references pass, unknown IDs rejected,
cross-Repository / cross-AnalysisRun references rejected (run isolation),
partial failure among multiple references, malformed IDs rejected, and
whole-result validation via ``validate_evaluation_result``.

P6-2 addition (rule-2 — ARCHITECTURE.md section 6 :220): the criterion
vocabulary check — every criterion must be a registered
``PROFILE_CRITERION_IDS`` id (PRD FR-05 evaluation profile). Covered here
because the check lives in ``validation.py`` and shares these fixtures:
all ten profile ids pass, unregistered criteria (Korean label / case
variant / arbitrary string) are rejected, surrounding whitespace is
stripped before the exact match, and one violation among multiple
evaluations rejects the whole result (the established whole-rejection
convention).

Domain rows are constructed in memory (no database session): validation is a
pure function over model attributes, mirroring the P5-2 test convention. All
IDs are synthetic ``uuid4`` values; the LLM-facing reference side uses their
string form (the schema carries ``list[str]``), which is exactly the
str-vs-UUID boundary ``validation.py`` normalizes.
"""

import uuid

import pytest

from app.application.evaluation.schemas import EvaluationCriterion, EvaluationResult
from app.application.evaluation.validation import (
    CriterionValidationError,
    EvidenceValidationError,
    validate_evaluation_result,
    validate_evidence_references,
)
from app.domain.analysis.models import AnalysisRun
from app.domain.evaluation.profile import PROFILE_CRITERION_IDS
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository


@pytest.fixture
def repository() -> Repository:
    """The synthetic repository under evaluation."""
    return Repository(
        id=uuid.uuid4(),
        provider="GITHUB",
        external_id="123456789",
        full_name="octocat/hello-world",
        name="hello-world",
        visibility="PUBLIC",
        html_url="https://github.com/octocat/hello-world",
        clone_url="https://github.com/octocat/hello-world.git",
    )


@pytest.fixture
def analysis_run(repository: Repository) -> AnalysisRun:
    """The synthetic analysis run for the repository under evaluation."""
    return AnalysisRun(
        id=uuid.uuid4(),
        repository_id=repository.id,
        status="SUCCEEDED",
        analyzer_version="1.0.0",
        evaluation_schema_version="1",
    )


@pytest.fixture
def evidence_list(repository: Repository, analysis_run: AnalysisRun) -> list[Evidence]:
    """Evidence rows that belong to the repository and the run under test."""
    return [
        Evidence(
            id=uuid.uuid4(),
            analysis_run_id=analysis_run.id,
            repository_id=repository.id,
            category="structure",
            source_type="STATIC_ANALYSIS",
            observation="directories: 10 (empty: 2)",
        ),
        Evidence(
            id=uuid.uuid4(),
            analysis_run_id=analysis_run.id,
            repository_id=repository.id,
            category="manifest",
            source_type="MANIFEST",
            source_path="package.json",
            observation="manifest declares 1 dependency",
        ),
    ]


def _criterion(evidence: list[Evidence], **overrides: object) -> EvaluationCriterion:
    """A valid criterion referencing the given evidence rows (string IDs)."""
    payload: dict[str, object] = {
        "criterion": "technical_depth",
        "score": 80,
        "reasoning": "Grounded in the collected evidence.",
        "evidence_ids": [str(row.id) for row in evidence],
        "confidence_label": "medium",
    }
    payload.update(overrides)
    return EvaluationCriterion(**payload)


def test_valid_references_pass(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    # Every referenced ID exists and belongs to the same Repository/Run.
    validate_evidence_references(
        _criterion(evidence_list), evidence_list, repository, analysis_run
    )
    # A single-row reference passes as well.
    validate_evidence_references(
        _criterion(evidence_list[:1]), evidence_list, repository, analysis_run
    )


def test_unknown_evidence_id_rejected(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    evaluation = _criterion(evidence_list, evidence_ids=[str(uuid.uuid4())])
    with pytest.raises(EvidenceValidationError) as exc_info:
        validate_evidence_references(
            evaluation, evidence_list, repository, analysis_run
        )
    assert "does not exist" in str(exc_info.value)


def test_malformed_evidence_id_rejected(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    # A non-UUID string can never resolve to a real row: same rejection as
    # an unknown ID (no forged IDs — ARCHITECTURE.md section 10).
    evaluation = _criterion(evidence_list, evidence_ids=["not-a-uuid"])
    with pytest.raises(EvidenceValidationError) as exc_info:
        validate_evidence_references(
            evaluation, evidence_list, repository, analysis_run
        )
    assert "does not exist" in str(exc_info.value)


def test_evidence_from_other_repository_rejected(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    # Grounding from a *different* repository (its own run) — the repository
    # isolation check must fire before the run check.
    foreign = Evidence(
        id=uuid.uuid4(),
        analysis_run_id=uuid.uuid4(),
        repository_id=uuid.uuid4(),
        category="structure",
        source_type="STATIC_ANALYSIS",
        observation="evidence from another repository",
    )
    evaluation = _criterion([*evidence_list, foreign])
    with pytest.raises(EvidenceValidationError) as exc_info:
        validate_evidence_references(
            evaluation, [*evidence_list, foreign], repository, analysis_run
        )
    assert "belongs to repository" in str(exc_info.value)


def test_evidence_from_other_analysis_run_rejected(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    # Grounding from an *earlier run of the same repository* — the run
    # isolation check must fire (grounding never mixes across runs).
    earlier_run = Evidence(
        id=uuid.uuid4(),
        analysis_run_id=uuid.uuid4(),
        repository_id=repository.id,
        category="git",
        source_type="GIT_HISTORY",
        observation="commit history from an earlier run",
    )
    evaluation = _criterion([*evidence_list, earlier_run])
    with pytest.raises(EvidenceValidationError) as exc_info:
        validate_evidence_references(
            evaluation, [*evidence_list, earlier_run], repository, analysis_run
        )
    assert "belongs to analysis run" in str(exc_info.value)


def test_one_invalid_reference_among_many_rejected(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    # Three references, one unknown: the whole evaluation is rejected.
    mixed = [str(row.id) for row in evidence_list] + [str(uuid.uuid4())]
    evaluation = _criterion(evidence_list, evidence_ids=mixed)
    with pytest.raises(EvidenceValidationError):
        validate_evidence_references(
            evaluation, evidence_list, repository, analysis_run
        )


def test_validate_evaluation_result_rejects_when_any_criterion_invalid(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    good = _criterion(evidence_list[:1])
    bad = _criterion(evidence_list, evidence_ids=[str(uuid.uuid4())])
    result = EvaluationResult(evaluations=[good, bad])
    with pytest.raises(EvidenceValidationError):
        validate_evaluation_result(result, evidence_list, repository, analysis_run)


def test_validate_evaluation_result_passes_when_all_references_valid(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    result = EvaluationResult(
        evaluations=[
            _criterion(evidence_list[:1]),
            _criterion(evidence_list[1:], criterion="documentation"),
        ]
    )
    validate_evaluation_result(result, evidence_list, repository, analysis_run)


# --- P6-2: rule-2 criterion vocabulary (evaluation profile) -------------------


def test_validate_evaluation_result_accepts_all_profile_criterion_ids(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    # Every registered profile id (PRD FR-05 vocabulary) passes.
    for criterion_id in sorted(PROFILE_CRITERION_IDS):
        result = EvaluationResult(
            evaluations=[_criterion(evidence_list, criterion=criterion_id)]
        )
        validate_evaluation_result(result, evidence_list, repository, analysis_run)


def test_unregistered_criterion_rejected(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    # The category error subclasses EvidenceValidationError so the Phase 5
    # execution wrapper keeps catching every validation failure unchanged
    # (P6-2 worker decision).
    assert issubclass(CriterionValidationError, EvidenceValidationError)
    # Strict exact match: Korean label, case variant, pre-P6-2 free-form
    # sample and typo are all rejected — never mapped to the closest id.
    for bad in ("구현 완성도", "Technical_Depth", "code_quality", "technical_dept"):
        result = EvaluationResult(
            evaluations=[_criterion(evidence_list, criterion=bad)]
        )
        with pytest.raises(CriterionValidationError):
            validate_evaluation_result(result, evidence_list, repository, analysis_run)


def test_criterion_whitespace_padded_id_accepted(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    # "strip 후" tolerance (P6-2 spec): surrounding whitespace is stripped
    # before the exact match (the schema's empty-check strips the same way).
    result = EvaluationResult(
        evaluations=[_criterion(evidence_list, criterion=" technical_depth ")]
    )
    validate_evaluation_result(result, evidence_list, repository, analysis_run)


def test_one_unregistered_criterion_among_many_rejects_whole_result(
    repository: Repository,
    analysis_run: AnalysisRun,
    evidence_list: list[Evidence],
) -> None:
    # Whole-result rejection convention — consistent with the Evidence
    # validation above: one violation anywhere rejects the whole result.
    good = _criterion(evidence_list[:1])
    bad = _criterion(evidence_list, criterion="code_quality")
    result = EvaluationResult(evaluations=[good, bad])
    with pytest.raises(CriterionValidationError):
        validate_evaluation_result(result, evidence_list, repository, analysis_run)
