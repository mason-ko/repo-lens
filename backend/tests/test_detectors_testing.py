"""Test file / test directory detection tests (Phase 3-3, task 7).

Real synthetic trees under ``tmp_path`` scanned with the P3-2 scanner, plus a
hand-built ``ScanResult`` for the truncation case. Pattern matching is
case-sensitive and pinned to the task-spec constant sets.
"""

from pathlib import Path

from app.infrastructure.analyzers import detect_testing, scan_repository
from app.infrastructure.analyzers.scanner import ScannedFile, ScanResult
from app.infrastructure.analyzers.testing import (
    MAX_TEST_SAMPLE_PATHS,
    TEST_DIRECTORY_NAMES,
    TEST_FILE_PATTERNS,
    TESTING_DIRECTORIES_FACT_KEY,
    TESTING_FILES_FACT_KEY,
)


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


def test_patterns_pinned() -> None:
    assert TEST_DIRECTORY_NAMES == frozenset({"tests", "test", "__tests__", "spec"})
    assert TEST_FILE_PATTERNS == (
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
    assert MAX_TEST_SAMPLE_PATHS == 20
    assert TESTING_FILES_FACT_KEY == "testing.files"
    assert TESTING_DIRECTORIES_FACT_KEY == "testing.directories"


# --- test file patterns -----------------------------------------------------


def test_python_test_files_matched(tmp_path: Path) -> None:
    write(tmp_path, "test_alpha.py")
    write(tmp_path, "src/beta_test.py")
    write(tmp_path, "src/conftest.py")
    scan = scan_repository(tmp_path)
    files = facts_by_key(detect_testing(tmp_path, scan))[TESTING_FILES_FACT_KEY]

    assert files.availability == "PRESENT"
    assert files.value["count"] == 3
    assert files.value["sample_paths"] == [
        "src/beta_test.py",
        "src/conftest.py",
        "test_alpha.py",
    ]


def test_js_ts_test_files_matched(tmp_path: Path) -> None:
    write(tmp_path, "app.test.ts")
    write(tmp_path, "app.test.tsx")
    write(tmp_path, "app.test.js")
    write(tmp_path, "app.test.jsx")
    write(tmp_path, "app.spec.ts")
    write(tmp_path, "app.spec.tsx")
    scan = scan_repository(tmp_path)
    files = facts_by_key(detect_testing(tmp_path, scan))[TESTING_FILES_FACT_KEY]

    assert files.availability == "PRESENT"
    assert files.value["count"] == 6


def test_spec_js_not_in_pinned_set(tmp_path: Path) -> None:
    # "*.spec.js" is NOT in the pinned pattern set (task lists *.spec.ts(x)
    # only) — it must not match.
    write(tmp_path, "app.spec.js")
    scan = scan_repository(tmp_path)
    files = facts_by_key(detect_testing(tmp_path, scan))[TESTING_FILES_FACT_KEY]

    assert files.availability == "ABSENT"


def test_pattern_matching_is_case_sensitive(tmp_path: Path) -> None:
    write(tmp_path, "Test_Alpha.py")  # capital T — not "test_*.py"
    write(tmp_path, "APP.TEST.TS")  # not "*.test.ts"
    scan = scan_repository(tmp_path)
    files = facts_by_key(detect_testing(tmp_path, scan))[TESTING_FILES_FACT_KEY]

    assert files.availability == "ABSENT"


def test_source_file_not_a_test(tmp_path: Path) -> None:
    write(tmp_path, "src/contest.py")  # contains "test" but not a pattern
    write(tmp_path, "src/latest.py")
    write(tmp_path, "src/runner.py")
    scan = scan_repository(tmp_path)
    files = facts_by_key(detect_testing(tmp_path, scan))[TESTING_FILES_FACT_KEY]

    assert files.availability == "ABSENT"


# --- test directories -------------------------------------------------------


def test_test_directory_files_matched(tmp_path: Path) -> None:
    write(tmp_path, "tests/unit/helper.py")  # any file under tests/ counts
    write(tmp_path, "spec/api.rb")
    write(tmp_path, "__tests__/comp.jsx")
    write(tmp_path, "test/legacy.py")
    scan = scan_repository(tmp_path)
    dirs = facts_by_key(detect_testing(tmp_path, scan))[TESTING_DIRECTORIES_FACT_KEY]

    assert dirs.availability == "PRESENT"
    assert dirs.value["count"] == 4


def test_test_directory_at_any_depth(tmp_path: Path) -> None:
    write(tmp_path, "src/nested/tests/test_deep.py")
    scan = scan_repository(tmp_path)
    dirs = facts_by_key(detect_testing(tmp_path, scan))[TESTING_DIRECTORIES_FACT_KEY]
    files = facts_by_key(detect_testing(tmp_path, scan))[TESTING_FILES_FACT_KEY]

    assert dirs.availability == "PRESENT"
    assert dirs.value["sample_paths"] == ["src/nested/tests/test_deep.py"]
    # Also matches the test_*.py file pattern.
    assert files.availability == "PRESENT"


def test_directory_named_like_test_but_not_a_component(tmp_path: Path) -> None:
    # "testsomething/" is not "tests/"; the file is not under a test dir.
    write(tmp_path, "testsomething/test_helper.py")
    scan = scan_repository(tmp_path)
    dirs = facts_by_key(detect_testing(tmp_path, scan))[TESTING_DIRECTORIES_FACT_KEY]

    # test_helper.py matches the file pattern, but not the directory rule.
    assert dirs.availability == "ABSENT"


# --- independence, counts, caps, absence ------------------------------------


def test_files_and_directories_independent(tmp_path: Path) -> None:
    # A test file at root (no test dir): files PRESENT, directories ABSENT.
    write(tmp_path, "test_root.py")
    scan = scan_repository(tmp_path)
    facts = facts_by_key(detect_testing(tmp_path, scan))

    assert facts[TESTING_FILES_FACT_KEY].availability == "PRESENT"
    assert facts[TESTING_DIRECTORIES_FACT_KEY].availability == "ABSENT"


def test_sample_paths_capped_at_20(tmp_path: Path) -> None:
    for i in range(25):
        write(tmp_path, f"test_mod{i:02d}.py")
    scan = scan_repository(tmp_path)
    files = facts_by_key(detect_testing(tmp_path, scan))[TESTING_FILES_FACT_KEY]

    assert files.value["count"] == 25
    assert len(files.value["sample_paths"]) == MAX_TEST_SAMPLE_PATHS
    assert files.value["sample_paths"] == sorted(files.value["sample_paths"])


def test_absent_when_no_matches(tmp_path: Path) -> None:
    write(tmp_path, "src/app.py")
    write(tmp_path, "README.md")
    scan = scan_repository(tmp_path)
    facts = facts_by_key(detect_testing(tmp_path, scan))

    for key in (TESTING_FILES_FACT_KEY, TESTING_DIRECTORIES_FACT_KEY):
        assert facts[key].availability == "ABSENT"
        assert facts[key].value == {"count": 0, "sample_paths": []}


def test_source_type_and_category(tmp_path: Path) -> None:
    write(tmp_path, "test_x.py")
    scan = scan_repository(tmp_path)
    fact = detect_testing(tmp_path, scan)[0]

    assert fact.category == "testing"
    assert fact.source_type == "FILE"


# --- truncation -------------------------------------------------------------


def test_truncated_absence_downgraded_to_unknown(tmp_path: Path) -> None:
    scan = make_scan(["src/app.py"], truncated=True)
    facts = facts_by_key(detect_testing(tmp_path, scan))

    for key in (TESTING_FILES_FACT_KEY, TESTING_DIRECTORIES_FACT_KEY):
        assert facts[key].availability == "UNKNOWN"
        assert facts[key].value["partial"] is True
        assert facts[key].value["errors"][0]["kind"] == "scan_truncated"


def test_truncated_present_marked_partial(tmp_path: Path) -> None:
    scan = make_scan(["test_x.py"], truncated=True)
    files = facts_by_key(detect_testing(tmp_path, scan))[TESTING_FILES_FACT_KEY]

    assert files.availability == "PRESENT"
    assert files.value["partial"] is True
    assert files.value["count"] == 1
