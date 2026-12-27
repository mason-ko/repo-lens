"""Path-safety helpers for repository scanning (Phase 3-2).

The scanner must never expose absolute paths outside the repository root in
its output (untrusted-input discipline, docs/ARCHITECTURE.md section 10):
every recorded path is a repository-root-relative POSIX string. This module
owns that single conversion so later phases (P3-3/P3-4 evidence file
references) reuse the same discipline.

Boundary validation of the scan root itself (managed-workspace containment)
belongs to the caller — Phase 2 ``resolve_repo_path`` and Phase 3-4
orchestration. The scanner only enforces relative-POSIX output plus the
never-follow-links traversal rule of ``app.infrastructure.analyzers.scanner``.
"""

from pathlib import Path, PurePath


def relative_posix_path(root: Path | str, path: Path | str) -> str:
    """Return ``path`` relative to ``root`` as a POSIX-style string.

    ``PurePath.relative_to`` raises ``ValueError`` when ``path`` is not under
    ``root`` — a structural containment guarantee: the result never carries a
    drive letter, an absolute prefix or a ``\\`` separator.
    """
    return PurePath(path).relative_to(PurePath(root)).as_posix()
