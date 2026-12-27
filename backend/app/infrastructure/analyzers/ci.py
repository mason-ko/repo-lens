"""CI configuration detection (Phase 3-3, task 8).

Pure tree-matching collector over ``ScanResult.files`` relative paths (no
re-scan, no content read). One ``ci.config`` fact: ``PRESENT`` lists every
matched config path (relative POSIX), ``ABSENT`` requires zero matches in a
completed scan; a truncated scan downgrades absence to ``UNKNOWN``
(``scan_truncated``) and marks present determinations ``partial``
(decision 3 discipline).

Matching rules (pinned by tests/test_detectors_ci.py):
- exact root-relative paths for the single-file conventions;
- ``.github/workflows/<leaf>.yml``/``.yaml`` — the prefix must match exactly
  and the config file must be a direct child (a nested ``sub/x.yml`` under
  ``.github/workflows/`` is not a GitHub workflow).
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

# Pinned exact root-relative CI config paths (task spec verbatim). Pinned by
# tests/test_detectors_ci.py.
CI_EXACT_PATHS: Final[frozenset[str]] = frozenset(
    {
        ".gitlab-ci.yml",
        "Jenkinsfile",
        ".circleci/config.yml",
        "azure-pipelines.yml",
        ".travis.yml",
        "bitbucket-pipelines.yml",
    }
)

# GitHub Actions workflow directory prefix (task spec verbatim).
GITHUB_WORKFLOWS_PREFIX: Final = ".github/workflows/"
GITHUB_WORKFLOW_EXTENSIONS: Final[frozenset[str]] = frozenset({".yml", ".yaml"})

CI_CONFIG_FACT_KEY: Final = "ci.config"


def _is_github_workflow(rel_path: str) -> bool:
    """``True`` for ``.github/workflows/<leaf>`` with a workflow extension."""
    if not rel_path.startswith(GITHUB_WORKFLOWS_PREFIX):
        return False
    leaf = rel_path[len(GITHUB_WORKFLOWS_PREFIX) :]
    if "/" in leaf or not leaf:
        return False
    return PurePosixPath(leaf).suffix.lower() in GITHUB_WORKFLOW_EXTENSIONS


def _matched_ci_paths(scan: ScanResult) -> list[str]:
    return [
        scanned.path
        for scanned in scan.files
        if scanned.path in CI_EXACT_PATHS or _is_github_workflow(scanned.path)
    ]


def detect_ci(repo_path: Path, scan: ScanResult) -> list[FactCandidate]:
    """Detect CI configuration presence; never raises.

    ``repo_path`` is part of the pinned detector contract (uniform
    ``(repo_path, scan)`` shape for P3-4); detection is pure tree matching.
    An unexpected failure reduces the fact to ``UNKNOWN`` and never affects
    the other detectors (section 7.4 decision 6 discipline).
    """
    try:
        matched = _matched_ci_paths(scan)
        if matched:
            return [
                FactCandidate(
                    category="ci",
                    fact_key=CI_CONFIG_FACT_KEY,
                    value=presence_value(matched, partial=scan.truncated),
                    availability=PRESENT,
                    source_type=FILE_SOURCE,
                )
            ]
        if scan.truncated:
            return [
                FactCandidate(
                    category="ci",
                    fact_key=CI_CONFIG_FACT_KEY,
                    value=unknown_value(truncated_scan_error(), partial=True),
                    availability=UNKNOWN,
                    source_type=FILE_SOURCE,
                )
            ]
        return [
            FactCandidate(
                category="ci",
                fact_key=CI_CONFIG_FACT_KEY,
                value=presence_value([]),
                availability=ABSENT,
                source_type=FILE_SOURCE,
            )
        ]
    except Exception:  # noqa: BLE001 - isolation contract: never raise
        return [
            FactCandidate(
                category="ci",
                fact_key=CI_CONFIG_FACT_KEY,
                value=unknown_value(error_entry(ERROR_UNEXPECTED)),
                availability=UNKNOWN,
                source_type=FILE_SOURCE,
            )
        ]
