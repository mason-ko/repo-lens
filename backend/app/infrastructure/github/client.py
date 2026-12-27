"""GitHub REST connector: repository list discovery (Phase 1-2).

Implements the Repository Discovery stage of docs/ARCHITECTURE.md section 5:
collects the authenticated account's repository list and metadata via
``GET /user/repos`` and never fetches repository code. Authentication is a
PAT sent as a Bearer token (section 3); the token value and authorization
headers are never logged or embedded in exception messages (section 10).

Pagination contract (docs/PROJECT_CONTEXT.md section 7.2 decision 8):
``per_page=100`` with ``sort=full_name`` for stable ordering, looping until
an empty page. Worker decisions recorded in the P1-2 implementer report:
pydantic model for ``RepositoryData`` (schema-level validation of untrusted
API input), the ``MAX_PAGES`` safety cap, per-request authorization headers,
and the unmapped-status behavior (``httpx.HTTPStatusError``).
"""

import logging
from datetime import datetime
from enum import Enum
from typing import Self

import httpx
from pydantic import BaseModel, ConfigDict, Field, field_validator

logger = logging.getLogger(__name__)

# GitHub REST repositories endpoint.
REPOS_ENDPOINT = "/user/repos"
# Page size pinned by the pagination contract (PROJECT_CONTEXT 7.2 decision 8).
PER_PAGE = 100
# Sort key for stable pagination (PROJECT_CONTEXT 7.2 decision 8).
SORT = "full_name"
# Safety cap on the page count so a misbehaving API cannot loop forever
# (worker decision, P1-2 report): 50 pages x 100 repos = 5000 max.
MAX_PAGES = 50
# REST API version pin for api.github.com (ARCHITECTURE section 3).
GITHUB_API_VERSION = "2022-11-28"


class RepositoryVisibility(str, Enum):
    """Repository visibility (docs/DATA_MODEL.md Repository.visibility)."""

    PUBLIC = "PUBLIC"
    PRIVATE = "PRIVATE"


class RepositoryData(BaseModel):
    """Connector-level repository record mapped from a GitHub API payload.

    Field mapping: ``id`` -> ``external_id``, ``private`` -> ``visibility``
    (PROJECT_CONTEXT 7.2 decision 8: ``true`` -> ``PRIVATE``, otherwise ->
    ``PUBLIC``), ``pushed_at`` -> ``last_commit_at_remote`` (nullable; GitHub
    returns ``null`` for empty repositories). Unknown payload fields are
    ignored: the GitHub response is untrusted input (ARCHITECTURE section 10)
    and only the mapped fields are kept.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    external_id: int = Field(validation_alias="id")
    full_name: str
    name: str
    description: str | None = None
    html_url: str
    clone_url: str
    default_branch: str
    created_at: datetime
    updated_at: datetime
    last_commit_at_remote: datetime | None = Field(
        validation_alias="pushed_at", default=None
    )
    visibility: RepositoryVisibility = Field(validation_alias="private")

    @field_validator("visibility", mode="before")
    @classmethod
    def _map_private_to_visibility(cls, value: object) -> object:
        """Map the GitHub ``private`` boolean to visibility (7.2 decision 8)."""
        if isinstance(value, bool):
            return (
                RepositoryVisibility.PRIVATE if value else RepositoryVisibility.PUBLIC
            )
        return value


class GitHubConnectorError(Exception):
    """Base class for the typed connector errors raised by ``GitHubClient``."""


class GitHubAuthError(GitHubConnectorError):
    """Authentication/permission failure (HTTP 401/403) or missing token.

    The message never contains the token value (ARCHITECTURE section 10).
    """


class GitHubRateLimitError(GitHubConnectorError):
    """Rate limit hit (HTTP 429, or 403 with rate-limit indicators).

    ``retry_after`` is the server-provided wait time in seconds, or ``None``
    when the response carries no ``Retry-After`` header.
    """

    def __init__(self, message: str, retry_after: int | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class GitHubConnectionError(GitHubConnectorError):
    """Transport failure or GitHub 5xx response."""


class GitHubClient:
    """Collects the authenticated account's repository list (Phase 1-2).

    ``token`` is the PAT from ``Settings.github_token``; it is kept private
    and never logged or embedded in exception messages. Pass ``http_client``
    to inject a client (e.g. one built with ``httpx.MockTransport`` in tests);
    otherwise a default ``httpx.Client`` is created and closed with this
    instance.
    """

    def __init__(
        self,
        token: str,
        *,
        base_url: str = "https://api.github.com",
        http_client: httpx.Client | None = None,
        timeout_seconds: float = 10.0,
    ) -> None:
        # Private attribute: never log, never interpolate into messages.
        self._token = token
        self._base_url = base_url.rstrip("/")
        self._owns_client = http_client is None
        self._client = (
            http_client
            if http_client is not None
            else httpx.Client(timeout=timeout_seconds)
        )

    def _auth_headers(self) -> dict[str, str]:
        """Per-request headers: Bearer PAT plus API version pins.

        Built per request (rather than as client defaults) so an injected
        transport/client can be inspected in tests (ARCHITECTURE section 3).
        """
        return {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": GITHUB_API_VERSION,
        }

    def fetch_all_repos(self) -> list[RepositoryData]:
        """Collect every repository visible to the token, page by page.

        Raises:
            GitHubAuthError: token missing/blank, or HTTP 401/403 without
                rate-limit indicators.
            GitHubRateLimitError: HTTP 429, or 403 with ``X-RateLimit-Remaining: 0``
                or a ``Retry-After`` header (``retry_after`` in seconds).
            GitHubConnectionError: httpx transport error, 5xx, or a response
                body that yields no usable repository list.
        """
        if not self._token.strip():
            # Pre-check before any HTTP call (PROJECT_CONTEXT 7.2 decision 6:
            # empty GITHUB_TOKEN -> not-configured, never a token value).
            raise GitHubAuthError("GITHUB_TOKEN is not configured")

        repos: list[RepositoryData] = []
        page = 1
        while page <= MAX_PAGES:
            payload = self._fetch_page(page)
            if not payload:
                break  # Empty page terminates pagination.
            repos.extend(RepositoryData.model_validate(item) for item in payload)
            page += 1
        else:
            # Safety cap reached without an empty page: there may be more
            # repositories beyond MAX_PAGES * PER_PAGE.
            logger.warning(
                "github pagination safety cap reached (max_pages=%s)", MAX_PAGES
            )

        logger.info("collected %s repositories from github", len(repos))
        return repos

    def _fetch_page(self, page: int) -> list[dict[str, object]]:
        """Fetch one page of the repository list, classifying any failure."""
        url = f"{self._base_url}{REPOS_ENDPOINT}"
        params = {"per_page": PER_PAGE, "sort": SORT, "page": page}
        try:
            response = self._client.get(
                url, params=params, headers=self._auth_headers()
            )
        except httpx.TransportError as exc:
            # httpx error messages carry the transport message/URL only - never
            # headers or token values (ARCHITECTURE section 10).
            raise GitHubConnectionError(f"GitHub request failed: {exc}") from exc

        status = response.status_code
        if status == 200:
            return self._parse_page(response)
        if status == 401:
            raise GitHubAuthError("GitHub authentication failed (HTTP 401)")
        if status == 403:
            if _is_rate_limited(response):
                raise _rate_limit_error(response, status)
            raise GitHubAuthError("GitHub permission denied (HTTP 403)")
        if status == 429:
            raise _rate_limit_error(response, status)
        if status >= 500:
            raise GitHubConnectionError(f"GitHub server error (HTTP {status})")
        if status >= 400:
            # Unmapped 4xx (e.g. 404): surface the httpx error unchanged so
            # callers see the real status (worker decision, P1-2 report).
            response.raise_for_status()
        # Non-200 2xx/3xx cannot occur on this endpoint; treat as unexpected.
        raise GitHubConnectionError(f"Unexpected GitHub response (HTTP {status})")

    def _parse_page(self, response: httpx.Response) -> list[dict[str, object]]:
        """Validate the JSON body of a 200 response into raw payload items."""
        try:
            payload = response.json()
        except ValueError as exc:
            # A 200 with a non-JSON body yields no usable list (worker
            # decision, P1-2): classify as a connection-class failure.
            raise GitHubConnectionError("GitHub returned a non-JSON response") from exc
        if not isinstance(payload, list):
            raise GitHubConnectionError("GitHub returned an unexpected response shape")
        return payload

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


def _is_rate_limited(response: httpx.Response) -> bool:
    """True when the response carries rate-limit indicators (task spec)."""
    remaining = response.headers.get("X-RateLimit-Remaining", "")
    if remaining.strip() == "0":
        return True
    return "Retry-After" in response.headers


def _rate_limit_error(response: httpx.Response, status: int) -> GitHubRateLimitError:
    """Build a rate-limit error with ``retry_after`` parsed from headers."""
    retry_after = _retry_after_seconds(response)
    message = f"GitHub rate limit exceeded (HTTP {status})"
    if retry_after is not None:
        message += f"; retry after {retry_after}s"
    return GitHubRateLimitError(message, retry_after=retry_after)


def _retry_after_seconds(response: httpx.Response) -> int | None:
    """Parse the ``Retry-After`` header as seconds; ``None`` if absent/invalid."""
    raw = response.headers.get("Retry-After")
    if raw is None:
        return None
    try:
        return int(raw.strip())
    except ValueError:
        return None
