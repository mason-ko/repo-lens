"""Purpose-similarity comparison execution (Phase 8-3).

DEVELOPMENT_PLAN Phase 8 tasks 4-5. The end-to-end LLM comparison flow that
ties the Phase 8-3 modules together: grounding precondition -> bounded
context building (P8-3 ``context.py``) -> prompt messages (``prompts.py``)
-> LLM call (P5-1 adapter, injected) -> strict output-schema parsing
(``schemas.py``) -> pair-aware Evidence-reference validation
(``validation.py``), returning the validated
:class:`~app.application.comparison.schemas.PurposeSimilarityResult`.

Single responsibility: this module *executes* one purpose-similarity
comparison; persisting the result is the caller's responsibility (the
function takes no database session - the evaluation ``execute_evaluation``
contract mirror). Execution failures (LLM call, schema parsing, validation)
are wrapped in :class:`ComparisonSemanticError` (original chained as
``__cause__``); the grounding precondition and the input-contract
fast-fails propagate as **unwrapped** ``ValueError`` - a precondition the
caller must satisfy is not an execution failure (the evaluation precedent:
``build_evaluation_context`` :449-450, PROJECT_CONTEXT 7.6 decision 7
"propagates unwrapped", decision 11 "missing data is not a negative
fact").

Skip semantics (R-83.7 - P8-4 consumes the codes verbatim):

- **Grounding precondition failure** (either side's grounding set is
  empty) maps to the P8-2 skip code ``SKIP_NO_CITABLE_EVIDENCE``
  (``no_citable_evidence`` - reused; the meaning is congruent: zero
  citable Evidence). The reusable pre-check shape: call
  :func:`purpose_grounding` on both sides; either list empty -> skip
  (worker decision - function shape, documented rule).
- **LLM deferred judgement** (``score is None``) maps to the new skip code
  :data:`SKIP_DEFERRED_JUDGEMENT` (``deferred_judgement`` - nominated
  from the spec's candidates; ``has_deferred_judgement`` vocabulary mirror;
  owner-review grade). :func:`is_deferred_judgement` is the detection seam.
- **Validation / LLM failure** propagates as an exception - a skip is
  never an error concealment (honest failure propagation; the P8-4
  orchestration maps failures to zero rows).

A skip records **no row** (the P8-2 skip discipline - NULL/deferred is
never 0; DEVELOPMENT_PLAN Phase 8 completion criterion "comparisons with
insufficient analysis information are deferred").

Prompt-version recording gap (honest record - owner queue): the evaluation
flow records ``PROMPT_VERSION`` on ``AnalysisRun.prompt_version`` in memory
on success; ``RepositoryRelation`` (P8-1, 8 fields measured) has **no**
``prompt_version`` column, so a comparison row cannot record the prompt
version that produced it. ``COMPARISON_PROMPT_VERSION`` therefore lives as
a constant + docstring discipline only (bump on every template change);
row-level version recording is a DATA_MODEL gap decision for the owner -
same tier as the 7.5 ``fact_key`` join gap. Non-blocking; this function
mutates no input object (the caller owns persistence).

Purity contract (R-83.1 - import-grep verifiable): inputs are persisted
domain rows + an injected LLM client; imports are stdlib + own-package
modules + ``app.domain.*`` models + ``app.infrastructure.llm`` (the client
type/exceptions/messages) + the pure ``app.application.evaluation.limits``
constants (cross-package import of verified pure constants - worker
decision). Zero database / session / persistence / logging imports (the
evaluation ``execution.py`` precedent: adapter-level sanitization;
exception messages never carry API keys - :32 discipline).
"""

from collections.abc import Sequence
from typing import Final
from uuid import UUID

from pydantic import ValidationError

from app.application.comparison.context import build_comparison_context
from app.application.comparison.prompts import build_comparison_messages
from app.application.comparison.schemas import PurposeSimilarityResult
from app.application.comparison.validation import (
    ComparisonEvidenceValidationError,
    validate_purpose_result,
)
from app.domain.analysis.models import RepositoryFact
from app.domain.comparison.models import validate_relation_type
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository
from app.infrastructure.llm.client import OpenAIClient
from app.infrastructure.llm.exceptions import (
    LLMAdapterError,
    LLMParseError,
    LLMTimeoutError,
)
from app.infrastructure.llm.models import ChatCompletionResponse

# The fixed relation type of this wave's LLM dimension (R-83.4): the LLM
# output never carries a relation type - the constant is applied at the P8-4
# mapping boundary (``ComparisonDimensionResult.relation_type``). Validated
# against the domain vocabulary at import (fast-fail on drift; P8-2
# ``validate_relation_type`` precedent).
PURPOSE_RELATION_TYPE: Final[str] = validate_relation_type("PURPOSE_SIMILARITY")

# Skip reason code - LLM deferred judgement (R-83.7; nominated from the
# spec's candidates "llm_deferred_judgement" / "deferred_judgement"; the
# ``has_deferred_judgement`` vocabulary mirror and the P8-2 concise
# reason-code style decide. Owner-review grade - recorded in the report).
# P8-4 consumes the string verbatim.
SKIP_DEFERRED_JUDGEMENT: Final = "deferred_judgement"

# The grounding ruling's category/validity literals (R-83.4: citable
# grounding = documentation-category VALID Evidence per side). Restated, not
# imported (the evaluation-context / P8-2 restatement precedent).
_DOCUMENTATION_CATEGORY: Final = "documentation"
_VALID: Final = "VALID"


class ComparisonSemanticError(Exception):
    """Purpose-similarity execution failed (LLM call, schema, validation)."""


def purpose_grounding(evidence: Sequence[Evidence]) -> list[Evidence]:
    """One side's citable grounding set (the R-83.4 ruling).

    Documentation-category ``VALID`` rows only. ``STALE``/``UNAVAILABLE``
    rows are a policy filter, not an attribution anomaly - they are not
    counted as rejections (the P8-2 VALID-only precedent). The same set is
    what the context presents (side-labeled) and what the validation checks
    citations against - built once by the caller and passed by identity.

    This function is also the reusable precondition-check shape for P8-4:
    the grounding precondition holds when ``purpose_grounding(evidence_a)``
    and ``purpose_grounding(evidence_b)`` are both non-empty; either empty
    -> ``SKIP_NO_CITABLE_EVIDENCE`` skip (no row recorded).
    """
    return [
        row
        for row in evidence
        if row.category == _DOCUMENTATION_CATEGORY and row.validity_status == _VALID
    ]


def _run_anchor(facts: Sequence[RepositoryFact]) -> UUID | None:
    """The side's fact-derived run id; ``None`` when the side carries no facts.

    The P8-2 ``_run_anchor`` mirror (decision 6/10 precedent): one side =
    one run; facts spanning more than one run id fast-fail with a ValueError
    quoting the received ids (rule-2 message discipline). A ``None`` anchor
    makes the side's grounding rows unattributable - the validation rejects
    citations of them (honest; missing data is not a negative fact).
    """
    ids = {row.analysis_run_id for row in facts}
    if len(ids) > 1:
        raise ValueError(f"comparison side facts span multiple runs: {sorted(ids)}")
    return next(iter(ids)) if ids else None


def execute_purpose_comparison(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: Sequence[RepositoryFact],
    facts_b: Sequence[RepositoryFact],
    evidence_a: Sequence[Evidence],
    evidence_b: Sequence[Evidence],
    llm_client: OpenAIClient,
) -> PurposeSimilarityResult:
    """Execute one repository-pair purpose comparison end to end.

    Flow: side run anchors -> grounding precondition -> bounded context
    (``context.py``) -> prompt messages (``prompts.py``) -> LLM call
    (injected client) -> strict schema parsing (``schemas.py``) ->
    pair-aware Evidence validation (``validation.py``).

    Args:
        repository_a / repository_b: the two compared repositories
            (metadata for the context + the validation's repository
            reference).
        facts_a / facts_b: one side's ``RepositoryFact`` rows (the
            documentation-category facts feed the context summary; the
            sides' run anchors are derived from them).
        evidence_a / evidence_b: one side's ``Evidence`` rows (the raw
            input; ``purpose_grounding`` filters the citable set).
        llm_client: the injected OpenAI-compatible client for the call
            (parameter injection - no client construction here; the
            ``llm_enabled``/``llm_model`` API gate is P8-5 scope).

    Returns:
        The validated :class:`PurposeSimilarityResult` (``score`` may be
        ``None`` - a deferred judgement; :func:`is_deferred_judgement` is
        the detection seam and P8-4 maps it to a
        ``SKIP_DEFERRED_JUDGEMENT`` skip - no row recorded).

    Raises:
        ValueError: **unwrapped** - the grounding precondition (either
            side's grounding set is empty; the caller maps it to a
            ``SKIP_NO_CITABLE_EVIDENCE`` skip) or an input-contract
            fast-fail (a side's facts span multiple runs).
        ComparisonSemanticError: the LLM call failed
            (``LLMAdapterError``/``LLMTimeoutError``/``LLMParseError``),
            the response failed schema parsing, or Evidence validation
            failed. The original exception is chained as ``__cause__``.
    """
    # 1. Side run anchors (input-contract fast-fail; ValueError unwrapped -
    # the P8-2 decision 6 precedent: one side = one run).
    anchor_a = _run_anchor(facts_a)
    anchor_b = _run_anchor(facts_b)

    # 2. Grounding sets (R-83.4 ruling: documentation-category VALID per
    # side; built once - the context presents exactly this set).
    grounding_a = purpose_grounding(evidence_a)
    grounding_b = purpose_grounding(evidence_b)

    # 3. Grounding precondition: either side without citable grounding ->
    # ValueError unwrapped (the :449-450 / PROJECT_CONTEXT 7.6 decision 7
    # precedent - a precondition, not an execution failure; P8-4 maps it to
    # the SKIP_NO_CITABLE_EVIDENCE skip - no row recorded).
    if not grounding_a or not grounding_b:
        raise ValueError(
            "cannot compare project purpose without grounding evidence on "
            f"side a ({len(grounding_a)} rows) and side b ({len(grounding_b)} rows)"
        )

    # 4. Bounded structured context (side-labeled grounding + metadata +
    # documentation summaries; excerpt/content_hash excluded).
    context = build_comparison_context(
        repository_a, repository_b, facts_a, facts_b, grounding_a, grounding_b
    )

    # 5. Prompt messages: fixed system prompt + the context strictly as
    # data in the user message (section 10).
    messages = build_comparison_messages(context)

    # 6. LLM call (injected client). All adapter failures are wrapped; the
    # adapter's own messages are already secret-sanitized (section 10).
    try:
        response: ChatCompletionResponse = llm_client.chat_completion(messages)
    except (LLMAdapterError, LLMTimeoutError, LLMParseError) as exc:
        raise ComparisonSemanticError(f"LLM call failed: {exc}") from exc

    # 7. Strict output-schema parsing. The response is untrusted: invalid
    # JSON or a schema violation fails here, before any use.
    try:
        result = PurposeSimilarityResult.model_validate_json(response.content)
    except ValidationError as exc:
        raise ComparisonSemanticError(f"Schema parsing failed: {exc}") from exc

    # 8. Pair-aware Evidence-reference validation: existence in the
    # grounding union + side attribution - forged / cross-side / cross-run
    # citations reject the whole result.
    try:
        validate_purpose_result(
            result,
            grounding_a,
            grounding_b,
            anchor_a,
            anchor_b,
            repository_a,
            repository_b,
        )
    except ComparisonEvidenceValidationError as exc:
        raise ComparisonSemanticError(f"Evidence validation failed: {exc}") from exc

    # 9. Prompt-version recording: GAP - RepositoryRelation has no
    # prompt_version column (P8-1 measurement; module docstring). The
    # constant + docstring discipline stands in (bump on template change);
    # no input object is mutated - the caller owns persistence.
    return result


def is_deferred_judgement(result: PurposeSimilarityResult) -> bool:
    """Whether the judgement deferred its score (``score is None``).

    ``None`` expresses insufficient evidence (the score is omitted, never
    fabricated - the ``has_deferred_judgement`` vocabulary mirror). P8-4
    maps a deferred judgement to a ``SKIP_DEFERRED_JUDGEMENT`` skip; a skip
    records no row (NULL/deferred is never 0).
    """
    return result.score is None


__all__ = [
    "PURPOSE_RELATION_TYPE",
    "SKIP_DEFERRED_JUDGEMENT",
    "ComparisonSemanticError",
    "execute_purpose_comparison",
    "is_deferred_judgement",
    "purpose_grounding",
]
