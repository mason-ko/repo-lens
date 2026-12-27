"""Safe git CLI runner (Phase 2-1 infrastructure).

Executes Git CLI commands as subprocess argument arrays — never with
``shell=True`` (docs/ARCHITECTURE.md sections 3 and 10;
docs/PROJECT_CONTEXT.md section 7.3 decisions 4 and 7). Design contract:

- ``run_git(args, ...)`` takes git subcommand arguments (the runner prepends
  the ``git`` executable itself); a command string is rejected before it
  reaches the executor.
- The environment is a copy of ``os.environ`` plus ``GIT_TERMINAL_PROMPT=0``
  (fail-fast instead of a credential prompt). When a token is requested it is
  injected only via ``GIT_CONFIG_COUNT``/``GIT_CONFIG_KEY_0``/
  ``GIT_CONFIG_VALUE_0`` (``http.extraheader``) — never in argv (visible in
  process listings), never persisted into ``.git/config``.
- stdout/stderr are scrubbed (token value -> ``***``) and truncated to
  ``MAX_OUTPUT_CHARS`` before being returned or logged.
- A timeout kills the process and returns ``timed_out=True``; a missing git
  binary raises ``GitNotFoundError`` so the Phase 2-3 clone service can map
  it to ``GIT_NOT_FOUND``.

Clone orchestration, API routes, and error-code mapping are P2-3 scope; this
module provides only the safe primitive.
"""

import logging
import os
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

# The executable this runner owns: callers pass git subcommand arguments only
# (never the leading "git"); run_git prepends it. Keeping the executable name
# here also makes GitNotFoundError precise - the missing binary is always git.
GIT_EXECUTABLE = "git"

# Timeout constants (PROJECT_CONTEXT 7.3 decision 7): module constants, not
# configuration keys. P2-3 passes them to run_git for clone/fetch operations.
CLONE_TIMEOUT_SECONDS = 300
FETCH_TIMEOUT_SECONDS = 120

# stdout/stderr cap (64 KiB) applied after scrubbing. git output captured in
# text mode is effectively ASCII/UTF-8, so a character cap approximates the
# byte cap.
MAX_OUTPUT_CHARS = 64 * 1024

# Environment variable names for the token-injection contract
# (PROJECT_CONTEXT 7.3 decision 4).
_TERMINAL_PROMPT_ENV = "GIT_TERMINAL_PROMPT"
_CONFIG_COUNT_ENV = "GIT_CONFIG_COUNT"
_CONFIG_KEY_0_ENV = "GIT_CONFIG_KEY_0"
_CONFIG_VALUE_0_ENV = "GIT_CONFIG_VALUE_0"


class GitRunnerError(Exception):
    """Base class for the typed errors raised by ``run_git``."""


class GitNotFoundError(GitRunnerError):
    """The git executable is not available.

    A dedicated exception (distinguishable signal) so the Phase 2-3 clone
    service can map it to the per-item ``GIT_NOT_FOUND`` error code
    (PROJECT_CONTEXT section 7.3 error enum). The message never contains a
    token value.
    """


@dataclass(frozen=True)
class GitResult:
    """Outcome of a single git CLI invocation.

    ``exit_code`` is ``None`` when ``timed_out`` is true: the process was
    killed by the timeout and never produced an exit code. ``stdout`` and
    ``stderr`` are already scrubbed (token value -> ``***``) and truncated to
    ``MAX_OUTPUT_CHARS``; they are safe to return, log, or classify.
    """

    exit_code: int | None
    stdout: str
    stderr: str
    timed_out: bool = False


def run_git(
    args: list[str],
    *,
    cwd: str | Path | None = None,
    token: str | None = None,
    timeout: float | None = None,
    executor: Callable[..., subprocess.CompletedProcess[str]] | None = None,
) -> GitResult:
    """Run one git CLI command as an argument array and return its result.

    ``shell=False`` always; ``capture_output`` and ``text`` are on so output
    is captured as ``str``. ``args`` are the git subcommand arguments
    (``["clone", url]``, ``["fetch", "origin"]``) — the runner prepends the
    ``git`` executable itself, so callers never pass it. ``args`` must be a
    list of argument strings; a command string is rejected with
    ``GitRunnerError`` (under ``shell=False`` it would be misread as the
    executable name, turning a caller bug into a misleading
    ``GitNotFoundError``).

    ``token`` (when non-empty) is injected only through the git config
    environment variables (see the module docstring); it never appears in
    argv. ``timeout`` is in seconds; ``None`` disables it — callers should
    always pass an explicit timeout (``CLONE_TIMEOUT_SECONDS`` for clone,
    ``FETCH_TIMEOUT_SECONDS`` for fetch/merge, per 7.3 decision 7).

    A missing git binary raises ``GitNotFoundError``; note that any
    ``FileNotFoundError`` from the executor (e.g. a nonexistent ``cwd``) maps
    to the same signal, so callers must validate paths before running git.
    ``executor`` injects the subprocess call (default ``subprocess.run``) for
    deterministic tests.

    Raises:
        GitRunnerError: ``args`` is a command string (programming error).
        GitNotFoundError: the git executable is not available.
    """
    if isinstance(args, str):
        raise GitRunnerError(
            "git arguments must be a list of arguments, never a command string"
        )

    run = executor if executor is not None else subprocess.run
    env = _build_env(token)
    command = [GIT_EXECUTABLE, *args]
    logger.debug("executing git command: %s", command)
    try:
        # Git emits UTF-8, so decode it as such: ``text=True`` with no
        # ``encoding`` uses the host locale codepage (cp949 here), and a
        # non-ASCII subject or branch name then crashes the subprocess reader
        # thread — the empty stdout becomes a false "no recent commits" fact
        # (P3-3 worker decision 6). ``errors="replace"`` is the legacy-
        # encoding safety net: a strict decode would raise UnicodeDecodeError
        # into callers (P2-3 classification) instead of substituting.
        completed = run(
            command,
            cwd=cwd,
            env=env,
            timeout=timeout,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            shell=False,
            check=False,
        )
    except FileNotFoundError as exc:
        # The git binary is absent (command[0] is always GIT_EXECUTABLE): the
        # distinguishable GIT_NOT_FOUND signal for P2-3.
        raise GitNotFoundError("git executable not found") from exc
    except subprocess.TimeoutExpired as exc:
        # subprocess.run killed the process; partial output rides on the
        # exception (str in text mode, or None).
        logger.warning("git command timed out (timeout=%ss)", timeout)
        return GitResult(
            exit_code=None,
            stdout=_sanitize_output(_as_text(exc.stdout), token),
            stderr=_sanitize_output(_as_text(exc.stderr), token),
            timed_out=True,
        )

    return GitResult(
        exit_code=completed.returncode,
        stdout=_sanitize_output(_as_text(completed.stdout), token),
        stderr=_sanitize_output(_as_text(completed.stderr), token),
        timed_out=False,
    )


def _build_env(token: str | None) -> dict[str, str]:
    """Build the subprocess environment (PROJECT_CONTEXT 7.3 decision 4).

    Always a copy of ``os.environ`` plus ``GIT_TERMINAL_PROMPT=0``. When a
    non-empty token is requested, it is carried only by
    ``GIT_CONFIG_COUNT``/``GIT_CONFIG_KEY_0``/``GIT_CONFIG_VALUE_0``
    (``http.extraheader``) — never in argv, never written into ``.git/config``
    by git itself.
    """
    env = os.environ.copy()
    env[_TERMINAL_PROMPT_ENV] = "0"
    if token:
        env[_CONFIG_COUNT_ENV] = "1"
        env[_CONFIG_KEY_0_ENV] = "http.extraheader"
        env[_CONFIG_VALUE_0_ENV] = f"Authorization: Bearer {token}"
    return env


def _as_text(value: object) -> str:
    """Normalize captured output to ``str`` (``None`` -> "", bytes -> UTF-8)."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _scrub_output(text: str, token: str | None) -> str:
    """Replace every occurrence of the token value with ``***``.

    A falsy token skips scrubbing: ``str.replace("", "***")`` would insert
    markers between every character.
    """
    if token and text and token in text:
        return text.replace(token, "***")
    return text


def _sanitize_output(text: str, token: str | None) -> str:
    """Scrub, then truncate (64 KiB cap) — in that order.

    Scrubbing runs on the full output before truncation so a token straddling
    the boundary is still fully replaced: truncating first could cut the token
    mid-value and leak its prefix into the result.
    """
    return _scrub_output(text, token)[:MAX_OUTPUT_CHARS]
