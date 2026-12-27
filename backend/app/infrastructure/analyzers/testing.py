"""Test file and test directory detection (Phase 3-3, task 7).

Pure pattern matching over ``ScanResult.files`` relative paths (no re-scan).
Two independent facts:

- ``testing.files``: files whose basename matches a pinned test-file glob
  (case-sensitive).
- ``testing.directories``: files living under a path component named like a
  pinned test directory (any depth). Empty test directories are invisible to
  a file-list-based detection (recorded limitation — ``ScanResult`` carries
  no per-directory names).

``PRESENT`` reports the match count plus at most ``MAX_TEST_SAMPLE_PATHS``
sorted sample paths; ``ABSENT`` requires zero matches in a completed scan; a
truncated scan downgrades absence to ``UNKNOWN`` (``scan_truncated``) and
marks present determinations ``partial`` (decision 3 discipline).
"""

import fnmatch
from pathlib import Path, PurePosixPath
from typing import Final

from app.infrastructure.analyzers.facts import (
    ABSENT,
    ERROR_UNEXPECTED,
    FILE_SOURCE,
    PRESENT,
    UNKNOWN,
    FactCandidate,
    error_entry,
    truncated_scan_error,
    unknown_value,
)
from app.infrastructure.analyzers.scanner import ScanResult

# Pinned test-directory names (task spec verbatim): a file matches when any
# parent path component equals one of these, at any depth. Pinned by
# tests/test_detectors_testing.py.
TEST_DIRECTORY_NAMES: Final[frozenset[str]] = frozenset(
    {"tests", "test", "__tests__", "spec"}
)

# Pinned test-file basename globs (task spec verbatim; ``*.test.ts(x)`` means
# ``*.test.ts`` and ``*.test.tsx``, likewise for ``.js``/``.jsx`` and
# ``.spec.ts``/``.spec.tsx``). Case-sensitive matching. Pinned by
# tests/test_detectors_testing.py.
TEST_FILE_PATTERNS: Final[tuple[str, ...]] = (
    "test_*.py",
    "*_test.py",
    "*.test.ts",
    "*.test.tsx",
    "*.test.js",
    "*.test.jsx",
    "*.spec.ts",
    "*.spec.tsx",
    "conftest.py",
)

# Sample-path cap for PRESENT facts (task spec: "샘플 경로 최대 20").
MAX_TEST_SAMPLE_PATHS: Final = 20

TESTING_FILES_FACT_KEY: Final = "testing.files"
TESTING_DIRECTORIES_FACT_KEY: Final = "testing.directories"


def _matches_file_pattern(basename: str) -> bool:
    return any(fnmatch.fnmatchcase(basename, pattern) for pattern in TEST_FILE_PATTERNS)


def _in_test_directory(rel_path: str) -> bool:
    """``True`` when a parent path component is a pinned test directory."""
    parts = PurePosixPath(rel_path).parts
    return any(part in TEST_DIRECTORY_NAMES for part in parts[:-1])


def _match_fact(
    fact_key: str, matched_paths: list[str], truncated: bool
) -> FactCandidate:
    if matched_paths:
        sample = sorted(matched_paths)[:MAX_TEST_SAMPLE_PATHS]
        value: dict = {"count": len(matched_paths), "sample_paths": sample}
        if truncated:
            value["partial"] = True
        return FactCandidate(
            category="testing",
            fact_key=fact_key,
            value=value,
            availability=PRESENT,
            source_type=FILE_SOURCE,
        )
    if truncated:
        return FactCandidate(
            category="testing",
            fact_key=fact_key,
            value=unknown_value(truncated_scan_error(), partial=True),
            availability=UNKNOWN,
            source_type=FILE_SOURCE,
        )
    return FactCandidate(
        category="testing",
        fact_key=fact_key,
        value={"count": 0, "sample_paths": []},
        availability=ABSENT,
        source_type=FILE_SOURCE,
    )


def _unknown_facts(error: dict) -> list[FactCandidate]:
    return [
        FactCandidate(
            category="testing",
            fact_key=fact_key,
            value=unknown_value(error),
            availability=UNKNOWN,
            source_type=FILE_SOURCE,
        )
        for fact_key in (TESTING_FILES_FACT_KEY, TESTING_DIRECTORIES_FACT_KEY)
    ]


def detect_testing(repo_path: Path, scan: ScanResult) -> list[FactCandidate]:
    """Detect test files and test directories; never raises.

    ``repo_path`` is part of the pinned detector contract (uniform
    ``(repo_path, scan)`` shape for P3-4); detection is pure tree matching.
    An unexpected failure reduces both facts to ``UNKNOWN`` and never
    affects the other detectors (section 7.4 decision 6 discipline).
    """
    try:
        file_matches = [
            scanned.path
            for scanned in scan.files
            if _matches_file_pattern(PurePosixPath(scanned.path).name)
        ]
        directory_matches = [
            scanned.path for scanned in scan.files if _in_test_directory(scanned.path)
        ]
        return [
            _match_fact(TESTING_FILES_FACT_KEY, file_matches, scan.truncated),
            _match_fact(
                TESTING_DIRECTORIES_FACT_KEY, directory_matches, scan.truncated
            ),
        ]
    except Exception:  # noqa: BLE001 - isolation contract: never raise
        return _unknown_facts(error_entry(ERROR_UNEXPECTED))
