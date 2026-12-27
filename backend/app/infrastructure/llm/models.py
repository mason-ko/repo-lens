"""LLM adapter transfer models (Phase 5-1).

Plain dataclasses for the Chat Completions request/response boundary
(design contract sections 2 and 4). These are transfer objects, not
validation boundaries: endpoint payloads are untrusted input
(docs/ARCHITECTURE.md section 10), so ``OpenAIClient`` validates the
response structure before constructing a :class:`ChatCompletionResponse`.

Prompt/context building and strict output-schema validation of model
judgements arrive in later Phase 5 tasks (P5-2, P5-3); they must not reuse
these classes as evidence-bearing types.
"""

from dataclasses import dataclass


@dataclass
class ChatMessage:
    """One chat message sent to the model.

    ``role`` follows the OpenAI Chat Completions convention: ``"system"``,
    ``"user"``, or ``"assistant"``.
    """

    role: str
    content: str


@dataclass
class ChatCompletionResponse:
    """Parsed chat completion response (design contract section 4).

    ``content`` is ``choices[0].message.content``. ``model`` is the model
    identifier reported by the endpoint (falling back to the configured
    model when the response omits it). ``finish_reason`` is ``None`` when
    the server does not report one. ``usage`` keeps the raw token-count
    dictionary (``prompt_tokens`` / ``completion_tokens`` /
    ``total_tokens``) when provided, else ``None``.
    """

    content: str
    model: str
    finish_reason: str | None
    usage: dict | None
