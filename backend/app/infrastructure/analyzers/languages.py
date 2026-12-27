"""Extension-based language detection (Phase 3-2 scanner core).

Implements the baseline language scope of docs/PROJECT_CONTEXT.md section 7.4
decision 2: Python, JavaScript and TypeScript plus the common data/config
languages enumerated by the Phase 3-2 task. Detection is extension-only —
the scanner never inspects content to classify a language, and an unmapped
extension falls into the ``other`` bucket (the scanner records per-extension
counts separately as the re-evaluation basis, so the baseline stays revisable
when real repositories appear).

Constants are pinned exactly by ``tests/test_language_detection.py``.
"""

from pathlib import PurePath
from typing import Final

# Language key for extensions outside the baseline mapping (task: the
# "other" bucket).
OTHER_LANGUAGE: Final = "other"

# Key inside ScanResult.other_extensions for files without any extension
# (``LICENSE``, ``Makefile``, ``.gitignore`` — a leading dot alone is not an
# extension, so PurePath suffix is empty for all of them).
NO_EXTENSION_KEY: Final = "(none)"

# Baseline extension -> language mapping (PROJECT_CONTEXT 7.4 decision 2 +
# Phase 3-2 task spec). Keys are lowercased extensions without the dot.
# Pinned exactly by test_language_detection.py::test_baseline_mapping_pinned.
LANGUAGE_BY_EXTENSION: Final[dict[str, str]] = {
    # code languages (baseline)
    "py": "python",
    "pyi": "python",
    "js": "javascript",
    "jsx": "javascript",
    "mjs": "javascript",
    "cjs": "javascript",
    "ts": "typescript",
    "tsx": "typescript",
    # data / config languages (baseline)
    "md": "markdown",
    "yaml": "yaml",
    "yml": "yaml",
    "json": "json",
    "toml": "toml",
    "sh": "shell",
    "bash": "shell",
    "sql": "sql",
    "html": "html",
    "css": "css",
    "rst": "restructuredtext",
}


def detect_language(file_name: str) -> tuple[str, str]:
    """Classify ``file_name`` by extension; return ``(language, extension)``.

    The extension is the PurePath suffix without the leading dot, lowercased
    (matching is case-insensitive; leading-dot names such as ``.gitignore``
    have no extension). An unmapped or missing extension returns
    ``OTHER_LANGUAGE`` together with the lowercased extension (``""`` when
    the file has none) — the scanner records per-extension counts for the
    re-evaluation basis.
    """
    extension = PurePath(file_name).suffix.lower().lstrip(".")
    if not extension:
        return OTHER_LANGUAGE, ""
    return LANGUAGE_BY_EXTENSION.get(extension, OTHER_LANGUAGE), extension
