"""README and LICENSE detection (Phase 3-3, task 6).

Pure tree-matching collector over ``ScanResult.files`` (no re-scan, no
content read): documentation existence is a structural fact. Basename
matching is case-insensitive (task spec: "대소문자 무시 변형"), at any depth,
and every variant found is reported (relative POSIX paths — the P3-2
ScanResult format produced through the ``relative_posix_path`` discipline).

Availability discipline (PROJECT_CONTEXT 7.4 decision 3): ``ABSENT`` only
when zero variants matched a completed scan; a truncated scan downgrades the
absence determination to ``UNKNOWN`` (``scan_truncated``) and marks present
determinations ``partial``.
"""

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
    presence_value,
    truncated_scan_error,
    unknown_value,
)
from app.infrastructure.analyzers.scanner import ScanResult

# Case-insensitive basename variants (task spec verbatim set). The
# "LICENCE*" variants are mirrored from the LICENSE set (licence, licence.md,
# licence.txt) — worker interpretation recorded in the P3-3 report. Pinned by
# tests/test_detectors_docs.py.
README_BASENAMES: Final[frozenset[str]] = frozenset(
    {"readme", "readme.md", "readme.rst", "readme.txt", "readme.markdown"}
)
LICENSE_BASENAMES: Final[frozenset[str]] = frozenset(
    {
        "license",
        "license.md",
        "license.txt",
        "licence",
        "licence.md",
        "licence.txt",
        "copying",
    }
)

README_FACT_KEY: Final = "readme"
LICENSE_FACT_KEY: Final = "license"


def _matched_paths(scan: ScanResult, basenames: frozenset[str]) -> list[str]:
    """Scan-file paths whose basename (lowercased) is in ``basenames``."""
    return [
        scanned.path
        for scanned in scan.files
        if PurePosixPath(scanned.path).name.lower() in basenames
    ]


def _presence_fact(fact_key: str, paths: list[str], truncated: bool) -> FactCandidate:
    if paths:
        return FactCandidate(
            category="documentation",
            fact_key=fact_key,
            value=presence_value(paths, partial=truncated),
            availability=PRESENT,
            source_type=FILE_SOURCE,
        )
    if truncated:
        # Absence cannot be asserted from a partial tree (decision 3).
        return FactCandidate(
            category="documentation",
            fact_key=fact_key,
            value=unknown_value(truncated_scan_error(), partial=True),
            availability=UNKNOWN,
            source_type=FILE_SOURCE,
        )
    return FactCandidate(
        category="documentation",
        fact_key=fact_key,
        value=presence_value([]),
        availability=ABSENT,
        source_type=FILE_SOURCE,
    )


def detect_documentation(repo_path: Path, scan: ScanResult) -> list[FactCandidate]:
    """Detect README and LICENSE presence; never raises.

    ``repo_path`` is part of the pinned detector contract (uniform
    ``(repo_path, scan)`` shape for P3-4); documentation detection is pure
    tree matching and does not read file content. Two independent facts
    (``readme``, ``license``): an unexpected failure reduces both to
    ``UNKNOWN`` and never affects the other detectors (section 7.4
    decision 6 discipline — detector-internal defense).
    """
    try:
        readme = _presence_fact(
            README_FACT_KEY, _matched_paths(scan, README_BASENAMES), scan.truncated
        )
        license_fact = _presence_fact(
            LICENSE_FACT_KEY, _matched_paths(scan, LICENSE_BASENAMES), scan.truncated
        )
        return [readme, license_fact]
    except Exception:  # noqa: BLE001 - isolation contract: never raise
        error = error_entry(ERROR_UNEXPECTED)
        return [
            FactCandidate(
                category="documentation",
                fact_key=README_FACT_KEY,
                value=unknown_value(error),
                availability=UNKNOWN,
                source_type=FILE_SOURCE,
            ),
            FactCandidate(
                category="documentation",
                fact_key=LICENSE_FACT_KEY,
                value=unknown_value(error),
                availability=UNKNOWN,
                source_type=FILE_SOURCE,
            ),
        ]
