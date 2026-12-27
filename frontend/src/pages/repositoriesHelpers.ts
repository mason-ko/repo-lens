/**
 * Pure helpers for the repositories list UI (Phase 1-4).
 *
 * Kept in a separate module from the view components so `react/only-export-components`
 * stays clean and the logic is unit-testable without rendering.
 */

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