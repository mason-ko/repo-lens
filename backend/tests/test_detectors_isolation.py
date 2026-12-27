"""FactCandidate contract, per-facet isolation, and purity tests (P3-3).

Covers the cross-cutting guarantees the task pins:
- ``FactCandidate`` validates category/availability/source_type against the
  P3-1 domain constants (fast-fail, P1-1 convention).
- Per-detector isolation (PROJECT_CONTEXT 7.4 decision 6 discipline): an
  unexpected exception inside one detector reduces only that detector's
  facts to ``UNKNOWN`` and never affects the others.
- Per-manifest-type isolation inside ``detect_manifests``.
- The scan-based detectors stay pure collectors (no execution/network
  imports); ``git_history`` is excluded here by design (it consumes the
  Phase 2-1 runner and is covered by test_git_history.py).
- Deterministic fact ordering and JSON-serializable values.
"""

import ast
import json
from pathlib import Path

import pytest

from app.domain.analysis.models import (
    FACT_AVAILABILITY,
    FACT_SOURCE_TYPES,
)
from app.infrastructure.analyzers import (
    FactCandidate,
    detect_ci,
    detect_documentation,
    detect_manifests,
    detect_testing,
    scan_repository,
)
from app.infrastructure.analyzers import ci as ci_module
from app.infrastructure.analyzers import documentation as documentation_module
from app.infrastructure.analyzers import facts as facts_module
from app.infrastructure.analyzers import manifests as manifests_module
from app.infrastructure.analyzers import testing as testing_module
from app.infrastructure.analyzers.facts import (
    ABSENT,
    FILE_SOURCE,
    MANIFEST_SOURCE,
    NOT_APPLICABLE,
    PRESENT,
    UNKNOWN,
)


def write(root: Path, rel: str, content: str = "x\n") -> None:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def _scan_with(paths: list[str], *, truncated: bool = False):
    """Hand-built ScanResult (shape pinned by P3-2) over the given paths."""
    from app.infrastructure.analyzers.scanner import ScannedFile, ScanResult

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


# --- FactCandidate validation against P3-1 constants ------------------------


def test_availability_constants_match_p3_1() -> None:
    assert {PRESENT, ABSENT, UNKNOWN, NOT_APPLICABLE} == set(FACT_AVAILABILITY)


def test_source_constants_match_p3_1_subset() -> None:
    assert FILE_SOURCE in FACT_SOURCE_TYPES
    assert MANIFEST_SOURCE in FACT_SOURCE_TYPES


def test_fact_candidate_validates_category() -> None:
    with pytest.raises(ValueError, match="unknown fact category"):
        FactCandidate(
            category="not_a_category",
            fact_key="k",
            value={},
            availability=PRESENT,
            source_type=FILE_SOURCE,
        )


def test_fact_candidate_validates_availability() -> None:
    with pytest.raises(ValueError, match="unknown fact availability"):
        FactCandidate(
            category="documentation",
            fact_key="k",
            value={},
            availability="MAYBE",
            source_type=FILE_SOURCE,
        )


def test_fact_candidate_validates_source_type() -> None:
    with pytest.raises(ValueError, match="unknown fact source type"):
        FactCandidate(
            category="documentation",
            fact_key="k",
            value={},
            availability=PRESENT,
            source_type="TELEPATHY",
        )


def test_fact_candidate_accepts_valid_values() -> None:
    fact = FactCandidate(
        category="documentation",
        fact_key="readme",
        value={"paths": []},
        availability=ABSENT,
        source_type=FILE_SOURCE,
    )
    assert fact.availability == ABSENT


# --- per-detector isolation -------------------------------------------------


def test_documentation_failure_is_isolated_from_other_detectors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write(tmp_path, "README.md")
    write(tmp_path, "test_x.py")
    write(tmp_path, ".travis.yml")
    write(tmp_path, "go.mod", "module x\n")
    scan = scan_repository(tmp_path)

    # Break the documentation detector internally.
    def boom(*args, **kwargs):
        raise RuntimeError("documentation detector exploded")

    monkeypatch.setattr(documentation_module, "_presence_fact", boom)

    # The broken detector degrades to UNKNOWN facts — it does not raise.
    doc_facts = detect_documentation(tmp_path, scan)
    assert [f.availability for f in doc_facts] == [UNKNOWN, UNKNOWN]
    assert all(f.value["errors"][0]["kind"] == "unexpected_error" for f in doc_facts)

    # The other detectors are unaffected by the same scan.
    testing_facts = detect_testing(tmp_path, scan)
    ci_facts = detect_ci(tmp_path, scan)
    manifest_facts = detect_manifests(tmp_path, scan)
    assert any(f.availability == PRESENT for f in testing_facts)
    assert any(f.availability == PRESENT for f in ci_facts)
    assert any(f.availability == PRESENT for f in manifest_facts)


def test_testing_failure_is_isolated(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*args, **kwargs):
        raise RuntimeError("testing detector exploded")

    monkeypatch.setattr(testing_module, "_match_fact", boom)
    # An empty scan lets the match lists succeed so _match_fact is reached.
    facts = detect_testing(Path("."), _scan_with([]))
    assert [f.availability for f in facts] == [UNKNOWN, UNKNOWN]
    assert facts[0].value["errors"][0]["kind"] == "unexpected_error"


def test_ci_failure_is_isolated(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*args, **kwargs):
        raise RuntimeError("ci detector exploded")

    monkeypatch.setattr(ci_module, "_matched_ci_paths", boom)
    facts = detect_ci(Path("."), _scan_with([]))
    assert [f.availability for f in facts] == [UNKNOWN]
    assert facts[0].value["errors"][0]["kind"] == "unexpected_error"


def test_manifest_type_isolation(monkeypatch: pytest.MonkeyPatch) -> None:
    # One baseline parser exploding reduces only its own type's facts. The
    # scan must contain pyproject.toml so the parser is actually reached.
    def boom(*args, **kwargs):
        raise RuntimeError("pyproject parser exploded")

    monkeypatch.setattr(manifests_module, "_parse_pyproject", boom)

    scan = _scan_with(["pyproject.toml", "go.mod"])
    facts = {f.fact_key: f for f in detect_manifests(Path("."), scan)}

    # pyproject type: UNKNOWN (both manifest + dependencies facts).
    assert facts["manifest.pyproject"].availability == UNKNOWN
    assert facts["dependencies.pyproject"].availability == UNKNOWN
    assert facts["manifest.pyproject"].value["errors"][0]["kind"] == "unexpected_error"
    # Other types are unaffected (go.mod present -> PRESENT + UNKNOWN dep).
    assert facts["manifest.go_mod"].availability == PRESENT
    assert facts["dependencies.go"].availability == UNKNOWN
    # An unrelated absent type stays ABSENT.
    assert facts["manifest.requirements"].availability == ABSENT


def test_manifest_global_match_failure_degrades_all_types(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # If path matching breaks for every type, each type is independently
    # isolated to UNKNOWN (per-type defense) — the detector still returns a
    # full fact list rather than raising.
    def boom(*args, **kwargs):
        raise RuntimeError("matching exploded")

    monkeypatch.setattr(manifests_module, "_matches", boom)
    facts = detect_manifests(Path("."), _scan_with(["some_file.txt"]))
    assert len(facts) == 2 * len(manifests_module.MANIFEST_DEFINITIONS)
    assert all(f.availability == UNKNOWN for f in facts)


# --- determinism and serializability ----------------------------------------


def test_all_detectors_deterministic_order(tmp_path: Path) -> None:
    write(tmp_path, "pyproject.toml", '[project]\nname="x"\n')
    write(tmp_path, "README.md")
    write(tmp_path, "LICENSE")
    write(tmp_path, "tests/test_a.py")
    write(tmp_path, ".travis.yml")
    scan = scan_repository(tmp_path)

    def all_keys():
        keys = []
        for detector in (
            detect_manifests,
            detect_documentation,
            detect_testing,
            detect_ci,
        ):
            keys.extend(f.fact_key for f in detector(tmp_path, scan))
        return keys

    assert all_keys() == all_keys()


def test_all_fact_values_json_serializable(tmp_path: Path) -> None:
    write(tmp_path, "pyproject.toml", '[project]\ndependencies=["flask"]\n')
    write(tmp_path, "package.json", json.dumps({"dependencies": {"react": "^19"}}))
    write(tmp_path, "go.mod", "module x\n")
    write(tmp_path, "README.md")
    write(tmp_path, "tests/test_a.py")
    write(tmp_path, ".github/workflows/ci.yml")
    scan = scan_repository(tmp_path)

    for detector in (
        detect_manifests,
        detect_documentation,
        detect_testing,
        detect_ci,
    ):
        for fact in detector(tmp_path, scan):
            json.dumps(fact.value)  # must not raise


# --- purity: scan-based detectors import only pure stdlib + app -------------


def test_scan_detectors_import_only_pure_stdlib() -> None:
    """Static guard: the scan-based detectors stay pure collectors.

    No subprocess/socket/urllib/http imports are allowed — execution and
    network are out of scope by contract (ARCHITECTURE sections 5 and 10).
    ``git_history`` is intentionally excluded: it consumes the Phase 2-1
    git runner by design (test_git_history.py covers its command set).
    """
    allowed_roots = {
        "dataclasses",
        "fnmatch",
        "json",
        "pathlib",
        "re",
        "tomllib",
        "typing",
        "app",
    }
    modules = (
        facts_module,
        manifests_module,
        documentation_module,
        testing_module,
        ci_module,
    )
    for module in modules:
        source = Path(module.__file__)
        tree = ast.parse(source.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                if node.module is None:
                    continue
                roots = {node.module.split(".")[0]}
            else:
                continue
            stray = roots - allowed_roots
            assert not stray, f"{module.__name__} imports non-pure {stray}"
