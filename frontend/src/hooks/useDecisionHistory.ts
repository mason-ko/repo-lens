/**
 * React Query hooks for the Decision History screen (Phase 7-7, ruling
 * R-X1) — the repository-scoped current-decision + decision-history
 * queries and the append-only record-decision mutation.
 *
 * Query key design (P7-5 계승): `['repositories', repositoryId, 'decisions']`
 * (history) and `['repositories', repositoryId, 'decisions', 'current']`
 * (current) — repository-scoped prefixes extending the `['repositories',
 * id]` key family of useRepositoryDetail.ts. The record mutation invalidates
 * BOTH keys on success (the ruling's 2-key invalidation — the new decision
 * appears in the current panel and the history table after refetch).
 * Options factories are exported for DOM-free `QueryObserver`/
 * `MutationObserver` tests (the useEvidenceExplorer.ts convention).
 *
 * Contract discipline (api/decision.ts — do not drift):
 * - current is the honest 200+null state (no history is a state, not a 404
 *   — "결측은 부정 사실 아님"); it resolves as data.
 * - history keeps the service's `(created_at, id)` ascending order — a
 *   passthrough (정렬 재발명 금지).
 * - the history is append-only: this module exposes the record mutation
 *   only — there is no update/delete mutation to invent (the contract has
 *   no such route; the UI must not offer one either).
 * - an invalid category rejects with the fixed 422 message verbatim
 *   ("invalid final_category" — the submitted value is never reflected).
 */
import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import {
  getCurrentDecision,
  listDecisionHistory,
  recordDecision,
  type DecisionRequest,
} from '../api/decision.ts'

/** Query key for one repository's decision history (GET /repositories/{id}/decisions/history). */
export const decisionsQueryKey = (repositoryId: string) =>
  ['repositories', repositoryId, 'decisions'] as const

/** Query key for one repository's current decision (GET /repositories/{id}/decisions/current). */
export const currentDecisionQueryKey = (repositoryId: string) =>
  ['repositories', repositoryId, 'decisions', 'current'] as const

/**
 * Query options for the decision history — the service order
 * `(created_at, id)` ASC is a passthrough (no client re-sorting; the
 * append-only history order IS the contract).
 */
export function decisionsQueryOptions(repositoryId: string) {
  return {
    queryKey: decisionsQueryKey(repositoryId),
    queryFn: () => listDecisionHistory(repositoryId),
  }
}

/**
 * Query options for the current decision (the most recent valid decision) —
 * no history resolves as data (`decision: null`), not an error.
 */
export function currentDecisionQueryOptions(repositoryId: string) {
  return {
    queryKey: currentDecisionQueryKey(repositoryId),
    queryFn: () => getCurrentDecision(repositoryId),
  }
}

/** GET /repositories/{id}/decisions/history query — the history table. */
export function useDecisionHistory(repositoryId: string) {
  return useQuery(decisionsQueryOptions(repositoryId))
}

/** GET /repositories/{id}/decisions/current query — the current-decision panel. */
export function useCurrentDecision(repositoryId: string) {
  return useQuery(currentDecisionQueryOptions(repositoryId))
}

/**
 * Mutation options for POST /repositories/{id}/decisions (R-X1): the
 * append-only record; on success BOTH decisions keys are invalidated so the
 * new decision appears in the current panel and the history table (the
 * reevaluation/validate mutation conventions). Both invalidations are
 * `exact` — the current key is a prefix extension of the history key, so a
 * non-exact parent invalidation would re-trigger the current refetch
 * (worker decision, recorded in the task report). An invalid category
 * rejects with the fixed 422 message verbatim — the view presents it
 * without reflecting the submitted value.
 */
export function recordDecisionMutationOptions(repositoryId: string, queryClient: QueryClient) {
  return {
    mutationFn: (decision: DecisionRequest) => recordDecision(repositoryId, decision),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: decisionsQueryKey(repositoryId),
        exact: true,
      })
      queryClient.invalidateQueries({
        queryKey: currentDecisionQueryKey(repositoryId),
        exact: true,
      })
    },
  }
}

/**
 * POST /repositories/{id}/decisions mutation; on success the current +
 * history keys are invalidated (refetched). The form state is owned by the
 * page (the DecisionHistoryPage convention — the view is controlled).
 */
export function useRecordDecision(repositoryId: string) {
  const queryClient = useQueryClient()
  return useMutation(recordDecisionMutationOptions(repositoryId, queryClient))
}