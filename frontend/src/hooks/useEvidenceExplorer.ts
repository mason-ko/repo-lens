/**
 * React Query hooks for the Evidence Explorer screen (Phase 7-6, ruling
 * R-E3/R-E5) — the run-scoped evidence list query and the validate
 * re-check mutation.
 *
 * Query key design (P7-5 계승): `['analysis-runs', runId, 'evidence']` —
 * the run-scoped prefix extending the `['analysis-runs', runId]` run-detail
 * key family. The validate mutation invalidates exactly this run's evidence
 * key on success (the re-check's validity transition is reflected on
 * refetch — the reevaluationMutationOptions convention). Options factories
 * are exported for DOM-free `QueryObserver`/`MutationObserver` tests.
 *
 * Every re-check failure mode is a deterministic 200 outcome server-side
 * (state maintained + reason) — only request-level failures (e.g. the 404
 * "evidence not found") reject with the verbatim `ApiRequestError`.
 */
import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { listRunEvidence, validateEvidence } from '../api/evidence.ts'

/** Query key for one run's evidence list (GET /analysis-runs/{id}/evidence). */
export const evidenceQueryKey = (runId: string) => ['analysis-runs', runId, 'evidence'] as const

/**
 * Query options for the run's evidence list — default parameters (limit
 * 100, no filters; the filter UI is P7-8).
 */
export function evidenceQueryOptions(runId: string) {
  return {
    queryKey: evidenceQueryKey(runId),
    queryFn: () => listRunEvidence(runId),
  }
}

/** GET /analysis-runs/{id}/evidence query — the evidence rows. */
export function useRunEvidence(runId: string) {
  return useQuery(evidenceQueryOptions(runId))
}

/**
 * Mutation options for POST /evidence/{id}/validate (R-E3): the bodyless
 * re-check; on success the run's evidence list is invalidated so the
 * post-recheck validity_status is reflected (the re-check outcome itself
 * carries evidence_id + validity_status + reason for the summary line).
 */
export function validateMutationOptions(runId: string, queryClient: QueryClient) {
  return {
    mutationFn: (evidenceId: string) => validateEvidence(evidenceId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: evidenceQueryKey(runId) })
    },
  }
}

/**
 * POST /evidence/{id}/validate mutation; on success the evidence list is
 * invalidated (refetched) and the mutation result carries the deterministic
 * re-check outcome for the `role="status"` summary line.
 */
export function useValidateEvidence(runId: string) {
  const queryClient = useQueryClient()
  return useMutation(validateMutationOptions(runId, queryClient))
}