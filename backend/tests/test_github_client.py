"""GitHub connector tests (Phase 1-2).

All HTTP goes through httpx ``MockTransport`` - no real GitHub calls
(docs/PROJECT_CONTEXT.md section 7.2 decision 7). The real-account run
stays open until the user sets GITHUB_TOKEN in the root .env.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime

import httpx
import pytest

from app.core.security import mask_secret
from app.infrastructure.github import (
    GitHubAuthError,
    GitHubClient,
    GitHubConnectionError,
    GitHubConnectorError,
    GitHubRateLimitError,
    RepositoryVisibility,
)
from app.infrastructure.github.client import (
    GITHUB_API_VERSION,
    MAX_PAGES,
    PER_PAGE,
    SORT,
)

# Synthetic value only - never a real token (ARCHITECTURE section 10).
FAKE_TOKEN = "test-token-abcdef0123456789"


def repo_payload(repo_id: int, **overrides: object) -> dict[str, object]:
    """A GitHub /user/repos item; extra fields must be ignored by mapping."""
    payload: dict[str, object] = {
        "id": repo_id,
        "full_name": f"owner/repo-{repo_id}",
        "name": f"repo-{repo_id}",
        "description": f"repository {repo_id}",
        "html_url": f"https://github.com/owner/repo-{repo_id}",
        "clone_url": f"https://github.com/owner/repo-{repo_id}.git",
        "default_branch": "main",
        "created_at": "2026-01-01T00:00:00Z",
        "updated_at": "2026-01-02T00:00:00Z",
        "pushed_at": "2026-01-03T00:00:00Z",
        "private": False,
        # Fields beyond the connector mapping: untrusted input, ignored.
        "owner": {"login": "owner"},
        "topics": ["demo"],
    }
    payload.update(overrides)
    return payload


def make_client(
    handler: Callable[[httpx.Request], httpx.Response],
    token: str = FAKE_TOKEN,
) -> GitHubClient:
    transport = httpx.MockTransport(handler)
    return GitHubClient(token, http_client=httpx.Client(transport=transport))


def paged_handler(
    pages: list[list[dict[str, object]]],
    requests: list[httpx.Request] | None = None,
) -> Callable[[httpx.Request], httpx.Response]:
    """Serve ``pages`` by page number; pages beyond the list are empty."""

    def handler(request: httpx.Request) -> httpx.Response:
        if requests is not None:
            requests.append(request)
        page = int(request.url.params["page"])
        body = pages[page - 1] if page <= len(pages) else []
        return httpx.Response(200, json=body)

    return handler


def _unauthorized(request: httpx.Request) -> httpx.Response:
    return httpx.Response(401)


def _rate_limited(request: httpx.Request) -> httpx.Response:
    return httpx.Response(429, headers={"Retry-After": "7"})


def _transport_failure(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("connection refused", request=request)


def test_fetch_collects_all_pages_until_empty_page() -> None:
    requests: list[httpx.Request] = []
    pages = [
        [repo_payload(1), repo_payload(2)],
        [repo_payload(3), repo_payload(4), repo_payload(5)],
        [repo_payload(6)],
        [],
    ]
    client = make_client(paged_handler(pages, requests))

    repos = client.fetch_all_repos()

    assert [repo.external_id for repo in repos] == [1, 2, 3, 4, 5, 6]
    # Stops at the empty page: exactly len(pages) requests, no extra page.
    assert len(requests) == len(pages)
    assert [request.url.params["page"] for request in requests] == ["1", "2", "3", "4"]
    for request in requests:
        assert request.url.path == "/user/repos"
        assert request.url.host == "api.github.com"
        assert request.url.params["per_page"] == str(PER_PAGE)
        assert request.url.params["sort"] == SORT


def test_fetch_single_page() -> None:
    requests: list[httpx.Request] = []
    pages = [[repo_payload(1), repo_payload(2), repo_payload(3)], []]
    client = make_client(paged_handler(pages, requests))

    repos = client.fetch_all_repos()

    assert len(repos) == 3
    assert len(requests) == 2


def test_fetch_empty_account() -> None:
    client = make_client(paged_handler([[]]))

    assert client.fetch_all_repos() == []


def test_private_flag_maps_to_visibility() -> None:
    pages = [[repo_payload(1, private=True), repo_payload(2, private=False)], []]
    client = make_client(paged_handler(pages))

    repos = client.fetch_all_repos()

    assert repos[0].visibility is RepositoryVisibility.PRIVATE
    assert repos[1].visibility is RepositoryVisibility.PUBLIC


def test_pushed_at_maps_to_nullable_last_commit_at_remote() -> None:
    null_payload = repo_payload(1, pushed_at=None)
    missing_payload = repo_payload(2)
    del missing_payload["pushed_at"]
    pages = [[null_payload, missing_payload, repo_payload(3)], []]
    client = make_client(paged_handler(pages))

    repos = client.fetch_all_repos()

    assert repos[0].last_commit_at_remote is None
    assert repos[1].last_commit_at_remote is None
    assert repos[2].last_commit_at_remote == datetime(2026, 1, 3, tzinfo=UTC)


def test_pagination_safety_cap_stops_the_loop() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=[repo_payload(i) for i in range(PER_PAGE)])

    client = make_client(handler)

    repos = client.fetch_all_repos()

    # The API never returns an empty page; the cap must still end the loop.
    assert len(repos) == MAX_PAGES * PER_PAGE
    assert len(requests) == MAX_PAGES


def test_401_maps_to_auth_error() -> None:
    client = make_client(_unauthorized)

    with pytest.raises(GitHubAuthError):
        client.fetch_all_repos()


def test_403_without_rate_limit_indicators_maps_to_auth_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, headers={"X-RateLimit-Remaining": "45"})

    client = make_client(handler)

    with pytest.raises(GitHubAuthError):
        client.fetch_all_repos()


def test_403_with_zero_remaining_maps_to_rate_limit_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, headers={"X-RateLimit-Remaining": "0"})

    client = make_client(handler)

    with pytest.raises(GitHubRateLimitError) as excinfo:
        client.fetch_all_repos()

    assert excinfo.value.retry_after is None


def test_429_with_retry_after_maps_to_rate_limit_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "30"})

    client = make_client(handler)

    with pytest.raises(GitHubRateLimitError) as excinfo:
        client.fetch_all_repos()

    assert excinfo.value.retry_after == 30


def test_transport_error_maps_to_connection_error() -> None:
    client = make_client(_transport_failure)

    with pytest.raises(GitHubConnectionError):
        client.fetch_all_repos()


def test_5xx_maps_to_connection_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    client = make_client(handler)

    with pytest.raises(GitHubConnectionError):
        client.fetch_all_repos()


@pytest.mark.parametrize("token", ["", "   "])
def test_blank_token_raises_auth_error_without_http_call(token: str) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("no HTTP call is allowed with a blank token")

    client = make_client(handler, token=token)

    with pytest.raises(GitHubAuthError) as excinfo:
        client.fetch_all_repos()

    assert "not configured" in str(excinfo.value)


@pytest.mark.parametrize(
    ("handler", "error_type"),
    [
        (_unauthorized, GitHubAuthError),
        (_rate_limited, GitHubRateLimitError),
        (_transport_failure, GitHubConnectionError),
    ],
)
def test_token_absent_from_exception_messages(
    handler: Callable[[httpx.Request], httpx.Response],
    error_type: type[GitHubConnectorError],
) -> None:
    client = make_client(handler)

    with pytest.raises(error_type) as excinfo:
        client.fetch_all_repos()

    assert FAKE_TOKEN not in str(excinfo.value)
    assert FAKE_TOKEN not in repr(excinfo.value)


def test_token_never_appears_in_logs(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)

    client = make_client(paged_handler([[repo_payload(1)], []]))
    client.fetch_all_repos()

    rate_limited = make_client(_rate_limited)
    with pytest.raises(GitHubRateLimitError):
        rate_limited.fetch_all_repos()

    assert FAKE_TOKEN not in caplog.text
    assert "Bearer" not in caplog.text


def test_requests_carry_bearer_auth_and_api_version_headers() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=[])

    client = make_client(handler)
    client.fetch_all_repos()

    assert len(requests) == 1
    headers = requests[0].headers
    assert headers["Authorization"] == f"Bearer {FAKE_TOKEN}"
    assert headers["X-GitHub-Api-Version"] == GITHUB_API_VERSION
    assert headers["Accept"] == "application/vnd.github+json"


def test_mask_secret_empty_and_short_values() -> None:
    assert mask_secret("") == ""
    assert mask_secret("short") == "***"
    # 12 characters is still fully masked (threshold: > 12).
    assert mask_secret("123456789012") == "***"


def test_mask_secret_partial_for_long_values() -> None:
    masked = mask_secret(FAKE_TOKEN)

    assert masked.startswith(FAKE_TOKEN[:4])
    assert masked.endswith(FAKE_TOKEN[-4:])
    assert FAKE_TOKEN not in masked
    assert FAKE_TOKEN[4:-4] not in masked
    # Fixed width (4 + 8 + 4): the masked form does not leak the length.
    assert len(masked) == 16
