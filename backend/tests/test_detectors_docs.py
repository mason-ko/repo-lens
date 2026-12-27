"""README / LICENSE detection tests (Phase 3-3, task 6).

Real synthetic trees under ``tmp_path`` scanned with the P3-2 scanner, plus a
hand-built ``ScanResult`` for the truncation case. Case-insensitive basename
matching at any depth; every variant found is reported.
"""

from pathlib import Path

from app.infrastructure.analyzers import detect_documentation, scan_repository
from app.infrastructure.analyzers.documentation import (
    LICENSE_BASENAMES,
    LICENSE_FACT_KEY,
    README_BASENAMES,
    README_FACT_KEY,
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


def test_readme_basenames_pinned() -> None:
    assert README_BASENAMES == frozenset(
        {"readme", "readme.md", "readme.rst", "readme.txt", "readme.markdown"}
    )
    assert README_FACT_KEY == "readme"


def test_license_basenames_pinned() -> None:
    assert LICENSE_BASENAMES == frozenset(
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
    assert LICENSE_FACT_KEY == "license"


# --- README -----------------------------------------------------------------


def test_readme_md_present(tmp_path: Path) -> None:
    write(tmp_path, "README.md", "# project\n")
    scan = scan_repository(tmp_path)
    readme = facts_by_key(detect_documentation(tmp_path, scan))["readme"]

    assert readme.availability == "PRESENT"
    assert readme.value == {"paths": ["README.md"]}
    assert readme.source_type == "FILE"
    assert readme.category == "documentation"


def test_readme_case_insensitive_variants(tmp_path: Path) -> None:
    # Windows FS is case-insensitive, so the variants cannot coexist as
    # distinct files in one dir; each variant gets its own unique subdir.
    for index, name in enumerate(
        ("readme.md", "README.MD", "Readme.Rst", "README.markdown")
    ):
        root = tmp_path / f"case{index}"
        root.mkdir()
        write(root, name)
        scan = scan_repository(root)
        readme = facts_by_key(detect_documentation(root, scan))["readme"]
        assert readme.availability == "PRESENT", name
        assert readme.value["paths"] == [name], name


def test_readme_no_extension(tmp_path: Path) -> None:
    write(tmp_path, "README")
    scan = scan_repository(tmp_path)
    readme = facts_by_key(detect_documentation(tmp_path, scan))["readme"]

    assert readme.availability == "PRESENT"
    assert readme.value["paths"] == ["README"]


def test_readme_at_any_depth(tmp_path: Path) -> None:
    write(tmp_path, "docs/README.rst")
    scan = scan_repository(tmp_path)
    readme = facts_by_key(detect_documentation(tmp_path, scan))["readme"]

    assert readme.availability == "PRESENT"
    assert readme.value["paths"] == ["docs/README.rst"]


def test_readme_multiple_variants_all_reported(tmp_path: Path) -> None:
    write(tmp_path, "README.md")
    write(tmp_path, "docs/README.txt")
    scan = scan_repository(tmp_path)
    readme = facts_by_key(detect_documentation(tmp_path, scan))["readme"]

    assert readme.availability == "PRESENT"
    assert readme.value["paths"] == ["README.md", "docs/README.txt"]


def test_readme_not_a_match(tmp_path: Path) -> None:
    # Names that merely contain "readme" must not match.
    write(tmp_path, "READMEX.md")
    write(tmp_path, "my_readme.md")
    write(tmp_path, "readme_me.md")
    scan = scan_repository(tmp_path)
    readme = facts_by_key(detect_documentation(tmp_path, scan))["readme"]

    assert readme.availability == "ABSENT"
    assert readme.value == {"paths": []}


# --- LICENSE ----------------------------------------------------------------


def test_license_variants_present(tmp_path: Path) -> None:
    for index, name in enumerate(
        ("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "LICENCE.md", "COPYING")
    ):
        root = tmp_path / f"lic{index}"
        root.mkdir()
        write(root, name)
        scan = scan_repository(root)
        license_fact = facts_by_key(detect_documentation(root, scan))["license"]
        assert license_fact.availability == "PRESENT", name
        assert license_fact.value["paths"] == [name], name


def test_license_lowercase_matches(tmp_path: Path) -> None:
    write(tmp_path, "license")
    scan = scan_repository(tmp_path)
    license_fact = facts_by_key(detect_documentation(tmp_path, scan))["license"]

    assert license_fact.availability == "PRESENT"


def test_license_absent_independent_of_readme(tmp_path: Path) -> None:
    write(tmp_path, "README.md")
    scan = scan_repository(tmp_path)
    facts = facts_by_key(detect_documentation(tmp_path, scan))

    assert facts["readme"].availability == "PRESENT"
    assert facts["license"].availability == "ABSENT"
    assert facts["license"].value == {"paths": []}


def test_both_absent_on_completed_scan(tmp_path: Path) -> None:
    write(tmp_path, "main.py", "print(1)\n")
    scan = scan_repository(tmp_path)
    facts = facts_by_key(detect_documentation(tmp_path, scan))

    assert facts["readme"].availability == "ABSENT"
    assert facts["license"].availability == "ABSENT"


# --- truncation -------------------------------------------------------------


def test_truncated_present_marked_partial(tmp_path: Path) -> None:
    scan = make_scan(["README.md"], truncated=True)
    readme = facts_by_key(detect_documentation(tmp_path, scan))["readme"]

    assert readme.availability == "PRESENT"
    assert readme.value["partial"] is True


def test_truncated_absence_downgraded_to_unknown(tmp_path: Path) -> None:
    scan = make_scan(["main.py"], truncated=True)
    facts = facts_by_key(detect_documentation(tmp_path, scan))

    for key in ("readme", "license"):
        assert facts[key].availability == "UNKNOWN"
        assert facts[key].value["partial"] is True
        assert facts[key].value["errors"][0]["kind"] == "scan_truncated"


def test_non_truncated_absence_is_absent_not_unknown(tmp_path: Path) -> None:
    scan = make_scan(["main.py"], truncated=False)
    facts = facts_by_key(detect_documentation(tmp_path, scan))

    assert facts["readme"].availability == "ABSENT"
    assert facts["license"].availability == "ABSENT"
