"""LLM adapter tests (Phase 5-1).

All HTTP goes through ``httpx.MockTransport`` - no real endpoint calls
(same convention as the GitHub connector tests; the task design contract
notes there is no local LLM in the test environment). ``Settings`` is
constructed with explicit keyword arguments so the machine-local root
``.env`` cannot change test outcomes.

Synthetic secret values only - never a real key (ARCHITECTURE section 10).
"""

import json
import logging
from collections.abc import Callable

import httpx
import pytest

from app.core.config import Settings
from app.infrastructure.llm import (
    ChatCompletionResponse,
    ChatMessage,
    LLMAdapterError,
    LLMParseError,
    LLMTimeoutError,
    OpenAIClient,
)
from app.infrastructure.llm.client import CHAT_COMPLETIONS_PATH, DEFAULT_TEMPERATURE

# Synthetic values only - never a real key (ARCHITECTURE section 10).
FAKE_API_KEY = "sk-fake-test-key-0123456789abcdef"
# .invalid TLD: MockTransport never resolves it; no real endpoint exists.
BASE_URL = "http://llm.test.invalid/v1"
MODEL = "test-model"


def make_settings(
    *,
    base_url: str = BASE_URL,
    model: str = MODEL,
    api_key: str = FAKE_API_KEY,
    timeout_seconds: int = 30,
) -> Settings:
    """Settings with every adapter-relevant field set explicitly."""
    return Settings(
        database_url="sqlite://",
        llm_base_url=base_url,
        llm_model=model,
        llm_api_key=api_key,
        llm_timeout_seconds=timeout_seconds,
    )


def make_client(
    handler: Callable[[httpx.Request], httpx.Response],
    *,
    settings: Settings | None = None,
) -> OpenAIClient:
    """An adapter wired to a MockTransport (no real endpoint calls)."""
    transport = httpx.MockTransport(handler)
    return OpenAIClient(
        settings if settings is not None else make_settings(),
        http_client=httpx.Client(transport=transport),
    )


def completion_payload(content: str = "ok", **overrides: object) -> dict[str, object]:
    """A Chat Completions response body; ``overrides`` replace top-level keys."""
    payload: dict[str, object] = {
        "id": "chatcmpl-test",
        "model": MODEL,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 11, "completion_tokens": 3, "total_tokens": 14},
    }
    payload.update(overrides)
    return payload


def _ok_handler(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=completion_payload())


def _server_error_handler(request: httpx.Request) -> httpx.Response:
    return httpx.Response(500)


# --- client initialization (contract test 1) --------------------------------


def test_client_reads_settings() -> None:
    client = OpenAIClient(make_settings(timeout_seconds=7))

    assert client.base_url == BASE_URL
    assert client.model == MODEL
    assert client.timeout == 7
    # Private by convention (never logged, section 10); asserted directly
    # because the contract requires the key to come from Settings.
    assert client._api_key == FAKE_API_KEY
    client.close()


def test_client_strips_trailing_slash_from_base_url() -> None:
    client = OpenAIClient(make_settings(base_url=f"{BASE_URL}/"))

    assert client.base_url == BASE_URL
    client.close()


# --- response parsing (contract tests 2 and 8) ------------------------------


def test_chat_completion_parses_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=completion_payload("LGTM"))

    client = make_client(handler)
    response = client.chat_completion([ChatMessage(role="user", content="Evaluate.")])

    assert isinstance(response, ChatCompletionResponse)
    assert response.content == "LGTM"
    assert response.model == MODEL
    assert response.finish_reason == "stop"


def test_response_model_prefers_payload_then_falls_back() -> None:
    reported = completion_payload(model="endpoint-reported-model")

    def reported_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=reported)

    client = make_client(reported_handler)
    response = client.chat_completion([ChatMessage(role="user", content="hi")])
    assert response.model == "endpoint-reported-model"

    fallback = completion_payload()
    del fallback["model"]

    def fallback_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=fallback)

    fallback_client = make_client(fallback_handler)
    response = fallback_client.chat_completion([ChatMessage(role="user", content="hi")])
    assert response.model == MODEL


def test_usage_is_parsed_when_present() -> None:
    client = make_client(_ok_handler)
    response = client.chat_completion([ChatMessage(role="user", content="hi")])

    assert response.usage == {
        "prompt_tokens": 11,
        "completion_tokens": 3,
        "total_tokens": 14,
    }


def test_usage_missing_is_none() -> None:
    payload = completion_payload()
    del payload["usage"]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    client = make_client(handler)
    response = client.chat_completion([ChatMessage(role="user", content="hi")])

    assert response.usage is None


# --- timeout and network errors (contract tests 3 and 4) --------------------


def test_timeout_maps_to_llm_timeout_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("read timed out", request=request)

    client = make_client(handler)

    with pytest.raises(LLMTimeoutError) as excinfo:
        client.chat_completion([ChatMessage(role="user", content="hi")])

    assert "timed out" in str(excinfo.value)
    assert excinfo.value.status_code is None


def test_transport_error_maps_to_adapter_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = make_client(handler)

    with pytest.raises(LLMAdapterError) as excinfo:
        client.chat_completion([ChatMessage(role="user", content="hi")])

    assert excinfo.value.status_code is None


@pytest.mark.parametrize("status_code", [400, 500])
def test_http_error_maps_with_status_code(status_code: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json={"error": {"message": "boom"}})

    client = make_client(handler)

    with pytest.raises(LLMAdapterError) as excinfo:
        client.chat_completion([ChatMessage(role="user", content="hi")])

    assert excinfo.value.status_code == status_code
    assert str(status_code) in str(excinfo.value)


# --- JSON parse failures (contract tests 5 and 6) ---------------------------


def test_non_json_response_maps_to_parse_error() -> None:
    garbage = "not json at all {{{" + "x" * 300

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=garbage)

    client = make_client(handler)

    with pytest.raises(LLMParseError) as excinfo:
        client.chat_completion([ChatMessage(role="user", content="hi")])

    snippet = excinfo.value.raw_response_snippet
    assert snippet == garbage[:200]  # first 200 characters only
    assert len(snippet) <= 200


def test_json_without_choices_maps_to_parse_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"error": {"message": "model not found"}})

    client = make_client(handler)

    with pytest.raises(LLMParseError) as excinfo:
        client.chat_completion([ChatMessage(role="user", content="hi")])

    assert "choices" in str(excinfo.value)
    assert excinfo.value.status_code is None


def test_non_string_content_maps_to_parse_error() -> None:
    payload = completion_payload()
    payload["choices"] = [
        {"message": {"role": "assistant", "content": None}, "finish_reason": "stop"}
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    client = make_client(handler)

    with pytest.raises(LLMParseError):
        client.chat_completion([ChatMessage(role="user", content="hi")])


def test_parse_error_snippet_masks_secret_patterns() -> None:
    leaked = (
        '{"error": "bad key sk-abc123def456 and Bearer supersecrettoken999",'
        ' "api_key=plaintext-value-1"}'
    )

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=leaked)

    client = make_client(handler)

    with pytest.raises(LLMParseError) as excinfo:
        client.chat_completion([ChatMessage(role="user", content="hi")])

    snippet = excinfo.value.raw_response_snippet
    assert snippet is not None
    assert "sk-abc123def456" not in snippet
    assert "supersecrettoken999" not in snippet
    assert "plaintext-value-1" not in snippet
    assert "***" in snippet


def test_parse_error_masks_echoed_api_key() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=f'{{"error": "key {FAKE_API_KEY} rejected"}}')

    client = make_client(handler)

    with pytest.raises(LLMParseError) as excinfo:
        client.chat_completion([ChatMessage(role="user", content="hi")])

    snippet = excinfo.value.raw_response_snippet
    assert snippet is not None
    assert FAKE_API_KEY not in snippet


# --- request serialization (contract test 7) --------------------------------


def test_request_body_and_headers() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=completion_payload())

    client = make_client(handler)
    client.chat_completion(
        [
            ChatMessage(role="system", content="You are a repository reviewer."),
            ChatMessage(role="user", content="Evaluate the project."),
        ],
        max_tokens=512,
    )

    assert len(requests) == 1
    request = requests[0]
    assert request.method == "POST"
    assert str(request.url) == f"{BASE_URL}{CHAT_COMPLETIONS_PATH}"
    assert request.headers["Authorization"] == f"Bearer {FAKE_API_KEY}"
    assert request.headers["Content-Type"] == "application/json"
    assert json.loads(request.content) == {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are a repository reviewer."},
            {"role": "user", "content": "Evaluate the project."},
        ],
        "temperature": DEFAULT_TEMPERATURE,
        "max_tokens": 512,
    }


def test_request_body_omits_none_max_tokens() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=completion_payload())

    client = make_client(handler)
    client.chat_completion([ChatMessage(role="user", content="hi")], temperature=0.0)

    body = json.loads(requests[0].content)
    assert "max_tokens" not in body
    assert body["temperature"] == 0.0


# --- security discipline (ARCHITECTURE section 10) --------------------------


def test_api_key_never_appears_in_errors_or_logs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)

    failing = make_client(_server_error_handler)
    with pytest.raises(LLMAdapterError) as excinfo:
        failing.chat_completion([ChatMessage(role="user", content="hi")])
    assert FAKE_API_KEY not in str(excinfo.value)
    assert "Bearer" not in str(excinfo.value)

    ok = make_client(_ok_handler)
    ok.chat_completion([ChatMessage(role="user", content="hi")])

    assert FAKE_API_KEY not in caplog.text
    assert "Bearer" not in caplog.text


# --- client ownership (GitHubClient convention) -----------------------------


def test_owned_client_closes_with_context_manager() -> None:
    with OpenAIClient(make_settings()) as client:
        assert not client._client.is_closed
    assert client._client.is_closed


def test_injected_client_is_not_closed_by_adapter() -> None:
    http_client = httpx.Client(transport=httpx.MockTransport(_server_error_handler))
    client = OpenAIClient(make_settings(), http_client=http_client)

    client.close()

    assert not http_client.is_closed
