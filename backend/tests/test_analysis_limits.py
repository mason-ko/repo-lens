"""Analysis-limit tests (Phase 3-2, task 10 + PROJECT_CONTEXT 7.4 decision 4).

Pins the limit/exclusion constants, the MAX_FILES truncation behaviour
(including the exact-limit boundary and the deterministic stop point), and
the MAX_CONTENT_BYTES rule: oversized files are counted in size statistics
only and never content-read.
"""

from pathlib import Path

from app.infrastructure.analyzers import (
    BINARY_EXTENSIONS,
    EXCLUDED_DIR_NAMES,
    MAX_CONTENT_BYTES,
    MAX_FILES,
    NUL_SNIFF_BYTES,
    scan_repository,
)


def _create_root_files(root: Path, count: int) -> None:
    """Create ``count`` empty root-level ``fNNNNN.txt`` files."""
    for index in range(count):
        (root / f"f{index:05d}.txt").write_bytes(b"")


# --- constants pinned (module constants, no config keys) ---


def test_limit_constants_pinned() -> None:
    assert MAX_FILES == 10_000
    assert MAX_CONTENT_BYTES == 1 * 1024 * 1024  # 1 MiB
    assert NUL_SNIFF_BYTES == 8 * 1024


def test_excluded_dirs_constant_pinned() -> None:
    assert EXCLUDED_DIR_NAMES == frozenset(
        {
            ".git",
            "node_modules",
            "dist",
            "build",
            "venv",
            ".venv",
            "__pycache__",
            "vendor",
            "target",
            ".next",
            ".pytest_cache",
            ".mypy_cache",
            ".ruff_cache",
            "coverage",
            ".nyc_output",
            "htmlcov",
        }
    )


def test_binary_extensions_constant_pinned() -> None:
    assert BINARY_EXTENSIONS == frozenset(
        {
            "png",
            "jpg",
            "jpeg",
            "gif",
            "ico",
            "bmp",
            "webp",
            "tiff",
            "zip",
            "gz",
            "tgz",
            "tar",
            "bz2",
            "xz",
            "7z",
            "rar",
            "jar",
            "war",
            "whl",
            "exe",
            "dll",
            "so",
            "dylib",
            "bin",
            "o",
            "a",
            "lib",
            "obj",
            "class",
            "pyc",
            "pyo",
            "pyd",
            "woff",
            "woff2",
            "ttf",
            "otf",
            "eot",
            "mp3",
            "mp4",
            "avi",
            "mov",
            "wav",
            "ogg",
            "webm",
            "mkv",
            "pdf",
            "db",
            "sqlite",
            "sqlite3",
        }
    )


# --- MAX_FILES truncation ---


def test_truncation_at_max_files(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _create_root_files(root, MAX_FILES + 1)

    result = scan_repository(root)

    assert result.truncated is True
    assert result.total_files == MAX_FILES
    assert len(result.files) == MAX_FILES
    # Deterministic stop point: sorted traversal records f00000..f09999 and
    # stops before the (MAX_FILES + 1)-th file.
    assert result.files[0].path == "f00000.txt"
    assert result.files[-1].path == "f09999.txt"
    assert "f10000.txt" not in {scanned.path for scanned in result.files}


def test_no_truncation_at_exact_limit(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _create_root_files(root, MAX_FILES)

    result = scan_repository(root)

    assert result.truncated is False
    assert result.total_files == MAX_FILES


# --- MAX_CONTENT_BYTES: oversized files are statistics-only ---


def test_oversized_file_counted_in_stats_only(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "big.py").write_bytes(b"x" * (MAX_CONTENT_BYTES + 1))
    (root / "small.py").write_bytes(b"y" * 10)

    result = scan_repository(root)

    big = next(scanned for scanned in result.files if scanned.path == "big.py")
    assert big.size_bytes == MAX_CONTENT_BYTES + 1  # size statistics include it
    assert big.content_excluded_reason == "oversized"
    assert big.is_binary is False  # text extension; oversized -> content not read
    assert result.oversized_count == 1
    assert result.total_bytes == MAX_CONTENT_BYTES + 1 + 10
    python = result.language_counts["python"]
    assert python.files == 2
    assert python.code_bytes == 10  # only small.py contributes


def test_content_limit_boundary(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "exact.py").write_bytes(b"x" * MAX_CONTENT_BYTES)  # == cap: readable
    (root / "over.py").write_bytes(b"x" * (MAX_CONTENT_BYTES + 1))  # > cap

    result = scan_repository(root)

    reasons = {
        scanned.path: scanned.content_excluded_reason for scanned in result.files
    }
    assert reasons == {"exact.py": None, "over.py": "oversized"}
    assert result.language_counts["python"].code_bytes == MAX_CONTENT_BYTES
    assert result.oversized_count == 1
