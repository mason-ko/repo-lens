/**
 * React Query hook for the Dashboard summary (Phase 7-5, ruling R-D1).
 *
 * No aggregate endpoint exists (backend is untouched in this frontend wave),
 * so the dashboard derives its summary client-side from the repositories
 * list — the honest version. The query reuses the Explorer's
 * `['repositories']` key/options so the cache is shared across screens and
 * the sync mutation's invalidation reaches both.
 */
import { useQuery } from '@tanstack/react-query'
import { repositoriesQueryOptions } from './useRepositories.ts'

/**
 * Dashboard query options — the shared repositories list query (GET
 * /repositories). Exported for tests (the factory convention); the summary
 * derivation lives in `pages/dashboardHelpers.ts` (pure).
 */
export function dashboardQueryOptions() {
  return repositoriesQueryOptions()
}

/** GET /repositories query backing the dashboard summary (shared key). */
export function useDashboard() {
  return useQuery(dashboardQueryOptions())
}