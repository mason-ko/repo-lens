"""Language detection tests (Phase 3-2, task 3 + PROJECT_CONTEXT 7.4 decision 2).

Pins the full baseline extension mapping, the ``other`` bucket behaviour
(per-extension counts as the re-evaluation basis), case-insensitive matching,
and the rule that per-language code bytes count only content-readable files
(the evidence upstream needs for its UNKNOWN discipline, decision 3).
"""

from pathlib import Path

import pytest

from app.infrastructure.analyzers import (
    LANGUAGE_BY_EXTENSION,
    NO_EXTENSION_KEY,
    OTHER_LANGUAGE,
    detect_language,
    scan_repository,
)

# The exact baseline set (PROJECT_CONTEXT 7.4 decision 2 + task spec):
# Python + JavaScript + TypeScript plus data/config languages.
EXPECTED_BASELINE: dict[str, str] = {
    "py": "python",
    "pyi": "python",
    "js": "javascript",
    "jsx": "javascript",
    "mjs": "javascript",
    "cjs": "javascript",
    "ts": "typescript",
    "tsx": "typescript",
    "md": "markdown",
    "yaml": "yaml",
    "yml": "yaml",
    "json": "json",
    "toml": "toml",
    "sh": "shell",
    "bash": "shell",
    "sql": "sql",
    "html": "html",
    "css": "css",
    "rst": "restructuredtext",
}


def _write(root: Path, rel: str, content: bytes | str = "") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, str):
        content = content.encode("utf-8")
    path.write_bytes(content)
    return path


# --- mapping completeness (baseline 전수) ---


def test_baseline_mapping_pinned() -> None:
    assert LANGUAGE_BY_EXTENSION == EXPECTED_BASELINE


@pytest.mark.parametrize(
    ("file_name", "language"),
    [
        ("main.py", "python"),
        ("stub.pyi", "python"),
        ("app.js", "javascript"),
        ("component.jsx", "javascript"),
        ("module.mjs", "javascript"),
        ("legacy.cjs", "javascript"),
        ("index.ts", "typescript"),
        ("component.tsx", "typescript"),
        ("README.md", "markdown"),
        ("config.yaml", "yaml"),
        ("config.yml", "yaml"),
        ("package.json", "json"),
        ("pyproject.toml", "toml"),
        ("entry.sh", "shell"),
        ("entry.bash", "shell"),
        ("schema.sql", "sql"),
        ("page.html", "html"),
        ("styles.css", "css"),
        ("guide.rst", "restructuredtext"),
    ],
)
def test_detect_language_baseline(file_name: str, language: str) -> None:
    detected, extension = detect_language(file_name)
    assert detected == language
    assert extension  # the extension is reported alongside the language


def test_other_language_key() -> None:
    assert OTHER_LANGUAGE == "other"
    assert detect_language("main.rs") == ("other", "rs")
    assert detect_language("Makefile") == ("other", "")


# --- other bucket + per-extension counts (재평가 근거) ---


def test_unmapped_extensions_go_to_other_bucket(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "main.rs", "fn main() {}")
    _write(root, "prog.go", "package main")
    # Distinct base names on purpose: Windows stores file names
    # case-insensitively, so "Main.RS" would overwrite "main.rs" instead of
    # landing as a second file. The extension case still differs ("RS").
    _write(root, "Alpha.RS", "x")

    result = scan_repository(root)

    assert result.language_counts["other"].files == 3
    assert result.language_counts["other"].code_bytes == len(b"fn main() {}") + len(
        b"package main"
    ) + len(b"x")
    assert result.other_extensions == {"rs": 2, "go": 1}


def test_files_without_extension_use_none_bucket(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "Makefile", "all:")
    _write(root, "LICENSE", "MIT")
    _write(root, ".gitignore", "*.pyc")

    result = scan_repository(root)

    assert result.language_counts["other"].files == 3
    assert result.other_extensions == {NO_EXTENSION_KEY: 3}


def test_extension_matching_is_case_insensitive(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "MAIN.PY", "x = 1")
    _write(root, "Archive.TAR.GZ", b"\x1f\x8b")  # .GZ -> gz -> binary fast path

    result = scan_repository(root)

    by_path = {scanned.path: scanned for scanned in result.files}
    assert by_path["MAIN.PY"].language == "python"
    assert by_path["MAIN.PY"].extension == "py"
    assert by_path["Archive.TAR.GZ"].extension == "gz"
    assert by_path["Archive.TAR.GZ"].is_binary is True


# --- code bytes: content-readable only (decision 3 evidence) ---


def test_code_bytes_count_readable_files_only(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "a.py", "x" * 10)
    _write(root, "b.py", "y" * 20)
    _write(root, "big.py", "z" * (1024 * 1024 + 1))  # oversized: stats only
    _write(root, "nul.py", b"a\x00" + b"b" * 50)  # NUL sniff: binary
    _write(root, "bad.py", b"\xff\xfe" + b"c" * 50)  # undecodable: binary
    _write(root, "index.md", "m" * 5)

    result = scan_repository(root)

    python = result.language_counts["python"]
    assert python.files == 5  # structural count: every .py file
    assert python.code_bytes == 30  # only the two readable files
    assert result.language_counts["markdown"].files == 1
    assert result.language_counts["markdown"].code_bytes == 5

    reasons = {
        scanned.path: scanned.content_excluded_reason for scanned in result.files
    }
    assert reasons == {
        "a.py": None,
        "b.py": None,
        "big.py": "oversized",
        "nul.py": "binary",
        "bad.py": "encoding_failed",
        "index.md": None,
    }
    assert result.binary_count == 2  # nul.py + bad.py (decode failure -> binary)
    assert result.oversized_count == 1
    assert result.content_excluded_counts == {
        "binary": 1,
        "encoding_failed": 1,
        "oversized": 1,
    }


def test_language_counts_keys_sorted(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "z.py", "x")
    _write(root, "a.md", "y")
    _write(root, "m.js", "z")

    result = scan_repository(root)

    assert list(result.language_counts) == ["javascript", "markdown", "python"]
