# Phase 2-2: 클론 UI (frontend) — Implementer Report

- Task ID: task_208b5900b434
- Dispatch ID: ctx_8514618be7b3
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Connected the existing selection UI (P1-4) to the pinned clone contract
(`POST /repositories/clone` — backend lands in P2-3 with the identical pinned
block; the frontend was implemented strictly against it). Added per-row clone
state ("클론됨" badge + `local_path` display), row-level failure display
(message + "재시도 가능" badge when `retryable`), a "실패 재시도" action that
re-calls clone with only the failed ids (§7.3 decision 8 — idempotent
endpoint), a request-level error state with "다시 시도" (P1-4 pattern), and
the `클론 성공 N · 실패 N` summary. Clone state is page-lifetime client state
(§7.3 decision 9 — no persistence, no localStorage; verified by grep: only
comment mentions, no storage API). `GET /repositories` contract untouched
(§7.3 decision 11 — the list query is not invalidated after clone). No new
dependencies; `package.json` untouched. Owned paths respected: all changes
under `frontend/src/**` (the untracked `backend/` files in the working tree
belong to the parallel P2-1 worker and were not touched).

## Files

- `frontend/src/api/repositories.ts`: `CloneErrorCode` (10-value enum, §7.3
  pinned), `CloneItemError`, `CloneItemResult`, `CloneResult` types;
  `cloneRepositories(repositoryIds)` (POST + `{"repository_ids"}` JSON body);
  `describeCloneError` (request-level guidance, mirrors `describeSyncError`
  convention — passes backend messages through since clone request-level
  codes are not pinned); contract docblock extended.
- `frontend/src/hooks/useRepositories.ts`: `cloneMutationOptions(onCloned?)`
  + `useCloneRepositories(onCloned?)`. `onSuccess` hands each round result to
  the caller for page-state accumulation; no list invalidation (§7.3
  decision 11). Partial failure (200 + FAILED items) is a success path.
- `frontend/src/pages/repositoriesHelpers.ts`: `CloneRowState` (Set<id> +
  path map), `applyCloneResult` (immutable merge — successful items with
  `local_path` add id+path; entries never removed, so a row keeps badge/path
  when a later round fails for it, e.g. update MERGE_DIVERGED),
  `failedIdsOf` (retry selection), `formatCloneSummary`.
- `frontend/src/pages/RepositoriesView.tsx`: 8 clone props; 클론 button
  (disabled when selection empty or cloning; "클론"/"클론 중…" labels —
  sync-button convention); round summary; "실패 재시도" button (only when the
  round has failures, disabled while cloning); request-level error alert with
  "다시 시도"; new 로컬 table column via `LocalStatusCell` (클론됨 badge +
  path; failure message + 재시도 가능 badge; em dash when absent). 4-state
  UI and selection behavior unchanged.
- `frontend/src/pages/RepositoriesPage.tsx`: clone wiring — page-lifetime
  `clonedIds`/`clonePaths` state (one `CloneRowState`, functional updates via
  `applyCloneResult`), `lastCloneIds` for request-level retry, `startClone`
  shared by onClone/onRetryFailed/onRetryClone.
- `frontend/src/test/fixtures.ts`: `makeCloneItem`, `makeFailedCloneItem`,
  `makeCloneResult` (counts default to the results array, overridable).
- Tests (+32, existing 44 preserved): `api/repositories.test.ts` +7 (contract
  URL/body/shape, partial-failure 200, non-2xx + fetch-throw normalization,
  describeCloneError), `hooks/useRepositories.test.ts` +5 (onSuccess callback,
  partial failure as success path, body serialization, NETWORK_ERROR,
  request-level rejection), `pages/repositoriesHelpers.test.ts` +10
  (aggregation, immutability, failed-id extraction, summary),
  `pages/RepositoriesView.test.tsx` +9 (button states, summary, retry
  button, error alert, badge/path, retryable badge, badge+failure coexistence),
  `pages/RepositoriesPage.test.tsx` +1 (container wiring).

## Verification

All commands run in `frontend/`, all exit 0, results observed:

| Command/check | Result | Evidence |
|---|---|---|
| `npm ci` | PASS | exit 0 — "found 0 vulnerabilities" |
| `npm run lint` | PASS | exit 0 — oxlint, no findings |
| `npm test` | PASS | exit 0 — 6 files, **76/76 tests passed** (44 existing + 32 new) |
| `npm run build` | PASS | exit 0 — `tsc -b` + vite build, 144 modules transformed |
| `git status`/diff inspection | PASS | 11 modified files, all under `frontend/src/**`; no secrets; `package.json` untouched |
| localStorage/sessionStorage grep | PASS | only comment mentions in src/ — no storage API usage (§7.3 decision 9) |

Honest note: the first `npm test` run had 1 failure — my own assertion bug in
a new view test (`not.toContain('disabled')` also matched the Tailwind class
`disabled:opacity-50`). Fixed the assertion to check the `disabled=""`
attribute; full suite re-run green (76/76). No product code changed for it.

## Acceptance criteria

- [x] Clone button disabled when selection empty; "클론" / "클론 중…" + disabled while cloning — view tests
- [x] "클론됨" badge + `local_path` on rows with a successful clone — view tests
- [x] Page-lifetime `Set<id>` state, no persistence/localStorage — page state + grep evidence
- [x] Row-level failure message + "재시도 가능" badge when `retryable` — view tests
- [x] "실패 재시도" re-calls clone with only the failed ids — `failedIdsOf` + page wiring tests
- [x] Request-level error state + "다시 시도" (P1-4 pattern) — view test
- [x] Summary `클론 성공 N · 실패 N` — helper + view tests
- [x] 4-state UI (skeleton/error/empty/list) + selection preserved — existing tests unchanged and passing
- [x] Pinned contract honored (URL, body, response shape, partial failure = 200, `ApiRequestError` reuse) — API/hook tests
- [x] `GET /repositories` contract unchanged (16 fields) — list module untouched; no invalidation after clone
- [x] Existing 44 tests preserved — 76 = 44 + 32, all passing
- [x] No new dependencies / `package.json` untouched — diff evidence

## Risks and limitations

- The backend endpoint does not exist yet (P2-3 implements the same pinned
  contract) — end-to-end integration must be re-verified when P2-3 lands.
- Selections larger than the contract's 100-id cap are not guarded on the
  frontend (scope control); the backend enforces the limit and the resulting
  non-2xx surfaces through the normalized `ApiRequestError` state.
- Clone request-level error codes are not pinned (§7.3); `describeCloneError`
  passes backend messages through (mirrors `describeSyncError`'s default
  branch). Per-item errors render the contract `message` as-is.
- Recorded design decisions (within spec, no deviation): (1) request-level
  "다시 시도" re-sends the last attempted id set (`lastCloneIds`), mirroring
  P1-4 "retry the failed request" semantics rather than the current
  selection; (2) row failure display reflects the latest round only, while
  badge/path accumulate across rounds (a row cloned in an earlier round keeps
  its badge/path when absent from the latest round); (3) clone state lives in
  one `CloneRowState` object (a `Set<id>` plus a path map) so the two
  structures update atomically.

## Remaining work

- None for this task. QA/integration verification against the real P2-3
  endpoint is the natural follow-up (same pinned contract).