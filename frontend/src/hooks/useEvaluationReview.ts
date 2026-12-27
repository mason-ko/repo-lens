/**
 * React Query hooks for the Evaluation Review screen (Phase 7-6, ruling
 * R-E2/R-E5) — the run-scoped evaluations list + recommendation queries.
 *
 * Query key design (P7-5 계승): `['analysis-runs', runId, 'evaluations']`
 * and `['analysis-runs', runId, 'recommendation']` — run-scoped prefixes
 * extending the `['analysis-runs', runId]` run-detail key family (the
 * useRepositoryDetail.ts convention). Options factories are exported for
 * DOM-free `QueryObserver` tests.
 *
 * The recommendation query resolves the 200+null contract state as data
 * (`{recommendation: null}`) — absence is a state, not an error ("결측은
 * 부정 사실 아님"; the view renders the honest "추천 미생성" presentation).
 * The evaluations list keeps the service's `(created_at, id)` order — no
 * client re-sorting (R-E2 재발명 금지).
 */
import { useQuery } from '@tanstack/react-query'
import { getRecommendation, listEvaluations } from '../api/evaluation.ts'

/** Query key for one run's evaluations list (GET /analysis-runs/{id}/evaluations). */
export const evaluationsQueryKey = (runId: string) =>
  ['analysis-runs', runId, 'evaluations'] as const

/** Query key for one run's recommendation (GET /analysis-runs/{id}/recommendation). */
export const recommendationQueryKey = (runId: string) =>
  ['analysis-runs', runId, 'recommendation'] as const

/**
 * Query options for the run's evaluations list — the service order
 * `(created_at, id)` ASC is a passthrough (no client re-sorting).
 */
export function evaluationsQueryOptions(runId: string) {
  return {
    queryKey: evaluationsQueryKey(runId),
    queryFn: () => listEvaluations(runId),
  }
}

/**
 * Query options for the run's recommendation — the 200+null state is
 * resolved data (`recommendation: null`), not an error.
 */
export function recommendationQueryOptions(runId: string) {
  return {
    queryKey: recommendationQueryKey(runId),
    queryFn: () => getRecommendation(runId),
  }
}

/** GET /analysis-runs/{id}/evaluations query — the evaluation rows. */
export function useEvaluations(runId: string) {
  return useQuery(evaluationsQueryOptions(runId))
}

/** GET /analysis-runs/{id}/recommendation query — the recommendation panel. */
export function useRecommendation(runId: string) {
  return useQuery(recommendationQueryOptions(runId))
}