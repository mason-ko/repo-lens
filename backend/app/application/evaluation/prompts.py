"""Evaluation prompt templates and prompt-version management (Phase 5-2).

DEVELOPMENT_PLAN Phase 5 task 5. ``PROMPT_VERSION`` is the value recorded on
the ``AnalysisRun.prompt_version`` column (ARCHITECTURE.md section 7 —
analysis versioning and reproducibility): when a prompt changes, bump the
constant so a re-evaluation runs as a new ``AnalysisRun`` and never
overwrites earlier results.

Security discipline (ARCHITECTURE.md section 10): ``EVALUATION_SYSTEM_PROMPT``
is a fixed constant. The repository context is passed strictly as *data*
inside the user message, so instructions found in repository content (which
is untrusted) can never reach the system prompt or inject system-level
commands.

Phase 6-2 addition: the system prompt instructs the LLM that each
evaluation's criterion must be exactly one id from the criteria list in the
context (``PROMPT_VERSION`` bumped ``eval-v1`` -> ``eval-v2``; ARCHITECTURE
section 7 — earlier runs keep their v1 records and a re-evaluation runs as
a new ``AnalysisRun``). The criterion vocabulary is a fixed product
constant (``app.domain.evaluation.profile`` — PRD FR-05), never repository
input, so the section 10 discipline above is unchanged: the system prompt
stays a fixed constant.
"""

import json
from typing import Final

from app.infrastructure.llm.models import ChatMessage

# Prompt version recorded on ``AnalysisRun.prompt_version`` (ARCHITECTURE
# section 7). Bump whenever the templates below change. eval-v2 (P6-2):
# criterion-vocabulary instruction + the criteria list in the context;
# v1 records stay on their runs (section 7 — a re-evaluation runs as a
# new AnalysisRun, earlier results are never overwritten).
PROMPT_VERSION: Final[str] = "eval-v2"

# Fixed system prompt — never contains user/repository input.
EVALUATION_SYSTEM_PROMPT: Final[str] = """
You are a code repository evaluator. Analyze the provided repository context and evidence,
then produce a structured evaluation with criterion, score, reasoning, evidence_ids,
confidence_label, limitations, and missing_information.

The criterion of each evaluation must be exactly one id from the criteria list
provided in the context. Follow the output schema strictly. Reference only the
provided Evidence IDs. If evidence is insufficient for a criterion, set
confidence_label to "low" and populate missing_information.
"""

# User prompt template. ``{context_json}`` is the serialized evaluation
# context (data); the literal JSON braces are doubled so ``str.format``
# leaves them intact.
EVALUATION_USER_PROMPT_TEMPLATE: Final[str] = """
Evaluate this repository based on the provided context and evidence.

{context_json}

Produce a JSON object with the following structure:
{{
  "criterion": "<criterion_id>",
  "score": <0-100 or null>,
  "reasoning": "<explanation>",
  "evidence_ids": ["<evidence_id>", ...],
  "confidence_label": "<high|medium|low>",
  "limitations": ["<limitation>", ...],
  "missing_information": ["<missing_item>", ...]
}}
"""


def build_evaluation_messages(context: dict) -> list[ChatMessage]:
    """Build the chat messages for one evaluation call.

    The context (the output of :func:`build_evaluation_context`) is
    serialized to JSON and embedded as *data* in the user message; the
    system prompt is the fixed constant above (no context reaches it).

    Args:
        context: the dictionary returned by ``build_evaluation_context``.

    Returns:
        Two messages — the fixed ``system`` prompt, then the ``user`` prompt
        with the serialized context.
    """
    context_json = json.dumps(context)
    return [
        ChatMessage(role="system", content=EVALUATION_SYSTEM_PROMPT),
        ChatMessage(
            role="user",
            content=EVALUATION_USER_PROMPT_TEMPLATE.format(context_json=context_json),
        ),
    ]


__all__ = [
    "EVALUATION_SYSTEM_PROMPT",
    "EVALUATION_USER_PROMPT_TEMPLATE",
    "PROMPT_VERSION",
    "build_evaluation_messages",
]
