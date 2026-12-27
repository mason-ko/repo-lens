"""Manifest detection and dependency parsing (Phase 3-3, tasks 4+5).

Implements docs/PROJECT_CONTEXT.md section 7.4 decision 2 (baseline language
support scope):

- **Baseline, full support** (dependency parsing included): Python —
  ``pyproject.toml`` (``tomllib``: ``[project]`` dependencies +
  ``optional-dependencies``), ``requirements.txt`` (non-comment non-empty
  lines, ``#`` comments stripped, version specifiers kept as raw strings),
  ``setup.py`` (**never executed** — text-only parsing of the
  ``install_requires=[...]`` literal; failure maps to ``UNKNOWN``);
  JavaScript/TypeScript — ``package.json`` (dependencies/devDependencies/
  peerDependencies, values ``{name: specifier}``).
- **Existence-only** (dependency facts ``UNKNOWN`` with the reason
  "ecosystem not in initial support scope"): ``go.mod``, ``Cargo.toml``,
  ``pom.xml``, ``build.gradle``/``build.gradle.kts``, ``Gemfile``,
  ``composer.json``, ``*.csproj``.

Honesty rules (section 7.4 decision 3): a parse failure, an unavailable
manifest content, or an unsupported ecosystem is ``UNKNOWN`` — never
``ABSENT``. ``ABSENT`` is emitted only for a manifest type with zero matches
in a completed (non-truncated) scan.

The detector is a pure collector: it matches ``ScanResult.files`` paths (no
re-scan), reads manifest bytes, parses text/JSON/TOML, and executes nothing
(``setup.py`` is parsed as text, never imported or run). No network.
"""

import fnmatch
import json
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Final

from app.infrastructure.analyzers.facts import (
    ABSENT,
    ERROR_CONTENT_UNAVAILABLE,
    ERROR_ENCODING_FAILED,
    ERROR_INSTALL_REQUIRES_NOT_FOUND,
    ERROR_MERGE_CONFLICT,
    ERROR_NO_PROJECT_SECTION,
    ERROR_PARSE_FAILED,
    ERROR_READ_FAILED,
    ERROR_TEXT_PARSE_FAILED,
    ERROR_UNEXPECTED,
    ERROR_UNSAFE_PATH,
    MANIFEST_SOURCE,
    PRESENT,
    UNKNOWN,
    FactCandidate,
    error_entry,
    presence_value,
    truncated_scan_error,
    unknown_value,
)
from app.infrastructure.analyzers.scanner import ScannedFile, ScanResult

# Dependency listing cap (task spec): exceeded lists are truncated to this
# many entries, ``truncated: true`` is recorded, and the exact count is kept.
MAX_DEPENDENCIES_LISTED: Final = 500

# The pinned reason text for existence-only ecosystems (task spec verbatim).
ECOSYSTEM_NOT_SUPPORTED_REASON: Final = "ecosystem not in initial support scope"


@dataclass(frozen=True, slots=True)
class ManifestDefinition:
    """One manifest type in the pinned detection vocabulary.

    Attributes:
        manifest_fact_key: ``manifest``-category fact key (``manifest.*``).
        dependency_fact_key: ``dependencies``-category fact key
            (``dependencies.*``); emitted only when the manifest exists.
        parser: baseline parser name, or ``None`` for existence-only
            ecosystems (dependency fact stays ``UNKNOWN``).
        basenames: exact case-sensitive basenames matched at any depth.
        glob_patterns: case-sensitive basename globs (e.g. ``*.csproj``).
    """

    manifest_fact_key: str
    dependency_fact_key: str
    parser: str | None
    basenames: frozenset[str]
    glob_patterns: tuple[str, ...]


# Pinned detection order (deterministic fact ordering). Baseline types first,
# then existence-only ecosystems. Pinned by tests/test_detectors_manifests.py.
MANIFEST_DEFINITIONS: Final[tuple[ManifestDefinition, ...]] = (
    ManifestDefinition(
        "manifest.pyproject",
        "dependencies.pyproject",
        "pyproject",
        frozenset({"pyproject.toml"}),
        (),
    ),
    ManifestDefinition(
        "manifest.requirements",
        "dependencies.requirements",
        "requirements",
        frozenset({"requirements.txt"}),
        (),
    ),
    ManifestDefinition(
        "manifest.setup_py",
        "dependencies.setup_py",
        "setup_py",
        frozenset({"setup.py"}),
        (),
    ),
    ManifestDefinition(
        "manifest.package_json",
        "dependencies.package_json",
        "package_json",
        frozenset({"package.json"}),
        (),
    ),
    ManifestDefinition(
        "manifest.go_mod",
        "dependencies.go",
        None,
        frozenset({"go.mod"}),
        (),
    ),
    ManifestDefinition(
        "manifest.cargo_toml",
        "dependencies.rust",
        None,
        frozenset({"Cargo.toml"}),
        (),
    ),
    ManifestDefinition(
        "manifest.pom_xml",
        "dependencies.java_maven",
        None,
        frozenset({"pom.xml"}),
        (),
    ),
    ManifestDefinition(
        "manifest.gradle",
        "dependencies.java_gradle",
        None,
        frozenset({"build.gradle", "build.gradle.kts"}),
        (),
    ),
    ManifestDefinition(
        "manifest.gemfile",
        "dependencies.ruby",
        None,
        frozenset({"Gemfile"}),
        (),
    ),
    ManifestDefinition(
        "manifest.composer_json",
        "dependencies.php",
        None,
        frozenset({"composer.json"}),
        (),
    ),
    ManifestDefinition(
        "manifest.csproj",
        "dependencies.dotnet",
        None,
        frozenset(),
        ("*.csproj",),
    ),
)


@dataclass(frozen=True, slots=True)
class _FileParse:
    """Outcome of parsing one manifest file: value payload XOR error entry."""

    value: dict | None = None
    error: dict | None = None


# --- path safety and content reading ---------------------------------------


def _is_safe_rel_path(rel_path: str) -> bool:
    """``True`` when the scanner-produced relative POSIX path cannot escape.

    Defense in depth: ``ScanResult`` paths are root-relative by contract
    (P3-2), but a stray absolute path or ``..`` segment must never reach the
    filesystem here.
    """
    pure = PurePosixPath(rel_path)
    return not pure.is_absolute() and ".." not in pure.parts


def _read_manifest_text(
    repo_path: Path, rel_path: str
) -> tuple[str | None, dict | None]:
    """Read one manifest file as UTF-8 text (BOM tolerated).

    Returns ``(text, None)`` on success or ``(None, error)`` — a read/decode
    failure is a collection fact (``read_failed``/``encoding_failed``/
    ``unsafe_path``), never a negative fact.
    """
    if not _is_safe_rel_path(rel_path):
        return None, error_entry(ERROR_UNSAFE_PATH, rel_path)
    try:
        raw = (repo_path / rel_path).read_bytes()
    except OSError:
        return None, error_entry(ERROR_READ_FAILED, rel_path)
    try:
        return raw.decode("utf-8-sig"), None
    except UnicodeDecodeError:
        return None, error_entry(ERROR_ENCODING_FAILED, rel_path)


# --- baseline parsers (text/JSON/TOML only — nothing is executed) ----------


def _is_str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _parse_pyproject(repo_path: Path, rel_path: str) -> _FileParse:
    """Parse ``[project]`` dependencies + optional-dependencies (tomllib).

    A missing ``[project]`` section is ``no_project_section`` (``UNKNOWN``):
    dependencies may live in out-of-scope sections (``[tool.poetry]``,
    ``[tool.uv]``), so "no dependencies" cannot be claimed. Within an
    existing ``[project]``, absent keys mean empty (PEP 621 is exact).
    """
    text, error = _read_manifest_text(repo_path, rel_path)
    if error is not None:
        return _FileParse(error=error)
    try:
        data = tomllib.loads(text)
    except ValueError:  # TOMLDecodeError is a ValueError subclass
        return _FileParse(error=error_entry(ERROR_PARSE_FAILED, rel_path))
    project = data.get("project")
    if project is None:
        return _FileParse(error=error_entry(ERROR_NO_PROJECT_SECTION, rel_path))
    if not isinstance(project, dict):
        return _FileParse(error=error_entry(ERROR_PARSE_FAILED, rel_path))
    dependencies = project.get("dependencies", [])
    if not _is_str_list(dependencies):
        return _FileParse(error=error_entry(ERROR_PARSE_FAILED, rel_path))
    optional = project.get("optional-dependencies", {})
    optional_valid = isinstance(optional, dict) and all(
        _is_str_list(items) for items in optional.values()
    )
    if not optional_valid:
        return _FileParse(error=error_entry(ERROR_PARSE_FAILED, rel_path))
    return _FileParse(
        value={
            "dependencies": list(dependencies),
            "optional_dependencies": {
                group: list(items) for group, items in optional.items()
            },
        }
    )


def _parse_requirements(repo_path: Path, rel_path: str) -> _FileParse:
    """Parse requirements.txt: non-comment non-empty lines, raw strings.

    ``#`` comments (full-line and inline) are stripped; version specifiers
    and environment markers stay as the original line text. Option lines
    (``-r``, ``--index-url``) are kept verbatim — the file's declared lines
    are reported as-is (worker decision, recorded in the P3-3 report).
    """
    text, error = _read_manifest_text(repo_path, rel_path)
    if error is not None:
        return _FileParse(error=error)
    requirements: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if line:
            requirements.append(line)
    return _FileParse(value={"requirements": requirements})


_INSTALL_REQUIRES_KEY: Final = re.compile(r"install_requires\s*=\s*")
_STRING_LITERAL: Final = re.compile(
    r"'((?:\\.|[^'\\])*)'|\"((?:\\.|[^\"\\])*)\"", re.DOTALL
)
# Residual characters allowed around string literals inside the list: only
# separators and the brackets themselves. Anything else (a bare variable, a
# nested structure, a comprehension) means the list is not fully literal.
_RESIDUAL_ALLOWED: Final = " \t\r\n,[]"


def _extract_bracketed(text: str, start: int) -> str | None:
    """Extract the bracketed literal starting at ``text[start] == '['``.

    Tracks quoted strings (backslash escapes) and bracket depth so a ``]``
    inside a string (e.g. ``"requests[security]>=2.0"``) or a nested
    bracket does not end the literal. ``None`` when unbalanced.
    """
    depth = 0
    quote: str | None = None
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    return None


def _extract_string_literals(literal: str) -> tuple[list[str], str]:
    """Return (quoted string contents, residual text outside the strings)."""
    strings: list[str] = []
    residual_parts: list[str] = []
    last_end = 0
    for match in _STRING_LITERAL.finditer(literal):
        residual_parts.append(literal[last_end : match.start()])
        content = match.group(1)
        if content is None:
            content = match.group(2)
        strings.append(content)
        last_end = match.end()
    residual_parts.append(literal[last_end:])
    return strings, "".join(residual_parts)


def _parse_setup_py(repo_path: Path, rel_path: str) -> _FileParse:
    """Text-only extraction of the ``install_requires=[...]`` literal.

    The file is **never executed or imported** (AGENTS.md safety rules).
    Failure modes map to ``UNKNOWN``: key absent
    (``install_requires_not_found``), no extractable balanced literal or a
    non-literal element inside it (``text_parse_failed`` — a bare variable
    like ``install_requires=[DEPS]`` cannot be resolved by text parsing).
    """
    text, error = _read_manifest_text(repo_path, rel_path)
    if error is not None:
        return _FileParse(error=error)
    key_match = _INSTALL_REQUIRES_KEY.search(text)
    if key_match is None:
        return _FileParse(error=error_entry(ERROR_INSTALL_REQUIRES_NOT_FOUND, rel_path))
    literal_start = key_match.end()
    if literal_start >= len(text) or text[literal_start] != "[":
        return _FileParse(error=error_entry(ERROR_TEXT_PARSE_FAILED, rel_path))
    literal = _extract_bracketed(text, literal_start)
    if literal is None:
        return _FileParse(error=error_entry(ERROR_TEXT_PARSE_FAILED, rel_path))
    strings, residual = _extract_string_literals(literal)
    if residual.strip(_RESIDUAL_ALLOWED):
        # Unresolved element (variable, nested structure, comprehension):
        # the list is not fully literal — honest UNKNOWN, never a partial
        # claim dressed as a complete one.
        return _FileParse(error=error_entry(ERROR_TEXT_PARSE_FAILED, rel_path))
    return _FileParse(value={"install_requires": strings})


def _parse_package_json(repo_path: Path, rel_path: str) -> _FileParse:
    """Parse package.json dependency sections (strict ``{name: specifier}``).

    Absent sections mean empty (npm has exactly one place per section —
    exact, unlike setup.py heuristics). A section that is present but not a
    ``{str: str}`` mapping is ``parse_failed`` (strict validation).
    """
    text, error = _read_manifest_text(repo_path, rel_path)
    if error is not None:
        return _FileParse(error=error)
    try:
        data = json.loads(text)
    except ValueError:  # JSONDecodeError is a ValueError subclass
        return _FileParse(error=error_entry(ERROR_PARSE_FAILED, rel_path))
    if not isinstance(data, dict):
        return _FileParse(error=error_entry(ERROR_PARSE_FAILED, rel_path))
    value: dict = {}
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        raw = data.get(section, {})
        valid = isinstance(raw, dict) and all(
            isinstance(key, str) and isinstance(spec, str) for key, spec in raw.items()
        )
        if not valid:
            return _FileParse(error=error_entry(ERROR_PARSE_FAILED, rel_path))
        value[section] = dict(raw)
    return _FileParse(value=value)


def _dispatch_parser(parser_name: str, repo_path: Path, rel_path: str) -> _FileParse:
    """Route a baseline manifest type to its parser (module-global lookup so
    tests can monkeypatch individual parsers)."""
    if parser_name == "pyproject":
        return _parse_pyproject(repo_path, rel_path)
    if parser_name == "requirements":
        return _parse_requirements(repo_path, rel_path)
    if parser_name == "setup_py":
        return _parse_setup_py(repo_path, rel_path)
    if parser_name == "package_json":
        return _parse_package_json(repo_path, rel_path)
    raise ValueError(f"unknown baseline parser {parser_name!r}")


# --- aggregation and listing cap --------------------------------------------


def _cap_list(items: list[str]) -> tuple[list[str], int, bool]:
    """Cap a dependency list at ``MAX_DEPENDENCIES_LISTED``; keep exact count."""
    total = len(items)
    truncated = total > MAX_DEPENDENCIES_LISTED
    return items[:MAX_DEPENDENCIES_LISTED], total, truncated


def _cap_dict(items: dict[str, str]) -> tuple[dict[str, str], int, bool]:
    """Cap a ``{name: specifier}`` mapping (sorted keys for determinism)."""
    total = len(items)
    truncated = total > MAX_DEPENDENCIES_LISTED
    capped = dict(sorted(items.items())[:MAX_DEPENDENCIES_LISTED])
    return capped, total, truncated


def _aggregate(parser_name: str, values: list[dict]) -> tuple[dict, list[dict]]:
    """Merge per-file payloads of one manifest type (sorted-path order).

    Lists concatenate (duplicates preserved — they are declared in multiple
    files). Mappings merge by key; a conflicting re-declaration keeps the
    first value and records a ``manifest_merge_conflict`` error on the
    (still ``PRESENT``) fact — the conflict is a fact, not a silence.
    """
    merge_errors: list[dict] = []
    if parser_name == "pyproject":
        dependencies: list[str] = []
        optional: dict[str, list[str]] = {}
        for value in values:
            dependencies.extend(value["dependencies"])
            for group, items in value["optional_dependencies"].items():
                optional.setdefault(group, []).extend(items)
        return (
            {"dependencies": dependencies, "optional_dependencies": optional},
            merge_errors,
        )
    if parser_name == "requirements":
        requirements: list[str] = []
        for value in values:
            requirements.extend(value["requirements"])
        return {"requirements": requirements}, merge_errors
    if parser_name == "setup_py":
        install_requires: list[str] = []
        for value in values:
            install_requires.extend(value["install_requires"])
        return {"install_requires": install_requires}, merge_errors
    # package_json: three-way sections merged per key.
    merged: dict[str, dict[str, str]] = {
        "dependencies": {},
        "devDependencies": {},
        "peerDependencies": {},
    }
    for value in values:
        for section, mapping in merged.items():
            for name, spec in value[section].items():
                if name in mapping and mapping[name] != spec:
                    merge_errors.append(
                        error_entry(ERROR_MERGE_CONFLICT, f"{section}:{name}")
                    )
                mapping.setdefault(name, spec)
    return merged, merge_errors


def _apply_listing_cap(parser_name: str, value: dict) -> dict:
    """Apply ``MAX_DEPENDENCIES_LISTED`` to every constituent list/mapping.

    Each constituent is capped at the limit; the fact-level ``truncated``
    flag is true when any constituent exceeded it; ``total_count`` keeps the
    exact total across all constituents (task spec).
    """
    total = 0
    truncated = False
    if parser_name == "package_json":
        for section in ("dependencies", "devDependencies", "peerDependencies"):
            capped, count, was_truncated = _cap_dict(value[section])
            value[section] = capped
            total += count
            truncated = truncated or was_truncated
    elif parser_name == "pyproject":
        capped, count, was_truncated = _cap_list(value["dependencies"])
        value["dependencies"] = capped
        total += count
        truncated = truncated or was_truncated
        capped_optional: dict[str, list[str]] = {}
        for group, items in value["optional_dependencies"].items():
            capped_items, group_count, group_truncated = _cap_list(items)
            capped_optional[group] = capped_items
            total += group_count
            truncated = truncated or group_truncated
        value["optional_dependencies"] = capped_optional
    elif parser_name == "requirements":
        capped, count, was_truncated = _cap_list(value["requirements"])
        value["requirements"] = capped
        total = count
        truncated = was_truncated
    else:  # setup_py
        capped, count, was_truncated = _cap_list(value["install_requires"])
        value["install_requires"] = capped
        total = count
        truncated = was_truncated
    value["total_count"] = total
    value["truncated"] = truncated
    return value


# --- matching and fact assembly ---------------------------------------------


def _matches(definition: ManifestDefinition, rel_path: str) -> bool:
    """Match one scanned file path against a manifest definition."""
    name = PurePosixPath(rel_path).name
    if name in definition.basenames:
        return True
    return any(
        fnmatch.fnmatchcase(name, pattern) for pattern in definition.glob_patterns
    )


def _parse_baseline_dependencies(
    repo_path: Path,
    definition: ManifestDefinition,
    matched: list[tuple[str, ScannedFile]],
    truncated: bool,
) -> FactCandidate:
    """Parse every matched baseline manifest file into one dependency fact.

    Any per-file failure (content unavailable, read/decode/parse error)
    makes the whole fact ``UNKNOWN`` with all errors recorded — a partial
    collection is never presented as complete.
    """
    assert definition.parser is not None  # baseline path only
    errors: list[dict] = []
    parsed_values: list[dict] = []
    for rel_path, scanned in matched:
        if scanned.content_excluded_reason is not None:
            errors.append(
                error_entry(
                    ERROR_CONTENT_UNAVAILABLE,
                    f"{rel_path}: {scanned.content_excluded_reason}",
                )
            )
            continue
        outcome = _dispatch_parser(definition.parser, repo_path, rel_path)
        if outcome.error is not None:
            errors.append(outcome.error)
        elif outcome.value is not None:
            parsed_values.append(outcome.value)
    if errors:
        return FactCandidate(
            category="dependencies",
            fact_key=definition.dependency_fact_key,
            value=unknown_value(*errors, partial=truncated),
            availability=UNKNOWN,
            source_type=MANIFEST_SOURCE,
        )
    value, merge_errors = _aggregate(definition.parser, parsed_values)
    value = _apply_listing_cap(definition.parser, value)
    if merge_errors:
        value["errors"] = merge_errors
    return FactCandidate(
        category="dependencies",
        fact_key=definition.dependency_fact_key,
        value=value,
        availability=PRESENT,
        source_type=MANIFEST_SOURCE,
    )


def _detect_manifest_type(
    repo_path: Path, scan: ScanResult, definition: ManifestDefinition
) -> list[FactCandidate]:
    """Emit the manifest fact (and dependency fact when matched) for one type."""
    matched = [
        (scanned.path, scanned)
        for scanned in scan.files
        if _matches(definition, scanned.path)
    ]
    truncated = scan.truncated

    if not matched:
        # No dependency fact when the manifest is absent: there is nothing
        # to assert about dependencies; the manifest fact carries the claim.
        if truncated:
            manifest_fact = FactCandidate(
                category="manifest",
                fact_key=definition.manifest_fact_key,
                value=unknown_value(truncated_scan_error(), partial=True),
                availability=UNKNOWN,
                source_type=MANIFEST_SOURCE,
            )
        else:
            manifest_fact = FactCandidate(
                category="manifest",
                fact_key=definition.manifest_fact_key,
                value=presence_value([]),
                availability=ABSENT,
                source_type=MANIFEST_SOURCE,
            )
        return [manifest_fact]

    manifest_fact = FactCandidate(
        category="manifest",
        fact_key=definition.manifest_fact_key,
        value=presence_value([rel_path for rel_path, _ in matched], partial=truncated),
        availability=PRESENT,
        source_type=MANIFEST_SOURCE,
    )

    if definition.parser is None:
        # Existence-only ecosystem: honest non-collection (decision 2).
        dependency_value: dict = {"reason": ECOSYSTEM_NOT_SUPPORTED_REASON}
        if truncated:
            dependency_value["partial"] = True
        dependency_fact = FactCandidate(
            category="dependencies",
            fact_key=definition.dependency_fact_key,
            value=dependency_value,
            availability=UNKNOWN,
            source_type=MANIFEST_SOURCE,
        )
    else:
        dependency_fact = _parse_baseline_dependencies(
            repo_path, definition, matched, truncated
        )
    return [manifest_fact, dependency_fact]


def _type_facts_unknown(
    definition: ManifestDefinition, error: dict
) -> list[FactCandidate]:
    """Both facts of one manifest type as ``UNKNOWN`` (isolation fallback)."""
    return [
        FactCandidate(
            category="manifest",
            fact_key=definition.manifest_fact_key,
            value=unknown_value(error),
            availability=UNKNOWN,
            source_type=MANIFEST_SOURCE,
        ),
        FactCandidate(
            category="dependencies",
            fact_key=definition.dependency_fact_key,
            value=unknown_value(error),
            availability=UNKNOWN,
            source_type=MANIFEST_SOURCE,
        ),
    ]


def detect_manifests(repo_path: Path, scan: ScanResult) -> list[FactCandidate]:
    """Detect manifests and parse baseline dependencies; never raises.

    Per-type isolation (section 7.4 decision 6 discipline): an unexpected
    exception inside one manifest type reduces **that type's** facts to
    ``UNKNOWN`` plus an ``unexpected_error`` entry, and the remaining types
    are unaffected. A failure escaping the whole loop reduces every fact of
    this detector to ``UNKNOWN`` — other detectors are separate calls and
    are never affected.
    """
    try:
        facts: list[FactCandidate] = []
        for definition in MANIFEST_DEFINITIONS:
            try:
                facts.extend(_detect_manifest_type(repo_path, scan, definition))
            except Exception:  # noqa: BLE001 - per-type isolation
                facts.extend(
                    _type_facts_unknown(definition, error_entry(ERROR_UNEXPECTED))
                )
        return facts
    except Exception:  # noqa: BLE001 - isolation contract: never raise
        return [
            fact
            for definition in MANIFEST_DEFINITIONS
            for fact in _type_facts_unknown(definition, error_entry(ERROR_UNEXPECTED))
        ]
