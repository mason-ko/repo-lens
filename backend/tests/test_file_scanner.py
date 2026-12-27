"""File-tree scanner core tests (Phase 3-2).

Pure unit tests on synthetic trees under ``tmp_path`` — no network, nothing
executed. Symlink tests skip when the OS refuses symlink creation (Windows
without developer mode), per the task spec; junction-based tests (Windows
only, where junction creation needs no privilege) pin the same never-follow
logic so the boundary discipline stays covered on machines like the dev
box. A static import-guard test pins the pure-collector property (no
execution/network imports in the scanner modules).
"""

import ast
import subprocess
import sys
from pathlib import Path

import pytest

from app.infrastructure.analyzers import (
    EXCLUDED_DIR_NAMES,
    ScanResult,
    scan_repository,
)


def _write(root: Path, rel: str, content: bytes | str = "") -> Path:
    """Create ``rel`` under ``root`` (parents included) with ``content``."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, str):
        content = content.encode("utf-8")
    path.write_bytes(content)
    return path


def _make_junction(link: Path, target: Path) -> bool:
    """Create a Windows junction ``link -> target``; False when refused."""
    proc = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        check=False,
        capture_output=True,
    )
    return proc.returncode == 0 and link.is_junction()


def _all_recorded_paths(result: ScanResult) -> list[str]:
    """Every path the result exposes (files, links, errors, largest files)."""
    paths = [scanned.path for scanned in result.files]
    paths += [record.path for record in result.symlinks]
    paths += [error.path for error in result.errors]
    paths += [stat.path for stat in result.largest_files]
    return paths


# --- exclusion directories (task 1 + 10) ---


def test_scan_excludes_standard_directories(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "app.py", "print(1)")
    for name in sorted(EXCLUDED_DIR_NAMES):
        _write(root, f"{name}/nested/inner.txt", "x")

    result = scan_repository(root)

    assert [scanned.path for scanned in result.files] == ["app.py"]
    assert result.skipped_dirs_count == len(EXCLUDED_DIR_NAMES)
    assert result.excluded_dirs_applied == tuple(sorted(EXCLUDED_DIR_NAMES))
    # Excluded directories never enter the tree: not counted, not empty-counted.
    assert result.directories_count == 0
    assert result.empty_directories_count == 0


def test_exclusion_is_by_name_at_any_depth(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    _write(root, "src/node_modules/dep/index.js", "x")
    _write(root, "src/keep.js", "y")

    result = scan_repository(root)

    assert [scanned.path for scanned in result.files] == ["src/keep.js"]
    assert result.directories_count == 1  # only "src"
    assert result.skipped_dirs_count == 1


# --- output path discipline (untrusted input, ARCHITECTURE section 10) ---


def test_paths_are_root_relative_posix(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    _write(root, "top.md", "# t")
    _write(root, "src/deep/mod.py", "x = 1")

    result = scan_repository(root)

    assert {scanned.path for scanned in result.files} == {
        "top.md",
        "src/deep/mod.py",
    }
    for path in _all_recorded_paths(result):
        assert not Path(path).is_absolute()
        assert not path.startswith("/")
        assert "\\" not in path
        assert ":" not in path  # no drive letter


# --- binary detection (task 1) ---


def test_nul_sniff_marks_binary(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "data.sql", b"abc\x00def")

    result = scan_repository(root)

    (scanned,) = result.files
    assert scanned.is_binary is True
    assert scanned.content_excluded_reason == "binary"
    assert result.binary_count == 1
    # Binary content is never parsed: the language bucket keeps the file
    # count but contributes no code bytes.
    assert result.language_counts["sql"].files == 1
    assert result.language_counts["sql"].code_bytes == 0


def test_nul_sniff_window_is_first_8k(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    # NUL beyond the 8 KiB sniff window, otherwise valid UTF-8: not binary.
    _write(root, "late.sql", b"a" * 9000 + b"\x00" + b"b" * 100)

    result = scan_repository(root)

    (scanned,) = result.files
    assert scanned.is_binary is False
    assert scanned.content_excluded_reason is None


def test_binary_extension_fast_path(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    # Content is valid UTF-8 here on purpose: the extension list decides.
    _write(root, "img.png", "not really a png, but .png is binary")

    result = scan_repository(root)

    (scanned,) = result.files
    assert scanned.is_binary is True
    assert scanned.content_excluded_reason == "binary"
    assert scanned.language == "other"  # .png is outside the baseline mapping


def test_undecodable_content_treated_as_binary(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "note.txt", b"\xff\xfe\xfd invalid utf-8, no NUL byte")

    result = scan_repository(root)

    (scanned,) = result.files
    assert scanned.is_binary is True  # task: encoding failure -> binary + flag
    assert scanned.content_excluded_reason == "encoding_failed"
    assert result.binary_count == 1
    assert result.content_excluded_counts == {"encoding_failed": 1}


# --- symlinks / junctions: recorded, never followed (task 1, boundary) ---


def test_internal_directory_symlink_recorded_not_followed(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "real/inside.py", "x")
    try:
        (root / "link").symlink_to(root / "real", target_is_directory=True)
    except OSError:
        pytest.skip("OS refuses symlink creation (Windows without developer mode)")

    result = scan_repository(root)

    # The real directory is walked once; the link adds nothing to the stats.
    assert [scanned.path for scanned in result.files] == ["real/inside.py"]
    assert len(result.symlinks) == 1
    assert result.symlinks[0].path == "link"
    assert result.symlinks[0].points_outside is False


def test_external_directory_symlink_not_traversed(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("s")
    try:
        (root / "escape").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("OS refuses symlink creation (Windows without developer mode)")

    result = scan_repository(root)

    assert result.files == []
    assert len(result.symlinks) == 1
    assert result.symlinks[0].path == "escape"
    assert result.symlinks[0].points_outside is True


def test_internal_file_symlink_recorded_not_read(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "target.txt", "hello")
    try:
        (root / "alias.txt").symlink_to(root / "target.txt")
    except OSError:
        pytest.skip("OS refuses symlink creation (Windows without developer mode)")

    result = scan_repository(root)

    assert [scanned.path for scanned in result.files] == ["target.txt"]
    assert result.symlinks[0].path == "alias.txt"
    assert result.symlinks[0].points_outside is False


@pytest.mark.skipif(
    sys.platform != "win32", reason="junctions are Windows reparse points"
)
def test_external_junction_recorded_not_traversed(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("s")
    if not _make_junction(root / "jnk", outside):
        pytest.skip("mklink /J refused")

    result = scan_repository(root)

    assert result.files == []
    assert len(result.symlinks) == 1
    assert result.symlinks[0].path == "jnk"
    assert result.symlinks[0].points_outside is True


@pytest.mark.skipif(
    sys.platform != "win32", reason="junctions are Windows reparse points"
)
def test_internal_junction_recorded_not_descended(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "real/inside.py", "x")
    if not _make_junction(root / "jnk_in", root / "real"):
        pytest.skip("mklink /J refused")

    result = scan_repository(root)

    assert [scanned.path for scanned in result.files] == ["real/inside.py"]
    assert len(result.symlinks) == 1
    assert result.symlinks[0].path == "jnk_in"
    assert result.symlinks[0].points_outside is False


# --- statistics (task 2) ---


def test_statistics_exact_counts(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _write(root, "a.py", "x" * 10)
    _write(root, "b.js", "y" * 20)
    _write(root, "sub/c.md", "z" * 30)
    _write(root, "sub/deep/d.sql", "w" * 40)
    (root / "empty_a").mkdir()
    (root / "empty_b" / "nested").mkdir(parents=True)

    result = scan_repository(root)

    assert result.total_files == 4
    assert result.total_bytes == 10 + 20 + 30 + 40
    # sub, sub/deep, empty_a, empty_b, empty_b/nested
    assert result.directories_count == 5
    # empty_a, empty_b, empty_b/nested (no file descendants, recursively)
    assert result.empty_directories_count == 3
    assert result.binary_count == 0
    assert result.oversized_count == 0
    assert result.truncated is False
    assert result.errors == []
    assert [(stat.path, stat.size_bytes) for stat in result.largest_files] == [
        ("sub/deep/d.sql", 40),
        ("sub/c.md", 30),
        ("b.js", 20),
        ("a.py", 10),
    ]


def test_largest_files_capped_at_top_10(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    for index in range(12):
        _write(root, f"f{index:02d}.txt", "x" * (index + 1))

    result = scan_repository(root)

    assert len(result.largest_files) == 10
    sizes = [stat.size_bytes for stat in result.largest_files]
    assert sizes == sorted(sizes, reverse=True)
    # Sizes 12..3 (f11..f02); f01 (2 bytes) and f00 (1 byte) fall out.
    assert {stat.path for stat in result.largest_files} == {
        f"f{index:02d}.txt" for index in range(2, 12)
    }


def test_empty_repository(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()

    result = scan_repository(root)

    assert result.total_files == 0
    assert result.total_bytes == 0
    assert result.directories_count == 0
    assert result.truncated is False
    assert result.language_counts == {}
    assert result.other_extensions == {}
    assert result.largest_files == []


# --- root validation ---


def test_scan_root_must_exist(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        scan_repository(tmp_path / "missing")


def test_scan_root_must_be_a_directory(tmp_path: Path) -> None:
    file_path = tmp_path / "file.txt"
    file_path.write_text("x")
    with pytest.raises(NotADirectoryError):
        scan_repository(file_path)


# --- safety: pure collector, nothing executed (ARCHITECTURE section 10) ---


def test_scanner_never_executes_repository_files(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    marker = tmp_path / "pwned.txt"
    # If anything ever executed or imported these, the marker would appear.
    _write(root, "trap.py", f"open(r'{marker}', 'w').write('owned')\n")
    _write(root, "run.sh", "#!/bin/sh\necho executed > /dev/null\n")

    result = scan_repository(root)

    assert {scanned.path for scanned in result.files} == {"run.sh", "trap.py"}
    assert not marker.exists()


def test_scanner_modules_import_only_pure_stdlib() -> None:
    """Static guard: the scanner core must stay a pure collector.

    No subprocess/socket/urllib/http imports are allowed in the scanner
    modules — execution and network are out of scope by contract
    (ARCHITECTURE sections 5 and 10)."""
    import app.infrastructure.analyzers.languages as languages_module
    import app.infrastructure.analyzers.scanner as scanner_module
    import app.infrastructure.filesystem.paths as paths_module

    allowed_roots = {"os", "pathlib", "dataclasses", "typing", "collections", "app"}

    def imported_roots(module_path: Path) -> set[str]:
        tree = ast.parse(module_path.read_text(encoding="utf-8"))
        roots: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    roots.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                roots.add(node.module.split(".")[0])
        return roots

    for module in (scanner_module, languages_module, paths_module):
        roots = imported_roots(Path(module.__file__))
        assert roots <= allowed_roots, (
            f"{module.__name__} imports {roots - allowed_roots}"
        )
