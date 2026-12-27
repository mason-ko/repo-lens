"""Evaluation execution orchestration tests (Phase 5-4).

Covers the design-contract test list (DEVELOPMENT_PLAN Phase 5 tasks 8-10):
the end-to-end execution flow with a mocked LLM client (no real endpoint
calls — contract test 11), the wrapped failure modes (LLM adapter/timeout/
parse errors, schema parsing, Evidence validation), deferred-judgement
detection, limitations/missing-information collection, ``PROMPT_VERSION``
recording, and the ``PROMPT_VERSION`` constant.

The ``OpenAIClient`` is mocked with ``unittest.mock.MagicMock(spec=...)`` —
the contract requires mocking the client itself (the HTTP layer is already
covered by the P5-1 adapter tests, which use ``httpx.MockTransport``).
Domain rows are constructed in memory (no database session), mirroring the
P5-2/P5-3 test convention; all IDs are synthetic ``uuid4`` values.
"""

import json
import uuid
from datetime import datetime
from unittest.mock import MagicMock

import pytest

from app.application.evaluation import (
    EVALUATION_SYSTEM_PROMPT,
    PROMPT_VERSION,
    EvaluationResult,
    EvidenceValidationError,
    execute_evaluation,
    get_limitations_summary,
    get_missing_information_summary,
    has_deferred_judgement,
)
from app.application.evaluation.execution import EvaluationExecutionError
from app.application.evaluation.schemas import EvaluationCriterion
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.llm import (
    ChatCompletionResponse,
    LLMAdapterError,
    LLMParseError,
    LLMTimeoutError,
    OpenAIClient,
)

CREATED_AT = datetime(2026, 1, 1, 12, 0, 0)
UPDATED_AT = datetime(2026, 6, 15, 8, 30, 0)
COLLECTED_AT = datetime(2026, 7, 1, 9, 45, 30)


# --- fixtures (contract test 12: P5-2/P5-3 convention, synthetic rows) -------


@pytest.fixture
def repository() -> Repository:
    """The synthetic repository under evaluation."""
    return Repository(
        id=uuid.uuid4(),
        provider="GITHUB",
        external_id="123456789",
        full_name="octocat/hello-world",
        name="hello-world",
        description="A synthetic test repository",
        visibility="PUBLIC",
        html_url="https://github.com/octocat/hello-world",
        clone_url="https://github.com/octocat/hello-world.git",
        default_branch="main",
        created_at=CREATED_AT,
        updated_at=UPDATED_AT,
    )


@pytest.fixture
def analysis_run(repository: Repository) -> AnalysisRun:
    """The synthetic analysis run the facts/evidence belong to."""
    return AnalysisRun(
        id=uuid.uuid4(),
        repository_id=repository.id,
        status="SUCCEEDED",
        commit_sha="a" * 40,
        analyzer_version="1.0.0",
        evaluation_schema_version="1",
    )


@pytest.fixture
def facts(analysis_run: AnalysisRun) -> list[RepositoryFact]:
    """A small PRESENT fact set for the context builder."""
    return [
        RepositoryFact(
            id=uuid.uuid4(),
            analysis_run_id=analysis_run.id,
            category="structure",
            fact_key="structure.directories",
            value_json=json.dumps({"count": 10, "empty_count": 2}),
            availability="PRESENT",
            source_type="STATIC_ANALYSIS",
            collected_at=COLLECTED_AT,
        ),
        RepositoryFact(
            id=uuid.uuid4(),
            analysis_run_id=analysis_run.id,
            category="documentation",
            fact_key="readme",
            value_json=json.dumps({"paths": ["README.md"]}),
            availability="PRESENT",
            source_type="STATIC_ANALYSIS",
            collected_at=COLLECTED_AT,
        ),
    ]


@pytest.fixture
def evidence(repository: Repository, analysis_run: AnalysisRun) -> list[Evidence]:
    """Evidence rows belonging to the repository and run under evaluation."""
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
            category="documentation",
            source_type="FILE",
            source_path="README.md",
            observation="README.md present at the repository root",
        ),
    ]


# --- helpers -----------------------------------------------------------------


def make_llm_client(
    *, content: str | None = None, error: Exception | None = None
) -> MagicMock:
    """A mocked ``OpenAIClient`` — no real endpoint calls (contract test 11)."""
    client = MagicMock(spec=OpenAIClient)
    if error is not None:
        client.chat_completion.side_effect = error
    else:
        client.chat_completion.return_value = ChatCompletionResponse(
            content=content if content is not None else "",
            model="stub-model",
            finish_reason="stop",
            usage=None,
        )
    return client


def evaluation_payload(evidence: list[Evidence], **overrides: object) -> str:
    """A valid one-criterion EvaluationResult JSON string for ``evidence``."""
    criterion: dict[str, object] = {
        "criterion": "technical_depth",
        "score": 80,
        "reasoning": "Grounded in the collected evidence.",
        "evidence_ids": [str(row.id) for row in evidence],
        "confidence_label": "medium",
    }
    criterion.update(overrides)
    return json.dumps({"evaluations": [criterion]})


def _criterion(**overrides: object) -> EvaluationCriterion:
    """A valid criterion; ``overrides`` replace payload fields."""
    payload: dict[str, object] = {
        "criterion": "technical_depth",
        "score": 70,
        "reasoning": "Grounded in the collected evidence.",
        "evidence_ids": [str(uuid.uuid4())],
        "confidence_label": "medium",
    }
    payload.update(overrides)
    return EvaluationCriterion(**payload)


# --- execution flow (contract tests 1, 12) ------------------------------------


def test_execute_evaluation_returns_validated_result(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> None:
    # Context -> messages -> mocked LLM call -> schema parse -> validation.
    client = make_llm_client(content=evaluation_payload(evidence))
    result = execute_evaluation(repository, analysis_run, facts, evidence, client)
    assert isinstance(result, EvaluationResult)
    assert len(result.evaluations) == 1
    criterion = result.evaluations[0]
    assert criterion.criterion == "technical_depth"
    assert criterion.score == 80
    assert criterion.evidence_ids == [str(row.id) for row in evidence]
    assert criterion.confidence_label == "medium"


def test_execute_evaluation_sends_prompt_and_context_as_data(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> None:
    client = make_llm_client(content=evaluation_payload(evidence))
    execute_evaluation(repository, analysis_run, facts, evidence, client)
    client.chat_completion.assert_called_once()
    messages = client.chat_completion.call_args.args[0]
    assert [message.role for message in messages] == ["system", "user"]
    assert messages[0].content == EVALUATION_SYSTEM_PROMPT
    # The context reaches the model strictly as data in the user message.
    assert "octocat/hello-world" in messages[1].content
    assert str(evidence[0].id) in messages[1].content


def test_execute_evaluation_records_prompt_version(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> None:
    client = make_llm_client(content=evaluation_payload(evidence))
    execute_evaluation(repository, analysis_run, facts, evidence, client)
    assert analysis_run.prompt_version == PROMPT_VERSION


def test_prompt_version_not_recorded_when_execution_fails(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> None:
    # A failed execution produced no evaluation: the version is not recorded.
    client = make_llm_client(error=LLMAdapterError("endpoint down"))
    with pytest.raises(EvaluationExecutionError):
        execute_evaluation(repository, analysis_run, facts, evidence, client)
    assert analysis_run.prompt_version is None


# --- failure wrapping (contract tests 2-6) ------------------------------------


def test_llm_adapter_error_wrapped(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> None:
    client = make_llm_client(
        error=LLMAdapterError(
            "LLM endpoint returned an error (HTTP 500)", status_code=500
        )
    )
    with pytest.raises(EvaluationExecutionError) as exc_info:
        execute_evaluation(repository, analysis_run, facts, evidence, client)
    assert "LLM call failed" in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, LLMAdapterError)


def test_llm_timeout_error_wrapped(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> None:
    client = make_llm_client(error=LLMTimeoutError("LLM request timed out after 30s"))
    with pytest.raises(EvaluationExecutionError) as exc_info:
        execute_evaluation(repository, analysis_run, facts, evidence, client)
    assert "LLM call failed" in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, LLMTimeoutError)


def test_llm_parse_error_wrapped(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> None:
    client = make_llm_client(
        error=LLMParseError("LLM endpoint returned a non-JSON response")
    )
    with pytest.raises(EvaluationExecutionError) as exc_info:
        execute_evaluation(repository, analysis_run, facts, evidence, client)
    assert "LLM call failed" in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, LLMParseError)


def test_invalid_json_response_wrapped(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> None:
    client = make_llm_client(content="this is not json")
    with pytest.raises(EvaluationExecutionError) as exc_info:
        execute_evaluation(repository, analysis_run, facts, evidence, client)
    assert "Schema parsing failed" in str(exc_info.value)


def test_schema_violation_response_wrapped(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> None:
    # Valid JSON, but not the EvaluationResult shape (no evaluations list).
    client = make_llm_client(content=json.dumps({"criterion": "technical_depth"}))
    with pytest.raises(EvaluationExecutionError) as exc_info:
        execute_evaluation(repository, analysis_run, facts, evidence, client)
    assert "Schema parsing failed" in str(exc_info.value)


def test_unknown_evidence_id_wrapped(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
) -> None:
    # Schema-valid output, but the cited Evidence ID does not exist.
    payload = json.dumps(
        {
            "evaluations": [
                {
                    "criterion": "technical_depth",
                    "score": 80,
                    "reasoning": "Grounded in the collected evidence.",
                    "evidence_ids": [str(uuid.uuid4())],
                    "confidence_label": "medium",
                }
            ]
        }
    )
    client = make_llm_client(content=payload)
    with pytest.raises(EvaluationExecutionError) as exc_info:
        execute_evaluation(repository, analysis_run, facts, evidence, client)
    assert "Evidence validation failed" in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, EvidenceValidationError)


# --- deferred judgement and limitations (contract tests 7-9) ------------------


def test_has_deferred_judgement_true_when_score_is_none() -> None:
    result = EvaluationResult(
        evaluations=[
            _criterion(
                criterion="testing_verification",
                score=None,
                reasoning="No coverage data was collected.",
                confidence_label="low",
            ),
            _criterion(score=70),
        ]
    )
    assert has_deferred_judgement(result) is True


def test_has_deferred_judgement_false_when_all_scored() -> None:
    result = EvaluationResult(evaluations=[_criterion(score=70), _criterion(score=90)])
    assert has_deferred_judgement(result) is False


def test_get_limitations_summary_deduplicates() -> None:
    result = EvaluationResult(
        evaluations=[
            _criterion(limitations=["only some files were analyzed", "shallow scan"]),
            _criterion(
                criterion="documentation",
                confidence_label="low",
                limitations=["only some files were analyzed", "no CI metadata"],
            ),
        ]
    )
    assert get_limitations_summary(result) == [
        "no CI metadata",
        "only some files were analyzed",
        "shallow scan",
    ]


def test_get_missing_information_summary_deduplicates() -> None:
    result = EvaluationResult(
        evaluations=[
            _criterion(
                missing_information=["test coverage data", "CI run history"],
            ),
            _criterion(
                criterion="implementation_completeness",
                confidence_label="low",
                missing_information=["test coverage data", "dependency lockfiles"],
            ),
        ]
    )
    assert get_missing_information_summary(result) == [
        "CI run history",
        "dependency lockfiles",
        "test coverage data",
    ]


def test_prompt_version_constant() -> None:
    # Contract test 10: the version recorded on AnalysisRun.prompt_version.
    assert PROMPT_VERSION == "eval-v2"
