"""Static analysis collectors (Phase 3-2 scanner core).

The Static Analysis stage (docs/ARCHITECTURE.md section 5) collects
objective repository facts without executing repository code. This package
currently holds the scanner core (docs/DEVELOPMENT_PLAN.md Phase 3 tasks
1/2/3/10):

- ``scanner``: the file-tree walk with exclusion directories, analysis
  limits (``MAX_FILES``/``MAX_CONTENT_BYTES``), binary/readability
  classification and structured statistics (``scan_repository`` ->
  ``ScanResult``).
- ``languages``: the baseline extension -> language mapping and detection.

Manifest/dependency/documentation/testing/CI detectors and git-history
collection are P3-3 scope; fact assembly, persistence and orchestration are
P3-4 scope. The scanner is a pure collector: it reads bytes, executes
nothing, opens no network, and reports failures as recorded reasons (never
as absence — PROJECT_CONTEXT 7.4 decision 3).
"""

from app.infrastructure.analyzers.languages import (
    LANGUAGE_BY_EXTENSION,
    NO_EXTENSION_KEY,
    OTHER_LANGUAGE,
    detect_language,
)
from app.infrastructure.analyzers.scanner import (
    BINARY_EXTENSIONS,
    EXCLUDED_DIR_NAMES,
    MAX_CONTENT_BYTES,
    MAX_FILES,
    NUL_SNIFF_BYTES,
    FileStat,
    LanguageStat,
    ScanError,
    ScannedFile,
    ScanResult,
    SymlinkRecord,
    scan_repository,
)

__all__ = [
    "BINARY_EXTENSIONS",
    "EXCLUDED_DIR_NAMES",
    "LANGUAGE_BY_EXTENSION",
    "MAX_CONTENT_BYTES",
    "MAX_FILES",
    "NO_EXTENSION_KEY",
    "NUL_SNIFF_BYTES",
    "OTHER_LANGUAGE",
    "FileStat",
    "LanguageStat",
    "ScanError",
    "ScanResult",
    "ScannedFile",
    "SymlinkRecord",
    "detect_language",
    "scan_repository",
]
