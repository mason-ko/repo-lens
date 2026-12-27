/**
 * React Query hooks for the Repository Detail screen (Phase 7-5, ruling
 * R-D3/R-D4/R-D5) — the operations hub queries and the re-evaluation
 * trigger mutation.
 *
 * Query key design (R-D5): `['repositories', id]` (detail),
 * `['repositories', id, 'analysis-runs']` (runs), `['analysis-runs', runId]`
 * (run detail), `['analysis-runs', runId, 'facts']` (facts). The runs key is
 * a repository-scoped prefix, so the trigger mutation invalidates exactly
 * this repository's runs list (the new run appears after refetch). Options
 * factories are exported for DOM-free `QueryObserver`/`MutationObserver`
 * tests (the useRepositories.ts convention).
 *
 * The selected-run queries are disabled until a run is selected (page
 * state): `runId === null` yields an inert placeholder key that never
 * fetches — no request is invented before selection (R-D3).
 */
import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import {
  getAnalysisRun,
  getRepository,
  listAnalysisRuns,
  listRunFacts,
} from '../api/analysis.ts'
import { triggerReevaluation } from '../api/reevaluation.ts'

/** Query key for one repository's detail (GET /repositories/{id}). */
export const repositoryDetailQueryKey = (repositoryId: string) =>
  ['repositories', repositoryId] as const

/** Query key for one repository's analysis runs list (repository-scoped prefix). */
export const analysisRunsQueryKey = (repositoryId: string) =>
  ['repositories', repositoryId, 'analysis-runs'] as const

/** Query key for one analysis run's detail (GET /analysis-runs/{id}). */
export const analysisRunQueryKey = (runId: string) => ['analysis-runs', runId] as const

/** Query key for one analysis run's facts (GET /analysis-runs/{id}/facts). */
export const runFactsQueryKey = (runId: string) => ['analysis-runs', runId, 'facts'] as const

/** Query options for the repository detail (RepositoryOut — P1 shape reused). */
export function repositoryDetailQueryOptions(repositoryId: string) {
  return {
    queryKey: repositoryDetailQueryKey(repositoryId),
    queryFn: () => getRepository(repositoryId),
  }
}

/**
 * Query options for the repository's analysis runs list — the service
 * order `(started_at, id)` DESC is a passthrough (no client re-sorting;
 * R-D3 forbids re-inventing the service order).
 */
export function analysisRunsQueryOptions(repositoryId: string) {
  return {
    queryKey: analysisRunsQueryKey(repositoryId),
    queryFn: () => listAnalysisRuns(repositoryId),
  }
}

/**
 * Query options for the selected run's detail. `runId === null` (nothing
 * selected yet) disables the query — the `''` placeholder key never
 * fetches.
 */
export function analysisRunQueryOptions(runId: string | null) {
  return {
    queryKey: analysisRunQueryKey(runId ?? ''),
    queryFn: () => getAnalysisRun(runId ?? ''),
    enabled: runId !== null,
  }
}

/**
 * Query options for the selected run's facts — `(category, fact_key)` ASC
 * service order passthrough. `runId === null` disables the query (same
 * inert-placeholder discipline as `analysisRunQueryOptions`).
 */
export function runFactsQueryOptions(runId: string | null) {
  return {
    queryKey: [...analysisRunQueryKey(runId ?? ''), 'facts'],
    queryFn: () => listRunFacts(runId ?? ''),
    enabled: runId !== null,
  }
}

/** GET /repositories/{id} query — the repository info panel. */
export function useRepositoryDetail(repositoryId: string) {
  return useQuery(repositoryDetailQueryOptions(repositoryId))
}

/** GET /repositories/{id}/analysis-runs query — the runs list. */
export function useAnalysisRuns(repositoryId: string) {
  return useQuery(analysisRunsQueryOptions(repositoryId))
}

/** GET /analysis-runs/{id} query — the selected run's detail panel (disabled until selection). */
export function useSelectedRunDetail(runId: string | null) {
  return useQuery(analysisRunQueryOptions(runId))
}

/** GET /analysis-runs/{id}/facts query — the selected run's facts table (disabled until selection). */
export function useSelectedRunFacts(runId: string | null) {
  return useQuery(runFactsQueryOptions(runId))
}

/**
 * Mutation options for POST /repositories/{id}/reevaluation (R-D4): the
 * synchronous trigger (P3-4 convention), and on success the runs list query
 * is invalidated so the new run appears (a FAILED run arrives as an honest
 * 200 success path — the invalidation covers it like any other run).
 * Gate refusals (409) and pipeline failures (502) reject with the verbatim
 * fixed-message `ApiRequestError` for the view to present.
 */
export function reevaluationMutationOptions(repositoryId: string, queryClient: QueryClient) {
  return {
    mutationFn: () => triggerReevaluation(repositoryId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: analysisRunsQueryKey(repositoryId) })
    },
  }
}

/**
 * POST /repositories/{id}/reevaluation mutation; on success the runs list
 * is invalidated (refetched) and the mutation result carries the completed
 * trigger envelope (run + evaluations_count + recommendation) for the UI.
 */
export function useTriggerReevaluation(repositoryId: string) {
  const queryClient = useQueryClient()
  return useMutation(reevaluationMutationOptions(repositoryId, queryClient))
}