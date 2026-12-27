"""Evaluation execution orchestration (Phase 5-4).

DEVELOPMENT_PLAN Phase 5 tasks 8-10. The end-to-end evaluation flow that
ties the Phase 5 infrastructure together: bounded context building (P5-2)
-> prompt messages (P5-2) -> LLM call (P5-1 adapter) -> strict output-schema
parsing (P5-3) -> Evidence-ID reference validation (P5-3), returning the
validated :class:`~app.application.evaluation.schemas.EvaluationResult`.

Single responsibility: this module *executes* an evaluation; persisting the
result is the caller's responsibility (the function takes no database
session). Every execution failure is wrapped in
:class:`EvaluationExecutionError` (original chained as ``__cause__``) so
callers handle them uniformly.

Deferred judgement and limitations (task 9): a criterion with ``score=None``
is a *deferred judgement* — insufficient evidence, the score omitted and
never fabricated (ARCHITECTURE.md section 6; AGENTS.md "missing data is not
a negative fact"). Phase 6 maps deferred judgements to a review-needed
recommendation; ``limitations`` and ``missing_information`` feed the UI and
improvement suggestions via the summary helpers below.

Re-evaluation direction (ARCHITECTURE.md section 7, task 10): a
re-evaluation runs as a *new* ``AnalysisRun`` and never overwrites earlier
results; a different ``prompt_version`` counts as a different prompt (a
re-evaluation trigger). The concrete re-evaluation service (e.g.
``reevaluate_repository``) is a later task (P5-5); here ``PROMPT_VERSION``
is recorded on the run object in memory — the session commit stays with the
caller.

Security discipline (ARCHITECTURE.md section 10): the LLM response is
untrusted until it passes schema parsing and Evidence validation — nothing
from it is used before both. Exception messages never carry API keys or
authorization headers (the wrapped adapter exceptions are already sanitized
by the LLM layer; repository content never reaches an exception message).
"""

from pydantic import ValidationError

from app.application.evaluation.context import build_evaluation_context
from app.application.evaluation.prompts import (
    PROMPT_VERSION,
    build_evaluation_messages,
)
from app.application.evaluation.schemas import EvaluationResult
from app.application.evaluation.validation import (
    EvidenceValidationError,
    validate_evaluation_result,
)
from app.domain.analysis.models import AnalysisRun, RepositoryFact
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.llm.client import OpenAIClient
from app.infrastructure.llm.exceptions import (
    LLMAdapterError,
    LLMParseError,
    LLMTimeoutError,
)
from app.infrastructure.llm.models import ChatCompletionResponse


class EvaluationExecutionError(Exception):
    """Evaluation execution failed (LLM call, schema parsing, or validation)."""


def execute_evaluation(
    repository: Repository,
    analysis_run: AnalysisRun,
    facts: list[RepositoryFact],
    evidence: list[Evidence],
    llm_client: OpenAIClient,
) -> EvaluationResult:
    """Execute one repository evaluation end to end.

    Flow: bounded context (P5-2) -> prompt messages (P5-2) -> LLM call
    (P5-1) -> strict schema parsing (P5-3) -> Evidence-ID validation
    (P5-3) -> ``PROMPT_VERSION`` recorded on the run object.

    Args:
        repository: the repository under evaluation.
        analysis_run: the analysis run whose facts/evidence are evaluated;
            its ``prompt_version`` is set in memory on success (the caller
            owns the session commit — this function takes no session).
        facts: the run's ``RepositoryFact`` rows (context-builder input).
        evidence: the run's ``Evidence`` rows (context + validation input).
        llm_client: the OpenAI-compatible client for the evaluation call.

    Returns:
        The validated :class:`EvaluationResult`.

    Raises:
        EvaluationExecutionError: the LLM call failed
            (``LLMAdapterError``/``LLMTimeoutError``/``LLMParseError``), the
            response failed schema parsing, or Evidence validation failed.
            The original exception is chained as ``__cause__``.
    """
    # 1. Bounded structured context (P5-2). Raises ValueError when there is
    # no grounding evidence at all — a precondition the caller must satisfy,
    # not an execution failure (kept unwrapped per the design contract).
    context = build_evaluation_context(repository, analysis_run, facts, evidence)

    # 2. Prompt messages: fixed system prompt + the context strictly as data
    # in the user message (P5-2).
    messages = build_evaluation_messages(context)

    # 3. LLM call (P5-1 adapter). All adapter failures are wrapped; the
    # adapter's own messages are already secret-sanitized (section 10).
    try:
        response: ChatCompletionResponse = llm_client.chat_completion(messages)
    except (LLMAdapterError, LLMTimeoutError, LLMParseError) as exc:
        raise EvaluationExecutionError(f"LLM call failed: {exc}") from exc

    # 4. Strict output-schema parsing (P5-3). The response is untrusted:
    # invalid JSON or a schema violation fails here, before any use.
    try:
        result = EvaluationResult.model_validate_json(response.content)
    except ValidationError as exc:
        raise EvaluationExecutionError(f"Schema parsing failed: {exc}") from exc

    # 5. Evidence-ID reference validation (P5-3): existence plus Repository
    # and AnalysisRun isolation — no forged or cross-run grounding.
    try:
        validate_evaluation_result(result, evidence, repository, analysis_run)
    except EvidenceValidationError as exc:
        raise EvaluationExecutionError(f"Evidence validation failed: {exc}") from exc

    # 6. Record the prompt version on the run (ARCHITECTURE section 7). The
    # row object is mutated in memory only; persisting it is the caller's
    # responsibility (P5-5 owns the persistence/re-evaluation flow). Set
    # only on success — a failed execution produced no evaluation.
    analysis_run.prompt_version = PROMPT_VERSION

    return result


def has_deferred_judgement(result: EvaluationResult) -> bool:
    """Whether any criterion defers its judgement (``score is None``).

    ``None`` expresses insufficient evidence (the score is omitted, never
    fabricated); Phase 6 maps a deferred judgement to a review-needed
    recommendation.
    """
    return any(evaluation.score is None for evaluation in result.evaluations)


def get_limitations_summary(result: EvaluationResult) -> list[str]:
    """Distinct limitations across all criteria, sorted deterministically.

    Limitations describe what the evaluation could not cover (e.g. only part
    of the files were analyzed); the UI surfaces them.
    """
    collected: list[str] = []
    for evaluation in result.evaluations:
        collected.extend(evaluation.limitations)
    return sorted(set(collected))


def get_missing_information_summary(result: EvaluationResult) -> list[str]:
    """Distinct missing-information items across all criteria, sorted.

    Missing information records what the evidence lacked (e.g. no test
    coverage data); it feeds improvement suggestions.
    """
    collected: list[str] = []
    for evaluation in result.evaluations:
        collected.extend(evaluation.missing_information)
    return sorted(set(collected))


__all__ = [
    "EvaluationExecutionError",
    "execute_evaluation",
    "get_limitations_summary",
    "get_missing_information_summary",
    "has_deferred_judgement",
]
