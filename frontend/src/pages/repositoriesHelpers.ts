/**
 * Pure helpers for the repositories list UI (Phase 1-4, Phase 2-2 clone).
 *
 * Kept in a separate module from the view components so `react/only-export-components`
 * stays clean and the logic is unit-testable without rendering.
 */
import type { CloneResult, RepositoryOut } from '../api/repositories.ts'

/**
 * Toggle a repository id in the selection set (immutable).
 *
 * Selection is client-side only by design — PROJECT_CONTEXT.md §7.2 decision 5:
 * persistence starts in Phase 2 (DATA_MODEL has no `selected` field). Never
 * write this state to localStorage or any other store in Phase 1.
 */
export function toggleSelection(selected: ReadonlySet<string>, id: string): Set<string> {
  const next = new Set(selected)
  if (next.has(id)) {
    next.delete(id)
  } else {
    next.add(id)
  }
  return next
}

/**
 * Render an ISO 8601 timestamp as a plain `YYYY-MM-DD` date (UTC), or an
 * em dash when the value is null.
 *
 * Decision (Phase 1-4): ISO date instead of relative time ("3일 전") —
 * deterministic in tests, no clock dependency, and sufficient for a
 * single-user local dashboard. Null metadata renders as "—" (missing data is
 * not a negative fact, it is simply absent).
 */
export function formatDate(iso: string | null): string {
  if (iso === null) return '—'
  const date = iso.slice(0, 10)
  return /^\d{4}-\d{2}-\d{2}$/.test(date) ? date : '—'
}

/**
 * Accumulated page-lifetime clone state (§7.3 decision 9 — client-side only,
 * never persisted, no localStorage). §7.3 decision 11 keeps GET
 * /repositories unchanged (no `local_path` in the list contract), so per-row
 * clone state can only come from clone responses and must accumulate on the
 * client across rounds.
 */
export interface CloneRowState {
  /** Set<id> of repositories with at least one successful clone/update. */
  clonedIds: ReadonlySet<string>
  /** Workspace-relative `owner/name` path per cloned id (§7.3 decision 6). */
  clonePaths: ReadonlyMap<string, string>
}

/**
 * Merge one clone round result into the accumulated state: successful items
 * with a `local_path` add their id and path. Entries are never removed, so a
 * row keeps its badge/path even when a later round fails for it (e.g. an
 * update hitting MERGE_DIVERGED — the repository is still local). Immutable.
 */
export function applyCloneResult(prev: CloneRowState, result: CloneResult): CloneRowState {
  const clonedIds = new Set(prev.clonedIds)
  const clonePaths = new Map(prev.clonePaths)
  for (const item of result.results) {
    if (item.status === 'SUCCEEDED' && item.local_path !== null) {
      clonedIds.add(item.repository_id)
      clonePaths.set(item.repository_id, item.local_path)
    }
  }
  return { clonedIds, clonePaths }
}

/**
 * Ids that FAILED in the given round — the "실패 재시도" selection. §7.3
 * decision 8: retry re-calls the idempotent clone endpoint with only the
 * failed ids. Null (never cloned) yields an empty list.
 */
export function failedIdsOf(result: CloneResult | null): string[] {
  if (result === null) return []
  return result.results.filter((item) => item.status === 'FAILED').map((item) => item.repository_id)
}

/** Summary string `클론 성공 N · 실패 N` (mirrors the sync 요약 convention). */
export function formatCloneSummary(result: CloneResult): string {
  return `클론 성공 ${result.succeeded} · 실패 ${result.failed}`
}

/**
 * Display sort modes for the repositories list (P7-8, ruling R-Y3).
 * - `service`: the service order passthrough (`updated_at_remote DESC
 *   NULLS LAST, full_name ASC` — repositories.py :132-134; the default —
 *   no client re-sorting).
 * - `name`: `full_name` codepoint ascending — a DISPLAY-layer client sort
 *   authorized for this list only (the dashboardHelpers top-5 precedent:
 *   honest display-layer ordering, never a re-invention of the service
 *   order). Codepoint comparison (not `localeCompare`) keeps the order
 *   deterministic and locale-independent; `full_name` is unique, so it is
 *   a total order (no tie-break needed).
 */
export type RepositorySortMode = 'service' | 'name'

/**
 * The sort select options — display vocabulary in Korean (R-Y3: the mode
 * labels are display text, not wire vocabulary; the mode values are
 * client-internal).
 */
export const REPOSITORY_SORT_OPTIONS: readonly {
  value: RepositorySortMode
  label: string
}[] = [
  { value: 'service', label: '서비스 순서' },
  { value: 'name', label: '이름' },
]

/**
 * Sort the repositories list for display (P7-8, R-Y3). `service` mode is
 * the identity (the fetch order IS the render order — passthrough);
 * `name` mode orders by `full_name` codepoint ascending. Always returns a
 * NEW array — the input (the query result) is never reordered in place
 * (the summarizeRepositories immutability convention).
 */
export function sortRepositories(
  items: readonly RepositoryOut[],
  mode: RepositorySortMode,
): RepositoryOut[] {
  const sorted = [...items]
  if (mode === 'name') {
    sorted.sort((a, b) => (a.full_name < b.full_name ? -1 : a.full_name > b.full_name ? 1 : 0))
  }
  return sorted
}