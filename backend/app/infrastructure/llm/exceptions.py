"""LLM adapter exception hierarchy (Phase 5-1).

Error classification for OpenAI-compatible endpoint calls, per the task
design contract and docs/ARCHITECTURE.md section 10:

- :class:`LLMAdapterError` - base error for network/HTTP failures; carries
  the HTTP ``status_code`` when the server responded.
- :class:`LLMTimeoutError` - the request exceeded the configured timeout.
- :class:`LLMParseError` - the response was not JSON or did not match the
  expected Chat Completions shape. The retained snippet is truncated to
  200 characters and secret-like patterns are masked so diagnostics never
  leak response content.

Exception messages never contain the API key or ``Authorization`` header
values (ARCHITECTURE section 10; ``app/core/security.py`` logging rules).
"""

import re

# Secret-like patterns masked from response snippets (design contract
# section 6: ``Bearer``, ``api_key``, ``sk-`` etc.). Response bodies are
# untrusted input (ARCHITECTURE section 10), so anything key- or token-
# shaped is replaced with ``***`` before it is retained.
_SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]+"),
    re.compile(r"Bearer\s+[A-Za-z0-9._~+/-]+=*", re.IGNORECASE),
    re.compile(
        r"\b(api[_-]?key|apikey|token|secret|password)\b\s*[:=]\s*\S+",
        re.IGNORECASE,
    ),
)

# Maximum retained snippet length on LLMParseError (design contract
# section 6: "first 200 characters only").
SNIPPET_LIMIT = 200


def _mask_snippet(raw: str) -> str:
    """Truncate ``raw`` to :data:`SNIPPET_LIMIT` and mask secret-like runs."""
    snippet = raw[:SNIPPET_LIMIT]
    for pattern in _SECRET_PATTERNS:
        snippet = pattern.sub("***", snippet)
    return snippet


class LLMAdapterError(Exception):
    """Base LLM adapter error - network failure or non-2xx HTTP response.

    ``status_code`` is the HTTP status when the server responded, else
    ``None`` (transport-level failure). The message never contains the API
    key or authorization headers (ARCHITECTURE section 10).
    """

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        self.status_code = status_code
        super().__init__(message)


class LLMTimeoutError(LLMAdapterError):
    """The request exceeded the configured timeout (design contract 6)."""


class LLMParseError(LLMAdapterError):
    """The response could not be parsed as the expected JSON structure.

    ``raw_response_snippet`` holds at most the first 200 characters of the
    raw response with secret-like patterns masked (design contract section
    6); it is diagnostic context only, never parsed as fact.
    """

    def __init__(
        self, message: str, *, raw_response_snippet: str | None = None
    ) -> None:
        self.raw_response_snippet = (
            _mask_snippet(raw_response_snippet)
            if raw_response_snippet is not None
            else None
        )
        super().__init__(message)
