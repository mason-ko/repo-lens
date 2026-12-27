"""Purpose-similarity comparison tests (Phase 8-3, wave tasks 4-5).

Covers the R-83.8 scenario matrix for the LLM semantic layer: the fixed
system prompt + ``COMPARISON_PROMPT_VERSION`` pin, the strict single-dimension
output schema (score range/None-deferred, non-empty explanation, evidence_ids
>= 1 even when deferred, the three-level confidence vocabulary), the
pair-aware validation (forged / cross-side / cross-run citations, whole-result
rejection, the unattributable-side case), the execution flow (success, the
three wrapped LLM exception classes with ``__cause__``, malformed-JSON and
schema-violation wrapping, validation wrapping, the unwrapped grounding
precondition and multi-run fast-fail), the context builder (side labels, the
excerpt/content_hash exclusion pin, the per-side cap, the limits block, the
documentation summary honesty), the skip semantics (the reused
``no_citable_evidence`` precondition code, the new ``deferred_judgement``
code, the generated-dimension pin - the reverse of the P8-2 exclusion test),
and determinism (same input -> same context dict / same messages).

The ``OpenAIClient`` is mocked with ``unittest.mock.MagicMock(spec=...)`` -
the evaluation-execution-test convention (the HTTP layer is covered by the
P5-1 adapter tests). Domain rows are constructed in memory (no database
session); all IDs are fixed synthetic ``uuid.UUID(int=N)`` values (the
P8-2 policy-test convention).
"""

import inspect
import json
import uuid
from datetime import datetime
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.application.comparison import (
    COMPARISON_PROMPT_VERSION,
    COMPARISON_SYSTEM_PROMPT,
    COMPARISON_USER_PROMPT_TEMPLATE,
    PURPOSE_RELATION_TYPE,
    SKIP_DEFERRED_JUDGEMENT,
    SKIP_NO_CITABLE_EVIDENCE,
    ComparisonEvidenceValidationError,
    ComparisonSemanticError,
    PurposeSimilarityResult,
    build_comparison_context,
    build_comparison_messages,
    execute_purpose_comparison,
    is_deferred_judgement,
    purpose_grounding,
    validate_purpose_result,
)
from app.application.comparison.validation import SIDE_A, SIDE_B
from app.application.evaluation.limits import MAX_EVIDENCE_ITEMS
from app.domain.analysis.models import RepositoryFact
from app.domain.comparison.models import RELATION_TYPES
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.llm import (
    ChatCompletionResponse,
    LLMAdapterError,
    LLMParseError,
    LLMTimeoutError,
    OpenAIClient,
)

# Fixed ids for in-memory rows (the P8-2 policy-test convention).
_RUN_A = uuid.UUID(int=1)
_RUN_B = uuid.UUID(int=2)
_RUN_C = uuid.UUID(int=3)
_REPO_A = uuid.UUID(int=10)
_REPO_B = uuid.UUID(int=11)

CREATED_AT = datetime(2026, 1, 1, 12, 0, 0)
UPDATED_AT = datetime(2026, 6, 15, 8, 30, 0)

# The context evidence-item key set (side label + the evaluation contract
# fields; excerpt/content_hash absent - ARCHITECTURE section 10).
_EVIDENCE_ITEM_KEYS = {
    "side",
    "id",
    "category",
    "source_type",
    "source_path",
    "observation",
    "locator",
}


# --- fixtures (in-memory domain rows, no session) ----------------------------


def _repository(id_int: int, full_name: str, description: str | None) -> Repository:
    """One in-memory Repository row (the persisted shape)."""
    return Repository(
        id=uuid.UUID(int=id_int),
        provider="GITHUB",
        external_id=str(id_int),
        full_name=full_name,
        name=full_name.split("/")[1],
        description=description,
        visibility="PUBLIC",
        html_url=f"https://github.com/{full_name}",
        clone_url=f"https://github.com/{full_name}.git",
        default_branch="main",
        created_at=CREATED_AT,
        updated_at=UPDATED_AT,
    )


@pytest.fixture
def repository_a() -> Repository:
    return _repository(10, "octocat/alpha", "Alpha project purpose")


@pytest.fixture
def repository_b() -> Repository:
    # description None on purpose: the pass-through honesty pin (no invention).
    return _repository(11, "octocat/beta", None)


def _doc_fact(
    run_id: uuid.UUID,
    fact_key: str,
    value: dict,
    availability: str = "PRESENT",
) -> RepositoryFact:
    return RepositoryFact(
        analysis_run_id=run_id,
        category="documentation",
        fact_key=fact_key,
        value_json=json.dumps(value),
        availability=availability,
        source_type="FILE",
    )


@pytest.fixture
def facts_a() -> list[RepositoryFact]:
    """Side A: readme PRESENT, license ABSENT (definitive negative)."""
    return [
        _doc_fact(_RUN_A, "readme", {"paths": ["README.md"]}),
        _doc_fact(_RUN_A, "license", {"paths": []}, availability="ABSENT"),
    ]


@pytest.fixture
def facts_b() -> list[RepositoryFact]:
    """Side B: readme PRESENT with a truncated-scan partial flag, license PRESENT."""
    return [
        _doc_fact(_RUN_B, "readme", {"paths": ["README.md"], "partial": True}),
        _doc_fact(_RUN_B, "license", {"paths": ["LICENSE"]}),
    ]


def _evidence(
    run_id: uuid.UUID,
    repository_id: uuid.UUID,
    id_int: int,
    category: str = "documentation",
    validity: str = "VALID",
    observation: str = "README.md present at the repository root",
    source_type: str = "FILE",
    source_path: str | None = "README.md",
    locator: dict | None = None,
    excerpt: str | None = None,
    content_hash: str | None = None,
) -> Evidence:
    """One in-memory Evidence row (persisted shape, explicit id)."""
    return Evidence(
        id=uuid.UUID(int=id_int),
        analysis_run_id=run_id,
        repository_id=repository_id,
        category=category,
        source_type=source_type,
        source_path=source_path,
        locator_json=locator,
        observation=observation,
        excerpt=excerpt,
        content_hash=content_hash,
        validity_status=validity,
    )


@pytest.fixture
def evidence_a() -> list[Evidence]:
    """Side A grounding: 2 VALID documentation rows + a STALE row + an
    out-of-category VALID row (both must be filtered by purpose_grounding)."""
    return [
        _evidence(_RUN_A, _REPO_A, 100, observation="coverage grounding: readme"),
        _evidence(
            _RUN_A, _REPO_A, 101, source_path=None, observation="README.md FILE row"
        ),
        _evidence(
            _RUN_A,
            _REPO_A,
            102,
            validity="STALE",
            observation="stale documentation row",
        ),
        _evidence(
            _RUN_A,
            _REPO_A,
            103,
            category="structure",
            observation="out-of-category row",
        ),
    ]


@pytest.fixture
def evidence_b() -> list[Evidence]:
    """Side B grounding: 2 VALID documentation rows."""
    return [
        _evidence(_RUN_B, _REPO_B, 200, observation="coverage grounding: readme"),
        _evidence(_RUN_B, _REPO_B, 201, observation="LICENSE FILE row"),
    ]


# --- helpers -----------------------------------------------------------------


def make_llm_client(
    *, content: str | None = None, error: Exception | None = None
) -> MagicMock:
    """A mocked ``OpenAIClient`` - no real endpoint calls (P5-4 convention)."""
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


def comparison_payload(evidence_ids: list[str], **overrides: object) -> str:
    """A valid single-dimension comparison JSON string."""
    payload: dict[str, object] = {
        "score": 80,
        "explanation": "Grounded in the collected evidence.",
        "evidence_ids": evidence_ids,
        "confidence_label": "medium",
    }
    payload.update(overrides)
    return json.dumps(payload)


def _result(**overrides: object) -> PurposeSimilarityResult:
    """A valid PurposeSimilarityResult; ``overrides`` replace fields."""
    payload: dict[str, object] = {
        "score": 70,
        "explanation": "Grounded in the collected evidence.",
        "evidence_ids": [str(uuid.UUID(int=100))],
        "confidence_label": "medium",
    }
    payload.update(overrides)
    return PurposeSimilarityResult(**payload)


def _validate(
    result: PurposeSimilarityResult,
    grounding_a: list[Evidence],
    grounding_b: list[Evidence],
    anchor_a: uuid.UUID | None = _RUN_A,
    anchor_b: uuid.UUID | None = _RUN_B,
    repository_a: Repository | None = None,
    repository_b: Repository | None = None,
) -> None:
    """``validate_purpose_result`` with default side provenance."""
    validate_purpose_result(
        result,
        grounding_a,
        grounding_b,
        anchor_a,
        anchor_b,
        repository_a or _repository(10, "octocat/alpha", "A"),
        repository_b or _repository(11, "octocat/beta", "B"),
    )


# --- prompts: fixed constants + version pin ----------------------------------


def test_comparison_prompt_version_constant() -> None:
    # New-family first edition (the spec's proposed "compare-v1"); bump
    # discipline recorded in prompts.py (no column records it per row -
    # the DATA_MODEL gap, owner queue).
    assert COMPARISON_PROMPT_VERSION == "compare-v1"


def test_system_prompt_is_fixed_and_free_of_repository_input(
    repository_a: Repository, repository_b: Repository
) -> None:
    messages = build_comparison_messages({"probe": "data"})
    assert [message.role for message in messages] == ["system", "user"]
    assert messages[0].content == COMPARISON_SYSTEM_PROMPT
    # The fixed system prompt never contains repository input (section 10).
    assert repository_a.full_name not in messages[0].content
    assert repository_b.full_name not in messages[0].content


def test_user_prompt_embeds_context_as_data(repository_a: Repository) -> None:
    grounding = [_evidence(_RUN_A, _REPO_A, 100)]
    context = build_comparison_context(
        repository_a,
        _repository(11, "octocat/beta", None),
        [],
        [],
        grounding,
        grounding,
    )
    messages = build_comparison_messages(context)
    # The context reaches the model strictly as data in the user message.
    assert repository_a.full_name in messages[1].content
    assert str(grounding[0].id) in messages[1].content
    # The template's literal JSON braces survive str.format (the doubled-brace
    # convention): the output-structure skeleton is present, the placeholder
    # is substituted, and no doubled braces remain in the formatted message.
    assert '"confidence_label"' in messages[1].content
    assert "{context_json}" not in messages[1].content
    assert "{{" not in messages[1].content
    assert "{{" in COMPARISON_USER_PROMPT_TEMPLATE  # the source doubles them


# --- schema strictness (R-83.3) ----------------------------------------------


@pytest.mark.parametrize("score", [0, 50, 100, None])
def test_score_accepts_bounds_and_none(score: int | None) -> None:
    # 0 and 100 are real scores; None is the deferred judgement (never zero).
    result = _result(score=score)
    assert result.score == score


@pytest.mark.parametrize("score", [-1, 101])
def test_score_rejects_out_of_range(score: int) -> None:
    with pytest.raises(ValidationError):
        _result(score=score)


def test_score_none_is_deferred_not_zero() -> None:
    result = _result(score=None)
    assert result.score is None
    assert result.score != 0
    assert is_deferred_judgement(result) is True


@pytest.mark.parametrize("explanation", ["", "   ", "\n\t"])
def test_explanation_rejects_empty(explanation: str) -> None:
    with pytest.raises(ValidationError):
        _result(explanation=explanation)


def test_evidence_ids_require_at_least_one() -> None:
    with pytest.raises(ValidationError):
        _result(evidence_ids=[])
    assert _result(evidence_ids=[str(uuid.UUID(int=100))]).evidence_ids


def test_deferred_judgement_still_requires_evidence_ids() -> None:
    # An unevidenced deferral is rejected too: the citation must show the
    # insufficiency (evaluation :76-81 mirror - even deferred, >= 1).
    with pytest.raises(ValidationError):
        _result(score=None, evidence_ids=[])


@pytest.mark.parametrize("label", ["high", "medium", "low"])
def test_confidence_label_accepts_vocabulary(label: str) -> None:
    assert _result(confidence_label=label).confidence_label == label


@pytest.mark.parametrize("label", ["HIGH", "certain", ""])
def test_confidence_label_rejects_out_of_vocabulary(label: str) -> None:
    with pytest.raises(ValidationError):
        _result(confidence_label=label)


def test_optional_lists_default_to_empty() -> None:
    payload = {
        "score": 70,
        "explanation": "Grounded in the collected evidence.",
        "evidence_ids": [str(uuid.UUID(int=100))],
        "confidence_label": "medium",
    }
    result = PurposeSimilarityResult.model_validate(payload)
    assert result.limitations == []
    assert result.missing_information == []


# --- grounding filter + precondition (R-83.4 / R-83.7) ------------------------


def test_purpose_grounding_valid_documentation_only(
    evidence_a: list[Evidence],
) -> None:
    grounding = purpose_grounding(evidence_a)
    assert [row.id for row in grounding] == [
        uuid.UUID(int=100),
        uuid.UUID(int=101),
    ]
    # STALE/UNAVAILABLE = policy filter (not counted as rejections - P8-2);
    # out-of-category rows are not purpose grounding.
    assert all(row.validity_status == "VALID" for row in grounding)
    assert all(row.category == "documentation" for row in grounding)


def test_precondition_grounding_zero_raises_unwrapped(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
) -> None:
    # Side B has only a STALE documentation row -> grounding empty.
    evidence_b = [
        _evidence(_RUN_B, _REPO_B, 200, validity="STALE"),
    ]
    client = make_llm_client(content=comparison_payload([]))
    with pytest.raises(ValueError) as exc_info:
        execute_purpose_comparison(
            repository_a, repository_b, facts_a, facts_b, evidence_a, evidence_b, client
        )
    # Unwrapped (the :449-450 / 7.6 decision 7 precedent) - not an execution
    # failure, and the LLM is never called.
    assert not isinstance(exc_info.value, ComparisonSemanticError)
    assert "side b (0 rows)" in str(exc_info.value)
    client.chat_completion.assert_not_called()


def test_multi_run_side_fast_fail_unwrapped(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
) -> None:
    # One side = one run (the P8-2 decision 6 contract); the message quotes
    # the received ids (rule-2 discipline).
    spanning = facts_a + [
        _doc_fact(_RUN_B, "readme", {"paths": ["README.md"]}),
    ]
    client = make_llm_client(content=comparison_payload([]))
    with pytest.raises(ValueError) as exc_info:
        execute_purpose_comparison(
            repository_a,
            repository_b,
            spanning,
            facts_b,
            evidence_a,
            evidence_b,
            client,
        )
    assert str(_RUN_A) in str(exc_info.value)
    assert str(_RUN_B) in str(exc_info.value)
    client.chat_completion.assert_not_called()


def test_execute_signature_takes_no_session_or_run() -> None:
    # Purity contract at the signature level: the caller owns persistence
    # and the version gap (no run object, no session - the evaluation
    # execute_evaluation contract mirror).
    params = list(inspect.signature(execute_purpose_comparison).parameters)
    assert params == [
        "repository_a",
        "repository_b",
        "facts_a",
        "facts_b",
        "evidence_a",
        "evidence_b",
        "llm_client",
    ]


# --- execution flow (R-83.5) ---------------------------------------------------


def test_execute_purpose_comparison_success(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
) -> None:
    grounding_a = purpose_grounding(evidence_a)
    grounding_b = purpose_grounding(evidence_b)
    ids = [str(grounding_a[0].id), str(grounding_b[0].id)]
    client = make_llm_client(
        content=comparison_payload(ids, score=85, confidence_label="high")
    )
    result = execute_purpose_comparison(
        repository_a, repository_b, facts_a, facts_b, evidence_a, evidence_b, client
    )
    assert isinstance(result, PurposeSimilarityResult)
    assert result.score == 85
    assert result.confidence_label == "high"
    assert result.evidence_ids == ids
    assert is_deferred_judgement(result) is False


def test_execute_sends_fixed_system_prompt_and_context_as_data(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
) -> None:
    ids = [str(purpose_grounding(evidence_a)[0].id)]
    client = make_llm_client(content=comparison_payload(ids))
    execute_purpose_comparison(
        repository_a, repository_b, facts_a, facts_b, evidence_a, evidence_b, client
    )
    client.chat_completion.assert_called_once()
    messages = client.chat_completion.call_args.args[0]
    assert [message.role for message in messages] == ["system", "user"]
    assert messages[0].content == COMPARISON_SYSTEM_PROMPT
    assert repository_a.full_name in messages[1].content
    assert ids[0] in messages[1].content


def test_execute_deterministic_messages(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
) -> None:
    ids = [str(purpose_grounding(evidence_a)[0].id)]
    content = comparison_payload(ids)
    client_one = make_llm_client(content=content)
    client_two = make_llm_client(content=content)
    execute_purpose_comparison(
        repository_a, repository_b, facts_a, facts_b, evidence_a, evidence_b, client_one
    )
    execute_purpose_comparison(
        repository_a, repository_b, facts_a, facts_b, evidence_a, evidence_b, client_two
    )
    messages_one = client_one.chat_completion.call_args.args[0]
    messages_two = client_two.chat_completion.call_args.args[0]
    assert messages_one == messages_two


@pytest.mark.parametrize(
    "error, error_type",
    [
        (LLMAdapterError("LLM endpoint returned an error (HTTP 500)"), LLMAdapterError),
        (LLMTimeoutError("LLM request timed out after 30s"), LLMTimeoutError),
        (LLMParseError("LLM endpoint returned a non-JSON response"), LLMParseError),
    ],
)
def test_llm_errors_wrapped_with_cause(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
    error: Exception,
    error_type: type,
) -> None:
    client = make_llm_client(error=error)
    with pytest.raises(ComparisonSemanticError) as exc_info:
        execute_purpose_comparison(
            repository_a, repository_b, facts_a, facts_b, evidence_a, evidence_b, client
        )
    assert "LLM call failed" in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, error_type)


def test_invalid_json_response_wrapped(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
) -> None:
    client = make_llm_client(content="this is not json")
    with pytest.raises(ComparisonSemanticError) as exc_info:
        execute_purpose_comparison(
            repository_a, repository_b, facts_a, facts_b, evidence_a, evidence_b, client
        )
    assert "Schema parsing failed" in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, ValidationError)


def test_schema_violation_response_wrapped(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
) -> None:
    # Valid JSON, but missing the required fields (the untrusted response is
    # rejected at the schema gate before any use).
    client = make_llm_client(content=json.dumps({"score": 80}))
    with pytest.raises(ComparisonSemanticError) as exc_info:
        execute_purpose_comparison(
            repository_a, repository_b, facts_a, facts_b, evidence_a, evidence_b, client
        )
    assert "Schema parsing failed" in str(exc_info.value)


def test_validation_failure_wrapped(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
) -> None:
    # Schema-valid output, but the cited Evidence ID does not exist.
    forged = str(uuid.uuid4())
    client = make_llm_client(content=comparison_payload([forged]))
    with pytest.raises(ComparisonSemanticError) as exc_info:
        execute_purpose_comparison(
            repository_a, repository_b, facts_a, facts_b, evidence_a, evidence_b, client
        )
    assert "Evidence validation failed" in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, ComparisonEvidenceValidationError)


# --- validation: pair-aware reference checks (R-83.4) --------------------------


def test_valid_citations_pass() -> None:
    grounding_a = [_evidence(_RUN_A, _REPO_A, 100)]
    grounding_b = [_evidence(_RUN_B, _REPO_B, 200)]
    result = _result(
        evidence_ids=[str(grounding_a[0].id), str(grounding_b[0].id)],
    )
    _validate(result, grounding_a, grounding_b)  # no raise


def test_forged_evidence_id_rejected() -> None:
    grounding_a = [_evidence(_RUN_A, _REPO_A, 100)]
    forged = str(uuid.UUID(int=999))
    result = _result(evidence_ids=[forged])
    with pytest.raises(ComparisonEvidenceValidationError) as exc_info:
        _validate(result, grounding_a, [])
    # The message quotes the received value (rule-2 discipline).
    assert forged in str(exc_info.value)
    assert "does not exist" in str(exc_info.value)


def test_cross_side_attribution_rejected() -> None:
    # A row presented in side A's bucket but belonging to side B's run.
    row = _evidence(_RUN_B, _REPO_A, 100)
    result = _result(evidence_ids=[str(row.id)])
    with pytest.raises(ComparisonEvidenceValidationError) as exc_info:
        _validate(result, [row], [])
    assert str(row.id) in str(exc_info.value)
    assert "side a" in str(exc_info.value)


def test_cross_run_attribution_rejected() -> None:
    # A row belonging to a third run (neither side's anchor).
    row = _evidence(_RUN_C, _REPO_A, 100)
    result = _result(evidence_ids=[str(row.id)])
    with pytest.raises(ComparisonEvidenceValidationError):
        _validate(result, [row], [])


def test_repository_mismatch_rejected() -> None:
    # Side A's bucket holding a row of repository B (run matches side A).
    row = _evidence(_RUN_A, _REPO_B, 100)
    result = _result(evidence_ids=[str(row.id)])
    with pytest.raises(ComparisonEvidenceValidationError) as exc_info:
        _validate(result, [row], [])
    assert "repository" in str(exc_info.value)


def test_whole_result_rejection_single_bad_id() -> None:
    # One violation anywhere rejects the whole result (the :133-139
    # convention - a partially valid result is never accepted).
    grounding_a = [_evidence(_RUN_A, _REPO_A, 100)]
    forged = str(uuid.UUID(int=999))
    result = _result(evidence_ids=[str(grounding_a[0].id), forged])
    with pytest.raises(ComparisonEvidenceValidationError) as exc_info:
        _validate(result, grounding_a, [])
    assert forged in str(exc_info.value)


def test_unattributable_side_without_facts() -> None:
    # A side without facts has no run anchor: its grounding rows cannot be
    # attributed (honest rejection - missing data is not a negative fact).
    row = _evidence(_RUN_A, _REPO_A, 100)
    result = _result(evidence_ids=[str(row.id)])
    with pytest.raises(ComparisonEvidenceValidationError) as exc_info:
        _validate(result, [row], [], anchor_a=None)
    assert "no run anchor" in str(exc_info.value)


# --- context builder (R-83.6) ---------------------------------------------------


def test_context_side_labels_and_order(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
) -> None:
    grounding_a = purpose_grounding(evidence_a)
    grounding_b = purpose_grounding(evidence_b)
    context = build_comparison_context(
        repository_a, repository_b, facts_a, facts_b, grounding_a, grounding_b
    )
    items = context["evidence"]
    # Side A block first (id-ascending within the side), then side B.
    assert [item["side"] for item in items] == [SIDE_A] * 2 + [SIDE_B] * 2
    assert [item["id"] for item in items[:2]] == [str(row.id) for row in grounding_a]
    assert [item["id"] for item in items[2:]] == [str(row.id) for row in grounding_b]
    # The context presents exactly the grounding union (side-labeled).
    presented = {item["id"] for item in items}
    expected = {str(row.id) for row in [*grounding_a, *grounding_b]}
    assert presented == expected


def test_context_excludes_excerpt_and_content_hash(
    repository_a: Repository,
) -> None:
    # ARCHITECTURE section 10: the context must not carry source code - the
    # excerpt (a file excerpt) and content_hash are excluded (pin).
    row = _evidence(
        _RUN_A,
        _REPO_A,
        100,
        excerpt="raw source code that must NOT reach the context",
        content_hash="a" * 64,
    )
    context = build_comparison_context(
        repository_a,
        _repository(11, "octocat/beta", None),
        [],
        [],
        [row],
        [row],
    )
    assert set(context["evidence"][0]) == _EVIDENCE_ITEM_KEYS
    assert "raw source code" not in json.dumps(context)
    assert "a" * 64 not in json.dumps(context)


def test_context_evidence_cap_per_side(
    repository_a: Repository,
    repository_b: Repository,
) -> None:
    # The cap binds per side (worker decision): side A's 51 rows keep the
    # 50 lowest ids; side B is unaffected.
    grounding_a = [
        _evidence(_RUN_A, _REPO_A, 1000 + index)
        for index in range(MAX_EVIDENCE_ITEMS + 1)
    ]
    grounding_b = [_evidence(_RUN_B, _REPO_B, 200)]
    context = build_comparison_context(
        repository_a, repository_b, [], [], grounding_a, grounding_b
    )
    items = context["evidence"]
    side_a_items = [item for item in items if item["side"] == SIDE_A]
    side_b_items = [item for item in items if item["side"] == SIDE_B]
    assert len(side_a_items) == MAX_EVIDENCE_ITEMS
    assert len(side_b_items) == 1
    # id-ascending within the side: the highest id (the 51st) is dropped.
    assert side_a_items[-1]["id"] == str(uuid.UUID(int=1000 + MAX_EVIDENCE_ITEMS - 1))


def test_context_limits_block(repository_a: Repository) -> None:
    context = build_comparison_context(
        repository_a, _repository(11, "octocat/beta", None), [], [], [], []
    )
    # The limits block reports the caps that actually apply (the evaluation
    # precedent): only max_evidence_items binds this context.
    assert context["limits"] == {"max_evidence_items": MAX_EVIDENCE_ITEMS}
    assert MAX_EVIDENCE_ITEMS == 50


def test_context_repository_sections_no_invention(
    repository_a: Repository, repository_b: Repository
) -> None:
    context = build_comparison_context(repository_a, repository_b, [], [], [], [])
    for key in ("repository_a", "repository_b"):
        assert set(context[key]) == {
            "full_name",
            "description",
            "visibility",
            "default_branch",
            "provider",
            "created_at",
            "updated_at",
        }
    assert context["repository_a"]["full_name"] == "octocat/alpha"
    assert context["repository_a"]["created_at"] == "2026-01-01T12:00:00"
    # A None description passes through as None (Option A - no invention).
    assert context["repository_b"]["description"] is None


def test_context_documentation_summary(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
) -> None:
    context = build_comparison_context(
        repository_a, repository_b, facts_a, facts_b, [], []
    )
    # Side A: readme PRESENT (True), license ABSENT (the definitive False).
    assert context["documentation_a"] == {
        "has_readme": True,
        "has_license": False,
        "truncated_facts": [],
    }
    # Side B: both present; the partial readme discloses truncation (the
    # P8-2 truncated-disclosure carry-over).
    assert context["documentation_b"] == {
        "has_readme": True,
        "has_license": True,
        "truncated_facts": ["readme"],
    }


def test_context_unknown_documentation_is_none(repository_a: Repository) -> None:
    # UNKNOWN never becomes a fabricated negative (decision 3 discipline).
    facts = [
        _doc_fact(
            _RUN_A,
            "readme",
            {"errors": [{"kind": "scan_truncated"}], "partial": True},
            availability="UNKNOWN",
        ),
    ]
    context = build_comparison_context(
        repository_a, _repository(11, "octocat/beta", None), facts, [], [], []
    )
    assert context["documentation_a"]["has_readme"] is None
    assert context["documentation_a"]["has_license"] is None
    assert context["documentation_a"]["truncated_facts"] == ["readme"]


def test_context_determinism_and_order_independence(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: list[RepositoryFact],
    facts_b: list[RepositoryFact],
    evidence_a: list[Evidence],
    evidence_b: list[Evidence],
) -> None:
    grounding_a = purpose_grounding(evidence_a)
    grounding_b = purpose_grounding(evidence_b)
    context_one = build_comparison_context(
        repository_a, repository_b, facts_a, facts_b, grounding_a, grounding_b
    )
    # Fresh instances with the same values + a shuffled input order: the
    # context is deterministic and independent of input order (R-83.6).
    repository_a_copy = _repository(10, "octocat/alpha", "Alpha project purpose")
    repository_b_copy = _repository(11, "octocat/beta", None)
    facts_a_copy = list(facts_a)
    facts_b_copy = list(facts_b)
    grounding_a_copy = list(reversed(grounding_a))
    context_two = build_comparison_context(
        repository_a_copy,
        repository_b_copy,
        facts_a_copy,
        facts_b_copy,
        grounding_a_copy,
        grounding_b,
    )
    assert context_one == context_two


# --- skip semantics + generated-dimension pin (R-83.7 / R-83.4) ----------------


def test_skip_deferred_judgement_code_verbatim() -> None:
    # The new LLM-layer skip code (worker-nominated from the spec's
    # candidates; has_deferred_judgement vocabulary mirror; owner-review
    # grade - recorded in the report). P8-4 consumes the string verbatim.
    assert SKIP_DEFERRED_JUDGEMENT == "deferred_judgement"


def test_skip_no_citable_evidence_reuse() -> None:
    # The grounding-precondition skip reuses the P8-2 code (meaning
    # congruent: zero citable Evidence).
    assert SKIP_NO_CITABLE_EVIDENCE == "no_citable_evidence"


def test_is_deferred_judgement_distinguishes_none_from_zero() -> None:
    assert is_deferred_judgement(_result(score=None)) is True
    # A computed zero is a real score, not a deferral (NULL != 0 discipline).
    assert is_deferred_judgement(_result(score=0)) is False
    assert is_deferred_judgement(_result(score=100)) is False


def test_purpose_relation_type_constant_surface() -> None:
    # The fixed dimension of this wave (R-83.4): the LLM output never
    # carries a relation type; the constant is applied at the P8-4 mapping.
    assert PURPOSE_RELATION_TYPE == "PURPOSE_SIMILARITY"
    assert PURPOSE_RELATION_TYPE in RELATION_TYPES
    # The package surface exposes exactly one relation-type constant - the
    # other three types have no LLM-layer generator (the reverse of the
    # P8-2 exclusion pin: compare_runs generates TECH/STRUCTURE only).
    import app.application.comparison as package

    relation_constants = [
        name for name in package.__all__ if name.endswith("RELATION_TYPE")
    ]
    assert relation_constants == ["PURPOSE_RELATION_TYPE"]


def test_schema_carries_no_relation_type_field() -> None:
    # Single-dimension output: no relation_type / criterion field - the LLM
    # does not receive (and cannot forge) the dimension identity.
    assert "relation_type" not in PurposeSimilarityResult.model_fields
    assert "criterion" not in PurposeSimilarityResult.model_fields
