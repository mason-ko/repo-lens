"""OpenAI-compatible Chat Completions client (Phase 5-1).

The adapter connects RepoLens to any OpenAI-compatible endpoint - a local
inference server by default (design contract section 3;
docs/PROJECT_CONTEXT.md section 4 requires the provider and inference
server to stay swappable). It sends chat completion requests and parses
the JSON response; context building, prompt versioning, and strict output
schema validation belong to later Phase 5 tasks (P5-2, P5-3).

Security discipline (ARCHITECTURE section 10, AGENTS.md):

- The API key is kept private and is never logged or interpolated into
  exception messages.
- Response bodies are untrusted input: parse failures retain at most a
  200-character masked snippet (:mod:`app.infrastructure.llm.exceptions`).
- No retry logic in this phase (design contract section 6); retry policy
  is a later decision.
"""

import logging
from typing import Self

import httpx

from app.core.config import Settings
from app.infrastructure.llm.exceptions import (
    LLMAdapterError,
    LLMParseError,
    LLMTimeoutError,
)
from app.infrastructure.llm.models import ChatCompletionResponse, ChatMessage

logger = logging.getLogger(__name__)

# Chat completions path appended to ``llm_base_url`` (OpenAI-compatible
# convention; e.g. Ollama serves ``http://127.0.0.1:11434/v1/chat/completions``).
CHAT_COMPLETIONS_PATH = "/chat/completions"
# Default sampling temperature for evaluation calls (design contract section 2).
DEFAULT_TEMPERATURE = 0.7


class OpenAIClient:
    """Chat Completions client for OpenAI-compatible endpoints.

    Reads ``base_url``, ``model``, API key, and timeout from ``Settings``
    (``llm_base_url``, ``llm_model``, ``llm_api_key``,
    ``llm_timeout_seconds``). Pass ``http_client`` to inject a client
    (e.g. one built with ``httpx.MockTransport`` in tests); otherwise an
    owned ``httpx.Client`` with connection pooling is created and closed
    with this instance - the same ownership convention as
    :class:`app.infrastructure.github.client.GitHubClient`.

    The API key is stored privately (``self._api_key``) and never logged
    or embedded in error messages (worker decision, P5-1 report; the
    design contract sketch showed a public ``api_key`` attribute, but the
    repository convention for secrets is a private attribute).
    """

    def __init__(
        self,
        settings: Settings,
        *,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.base_url = settings.llm_base_url.rstrip("/")
        self.model = settings.llm_model
        # Private: never log, never interpolate into messages (section 10).
        self._api_key = settings.llm_api_key
        self.timeout = settings.llm_timeout_seconds
        self._owns_client = http_client is None
        self._client = (
            http_client
            if http_client is not None
            else httpx.Client(timeout=httpx.Timeout(self.timeout))
        )

    def chat_completion(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float = DEFAULT_TEMPERATURE,
        max_tokens: int | None = None,
    ) -> ChatCompletionResponse:
        """Send a chat completion request and parse the response.

        Args:
            messages: ordered chat messages (system/user/assistant).
            temperature: sampling temperature (design contract default 0.7).
            max_tokens: optional completion token cap; omitted from the
                request body when ``None``.

        Returns:
            The parsed :class:`ChatCompletionResponse`.

        Raises:
            LLMTimeoutError: the request exceeded the configured timeout.
            LLMAdapterError: network error or non-2xx HTTP response;
                ``status_code`` is set when the server responded.
            LLMParseError: the response was not JSON or did not match the
                expected Chat Completions shape.
        """
        body = self._request_body(
            messages, temperature=temperature, max_tokens=max_tokens
        )
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        try:
            response = self._client.post(
                f"{self.base_url}{CHAT_COMPLETIONS_PATH}", json=body, headers=headers
            )
            response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(
                f"LLM request timed out after {self.timeout}s"
            ) from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            raise LLMAdapterError(
                f"LLM endpoint returned an error (HTTP {status})", status_code=status
            ) from exc
        except httpx.HTTPError as exc:
            # httpx error messages carry the transport message/URL only -
            # never headers or the API key (section 10).
            raise LLMAdapterError(f"LLM request failed: {exc}") from exc
        return _parse_completion(response, fallback_model=self.model)

    def _request_body(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float,
        max_tokens: int | None,
    ) -> dict[str, object]:
        """Serialize the request body (design contract section 2).

        ``max_tokens`` is omitted when ``None`` so compatible servers that
        reject an explicit ``null`` still accept the request (worker
        decision, P5-1 report).
        """
        body: dict[str, object] = {
            "model": self.model,
            "messages": [
                {"role": message.role, "content": message.content}
                for message in messages
            ],
            "temperature": temperature,
        }
        if max_tokens is not None:
            body["max_tokens"] = max_tokens
        return body

    def close(self) -> None:
        """Close the underlying HTTP client when this instance created it.

        An injected ``http_client`` stays owned by its caller.
        """
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()


def _parse_completion(
    response: httpx.Response, *, fallback_model: str
) -> ChatCompletionResponse:
    """Extract ``choices[0].message.content`` and metadata (design contract 2).

    Every structural failure - non-JSON body, unexpected shape, missing
    ``content`` - raises :class:`LLMParseError` with a masked snippet.
    The response is untrusted input (ARCHITECTURE section 10): nothing
    here is treated as fact beyond the extracted strings.
    """
    try:
        payload = response.json()
    except ValueError as exc:
        # json.JSONDecodeError (and body decoding failures) are ValueError
        # subclasses; a non-JSON body is a parse failure, never silently
        # retried (design contract section 6).
        raise LLMParseError(
            "LLM endpoint returned a non-JSON response",
            raw_response_snippet=response.text,
        ) from exc
    if not isinstance(payload, dict):
        raise LLMParseError(
            "LLM endpoint returned an unexpected response shape",
            raw_response_snippet=response.text,
        )
    try:
        choice = payload["choices"][0]
        content = choice["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMParseError(
            "LLM endpoint response is missing choices[0].message.content",
            raw_response_snippet=response.text,
        ) from exc
    if not isinstance(content, str):
        raise LLMParseError(
            "LLM endpoint response content is not a string",
            raw_response_snippet=response.text,
        )
    finish_reason = choice.get("finish_reason")
    usage = payload.get("usage")
    model = payload.get("model") or fallback_model
    # Debug-level only: model name, finish reason, and token counts carry
    # no secret and no response content (section 10).
    logger.debug(
        "llm chat completion parsed (model=%s, finish_reason=%s, usage=%s)",
        model,
        finish_reason,
        usage,
    )
    return ChatCompletionResponse(
        content=content,
        model=model,
        finish_reason=finish_reason,
        usage=usage,
    )
