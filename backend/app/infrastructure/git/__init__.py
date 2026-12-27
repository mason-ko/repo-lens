"""Safe git CLI infrastructure (Phase 2-1).

The Local Repository Manager (docs/ARCHITECTURE.md section 5) clones/updates
only user-selected repositories into a managed workspace. This package holds
the infrastructure primitives the Phase 2-3 clone service consumes:

- ``runner``: the subprocess argument-array git runner with token-safe
  environment injection (``GIT_CONFIG_*``/``http.extraheader``), output
  scrubbing/truncation, timeout and git-missing signals.
- ``paths``: workspace segment validation, realpath containment resolution,
  and clone URL construction from validated segments.

Clone orchestration, API routes, and error-code mapping are out of scope here.
"""

from app.infrastructure.git.paths import (
    GitPathError,
    InvalidSegmentError,
    WorkspacePathError,
    build_clone_url,
    resolve_repo_path,
    validate_segment,
)
from app.infrastructure.git.runner import (
    CLONE_TIMEOUT_SECONDS,
    FETCH_TIMEOUT_SECONDS,
    GitNotFoundError,
    GitResult,
    GitRunnerError,
    run_git,
)

__all__ = [
    "CLONE_TIMEOUT_SECONDS",
    "FETCH_TIMEOUT_SECONDS",
    "GitNotFoundError",
    "GitPathError",
    "GitResult",
    "GitRunnerError",
    "InvalidSegmentError",
    "WorkspacePathError",
    "build_clone_url",
    "resolve_repo_path",
    "run_git",
    "validate_segment",
]
