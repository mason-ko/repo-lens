"""LLM adapter (Phase 5-1).

OpenAI-compatible Chat Completions client for local-first evaluation
(docs/ARCHITECTURE.md sections 5-6). Context building, prompt versioning,
and strict output schema validation arrive in later Phase 5 tasks
(P5-2, P5-3).
"""

from app.infrastructure.llm.client import OpenAIClient
from app.infrastructure.llm.exceptions import (
    LLMAdapterError,
    LLMParseError,
    LLMTimeoutError,
)
from app.infrastructure.llm.models import ChatCompletionResponse, ChatMessage

__all__ = [
    "ChatCompletionResponse",
    "ChatMessage",
    "LLMAdapterError",
    "LLMParseError",
    "LLMTimeoutError",
    "OpenAIClient",
]
