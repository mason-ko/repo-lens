/**
 * Pure helpers for the Dashboard summary (Phase 7-5, ruling R-D1).
 *
 * No aggregate endpoint exists (GET /repositories is the single source), so
 * the summary is derived client-side from the list payload — the honest
 * version. Kept in a separate module from the view so the logic is
 * unit-testable without rendering (the repositoriesHelpers.ts convention).
 */
import type { RepositoryOut, RepositoriesResponse } from '../api/repositories.ts'

/** Client-side dashboard summary derived from the repositories list. */
export interface DashboardSummary {
  /** Total repository count (the rendered list length). */
  total: number
  /** Repositories with a non-null `last_synced_at` (actually synced). */
  synced: number
  /** The 5 most recently synced repositories (sorted, see `recentSyncKey`). */
  recentSyncs: RepositoryOut[]
}

/**
 * The recency sort/display key: `last_synced_at` when synced, otherwise the
 * remote `updated_at` fallback (R-D1 — the ranking key doubles as the
 * displayed date so the list order and the shown date never disagree).
 */
export function recentSyncKey(repo: RepositoryOut): string {
  return repo.last_synced_at ?? repo.updated_at
}

/**
 * Derive the dashboard summary from the list payload: total count, synced
 * count (`last_synced_at != null`), and the top 5 by `recentSyncKey`
 * descending. ISO 8601 strings sort lexicographically (deterministic, no
 * clock); equal keys keep the list order (stable sort). Immutable — the
 * input array is never reordered in place.
 */
export function summarizeRepositories(data: RepositoriesResponse): DashboardSummary {
  const total = data.items.length
  const synced = data.items.filter((repo) => repo.last_synced_at !== null).length
  const recentSyncs = [...data.items]
    .sort((a, b) => recentSyncKey(b).localeCompare(recentSyncKey(a)))
    .slice(0, 5)
  return { total, synced, recentSyncs }
}