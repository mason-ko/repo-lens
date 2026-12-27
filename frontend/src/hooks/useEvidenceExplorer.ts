/**
 * React Query hooks for the Evidence Explorer screen (Phase 7-6, ruling
 * R-E3/R-E5; Phase 7-8 filter/pagination extension, ruling R-Y1/R-Y2) —
 * the run-scoped evidence list query and the validate re-check mutation.
 *
 * Query key design (P7-5 계승): `['analysis-runs', runId, 'evidence']` —
 * the run-scoped prefix extending the `['analysis-runs', runId]` run-detail
 * key family. P7-8 (R-Y1.3): when a filter/pagination query is defined, a
 * 4th key element carries the DEFINED parameters only, serialized in a
 * fixed key order (the cache identity follows the server-side query
 * surface — two different parameter sets never share a cache entry). The
 * default call (no query) keeps the P7-6 3-element key, and the validate
 * mutation's invalidation is unchanged: its 3-element key is a prefix of
 * the extended keys, so the non-exact match still covers every filtered
 * variant (pinned by the invalidation test). The validate mutation
 * invalidates exactly this run's evidence key on success (the re-check's
 * validity transition is reflected on refetch — the reevaluationMutationOptions
 * convention). Options factories are exported for DOM-free
 * `QueryObserver`/`MutationObserver` tests.
 *
 * Every re-check failure mode is a deterministic 200 outcome server-side
 * (state maintained + reason) — only request-level failures (e.g. the 404
 * "evidence not found") reject with the verbatim `ApiRequestError`.
 */
import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import {
  listRunEvidence,
  validateEvidence,
  type ListRunEvidenceQuery,
} from '../api/evidence.ts'

/** Query key for one run's evidence list (GET /analysis-runs/{id}/evidence). */
export const evidenceQueryKey = (runId: string) => ['analysis-runs', runId, 'evidence'] as const

/**
 * Stable serialization of the DEFINED query parameters for the 4th key
 * element (R-Y1.3): fixed insertion order (category → source_type →
 * offset → limit), undefined parameters omitted — the same
 * defined-parameters-only discipline as `buildEvidenceQuery`'s URL
 * serialization. Two queries with the same defined parameters produce the
 * same key regardless of the caller's object literal order.
 */
function serializeEvidenceQuery(query: ListRunEvidenceQuery): Record<string, string | number> {
  const params: Record<string, string | number> = {}
  if (query.category !== undefined) params.category = query.category
  if (query.source_type !== undefined) params.source_type = query.source_type
  if (query.offset !== undefined) params.offset = query.offset
  if (query.limit !== undefined) params.limit = query.limit
  return params
}

/**
 * Query options for the run's evidence list. No query → the default
 * parameters (limit 100, no filters) and the P7-6 3-element key; a defined
 * query → the parameters are passed to the API verbatim and mirrored in
 * the 4th key element (defined params only, fixed order — R-Y1.3).
 */
export function evidenceQueryOptions(runId: string, query?: ListRunEvidenceQuery) {
  return {
    queryKey:
      query === undefined
        ? evidenceQueryKey(runId)
        : ([...evidenceQueryKey(runId), serializeEvidenceQuery(query)] as const),
    queryFn: () => listRunEvidence(runId, query),
  }
}

/** GET /analysis-runs/{id}/evidence query — the evidence rows. */
export function useRunEvidence(runId: string, query?: ListRunEvidenceQuery) {
  return useQuery(evidenceQueryOptions(runId, query))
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