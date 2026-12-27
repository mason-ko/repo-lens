"""Manifest detection + dependency parsing tests (Phase 3-3, tasks 4+5).

Real synthetic trees under ``tmp_path`` scanned with the P3-2 scanner (the
detectors read manifest content from disk), plus hand-built ``ScanResult``
objects for truncation cases. No network, nothing executed (``setup.py`` is
parsed as text — a side-effect trap test pins that).
"""

import json
from pathlib import Path

import pytest

from app.infrastructure.analyzers import (
    ECOSYSTEM_NOT_SUPPORTED_REASON,
    MAX_DEPENDENCIES_LISTED,
    detect_manifests,
    scan_repository,
)
from app.infrastructure.analyzers.manifests import MANIFEST_DEFINITIONS
from app.infrastructure.analyzers.scanner import ScannedFile, ScanResult


def make_scan(paths: list[str], *, truncated: bool = False) -> ScanResult:
    """Hand-built ScanResult for truncation tests (shape pinned by P3-2)."""
    files = [
        ScannedFile(
            path=path,
            size_bytes=10,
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
        total_bytes=len(files) * 10,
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


def write(root: Path, rel: str, content: str) -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


# --- constant pinning -------------------------------------------------------


def test_manifest_definitions_pinned() -> None:
    keys = [definition.manifest_fact_key for definition in MANIFEST_DEFINITIONS]
    assert keys == [
        "manifest.pyproject",
        "manifest.requirements",
        "manifest.setup_py",
        "manifest.package_json",
        "manifest.go_mod",
        "manifest.cargo_toml",
        "manifest.pom_xml",
        "manifest.gradle",
        "manifest.gemfile",
        "manifest.composer_json",
        "manifest.csproj",
    ]
    parsers = {
        definition.manifest_fact_key: definition.parser
        for definition in MANIFEST_DEFINITIONS
    }
    assert parsers["manifest.pyproject"] == "pyproject"
    assert parsers["manifest.go_mod"] is None  # existence-only
    assert parsers["manifest.csproj"] is None


def test_max_dependencies_listed_constant() -> None:
    assert MAX_DEPENDENCIES_LISTED == 500


# --- pyproject.toml ---------------------------------------------------------


def test_pyproject_dependencies_and_optional(tmp_path: Path) -> None:
    write(
        tmp_path,
        "pyproject.toml",
        '[project]\nname = "x"\ndependencies = ["requests>=2.0", "flask"]\n\n'
        '[project.optional-dependencies]\ndev = ["pytest>=8"]\ndocs = ["mkdocs"]\n',
    )
    scan = scan_repository(tmp_path)
    facts = facts_by_key(detect_manifests(tmp_path, scan))

    manifest = facts["manifest.pyproject"]
    assert manifest.availability == "PRESENT"
    assert manifest.value == {"paths": ["pyproject.toml"]}
    assert manifest.source_type == "MANIFEST"

    deps = facts["dependencies.pyproject"]
    assert deps.availability == "PRESENT"
    assert deps.value["dependencies"] == ["requests>=2.0", "flask"]
    assert deps.value["optional_dependencies"] == {
        "dev": ["pytest>=8"],
        "docs": ["mkdocs"],
    }
    assert deps.value["total_count"] == 4
    assert deps.value["truncated"] is False


def test_pyproject_missing_project_section_is_unknown_not_absent(
    tmp_path: Path,
) -> None:
    # A [tool.*]-only pyproject: dependencies may live out of baseline scope,
    # so "no dependencies" cannot be claimed (decision 3: failure != ABSENT).
    write(tmp_path, "pyproject.toml", '[tool.uv]\npython = "3.13"\n')
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.pyproject"]

    assert deps.availability == "UNKNOWN"
    assert deps.availability != "ABSENT"
    assert deps.value["errors"][0]["kind"] == "no_project_section"


def test_pyproject_invalid_toml_is_unknown_not_absent(tmp_path: Path) -> None:
    write(tmp_path, "pyproject.toml", "[project\ndependencies = broken")
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.pyproject"]

    assert deps.availability == "UNKNOWN"
    assert deps.availability != "ABSENT"
    assert deps.value["errors"][0]["kind"] == "parse_failed"
    # The manifest file itself still exists.
    manifest = facts_by_key(detect_manifests(tmp_path, scan))["manifest.pyproject"]
    assert manifest.availability == "PRESENT"


def test_pyproject_project_without_dependencies_key_is_present_empty(
    tmp_path: Path,
) -> None:
    write(tmp_path, "pyproject.toml", '[project]\nname = "x"\n')
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.pyproject"]

    assert deps.availability == "PRESENT"
    assert deps.value["dependencies"] == []
    assert deps.value["optional_dependencies"] == {}
    assert deps.value["total_count"] == 0


def test_pyproject_bad_structure_is_parse_failed(tmp_path: Path) -> None:
    write(tmp_path, "pyproject.toml", '[project]\ndependencies = "not-a-list"\n')
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.pyproject"]

    assert deps.availability == "UNKNOWN"
    assert deps.value["errors"][0]["kind"] == "parse_failed"


def test_pyproject_at_any_depth(tmp_path: Path) -> None:
    write(tmp_path, "packages/core/pyproject.toml", '[project]\nname = "core"\n')
    scan = scan_repository(tmp_path)
    manifest = facts_by_key(detect_manifests(tmp_path, scan))["manifest.pyproject"]

    assert manifest.availability == "PRESENT"
    assert manifest.value["paths"] == ["packages/core/pyproject.toml"]


# --- requirements.txt -------------------------------------------------------


def test_requirements_strips_comments_and_blank_lines(tmp_path: Path) -> None:
    write(
        tmp_path,
        "requirements.txt",
        "# full-line comment\n"
        "requests>=2.0  # inline comment\n"
        "\n"
        "   \n"
        "flask\n"
        "django==5.0 ; python_version >= '3.10'\n",
    )
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.requirements"]

    assert deps.availability == "PRESENT"
    # Raw strings kept (version specifiers + markers), comments stripped.
    assert deps.value["requirements"] == [
        "requests>=2.0",
        "flask",
        "django==5.0 ; python_version >= '3.10'",
    ]
    assert deps.value["total_count"] == 3
    assert deps.value["truncated"] is False


def test_requirements_scanner_flagged_content_is_unavailable(tmp_path: Path) -> None:
    # The real scanner flags undecodable content (encoding_failed); the
    # detector defers to that flag instead of re-reading, reporting
    # content_unavailable with the scanner reason in detail (UNKNOWN, not
    # ABSENT — decision 3).
    target = tmp_path / "requirements.txt"
    target.write_bytes(b"requests>=2.0\n\xff\xfe invalid utf-8\n")
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.requirements"]

    assert deps.availability == "UNKNOWN"
    assert deps.availability != "ABSENT"
    error = deps.value["errors"][0]
    assert error["kind"] == "content_unavailable"
    assert "encoding_failed" in error["detail"]


def test_requirements_detector_decode_failure_is_encoding_failed(
    tmp_path: Path,
) -> None:
    # Defensive path: when the scan reports content as readable but the
    # detector's own decode fails (hand-built scan), the specific
    # encoding_failed kind is recorded.
    target = tmp_path / "requirements.txt"
    target.write_bytes(b"requests\x8d\x8d not utf-8\n")
    scan = make_scan(["requirements.txt"])  # content_excluded_reason=None
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.requirements"]

    assert deps.availability == "UNKNOWN"
    assert deps.value["errors"][0]["kind"] == "encoding_failed"


def test_requirements_content_unavailable_when_binary(tmp_path: Path) -> None:
    # A NUL-containing requirements.txt is flagged binary by the scanner; the
    # detector must not parse it and reports content_unavailable (UNKNOWN).
    target = tmp_path / "requirements.txt"
    target.write_bytes(b"requests\x00>=2.0\n")
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.requirements"]

    assert deps.availability == "UNKNOWN"
    error = deps.value["errors"][0]
    assert error["kind"] == "content_unavailable"
    assert "binary" in error["detail"]


def test_requirements_multiple_files_aggregate(tmp_path: Path) -> None:
    write(tmp_path, "requirements.txt", "requests\nflask\n")
    write(tmp_path, "extra/requirements.txt", "django\n")
    scan = scan_repository(tmp_path)
    manifest = facts_by_key(detect_manifests(tmp_path, scan))["manifest.requirements"]
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.requirements"]

    assert manifest.value["paths"] == ["extra/requirements.txt", "requirements.txt"]
    # Sorted-path order: extra/ before root.
    assert deps.value["requirements"] == ["django", "requests", "flask"]


def test_requirements_truncated_at_cap(tmp_path: Path) -> None:
    lines = [f"pkg{i}" for i in range(MAX_DEPENDENCIES_LISTED + 1)]
    write(tmp_path, "requirements.txt", "\n".join(lines) + "\n")
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.requirements"]

    assert deps.availability == "PRESENT"
    assert len(deps.value["requirements"]) == MAX_DEPENDENCIES_LISTED
    assert deps.value["truncated"] is True
    assert deps.value["total_count"] == MAX_DEPENDENCIES_LISTED + 1


# --- setup.py (text parsing only — never executed) --------------------------


def test_setup_py_install_requires_extracted(tmp_path: Path) -> None:
    write(
        tmp_path,
        "setup.py",
        "from setuptools import setup\n"
        "setup(\n"
        "    name='x',\n"
        "    install_requires=[\n"
        "        'requests>=2.0',\n"
        '        "flask",\n'
        "    ],\n"
        ")\n",
    )
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.setup_py"]

    assert deps.availability == "PRESENT"
    assert deps.value["install_requires"] == ["requests>=2.0", "flask"]
    assert deps.value["total_count"] == 2


def test_setup_py_bracket_inside_string_not_terminated(tmp_path: Path) -> None:
    # "requests[security]>=2.0" contains a ']' inside a quoted string; the
    # literal extraction must not end there (extras are common).
    write(
        tmp_path,
        "setup.py",
        "setup(install_requires=['requests[security]>=2.0', 'flask'])\n",
    )
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.setup_py"]

    assert deps.availability == "PRESENT"
    assert deps.value["install_requires"] == ["requests[security]>=2.0", "flask"]


def test_setup_py_empty_list_is_present(tmp_path: Path) -> None:
    write(tmp_path, "setup.py", "setup(install_requires=[])\n")
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.setup_py"]

    assert deps.availability == "PRESENT"
    assert deps.value["install_requires"] == []
    assert deps.value["total_count"] == 0


def test_setup_py_missing_key_is_unknown(tmp_path: Path) -> None:
    write(tmp_path, "setup.py", "setup(name='x')\n")
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.setup_py"]

    assert deps.availability == "UNKNOWN"
    assert deps.availability != "ABSENT"
    assert deps.value["errors"][0]["kind"] == "install_requires_not_found"


def test_setup_py_variable_in_list_is_unknown(tmp_path: Path) -> None:
    # A bare variable cannot be resolved by text parsing: honest UNKNOWN.
    write(tmp_path, "setup.py", "DEPS=['a']\nsetup(install_requires=DEPS)\n")
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.setup_py"]

    # install_requires=DEPS -> no '[' right after '=' -> text_parse_failed
    assert deps.availability == "UNKNOWN"
    assert deps.value["errors"][0]["kind"] == "text_parse_failed"


def test_setup_py_inline_variable_is_unknown(tmp_path: Path) -> None:
    write(tmp_path, "setup.py", "setup(install_requires=['flask', EXTRA_DEP])\n")
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.setup_py"]

    assert deps.availability == "UNKNOWN"
    assert deps.value["errors"][0]["kind"] == "text_parse_failed"


def test_setup_py_is_never_executed(tmp_path: Path) -> None:
    # Trap: a setup.py with a top-level side effect must NOT run. The
    # detector reads text only.
    marker = tmp_path / "PWNED"
    write(
        tmp_path,
        "setup.py",
        f"open({str(marker)!r}, 'w').write('executed')\n"
        "setup(install_requires=['flask'])\n",
    )
    scan = scan_repository(tmp_path)
    detect_manifests(tmp_path, scan)

    assert not marker.exists()


def test_setup_py_truncated_at_cap(tmp_path: Path) -> None:
    items = ", ".join(f"'pkg{i}'" for i in range(MAX_DEPENDENCIES_LISTED + 5))
    write(tmp_path, "setup.py", f"setup(install_requires=[{items}])\n")
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.setup_py"]

    assert len(deps.value["install_requires"]) == MAX_DEPENDENCIES_LISTED
    assert deps.value["truncated"] is True
    assert deps.value["total_count"] == MAX_DEPENDENCIES_LISTED + 5


# --- package.json -----------------------------------------------------------


def test_package_json_three_way(tmp_path: Path) -> None:
    write(
        tmp_path,
        "package.json",
        json.dumps(
            {
                "name": "x",
                "dependencies": {"react": "^19.0.0"},
                "devDependencies": {"vitest": "^3.0.0"},
                "peerDependencies": {"react-dom": "^19.0.0"},
            }
        ),
    )
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.package_json"]

    assert deps.availability == "PRESENT"
    assert deps.value["dependencies"] == {"react": "^19.0.0"}
    assert deps.value["devDependencies"] == {"vitest": "^3.0.0"}
    assert deps.value["peerDependencies"] == {"react-dom": "^19.0.0"}
    assert deps.value["total_count"] == 3
    assert deps.value["truncated"] is False


def test_package_json_missing_sections_are_empty(tmp_path: Path) -> None:
    write(tmp_path, "package.json", json.dumps({"name": "x"}))
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.package_json"]

    assert deps.availability == "PRESENT"
    assert deps.value["dependencies"] == {}
    assert deps.value["devDependencies"] == {}
    assert deps.value["peerDependencies"] == {}
    assert deps.value["total_count"] == 0


def test_package_json_invalid_json_is_unknown_not_absent(tmp_path: Path) -> None:
    write(tmp_path, "package.json", "{ not json")
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.package_json"]

    assert deps.availability == "UNKNOWN"
    assert deps.availability != "ABSENT"
    assert deps.value["errors"][0]["kind"] == "parse_failed"


def test_package_json_non_string_value_is_parse_failed(tmp_path: Path) -> None:
    write(
        tmp_path,
        "package.json",
        json.dumps({"dependencies": {"react": 19}}),  # value not a string
    )
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.package_json"]

    assert deps.availability == "UNKNOWN"
    assert deps.value["errors"][0]["kind"] == "parse_failed"


def test_package_json_merge_conflict_recorded(tmp_path: Path) -> None:
    write(tmp_path, "package.json", json.dumps({"dependencies": {"react": "^18"}}))
    write(
        tmp_path,
        "sub/package.json",
        json.dumps({"dependencies": {"react": "^19"}}),
    )
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.package_json"]

    # Still PRESENT (data collected) but the conflict is recorded, not silent.
    assert deps.availability == "PRESENT"
    assert deps.value["dependencies"] == {"react": "^18"}  # first (sorted path)
    conflict_kinds = [error["kind"] for error in deps.value.get("errors", [])]
    assert "manifest_merge_conflict" in conflict_kinds


def test_package_json_truncated_at_cap(tmp_path: Path) -> None:
    deps_map = {f"pkg{i}": "^1.0.0" for i in range(MAX_DEPENDENCIES_LISTED + 3)}
    write(tmp_path, "package.json", json.dumps({"dependencies": deps_map}))
    scan = scan_repository(tmp_path)
    deps = facts_by_key(detect_manifests(tmp_path, scan))["dependencies.package_json"]

    assert len(deps.value["dependencies"]) == MAX_DEPENDENCIES_LISTED
    assert deps.value["truncated"] is True
    assert deps.value["total_count"] == MAX_DEPENDENCIES_LISTED + 3


# --- existence-only ecosystems ----------------------------------------------


@pytest.mark.parametrize(
    ("rel_path", "manifest_key", "dep_key"),
    [
        ("go.mod", "manifest.go_mod", "dependencies.go"),
        ("Cargo.toml", "manifest.cargo_toml", "dependencies.rust"),
        ("pom.xml", "manifest.pom_xml", "dependencies.java_maven"),
        ("build.gradle", "manifest.gradle", "dependencies.java_gradle"),
        ("build.gradle.kts", "manifest.gradle", "dependencies.java_gradle"),
        ("Gemfile", "manifest.gemfile", "dependencies.ruby"),
        ("composer.json", "manifest.composer_json", "dependencies.php"),
        ("src/MyApp.csproj", "manifest.csproj", "dependencies.dotnet"),
    ],
)
def test_existence_only_ecosystem(
    tmp_path: Path, rel_path: str, manifest_key: str, dep_key: str
) -> None:
    write(tmp_path, rel_path, "content\n")
    scan = scan_repository(tmp_path)
    facts = facts_by_key(detect_manifests(tmp_path, scan))

    manifest = facts[manifest_key]
    assert manifest.availability == "PRESENT"
    assert manifest.value["paths"] == [rel_path]

    dep = facts[dep_key]
    assert dep.availability == "UNKNOWN"
    assert dep.availability != "ABSENT"  # decision 2: honest non-collection
    assert dep.value["reason"] == ECOSYSTEM_NOT_SUPPORTED_REASON


def test_csproj_glob_matches_any_depth_and_name(tmp_path: Path) -> None:
    write(tmp_path, "src/App.csproj", "<Project/>\n")
    write(tmp_path, "test/App.Tests.csproj", "<Project/>\n")
    write(tmp_path, "not-a-project.txt", "x\n")
    scan = scan_repository(tmp_path)
    manifest = facts_by_key(detect_manifests(tmp_path, scan))["manifest.csproj"]

    assert manifest.availability == "PRESENT"
    assert manifest.value["paths"] == ["src/App.csproj", "test/App.Tests.csproj"]


# --- absence and truncation -------------------------------------------------


def test_all_manifests_absent_on_completed_scan(tmp_path: Path) -> None:
    write(tmp_path, "README.md", "# x\n")
    scan = scan_repository(tmp_path)
    facts = facts_by_key(detect_manifests(tmp_path, scan))

    for definition in MANIFEST_DEFINITIONS:
        assert facts[definition.manifest_fact_key].availability == "ABSENT"
        assert facts[definition.manifest_fact_key].value == {"paths": []}
        # No dependency fact when the manifest is absent.
        assert definition.dependency_fact_key not in facts


def test_truncated_scan_downgrades_absence_to_unknown(tmp_path: Path) -> None:
    write(tmp_path, "README.md", "# x\n")
    scan = make_scan(["README.md"], truncated=True)
    facts = facts_by_key(detect_manifests(tmp_path, scan))

    manifest = facts["manifest.go_mod"]
    assert manifest.availability == "UNKNOWN"
    assert manifest.value["partial"] is True
    assert manifest.value["errors"][0]["kind"] == "scan_truncated"


def test_truncated_scan_marks_present_partial(tmp_path: Path) -> None:
    write(tmp_path, "go.mod", "module x\n")
    scan = make_scan(["go.mod"], truncated=True)
    facts = facts_by_key(detect_manifests(tmp_path, scan))

    manifest = facts["manifest.go_mod"]
    assert manifest.availability == "PRESENT"
    assert manifest.value["partial"] is True
    dep = facts["dependencies.go"]
    assert dep.availability == "UNKNOWN"
    assert dep.value["partial"] is True


def test_fact_order_is_deterministic(tmp_path: Path) -> None:
    write(tmp_path, "pyproject.toml", "[project]\nname='x'\n")
    write(tmp_path, "go.mod", "module x\n")
    scan = scan_repository(tmp_path)

    first = [fact.fact_key for fact in detect_manifests(tmp_path, scan)]
    second = [fact.fact_key for fact in detect_manifests(tmp_path, scan)]
    assert first == second
    # Manifest facts follow MANIFEST_DEFINITIONS order.
    expected_order = [
        key
        for definition in MANIFEST_DEFINITIONS
        for key in (definition.manifest_fact_key,)
    ]
    manifest_keys_in_order = [key for key in first if key.startswith("manifest.")]
    assert manifest_keys_in_order == expected_order


def test_all_fact_values_are_json_serializable(tmp_path: Path) -> None:
    write(tmp_path, "pyproject.toml", '[project]\ndependencies=["flask"]\n')
    write(tmp_path, "package.json", json.dumps({"dependencies": {"react": "^19"}}))
    write(tmp_path, "go.mod", "module x\n")
    scan = scan_repository(tmp_path)

    for fact in detect_manifests(tmp_path, scan):
        json.dumps(fact.value)  # must not raise
