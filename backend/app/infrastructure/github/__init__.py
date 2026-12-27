"""GitHub REST connector (Phase 1-2).

Repository Discovery (docs/ARCHITECTURE.md section 5) collects the
account's repository list and metadata via the GitHub REST API; it never
fetches repository code. PAT authentication, pagination, visibility
mapping, and typed error classification live in ``client``.
"""

from app.infrastructure.github.client import (
    GitHubAuthError,
    GitHubClient,
    GitHubConnectionError,
    GitHubConnectorError,
    GitHubRateLimitError,
    RepositoryData,
    RepositoryVisibility,
)

__all__ = [
    "GitHubAuthError",
    "GitHubClient",
    "GitHubConnectionError",
    "GitHubConnectorError",
    "GitHubRateLimitError",
    "RepositoryData",
    "RepositoryVisibility",
]
