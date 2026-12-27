"""Workspace path validation and clone URL construction (Phase 2-1).

Implements the managed-workspace contract (docs/PROJECT_CONTEXT.md section 7.3
decisions 2-3) and the path-safety rules (docs/ARCHITECTURE.md section 10):

- Every workspace segment (``owner``/``name`` under ``workspace/<owner>/<name>``,
  and ``default_branch`` when it is used as a git argument) must match
  ``^[A-Za-z0-9._-]+$``; ``.``, ``..``, empty values, NUL and control
  characters are rejected.
- ``resolve_repo_path`` resolves through symlinks and rejects any real path
  outside the workspace root (traversal and symlink-escape defense).
- ``build_clone_url`` builds ``https://github.com/<owner>/<name>.git`` from
  validated segments; the API-provided ``clone_url`` is never passed to git
  (untrusted-input defense).

Directory creation and clone orchestration are P2-3 scope; these primitives
only validate and compute.
"""

import re
from pathlib import Path

# Segment character set (PROJECT_CONTEXT 7.3 decision 2). The ASCII-only class
# rejects slashes, backslashes, shell metacharacters, spaces, NUL, control
# characters and non-ASCII lookalikes in one rule. Matched with ``fullmatch``
# rather than ``$``: Python's ``$`` also matches before a trailing newline,
# which would let a segment like ``"repo\\n"`` through.
_SEGMENT_PATTERN = re.compile(r"[A-Za-z0-9._-]+")


class GitPathError(Exception):
    """Base class for workspace path/segment validation errors."""


class InvalidSegmentError(GitPathError):
    """A path segment failed ``validate_segment``.

    P2-3 maps this to the per-item ``INVALID_NAME`` error code
    (PROJECT_CONTEXT section 7.3 error enum).
    """


class WorkspacePathError(GitPathError):
    """The resolved real path escapes the workspace root.

    Raised when a symlink (or any resolved path component) points outside the
    managed workspace — the symlink-escape defense of ARCHITECTURE section 10.
    """


def validate_segment(name: str) -> str:
    """Validate one workspace path segment and return it unchanged.

    A segment must be non-empty, match ``^[A-Za-z0-9._-]+$``, and not be ``.``
    or ``..`` (PROJECT_CONTEXT 7.3 decision 2). The character class alone
    rejects traversal separators, shell metacharacters, NUL and control
    characters. Error messages never contain the segment value (untrusted
    input, ARCHITECTURE section 10).

    Raises:
        InvalidSegmentError: the segment is invalid.
    """
    if not name or name in (".", ".."):
        raise InvalidSegmentError(
            "path segment must be non-empty and must not be '.' or '..'"
        )
    if not _SEGMENT_PATTERN.fullmatch(name):
        raise InvalidSegmentError("path segment contains invalid characters")
    return name


def resolve_repo_path(workspace_root: str | Path, owner: str, name: str) -> Path:
    """Resolve the managed workspace path ``<workspace_root>/<owner>/<name>``.

    Both segments are validated first (``InvalidSegmentError`` on failure).
    The candidate is resolved through symlinks (``Path.resolve``) and the
    resolved real path must stay inside the resolved workspace root — the
    realpath containment check defends traversal and symlink escape
    (ARCHITECTURE section 10; PROJECT_CONTEXT 7.3 decision 2).

    The returned path is the resolved real path; no directory is created
    (clone orchestration — P2-3 — owns creation).

    Raises:
        InvalidSegmentError: ``owner`` or ``name`` is not a valid segment.
        WorkspacePathError: the resolved path escapes the workspace root.
    """
    owner = validate_segment(owner)
    name = validate_segment(name)
    root = Path(workspace_root).resolve()
    resolved = (root / owner / name).resolve()
    if not resolved.is_relative_to(root):
        raise WorkspacePathError("resolved repository path escapes the workspace root")
    return resolved


def build_clone_url(owner: str, name: str) -> str:
    """Build the git clone URL from validated segments (7.3 decision 3).

    Returns ``https://github.com/<owner>/<name>.git``. The URL is constructed
    from segments that passed ``validate_segment``; the GitHub API-provided
    ``clone_url`` is never passed to git (untrusted-input defense).

    Raises:
        InvalidSegmentError: ``owner`` or ``name`` is not a valid segment.
    """
    owner = validate_segment(owner)
    name = validate_segment(name)
    return f"https://github.com/{owner}/{name}.git"
