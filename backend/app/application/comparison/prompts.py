"""Comparison prompt templates and prompt-version management (Phase 8-3).

DEVELOPMENT_PLAN Phase 8 tasks 4-5 (project purpose comparison + LLM
semantic similarity evaluation). ``COMPARISON_PROMPT_VERSION`` follows the
evaluation pipeline's ``PROMPT_VERSION`` discipline (``evaluation/prompts.py``
:3-7/:30-35 - the ``eval-v1`` -> ``eval-v2`` bump pattern): when a template
changes, bump the constant so results produced under the old template stay
distinguishable from results of the new one.

**DATA_MODEL gap (honest record - owner queue).** ``RepositoryRelation``
(P8-1, 8 fields measured) carries no ``prompt_version`` column, so - unlike
``AnalysisRun.prompt_version`` - a comparison row cannot record which prompt
version produced it. Row-level per-row version recording is impossible in
this wave; the discipline that remains is the constant itself plus this
docstring (bump on every template change). Recorded as a DATA_MODEL gap
observation for owner review - same tier as the 7.5 ``fact_key`` join gap.
Non-blocking.

Security discipline (ARCHITECTURE.md section 10): ``COMPARISON_SYSTEM_PROMPT``
is a fixed constant. The repository context is passed strictly as *data*
inside the user message, so instructions found in repository content (which
is untrusted) can never reach the system prompt or inject system-level
commands. Repository content is never executed or followed as instructions
(AGENTS.md safety).
"""

import json
from typing import Final

from app.infrastructure.llm.models import ChatMessage

# Prompt version of the comparison prompt family - new-family first edition
# (the spec's proposed "compare-v1"). Bump whenever the templates below
# change (evaluation prompts.py :3-7/:30-35 discipline mirror). No column
# records this per row (DATA_MODEL gap - module docstring).
COMPARISON_PROMPT_VERSION: Final[str] = "compare-v1"

# Fixed system prompt - never contains user/repository input.
COMPARISON_SYSTEM_PROMPT: Final[str] = """
You are a code repository comparator. Compare the project purpose of the two
repositories from the provided context and evidence, then produce a structured
judgement with score, explanation, evidence_ids, confidence_label, limitations,
and missing_information.

Interpret only the facts provided in the context; never invent source locations
or factual observations. Reference only the provided Evidence IDs (each belongs
to one of the two compared sides). If the evidence is insufficient to judge
purpose similarity, set score to null and populate missing_information.
"""

# User prompt template. ``{context_json}`` is the serialized comparison
# context (data); the literal JSON braces are doubled so ``str.format``
# leaves them intact (evaluation prompts.py :49-55 convention mirror).
COMPARISON_USER_PROMPT_TEMPLATE: Final[str] = """
Compare the project purpose of the two repositories based on the provided
context and evidence.

{context_json}

Produce a JSON object with the following structure:
{{
  "score": <0-100 or null>,
  "explanation": "<explanation>",
  "evidence_ids": ["<evidence_id>", ...],
  "confidence_label": "<high|medium|low>",
  "limitations": ["<limitation>", ...],
  "missing_information": ["<missing_item>", ...]
}}
"""


def build_comparison_messages(context: dict) -> list[ChatMessage]:
    """Build the chat messages for one purpose-similarity call.

    The context (the output of ``build_comparison_context``) is serialized
    to JSON and embedded as *data* in the user message; the system prompt is
    the fixed constant above (no context reaches it).

    Args:
        context: the dictionary returned by ``build_comparison_context``.

    Returns:
        Two messages - the fixed ``system`` prompt, then the ``user`` prompt
        with the serialized context.
    """
    context_json = json.dumps(context)
    return [
        ChatMessage(role="system", content=COMPARISON_SYSTEM_PROMPT),
        ChatMessage(
            role="user",
            content=COMPARISON_USER_PROMPT_TEMPLATE.format(context_json=context_json),
        ),
    ]


__all__ = [
    "COMPARISON_PROMPT_VERSION",
    "COMPARISON_SYSTEM_PROMPT",
    "COMPARISON_USER_PROMPT_TEMPLATE",
    "build_comparison_messages",
]
