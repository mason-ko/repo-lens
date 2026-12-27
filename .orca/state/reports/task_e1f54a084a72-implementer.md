# Phase 2-3: 클론 서비스 + API (backend) — Implementer Report

- Task ID: task_e1f54a084a72
- Dispatch ID: ctx_658fdd226f74
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Implemented the synchronous batch clone/update orchestration for selected
repositories and the `POST /repositories/clone` endpoint, per the pinned
P2-2/P2-3 contract (PROJECT_CONTEXT.md §7.3 decisions 1/3/5/6/7/8 + the task
behavior contract). The service consumes the P2-1 git primitives without
touching that package: segment-validated clone URLs (`build_clone_url` — the
API `clone_url` never reaches git), `resolve_repo_path` containment,
`validate_segment` for `default_branch`, explicit `CLONE_TIMEOUT_SECONDS` /
`FETCH_TIMEOUT_SECONDS`, token-safe runner injection, and scrubbed-output
error messages. Clone vs update routing, per-item error classification
(full enum + retryable table), per-item `local_path` persistence (P1-1
convention), and the auth pre-check are covered by 43 service tests (fake
runner + real-git local-fixture integration) and 7 API-layer tests. All four
command-contract commands executed with exit 0; the pre-existing 144
collected tests are all preserved (suite now 193 passed + 1 skipped).

## Files

- `backend/app/application/services/repository_clone.py` (new): the clone
  orchestration service — `run_clone_batch(session, settings, repository_ids,
  *, runner=None)`; per-item flow (entity lookup → segment composition →
  clone/update routing → `default_branch` validation → auth pre-check → git
  operations → persistence); classification constants; module docstring
  records all worker decisions.
- `backend/app/api/schemas/repositories.py` (modified): `CloneRequest`
  (`list[UUID]`, pydantic `min_length=1`/`max_length=100` → 422),
  `CloneItemError`, `CloneItemResult`, `CloneResult`, the pinned
  `CloneErrorCodeLiteral`/`CloneOperationLiteral`/`CloneStatusLiteral`, and
  the clone contract block in the module docstring. Pure addition.
- `backend/app/api/routes/repositories.py` (modified): `POST
  /repositories/clone` endpoint (request-scoped session + settings, delegates
  to `run_clone_batch`; no route-level error mapping — every failure mode is
  a per-item contract code). Pure addition + docstring paragraph.
- `backend/tests/test_repository_clone_service.py` (new): 43 tests — routing
  (clone/update/edge), pre-checks with zero-subprocess assertions, the full
  classification table with per-code fake stderr fixtures, retryable table,
  truncation, per-item commit, PUBLIC anonymity, and 3 real-git integration
  tests (roundtrip clone→update→idempotent re-update with duplicate-clone
  prevention, empty-repository clone, diverged merge → MERGE_DIVERGED).
- `backend/tests/test_repositories_api.py` (modified): +7 clone tests
  (contract shape, >100 → 422, empty → 422, invalid uuid → 422, unknown id →
  per-item NOT_FOUND, PRIVATE+blank token → per-item AUTH_FAILED, partial
  failure 200 with mixed counts). Existing tests untouched (only the `uuid`
  import line extended and a docstring paragraph added).

Not touched (verified via `git status`): `app/infrastructure/git/**`,
`app/infrastructure/github/**`, `app/main.py`, `app/core/**`, `pyproject.toml`,
`alembic/**`, `frontend/**`, `docs/**`, `.env*`. `app/domain/repositories/**`
was left unchanged — the `local_path` persistence helper proved small enough
to live in the service as a private function (see decision D7).

## Verification

All commands run in `backend/` with the project venv (`.venv/Scripts/`);
results below are what was executed and observed, not assertions.

| Command/check | Result | Evidence |
|---|---|---|
| Baseline `pytest` (before changes) | observed | `143 passed, 1 skipped` (144 collected) — the skip is the pre-existing P2-1 symlink test (Windows without developer mode) |
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS (exit 0) | ran after changes; editable install re-verified |
| `.venv/Scripts/ruff.exe check .` | PASS (exit 0) | `All checks passed!` (after fixing 3 ISC004 implicit-concat findings in the new test file via parenthesized fixtures) |
| `.venv/Scripts/ruff.exe format --check .` | PASS (exit 0) | `41 files already formatted` |
| `.venv/Scripts/python.exe -m pytest` | PASS (exit 0) | `193 passed, 1 skipped, 1 warning in 2.78s` — +50 new tests (43 service + 7 API), all 143 pre-existing passes preserved; the 1 warning is the known Starlette/TestClient httpx2 deprecation (§7.3 decision 10 carryover) |
| `pytest tests/test_repository_clone_service.py` | PASS | `43 passed in 1.75s` (real-git integration included; local fixture only, no network, no token) |
| `pytest tests/test_repositories_api.py` | PASS | `24 passed` (17 existing + 7 new) |
| Diff review (`git status` + `git diff`) | clean | only the 5 owned files changed/added; the only deleted line across modified files is the extended `from uuid import UUID` import; no secrets (the `FAKE_TOKEN` test value is synthetic, same convention as P2-1 `test_git_runner.py`) |
| Repo-root `workspace/` leak check | clean | the pre-existing empty `workspace/` dir (dated 2026-12-21, gitignored) was not created by this task; every clone test uses a `tmp_path` workspace |
| commit/push | NOT RUN | prohibited by the task (commit/push 금지) — changes left in the working tree for the Coordinator |

## Acceptance criteria

- [x] `POST /repositories/clone` with the pinned contract (1–100 ids, 200 +
  per-item results, partial failure 200, request errors 422) — API tests
  assert exact field names/nesting/counts and every pinned status code path.
- [x] Clone/update routing per §7.3 decision 5 (`local_path` non-null +
  directory exists → update fetch+ff-only merge; otherwise clone) — unit +
  real-git tests, including stale-path and existing-directory edge cases.
- [x] URLs built only from validated segments; API `clone_url` never passed
  to git (decision 3) — asserted with a hostile `clone_url` fixture.
- [x] Auth per decision 4: PRIVATE → settings token to the runner; blank
  token → per-item `AUTH_FAILED` pre-check with zero subprocess calls;
  PUBLIC → anonymous (`token=None` even when a token is configured).
- [x] Explicit timeouts (decision 7): clone 300s, fetch/merge 120s —
  asserted on every recorded call.
- [x] Full error-code classification (enum complete, whitelist + UNKNOWN
  fallback) and the decision-8 retryable table — parametrized fixtures per
  code.
- [x] `local_path` persisted on success only, workspace-relative POSIX
  `owner/name`, per-item commit; mid-batch failure keeps earlier progress;
  failed items never change it (response `local_path` null, DB untouched).
- [x] Pinned edge cases: `default_branch` null/empty → fetch-only update
  SUCCEEDED; empty-repository clone → SUCCEEDED; diverged `merge --ff-only`
  → `MERGE_DIVERGED` (real-git integration).
- [x] No token in responses/logs (runner scrubbing relied on; fixed messages
  for pre-check/exception codes; stderr summaries truncated).
- [x] `ruff check .` + `ruff format --check .` clean; full suite green with
  all pre-existing tests preserved.

## Worker decision log (for Coordinator/QA)

Decisions with no prior convention (AGENTS.md rule 7 — smallest reasonable
choice, adjustable on objection). Pinned items from the task/§7.3 are not
restated here.

- **D1 — Per-item isolation via UNKNOWN.** The task pins the exception
  mappings (`GitNotFoundError`/`InvalidSegmentError`/`WorkspacePathError`/
  `timed_out`/stderr patterns) but not unexpected exceptions (e.g. an OS
  error creating the workspace directory, a DB error committing). Each item
  is wrapped: unexpected exceptions are logged (warning, id + traceback),
  the session is rolled back, and the item reports `UNKNOWN` — one bad item
  never breaks the 200 + per-item FAILED batch contract.
- **D2 — Classification order and case.** Whitelist patterns match
  case-insensitively (git mixes case: "Could not resolve host"). Check order:
  DIRECTORY_NOT_EMPTY → AUTH_FAILED → NETWORK → MERGE_DIVERGED → UNKNOWN.
  AUTH_FAILED is checked *before* NETWORK (a deliberate deviation from the
  task's enumeration order) so the pinned `403`/`access denied` patterns stay
  reachable: git wraps HTTP 403 in "unable to access ... returned error:
  403", which a NETWORK-first order would swallow. DNS/refused/RPC/timed-out
  messages contain no auth pattern and still classify as NETWORK. A test
  pins the 403-wrapped case as AUTH_FAILED.
- **D3 — Retryable for the token-not-configured pre-check.** `AUTH_FAILED`
  reports `retryable=true` for both the git-classified and the pre-check
  variants: decision 8's false list does not include `AUTH_FAILED`, and
  retrying after setting `GITHUB_TOKEN` can succeed.
- **D4 — Message shapes.** Git-classified failures carry a truncated
  first-line summary of the runner-scrubbed stderr (200-char cap + "...");
  empty stderr falls back to a per-code fixed message. Pre-check/exception
  codes carry fixed messages; `TIMEOUT` carries a fixed message (partial
  output of a killed process is noise). No raw-output echoing, no token.
- **D5 — Workspace root resolution.** `settings.repository_workspace`;
  relative paths anchor to the repository root (same convention as the
  SQLite URL resolution in `infrastructure/database/session.py` — location
  independent of the process working directory).
- **D6 — `local_path` is the "previously cloned" flag; the directory is
  derived from the current `full_name` segments.** `resolve_repo_path`
  re-validates segments and re-checks containment on every use (decision 6's
  "resolve and re-validate on every use"); a GitHub rename therefore routes
  the next update to the new `owner/name` directory instead of the stale one.
- **D7 — Domain unchanged.** The persistence helper is a private service
  function (`_persist_local_path`): it sets `local_path`, refreshes
  `updated_at` only when the value changed (mirrors the upsert timestamp
  convention), and commits per item (P1-1). An unchanged path is a no-op
  (no empty transaction). `app/domain/repositories/**` was not modified.
- **D8 — `default_branch` validation scope.** Validated only where it
  becomes a git argument (the update merge): null/empty → fetch-only update
  (pinned edge case); any other invalid value → `INVALID_NAME` *before* the
  fetch runs. The clone path never uses it as a git argument, so an invalid
  `default_branch` does not fail a clone.
- **D9 — Duplicate ids in one request** are processed in order (the second
  occurrence sees the first's committed `local_path` and routes to update).
  No de-duplication invented.
- **D10 — Test seams.** Unit tests inject the `runner` parameter; API tests
  monkeypatch the service module's `run_git` (resolved at call time, so both
  work). Real-git integration tests redirect `build_clone_url` to a local
  fixture repository so the clone stays offline — URL construction itself is
  pinned by P2-1, and the unit layer asserts the built URL (not the API
  `clone_url`) is what reaches git. `PATH_CONFLICT` is tested by monkeypatch
  of `resolve_repo_path` (a synthetic symlink escape is not portable on
  Windows without developer mode; the primitive itself is P2-1-pinned).

## Risks and limitations

- Case-insensitive substring classification can misclassify exotic stderr
  combinations (e.g. a repository name containing "403" or "conflict" would
  shift classification). The whitelist approach is task-pinned; segments are
  validated but not pattern-screened. Acceptable for MVP; flagged for QA.
- No locking around clone/update (§7.3 carryover) — concurrent duplicate
  requests are tolerated; git's existing-directory rejection is the second
  defense.
- Real GitHub clone/update was not exercised (network prohibited by the
  task): integration uses synthetic local fixtures. A real-account run
  remains user-side, mirroring the P1 token posture.
- The pre-existing empty repo-root `workspace/` dir (gitignored, dated
  2026-12-21) predates this task; noted so QA does not attribute it to P2-3.
- The Starlette/TestClient httpx2 deprecation warning is unchanged
  (§7.3 decision 10 carryover).

## Remaining work

- None within P2-3 scope. Awaiting Coordinator settlement / QA review.
- No commit/push performed (prohibited); changes are in the working tree.