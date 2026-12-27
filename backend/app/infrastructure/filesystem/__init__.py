"""Filesystem safety primitives (Phase 3-2).

Minimal package: the relative-POSIX path helper used by the scanner core so
no absolute path outside a repository root ever reaches scan output
(docs/ARCHITECTURE.md section 10). Further filesystem adapters materialize
in their own phases when needed (section 4: folders are a starting point;
avoid over-layering).
"""

from app.infrastructure.filesystem.paths import relative_posix_path

__all__ = ["relative_posix_path"]
