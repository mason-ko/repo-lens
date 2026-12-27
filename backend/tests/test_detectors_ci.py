"""CI configuration detection tests (Phase 3-3, task 8).

Real synthetic trees under ``tmp_path`` scanned with the P3-2 scanner, plus a
hand-built ``ScanResult`` for the truncation case. Exact root-relative paths
plus the ``.github/workflows/<leaf>`` prefix rule (nested files are not
GitHub workflows).
"""

from pathlib import Path

from app.infrastructure.analyzers import detect_ci, scan_repository
from app.infrastructure.analyzers.ci import (
    CI_CONFIG_FACT_KEY,
    CI_EXACT_PATHS,
    GITHUB_WORKFLOWS_PREFIX,
)
from app.infrastructure.analyzers.scanner import ScannedFile, ScanResult


def make_scan(paths: list[str], *, truncated: bool = False) -> ScanResult:
    files = [
        ScannedFile(
            path=path,
            size_bytes=5,
            language="other",
            extension="",
            is_binary=False,
            content_excluded_reason=None,
        )
        for path in paths
    ]
    return ScanResult(
        files=files,
        total_files=len(files),
        total_bytes=len(files) * 5,
        directories_count=0,
        empty_directories_count=0,
        binary_count=0,
        oversized_count=0,
        truncated=truncated,
        language_counts={},
        other_extensions={},
        largest_files=[],
        symlinks=[],
        errors=[],
        excluded_dirs_applied=(),
        skipped_dirs_count=0,
        content_excluded_counts={},
    )


def facts_by_key(facts) -> dict:
    return {fact.fact_key: fact for fact in facts}


def write(root: Path, rel: str, content: str = "x\n") -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


# --- constant pinning -------------------------------------------------------


def test_ci_patterns_pinned() -> None:
    assert CI_EXACT_PATHS == frozenset(
        {
            ".gitlab-ci.yml",
            "Jenkinsfile",
            ".circleci/config.yml",
            "azure-pipelines.yml",
            ".travis.yml",
            "bitbucket-pipelines.yml",
        }
    )
    assert GITHUB_WORKFLOWS_PREFIX == ".github/workflows/"
    assert CI_CONFIG_FACT_KEY == "ci.config"


# --- detection --------------------------------------------------------------


def test_github_workflows_yml_and_yaml(tmp_path: Path) -> None:
    write(tmp_path, ".github/workflows/ci.yml")
    write(tmp_path, ".github/workflows/release.yaml")
    scan = scan_repository(tmp_path)
    ci = facts_by_key(detect_ci(tmp_path, scan))[CI_CONFIG_FACT_KEY]

    assert ci.availability == "PRESENT"
    assert ci.value["paths"] == [
        ".github/workflows/ci.yml",
        ".github/workflows/release.yaml",
    ]
    assert ci.category == "ci"
    assert ci.source_type == "FILE"


def test_exact_root_ci_paths(tmp_path: Path) -> None:
    write(tmp_path, ".gitlab-ci.yml")
    write(tmp_path, "Jenkinsfile")
    write(tmp_path, ".circleci/config.yml")
    write(tmp_path, "azure-pipelines.yml")
    write(tmp_path, ".travis.yml")
    write(tmp_path, "bitbucket-pipelines.yml")
    scan = scan_repository(tmp_path)
    ci = facts_by_key(detect_ci(tmp_path, scan))[CI_CONFIG_FACT_KEY]

    assert ci.availability == "PRESENT"
    assert ci.value["paths"] == sorted(CI_EXACT_PATHS)


def test_nested_workflow_file_not_matched(tmp_path: Path) -> None:
    # GitHub reads only .github/workflows/<leaf>; a nested file is not a
    # workflow config.
    write(tmp_path, ".github/workflows/sub/ci.yml")
    write(tmp_path, ".github/other.yml")
    scan = scan_repository(tmp_path)
    ci = facts_by_key(detect_ci(tmp_path, scan))[CI_CONFIG_FACT_KEY]

    assert ci.availability == "ABSENT"


def test_wrong_extension_not_matched(tmp_path: Path) -> None:
    write(tmp_path, ".github/workflows/ci.txt")
    write(tmp_path, "gitlab-ci.yml")  # missing leading dot
    scan = scan_repository(tmp_path)
    ci = facts_by_key(detect_ci(tmp_path, scan))[CI_CONFIG_FACT_KEY]

    assert ci.availability == "ABSENT"


def test_circleci_yaml_variant_not_in_pinned_set(tmp_path: Path) -> None:
    # The task pins ".circleci/config.yml" only (not config.yaml).
    write(tmp_path, ".circleci/config.yaml")
    scan = scan_repository(tmp_path)
    ci = facts_by_key(detect_ci(tmp_path, scan))[CI_CONFIG_FACT_KEY]

    assert ci.availability == "ABSENT"


def test_multiple_ci_configs_all_listed(tmp_path: Path) -> None:
    write(tmp_path, ".github/workflows/ci.yml")
    write(tmp_path, ".travis.yml")
    scan = scan_repository(tmp_path)
    ci = facts_by_key(detect_ci(tmp_path, scan))[CI_CONFIG_FACT_KEY]

    assert ci.availability == "PRESENT"
    assert ci.value["paths"] == [".github/workflows/ci.yml", ".travis.yml"]


def test_absent_on_completed_scan(tmp_path: Path) -> None:
    write(tmp_path, "src/app.py")
    write(tmp_path, "README.md")
    scan = scan_repository(tmp_path)
    ci = facts_by_key(detect_ci(tmp_path, scan))[CI_CONFIG_FACT_KEY]

    assert ci.availability == "ABSENT"
    assert ci.value == {"paths": []}


# --- truncation -------------------------------------------------------------


def test_truncated_absence_downgraded_to_unknown(tmp_path: Path) -> None:
    scan = make_scan(["src/app.py"], truncated=True)
    ci = facts_by_key(detect_ci(tmp_path, scan))[CI_CONFIG_FACT_KEY]

    assert ci.availability == "UNKNOWN"
    assert ci.value["partial"] is True
    assert ci.value["errors"][0]["kind"] == "scan_truncated"


def test_truncated_present_marked_partial(tmp_path: Path) -> None:
    scan = make_scan([".travis.yml"], truncated=True)
    ci = facts_by_key(detect_ci(tmp_path, scan))[CI_CONFIG_FACT_KEY]

    assert ci.availability == "PRESENT"
    assert ci.value["partial"] is True
