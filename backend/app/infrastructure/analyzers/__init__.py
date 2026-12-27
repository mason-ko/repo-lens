"""Static analysis collectors (Phase 3-2 scanner core, Phase 3-3 detectors).

The Static Analysis stage (docs/ARCHITECTURE.md section 5) collects
objective repository facts without executing repository code. This package
holds:

- ``scanner``: the file-tree walk with exclusion directories, analysis
  limits (``MAX_FILES``/``MAX_CONTENT_BYTES``), binary/readability
  classification and structured statistics (``scan_repository`` ->
  ``ScanResult``).
- ``languages``: the baseline extension -> language mapping and detection.
- ``facts``: the ``FactCandidate`` output contract (P3-3 <-> P3-4) and the
  shared error vocabulary.
- ``manifests``: manifest detection + baseline dependency parsing and
  existence-only ecosystems (``detect_manifests``).
- ``documentation``: README/LICENSE detection (``detect_documentation``).
- ``testing``: test file/directory detection (``detect_testing``).
- ``ci``: CI configuration detection (``detect_ci``).
- ``git_history``: read-only git history collection through the Phase 2-1
  runner (``collect_git_history``).

The detectors are pure collectors: they execute nothing, open no network
(beyond the read-only git runner), and report failures as recorded reasons
(never as absence — PROJECT_CONTEXT 7.4 decision 3). Fact assembly,
persistence and orchestration are P3-4 scope.
"""

from app.infrastructure.analyzers.ci import CI_CONFIG_FACT_KEY, detect_ci
from app.infrastructure.analyzers.documentation import (
    LICENSE_BASENAMES,
    LICENSE_FACT_KEY,
    README_BASENAMES,
    README_FACT_KEY,
    detect_documentation,
)
from app.infrastructure.analyzers.facts import (
    FactCandidate,
    error_entry,
    presence_value,
    unknown_value,
)
from app.infrastructure.analyzers.git_history import (
    GIT_HISTORY_TIMEOUT_SECONDS,
    GIT_RECENT_COMMITS_LIMIT,
    collect_git_history,
)
from app.infrastructure.analyzers.languages import (
    LANGUAGE_BY_EXTENSION,
    NO_EXTENSION_KEY,
    OTHER_LANGUAGE,
    detect_language,
)
from app.infrastructure.analyzers.manifests import (
    ECOSYSTEM_NOT_SUPPORTED_REASON,
    MANIFEST_DEFINITIONS,
    MAX_DEPENDENCIES_LISTED,
    detect_manifests,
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
from app.infrastructure.analyzers.testing import (
    MAX_TEST_SAMPLE_PATHS,
    TEST_DIRECTORY_NAMES,
    TEST_FILE_PATTERNS,
    TESTING_DIRECTORIES_FACT_KEY,
    TESTING_FILES_FACT_KEY,
    detect_testing,
)

__all__ = [
    "BINARY_EXTENSIONS",
    "CI_CONFIG_FACT_KEY",
    "ECOSYSTEM_NOT_SUPPORTED_REASON",
    "EXCLUDED_DIR_NAMES",
    "GIT_HISTORY_TIMEOUT_SECONDS",
    "GIT_RECENT_COMMITS_LIMIT",
    "LANGUAGE_BY_EXTENSION",
    "LICENSE_BASENAMES",
    "LICENSE_FACT_KEY",
    "MANIFEST_DEFINITIONS",
    "MAX_CONTENT_BYTES",
    "MAX_DEPENDENCIES_LISTED",
    "MAX_FILES",
    "MAX_TEST_SAMPLE_PATHS",
    "NO_EXTENSION_KEY",
    "NUL_SNIFF_BYTES",
    "OTHER_LANGUAGE",
    "README_BASENAMES",
    "README_FACT_KEY",
    "TESTING_DIRECTORIES_FACT_KEY",
    "TESTING_FILES_FACT_KEY",
    "TEST_DIRECTORY_NAMES",
    "TEST_FILE_PATTERNS",
    "FactCandidate",
    "FileStat",
    "LanguageStat",
    "ScanError",
    "ScanResult",
    "ScannedFile",
    "SymlinkRecord",
    "collect_git_history",
    "detect_ci",
    "detect_documentation",
    "detect_language",
    "detect_manifests",
    "detect_testing",
    "error_entry",
    "presence_value",
    "scan_repository",
    "unknown_value",
]
