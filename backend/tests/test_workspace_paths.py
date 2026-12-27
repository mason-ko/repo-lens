"""Workspace path validation tests (Phase 2-1).

Pure unit tests - no subprocess, no network. The symlink-escape test skips
when the OS refuses symlink creation (Windows without developer mode), per
the task spec.
"""

from pathlib import Path

import pytest

from app.infrastructure.git import (
    GitPathError,
    InvalidSegmentError,
    WorkspacePathError,
    build_clone_url,
    resolve_repo_path,
    validate_segment,
)


def test_error_hierarchy() -> None:
    assert issubclass(InvalidSegmentError, GitPathError)
    assert issubclass(WorkspacePathError, GitPathError)


@pytest.mark.parametrize(
    "segment",
    [
        "owner",
        "repo-1",
        "my.repo",
        "a",
        "A9.x-2",
        "0",
        "_private",
        "Repo.Name-1_2",
    ],
)
def test_validate_segment_accepts_safe_segments(segment: str) -> None:
    assert validate_segment(segment) == segment


@pytest.mark.parametrize(
    "segment",
    [
        "",  # empty
        ".",  # current directory
        "..",  # parent traversal
        "owner/repo",  # forward slash
        "owner\\repo",  # backslash (Windows separator)
        "../escape",
        "..\\escape",
        "/etc/passwd",  # POSIX absolute path
        "C:\\Windows",  # Windows absolute path
        "with space",
        "trailing space ",
        " leading space",
        "semi;colon",  # shell metacharacters
        "pipe|char",
        "amp&char",
        "back`tick",
        "dollar$var",
        "star*glob",
        "question?mark",
        "paren(thesis)",
        "bracket[range]",
        "less>than",
        "caret^char",
        "bang!char",
        "hash#tag",
        "at@sign",
        "plus+sign",
        "equals=sign",
        "comma,sep",
        "tilde~home",
        "new\nline",  # control characters
        "tab\tchar",
        "carriage\rreturn",
        "nul\x00byte",
        "esc\x1bseq",
        "owñer",  # non-ASCII lookalike
        "ｆｕｌｌｗｉｄｔｈ",  # fullwidth characters
    ],
)
def test_validate_segment_rejects_unsafe_segments(segment: str) -> None:
    with pytest.raises(InvalidSegmentError):
        validate_segment(segment)


def test_resolve_repo_path_returns_path_under_workspace(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"

    resolved = resolve_repo_path(workspace, "owner", "repo")

    assert resolved == workspace.resolve() / "owner" / "repo"
    assert resolved.is_relative_to(workspace.resolve())
    # Pure computation: no directory is created (P2-3 owns creation).
    assert not workspace.exists()


@pytest.mark.parametrize(
    "segment",
    [
        "..",
        ".",
        "/etc/passwd",
        "C:\\Windows",
        "owner/repo",
        "owner\\repo",
        "../escape",
        "",
    ],
)
@pytest.mark.parametrize("which", ["owner", "name"])
def test_resolve_repo_path_rejects_traversal_segments(
    tmp_path: Path, segment: str, which: str
) -> None:
    workspace = tmp_path / "workspace"
    segments = {"owner": "good-owner", "name": "good-name"}
    segments[which] = segment

    with pytest.raises(InvalidSegmentError):
        resolve_repo_path(workspace, segments["owner"], segments["name"])


def test_symlink_escape_is_rejected(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        (workspace / "owner").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("OS refuses symlink creation (Windows without developer mode)")

    # 'owner' is a valid segment, but the symlink resolves outside the root:
    # the realpath containment check must reject it.
    with pytest.raises(WorkspacePathError):
        resolve_repo_path(workspace, "owner", "repo")


def test_build_clone_url_shape() -> None:
    assert build_clone_url("owner", "repo") == "https://github.com/owner/repo.git"
    assert build_clone_url("My.Owner", "repo-name_1") == (
        "https://github.com/My.Owner/repo-name_1.git"
    )


@pytest.mark.parametrize(
    ("owner", "name"),
    [
        ("..", "repo"),
        ("owner", ".."),
        ("owner/repo", "repo"),
        ("owner", "../escape"),
        ("owner", "C:\\Windows"),
        ("owner", "repo; rm -rf /"),
        ("", "repo"),
        ("owner", ""),
    ],
)
def test_build_clone_url_rejects_unsafe_segments(owner: str, name: str) -> None:
    with pytest.raises(InvalidSegmentError):
        build_clone_url(owner, name)
