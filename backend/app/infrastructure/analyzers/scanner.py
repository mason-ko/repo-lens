"""Repository file-tree scanner core (Phase 3-2).

Pure collector for the Static Analysis stage (docs/ARCHITECTURE.md section 5:
no code execution; safety limits on file size, file count and ignore
patterns). Responsibilities per docs/DEVELOPMENT_PLAN.md Phase 3 tasks
1/2/3/10 and docs/PROJECT_CONTEXT.md section 7.4 decisions 2-4:

- recursive tree walk with the standard exclusion directories, never
  following symlinks/junctions (ARCHITECTURE section 10 boundary discipline:
  links are recorded, not traversed, wherever they point),
- file-count and size statistics with the analysis limits ``MAX_FILES`` and
  ``MAX_CONTENT_BYTES`` as module constants (no configuration keys),
- binary classification (NUL sniff of the first 8 KiB, or extension list)
  and UTF-8 readability, with a per-file exclusion reason so upstream can
  map failures to ``UNKNOWN`` and never to ``ABSENT``
  (PROJECT_CONTEXT 7.4 decision 3).

The scanner executes nothing and opens no network: it only reads bytes.
Output paths are repository-root-relative POSIX strings (no absolute paths
outside the repository — untrusted-input discipline). Ratio computation,
fact assembly, manifest/documentation/testing/CI detectors and persistence
are out of scope here (P3-3/P3-4).
"""

import os
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from app.infrastructure.analyzers.languages import (
    NO_EXTENSION_KEY,
    OTHER_LANGUAGE,
    detect_language,
)
from app.infrastructure.filesystem import relative_posix_path

# --- analysis limits (PROJECT_CONTEXT 7.4 decision 4: module constants) ---

# File-count cap for the tree scan. Exceeding it stops the walk and sets
# ``ScanResult.truncated``; upstream treats the affected statistics as
# UNKNOWN. Pinned by tests/test_analysis_limits.py.
MAX_FILES: Final = 10_000

# Content-read cap per file (1 MiB). Larger files are counted in size
# statistics only and are never content-read; upstream marks the related
# facts UNKNOWN. Pinned by tests/test_analysis_limits.py.
MAX_CONTENT_BYTES: Final = 1 * 1024 * 1024

# NUL-byte sniff window for binary detection (task: first 8 KiB).
NUL_SNIFF_BYTES: Final = 8 * 1024

# Directories excluded from the tree walk by name, at any depth. ``.git`` is
# always excluded here — git history collection runs through the Phase 2
# git runner (P3-3), never through the file tree. Pinned by
# tests/test_analysis_limits.py::test_excluded_dirs_constant_pinned.
EXCLUDED_DIR_NAMES: Final[frozenset[str]] = frozenset(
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
        # coverage / cache directories
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "coverage",
        ".nyc_output",
        "htmlcov",
    }
)

# Extensions treated as binary without reading content (fast path; NUL
# sniffing catches binary files outside this list). Smallest reasonable
# baseline set — worker decision, recorded in the Phase 3-2 report.
# Pinned by tests/test_analysis_limits.py::test_binary_extensions_constant_pinned.
BINARY_EXTENSIONS: Final[frozenset[str]] = frozenset(
    {
        # images
        "png",
        "jpg",
        "jpeg",
        "gif",
        "ico",
        "bmp",
        "webp",
        "tiff",
        # archives / packages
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
        # compiled / binary artifacts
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
        # fonts
        "woff",
        "woff2",
        "ttf",
        "otf",
        "eot",
        # media
        "mp3",
        "mp4",
        "avi",
        "mov",
        "wav",
        "ogg",
        "webm",
        "mkv",
        # binary documents / databases
        "pdf",
        "db",
        "sqlite",
        "sqlite3",
    }
)

# ``ScanError.kind`` vocabulary.
_ERROR_DIRECTORY_READ = "directory_read_failed"
_ERROR_STAT = "stat_failed"
_ERROR_UNSUPPORTED_ENTRY = "unsupported_entry"


@dataclass(frozen=True, slots=True)
class ScannedFile:
    """One regular file discovered by the tree walk.

    Attributes:
        path: repository-root-relative POSIX string.
        size_bytes: size on disk in bytes (from stat; always recorded).
        language: detected language key, or ``"other"``.
        extension: lowercased extension without the dot, ``""`` when none.
        is_binary: binary classification — extension list, NUL sniff, or
            UTF-8 decode failure (an undecodable file is treated as binary
            and flagged; the failure is never treated as absence).
        content_excluded_reason: why the content is not parseable upstream —
            ``None`` when the content was read and decoded as UTF-8,
            otherwise one of ``"oversized"`` (size over
            ``MAX_CONTENT_BYTES``; content not read), ``"binary"``,
            ``"encoding_failed"``, ``"read_failed"``. A failure reason is a
            collection failure, never a negative fact: upstream maps it to
            ``UNKNOWN`` (PROJECT_CONTEXT 7.4 decision 3).
    """

    path: str
    size_bytes: int
    language: str
    extension: str
    is_binary: bool
    content_excluded_reason: str | None


@dataclass(frozen=True, slots=True)
class SymlinkRecord:
    """A symlink (or Windows junction) met during the walk — recorded only.

    Links are never followed regardless of where they point: external ones
    must not be traversed (ARCHITECTURE section 10 boundary discipline),
    internal ones are recorded but not followed (task spec). The resolved
    target is deliberately NOT recorded — an absolute target path outside
    the repository must not leak into scan output.

    Attributes:
        path: repository-root-relative POSIX string of the link itself.
        points_outside: ``True`` when the resolved target leaves the
            repository root (informational; the walk behavior is identical).
    """

    path: str
    points_outside: bool


@dataclass(frozen=True, slots=True)
class ScanError:
    """A collection failure during the walk — recorded, never dropped.

    Attributes:
        path: repository-root-relative POSIX string of the failing entry
            (``"."`` when the scan root itself could not be read).
        kind: one of ``"directory_read_failed"``, ``"stat_failed"``,
            ``"unsupported_entry"`` (FIFO/socket/device — not a regular
            file or directory).
    """

    path: str
    kind: str


@dataclass(frozen=True, slots=True)
class FileStat:
    """Path + size pair used for the largest-files ranking."""

    path: str
    size_bytes: int


@dataclass(frozen=True, slots=True)
class LanguageStat:
    """Raw per-language counts — ratio computation is P3-4's job.

    Attributes:
        files: every file whose extension maps to this language (binary,
            oversized and unreadable files included — language detection is
            extension-based and structural).
        code_bytes: summed size of the content-readable files only (reason
            ``None``); excluded files contribute nothing here, which is the
            evidence upstream needs for its UNKNOWN discipline.
    """

    files: int
    code_bytes: int


@dataclass(frozen=True, slots=True)
class ScanResult:
    """Structured output of ``scan_repository`` — consumed by P3-3/P3-4.

    Every path is a repository-root-relative POSIX string; no absolute path
    outside the repository appears anywhere in this result. Lists and mapping
    keys are ordered deterministically (``files``/``symlinks`` by path,
    ``largest_files`` by size then path, mapping keys sorted) so one tree
    always yields one result. ``errors`` keeps traversal order.

    Treat the result as read-only. When ``truncated`` is set, the walk
    stopped at ``MAX_FILES`` and every statistic below is partial — upstream
    must map the affected facts to ``UNKNOWN`` (PROJECT_CONTEXT 7.4
    decisions 3-4).
    """

    files: list[ScannedFile]
    total_files: int
    total_bytes: int
    directories_count: int
    empty_directories_count: int
    binary_count: int
    oversized_count: int
    truncated: bool
    language_counts: dict[str, LanguageStat]
    other_extensions: dict[str, int]
    largest_files: list[FileStat]
    symlinks: list[SymlinkRecord]
    errors: list[ScanError]
    excluded_dirs_applied: tuple[str, ...]
    skipped_dirs_count: int
    content_excluded_counts: dict[str, int]


def scan_repository(repo_path: Path) -> ScanResult:
    """Recursively scan ``repo_path`` and return structured statistics.

    The walk is depth-first over sorted directory entries (deterministic for
    a deterministic tree). Exclusion directories are skipped by name at any
    depth; symlinks and junctions are recorded and never followed; the walk
    stops at ``MAX_FILES`` with ``truncated=True``.

    The caller owns workspace-boundary validation of the root (Phase 2
    ``resolve_repo_path`` / P3-4 orchestration); the scanner enforces only
    the never-follow-links rule and relative-POSIX output.

    Raises:
        FileNotFoundError: the root does not exist.
        NotADirectoryError: the root is not a directory.
    """
    root = Path(repo_path)
    if not root.exists():
        raise FileNotFoundError("scan root does not exist")
    if not root.is_dir():
        raise NotADirectoryError("scan root is not a directory")

    root_resolved = root.resolve()

    files: list[ScannedFile] = []
    directories: set[str] = set()
    symlinks: list[SymlinkRecord] = []
    errors: list[ScanError] = []
    skipped_dirs_count = 0
    truncated = False

    stack: list[Path] = [root]
    while stack and not truncated:
        current = stack.pop()
        try:
            with os.scandir(current) as scan:
                entries = sorted(scan, key=lambda entry: entry.name)
        except OSError:
            errors.append(
                ScanError(
                    path=relative_posix_path(root, current),
                    kind=_ERROR_DIRECTORY_READ,
                )
            )
            continue

        child_dirs: list[Path] = []
        for entry in entries:
            entry_path = Path(entry.path)
            rel = relative_posix_path(root, entry_path)

            # Links first: never followed, wherever they point. ``is_junction``
            # catches Windows junctions, which report ``is_symlink() == False``.
            if entry.is_symlink() or entry.is_junction():
                symlinks.append(
                    SymlinkRecord(
                        path=rel,
                        points_outside=not _resolves_inside_root(
                            entry_path, root_resolved
                        ),
                    )
                )
                continue

            if entry.is_dir(follow_symlinks=False):
                if entry.name in EXCLUDED_DIR_NAMES:
                    skipped_dirs_count += 1
                    continue
                directories.add(rel)
                child_dirs.append(entry_path)
                continue

            if not entry.is_file(follow_symlinks=False):
                errors.append(ScanError(path=rel, kind=_ERROR_UNSUPPORTED_ENTRY))
                continue

            if len(files) >= MAX_FILES:
                truncated = True
                break

            try:
                size_bytes = entry.stat(follow_symlinks=False).st_size
            except OSError:
                errors.append(ScanError(path=rel, kind=_ERROR_STAT))
                continue

            files.append(_inspect_file(entry_path, rel, entry.name, size_bytes))

        # Push in reverse so depth-first visits subdirectories in sorted order.
        stack.extend(reversed(child_dirs))

    files.sort(key=lambda scanned: scanned.path)
    symlinks.sort(key=lambda record: record.path)
    return _build_result(
        files=files,
        directories=directories,
        symlinks=symlinks,
        errors=errors,
        skipped_dirs_count=skipped_dirs_count,
        truncated=truncated,
    )


def _inspect_file(path: Path, rel: str, name: str, size_bytes: int) -> ScannedFile:
    """Classify one regular file: language, binary flag, content readability.

    Reads at most ``size_bytes`` bytes (known to be within the content cap
    after the oversized check) and never executes anything. Exclusion-reason
    precedence: ``oversized`` (size known from stat — content not read) >
    ``binary`` (extension fast path — content not read) > NUL sniff >
    UTF-8 decode failure > ``read_failed``.
    """
    language, extension = detect_language(name)

    if size_bytes > MAX_CONTENT_BYTES:
        return ScannedFile(
            path=rel,
            size_bytes=size_bytes,
            language=language,
            extension=extension,
            is_binary=extension in BINARY_EXTENSIONS,
            content_excluded_reason="oversized",
        )

    if extension in BINARY_EXTENSIONS:
        return ScannedFile(
            path=rel,
            size_bytes=size_bytes,
            language=language,
            extension=extension,
            is_binary=True,
            content_excluded_reason="binary",
        )

    try:
        with open(path, "rb") as handle:
            content = handle.read()
    except OSError:
        # Collection failure: recorded as an exclusion reason, never as a
        # negative fact (PROJECT_CONTEXT 7.4 decision 3).
        return ScannedFile(
            path=rel,
            size_bytes=size_bytes,
            language=language,
            extension=extension,
            is_binary=False,
            content_excluded_reason="read_failed",
        )

    if b"\x00" in content[:NUL_SNIFF_BYTES]:
        return ScannedFile(
            path=rel,
            size_bytes=size_bytes,
            language=language,
            extension=extension,
            is_binary=True,
            content_excluded_reason="binary",
        )

    try:
        content.decode("utf-8")
    except UnicodeDecodeError:
        # Undecodable content is treated as binary and flagged (task spec);
        # the failure is never treated as absence.
        return ScannedFile(
            path=rel,
            size_bytes=size_bytes,
            language=language,
            extension=extension,
            is_binary=True,
            content_excluded_reason="encoding_failed",
        )

    return ScannedFile(
        path=rel,
        size_bytes=size_bytes,
        language=language,
        extension=extension,
        is_binary=False,
        content_excluded_reason=None,
    )


def _resolves_inside_root(link_path: Path, root_resolved: Path) -> bool:
    """``True`` when ``link_path``'s resolved target stays inside the root.

    Unresolvable links (e.g. symlink loops) are conservatively treated as
    outside. The flag is informational only — the walk never follows links
    regardless of where they point.
    """
    try:
        return link_path.resolve().is_relative_to(root_resolved)
    except OSError:
        return False


def _build_result(
    files: list[ScannedFile],
    directories: set[str],
    symlinks: list[SymlinkRecord],
    errors: list[ScanError],
    skipped_dirs_count: int,
    truncated: bool,
) -> ScanResult:
    """Assemble the deterministic :class:`ScanResult` from walk state."""
    total_bytes = sum(scanned.size_bytes for scanned in files)
    binary_count = sum(1 for scanned in files if scanned.is_binary)
    oversized_count = sum(
        1 for scanned in files if scanned.content_excluded_reason == "oversized"
    )

    language_files: dict[str, int] = defaultdict(int)
    language_code_bytes: dict[str, int] = defaultdict(int)
    other_extensions: dict[str, int] = defaultdict(int)
    content_excluded_counts: dict[str, int] = defaultdict(int)
    dirs_with_files: set[str] = set()

    for scanned in files:
        language_files[scanned.language] += 1
        if scanned.content_excluded_reason is None:
            language_code_bytes[scanned.language] += scanned.size_bytes
        if scanned.language == OTHER_LANGUAGE:
            key = scanned.extension if scanned.extension else NO_EXTENSION_KEY
            other_extensions[key] += 1
        if scanned.content_excluded_reason is not None:
            content_excluded_counts[scanned.content_excluded_reason] += 1
        parts = scanned.path.split("/")
        for depth in range(1, len(parts)):
            dirs_with_files.add("/".join(parts[:depth]))

    language_counts = {
        language: LanguageStat(
            files=language_files[language],
            code_bytes=language_code_bytes[language],
        )
        for language in sorted(language_files)
    }

    largest_files = [
        FileStat(path=scanned.path, size_bytes=scanned.size_bytes)
        for scanned in sorted(files, key=lambda item: (-item.size_bytes, item.path))[
            :10
        ]
    ]

    return ScanResult(
        files=files,
        total_files=len(files),
        total_bytes=total_bytes,
        directories_count=len(directories),
        empty_directories_count=len(directories - dirs_with_files),
        binary_count=binary_count,
        oversized_count=oversized_count,
        truncated=truncated,
        language_counts=language_counts,
        other_extensions=dict(sorted(other_extensions.items())),
        largest_files=largest_files,
        symlinks=symlinks,
        errors=errors,
        excluded_dirs_applied=tuple(sorted(EXCLUDED_DIR_NAMES)),
        skipped_dirs_count=skipped_dirs_count,
        content_excluded_counts=dict(sorted(content_excluded_counts.items())),
    )
