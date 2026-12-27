# Phase 5-2: Context Builder + Prompt Version 관리 — Implementer Report

- Task ID: task_f281c9fce879
- Dispatch ID: ctx_127a5e3fa9b3
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Implemented DEVELOPMENT_PLAN Phase 5 tasks 4–5: the **evaluation Context
Builder** (`build_evaluation_context`) and **Prompt Version management**
(`PROMPT_VERSION`, prompt templates, `build_evaluation_messages`). The builder
turns repository metadata + analysis-run provenance + collected static-analysis
facts + Evidence rows into the bounded structured JSON context the LLM
evaluates (ARCHITECTURE §6). Scope stayed at input-preparation infrastructure —
the Pydantic output schema (task 6) and Evidence-ID validation (task 7) are
P5-3 and were not touched.

**Contract adjustment (Coordinator ruling, msg_7832bc8af6c7 / Option A):** the
design contract required several context fields that no Phase 3/4 analyzer
collects. I raised the conflict via `ask` before implementing; the Coordinator
ruled **Option A** — build strictly from collected facts, omit uncollected
fields (no invention), record each omission as a worker decision. This report
records every omission and design choice below.

## Files

- `backend/app/application/evaluation/__init__.py`: new — package docstring +
  public re-exports (`build_evaluation_context`, `build_evaluation_messages`,
  `PROMPT_VERSION`, the two prompt templates, `MAX_EVIDENCE_ITEMS`,
  `MAX_FACTS_PER_CATEGORY`), following the `infrastructure/llm/__init__.py`
  convention.
- `backend/app/application/evaluation/context.py`: new — `build_evaluation_context`
  + per-section/per-category summary helpers.
- `backend/app/application/evaluation/prompts.py`: new — `PROMPT_VERSION`,
  `EVALUATION_SYSTEM_PROMPT`, `EVALUATION_USER_PROMPT_TEMPLATE`,
  `build_evaluation_messages`.
- `backend/app/application/evaluation/limits.py`: new — `MAX_EVIDENCE_ITEMS`,
  `MAX_FACTS_PER_CATEGORY`.
- `backend/tests/test_context_builder.py`: new — 22 test cases (the 10
  contract tests + Option A honesty invariants + a drift guard).
- No other file modified. `.orca/state/CURRENT_TASK.md` shows as modified in
  `git status` — changed by the Orca runtime/Coordinator during dispatch,
  **not touched by this worker** (P5-1 precedent). No commit/push performed.

## Context Builder structure

```
backend/app/application/evaluation/
├── __init__.py      # re-exports
├── context.py       # build_evaluation_context + summary helpers
├── prompts.py       # PROMPT_VERSION + templates + build_evaluation_messages
└── limits.py        # MAX_EVIDENCE_ITEMS / MAX_FACTS_PER_CATEGORY
```

`build_evaluation_context(repository, analysis_run, facts, evidence) -> dict`
returns five blocks (design contract §2):

- **`repository`** — `full_name`, `description`, `visibility`,
  `default_branch`, `provider`, `created_at` (ISO), `updated_at` (ISO). Only
  fields that exist on the `Repository` model.
- **`analysis`** — `commit_sha` (nullable passthrough), `completed_at` (ISO or
  `None`), `analyzer_version`.
- **`facts_summary`** — six keys mapped from the nine real fact categories:
  - `structure` ← `structure` + `languages` + `size`: `total_files`,
    `total_dirs`, `empty_dirs`, `symlinks`, `total_bytes`, `binary_files`,
    `oversized_files`, `languages` (capped), `languages_extra_count`.
  - `dependencies` ← `dependencies` + `manifest`: `manifests`
    (`[{type, path, dependency_count}]`, pinned `MANIFEST_DEFINITIONS` order)
    + `total_dependencies`.
  - `testing` — `has_tests`, `test_file_count`, `test_dir_count`,
    `sample_paths`.
  - `documentation` — `has_readme`, `has_license`.
  - `ci` — `has_ci`, `ci_providers`, `workflow_count`.
  - `git` — `commit_count`, `last_commit`.
- **`evidence`** — `id`-ascending, capped at `MAX_EVIDENCE_ITEMS`; each row
  carries only `id`, `category`, `source_type`, `source_path`, `observation`,
  `locator` (the model's `locator_json`). The `excerpt` (raw file excerpt) and
  `content_hash` are excluded.
- **`limits`** — `max_evidence_items`, `max_facts_per_category`.

Raises `ValueError("cannot evaluate without evidence")` on an empty evidence
list.

**Fact input type:** the contract sketched `facts: list[Fact]` with a `value`
field; the persisted model is `RepositoryFact` whose value lives in
`value_json` (a JSON string written by `upsert_fact` via `json.dumps`). The
builder accepts `RepositoryFact` rows (what the evaluation service loads from
the DB) and parses `value_json`. The server-written JSON is trusted; a parse
failure is a data-integrity bug that surfaces rather than being masked.

## Prompt Version management

- `PROMPT_VERSION = "eval-v1"` — the value recorded on
  `AnalysisRun.prompt_version` (ARCHITECTURE §7). Bumped when a prompt changes
  so re-evaluation runs as a new `AnalysisRun` (never overwrites).
- `EVALUATION_SYSTEM_PROMPT` / `EVALUATION_USER_PROMPT_TEMPLATE` — verbatim
  from the design contract §3.
- `build_evaluation_messages(context) -> list[ChatMessage]` — serializes the
  context with `json.dumps` and embeds it as **data** in the user message; the
  system prompt is the fixed constant. `ChatMessage` imported from
  `app.infrastructure.llm.models` (P5-1).

## Size-limit constants

- `MAX_EVIDENCE_ITEMS = 50` — evidence sorted by `id` ascending, top 50 kept.
- `MAX_FACTS_PER_CATEGORY = 10` — caps `structure.languages` (the only summary
  structure that grows with repository-specific items): top 10 by file count
  (descending, name tie-break); `languages_extra_count` records the rest.
  Every other summary field aggregates over a fixed fact-key vocabulary and is
  inherently bounded, so the cap does not alter them.

## Security discipline (ARCHITECTURE §10 / AGENTS.md)

- **No source code in the context.** The evidence section excludes `excerpt`
  (a raw file excerpt); only the analyzer-generated `observation` summary is
  carried. Tested (`test_evidence_section_excludes_excerpt` asserts the raw
  excerpt string never appears in the serialized context).
- **No system-command injection.** `EVALUATION_SYSTEM_PROMPT` is a fixed
  constant; the repository context reaches the model only as data inside the
  user message. Tested (`test_build_evaluation_messages_system_and_user`).
- **Bounded context.** `MAX_EVIDENCE_ITEMS` + `MAX_FACTS_PER_CATEGORY` manage
  the token budget (ARCHITECTURE §6 "제한된 크기의 구조화된 Context").
- **Availability honesty.** An `UNKNOWN`/`NOT_APPLICABLE`/missing fact yields
  `None` (never a fabricated negative); an `ABSENT` fact yields its definitive
  negative (PROJECT_CONTEXT §7.4 decision 3). Tested
  (`test_unknown_fact_yields_none_not_negative`,
  `test_absent_fact_yields_definitive_negative`).
- No GitHub write operations, no repository-script execution, no secrets in
  the new code or tests (synthetic values only).

## Verification (cwd `backend/`, all exit 0)

| Command | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS (exit 0) | editable install re-validated; no dependency changes |
| `.venv/Scripts/ruff.exe check .` | PASS | `All checks passed!` |
| `.venv/Scripts/ruff.exe format --check .` | PASS | `93 files already formatted` |
| `.venv/Scripts/python.exe -m pytest` (full suite) | PASS | `531 passed, 4 skipped, 1 warning in 22.84s` — baseline was `509 passed, 4 skipped` (P5-1 measured); +22 new cases; the 1 warning is the pre-existing Starlette/httpx2 deprecation |
| `.venv/Scripts/python.exe -m pytest tests/test_context_builder.py` | PASS | `22 passed in 0.41s` |
| `git status --short` diff inspection | PASS | only owned paths changed: new `backend/app/application/evaluation/`, new `backend/tests/test_context_builder.py`. `.orca/state/CURRENT_TASK.md` modified by the Orca runtime, not this worker. No secrets in diff. |

## Acceptance criteria

- [x] Context Builder converts repository metadata + analysis summary +
      evidence into a bounded structured JSON context
- [x] Prompt template + version constant managed (`PROMPT_VERSION` for
      `AnalysisRun.prompt_version`)
- [x] Size limits (`MAX_EVIDENCE_ITEMS`, `MAX_FACTS_PER_CATEGORY`) enforced
- [x] Empty-evidence rejection (`ValueError`)
- [x] ISO 8601 timestamps
- [x] All 10 contract tests implemented and passing (22 cases total)
- [x] Baseline suite preserved: 509 passed + 4 skipped → 531 passed + 4 skipped
- [x] ruff check + format clean; command contract exits 0
- [x] Security discipline (no source code, no system injection, bounded)
- [x] Option A omissions recorded as worker decisions (below)

## Worker decisions (smallest reasonable choice; Coordinator can overrule)

### Option A omissions (Coordinator ruling — fields the contract listed but no analyzer collects)

1. **`repository.language / stars / forks / open_issues` omitted.** None is a
   `Repository` column (P1-1, field-for-field with DATA_MODEL §2) and the
   GitHub client never fetches them. Including them would invent a fact.
2. **`testing.test_frameworks` omitted.** No fact collects frameworks; the
   testing analyzer records only `testing.files` / `testing.directories`
   counts + sample paths.
3. **`documentation.has_docs / doc_files` omitted.** The documentation analyzer
   detects only `readme` + `license` presence; there is no docs-directory
   detection.
4. **`git_history.first_commit` omitted.** History collection is bounded to
   `log --max-count=20` (§7.4 decision 5); the oldest commit is never collected.
5. **`git_history.contributors` omitted.** The git log format carries
   sha/author-date/subject only (no author field); contributors cannot be
   derived.

### Design choices within Option A

6. **`facts_summary` key mapping.** Six keys (`structure`, `dependencies`,
   `testing`, `documentation`, `ci`, `git`) from the nine categories:
   `languages`→`structure`, `manifest`→`dependencies` (Coordinator-directed);
   `size`→`structure` (the contract's `structure` shape already carries
   `total_files`, a `size` fact, so `size` folds there for a coherent
   repository-shape overview). The contract's `git_history` key is named `git`
   (the real fact category), per the ruling "map to the real nine categories".
7. **Availability handling.** `PRESENT`/`ABSENT` facts derive a value (`ABSENT`
   is the definitive negative: count 0 / empty paths); `UNKNOWN` /
   `NOT_APPLICABLE` / missing facts yield `None` — never a fabricated negative
   (§7.4 decision 3). This is why scalar summary fields are `T | None`.
8. **`total_dependencies`.** The exact sum only when every present manifest has
   a known `dependency_count`; otherwise `None` (a partial sum presented as a
   total would misread). With no present manifest it is `0` only when every
   manifest fact is definitively `ABSENT`, else `None`.
9. **`dependency_count` derivation.** Mirrors `evidence_issuance` decision 5:
   the paired `dependencies.*` fact's `total_count` (exact, aggregation-capped
   by the analyzer). Existence-only ecosystems (and any `UNKNOWN` dependency
   fact) have no `total_count` → `dependency_count: None`. Pairing uses
   `MANIFEST_DEFINITIONS` (the pinned source), imported as
   `evidence_issuance` does.
10. **`last_commit` = `recent_commits[0].sha`.** `git log` output is
    newest-first, so `commits[0]` is HEAD; the contract types it `str | None`.
    (It usually equals `analysis.commit_sha`; they are conceptually distinct —
    the run's analyzed commit vs. the repository's most recent commit.)
11. **`ci_providers` grounded map.** A fixed path→provider map covering the ci
    analyzer's pinned `CI_EXACT_PATHS` vocabulary plus the GitHub Actions
    workflow prefix. This is grounded derivation over collected `ci.config`
    paths, not an invented fact; a drift-guard test
    (`test_ci_provider_map_covers_analyzer_vocabulary`) pins the map keys to
    `CI_EXACT_PATHS`. `workflow_count` counts `.github/workflows/*` paths.
12. **`has_license` included.** The `documentation` category collects both
    `readme` and `license`; with `has_docs`/`doc_files` omitted, `has_license`
    is kept so the category is faithfully represented (Coordinator: "use
    readme/license presence").
13. **`testing` summary fields.** `has_tests`, `test_file_count`,
    `test_dir_count`, `sample_paths` — per the ruling "use files/directories
    counts and sample_paths". `sample_paths` are file paths (bounded ≤20 by the
    analyzer), not content.
14. **`limits` block reports the two real caps.** The contract sketch showed
    `limits.max_context_tokens`; no `MAX_CONTEXT_TOKENS` constant or
    token-counting enforcement is defined for this task (the budget is the item
    caps), so the block reports `max_evidence_items` + `max_facts_per_category`
    instead of a token figure nothing enforces. Adding a token-budget constant
    is a small follow-up if desired.
15. **Fact-key constants restated locally.** `context.py` restates the pinned
    fact-key strings rather than importing them, so the module is a
    self-contained consumer (mirrors `evidence_issuance`'s restatement
    precedent); the originals are pinned by the detector/orchestration tests,
    so a drift would fail those. Only `MANIFEST_DEFINITIONS` (structural
    pairing) is imported from an analyzer.

## Risks and limitations

- **No real-endpoint validation.** The builder produces a context dict; the
  first real LLM connection smoke test belongs to P5-3 (or a manual check when
  the user runs Ollama). This task verified the context shape and prompt
  messages, not a live completion.
- **`ci_providers` map is a maintained constant.** If the ci analyzer adds a
  new exact CI path, the drift-guard test fails until the map is updated —
  intentional (it forces the mapping to stay grounded), but it is a coupling.
- **`total_dependencies` is `None` for mixed/partial ecosystems.** A repository
  with any existence-only manifest (go/rust/java/…) gets
  `total_dependencies: None` (honest), with per-manifest counts still visible.
  A richer total would require collection-scope expansion (out of P5-2 scope).
- **`languages` cap drops beyond-top-10 detail.** Only the count
  (`languages_extra_count`) survives for languages past the top 10 by file
  count; the full per-language breakdown is not in the context (by design —
  bounded size).

## Remaining work

- P5-3 consumes this builder: the Pydantic output schema (task 6), Evidence-ID
  reference validation (task 7), per-criterion execution (task 8), and
  judgement-deferred/limitations handling (task 9) are out of this task's scope.
- `PROMPT_VERSION` must be recorded on `AnalysisRun.prompt_version` by the
  P5-3 evaluation service (this task only defines the constant).
- Optional follow-up: a `MAX_CONTEXT_TOKENS` budget constant if the Coordinator
  wants the contract's `limits.max_context_tokens` key populated (decision 14).