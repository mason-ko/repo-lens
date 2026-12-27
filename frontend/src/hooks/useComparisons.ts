/**
 * React Query hooks for the Comparison screen (Phase 8-6, Flow C) — the
 * pair-scoped comparison-list query and the synchronous comparison
 * trigger mutation.
 *
 * Query key design (worker decision, recorded in the task report): the
 * list key is PAIR-NORMALIZED — `['comparisons', ...sortedPair]` — because
 * the backend list is order-agnostic (an a/b swap yields identical rows;
 * the route docstring contract). Both selection orders therefore share one
 * cache entry, and the trigger's invalidation covers both. The idle state
 * (incomplete or self pair selection) keeps a distinct idle key with
 * `enabled: false` — no fetch is issued until a complete distinct pair is
 * selected (the page's client-side selection state; never persisted).
 * The `['repositories']` shared key is untouched (the repository list is
 * consumed through the existing `useRepositories` hook).
 *
 * The trigger mutation is pair-parameterized (the variables carry the
 * selected pair): on success it invalidates exactly the normalized pair
 * key (exact: true — the 3-element key), so the list surface reflects the
 * committed rows on refetch while the trigger envelope (the completed
 * comparison — relations + skips) drives the just-finished presentation
 * (skips exist only in the trigger response). Options factories are
 * exported for DOM-free `QueryObserver`/`MutationObserver` tests (the
 * useEvidenceExplorer.ts convention).
 *
 * Contract discipline (api/comparison.ts — do not drift): the trigger is
 * synchronous (the R-Y4 polling-rejection discipline); every refusal
 * (422 self pair / 409 gate x2 / 409 conflict / 404 repository / 502
 * incomplete) rejects with the fixed message VERBATIM (the never-echo
 * ruling — the submitted values and run ids are never reflected).
 */
import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import {
  listComparisons,
  triggerComparison,
  type ComparisonListResponse,
  type ComparisonTriggerRequest,
  type ComparisonTriggerResponse,
} from '../api/comparison.ts'

/**
 * Query key for one repository pair's comparison list — pair-normalized
 * (the two ids sorted): the backend list is order-agnostic (a/b swap ->
 * identical rows), so both selection orders share one cache entry and one
 * invalidation target.
 */
export const comparisonsQueryKey = (repositoryAId: string, repositoryBId: string) =>
  ['comparisons', ...[repositoryAId, repositoryBId].sort()] as const

/**
 * Idle key while the pair selection is incomplete or self — the query is
 * disabled (no fetch) and the key never collides with a real pair key
 * (a uuid-form id is never the literal 'unselected').
 */
const comparisonsIdleQueryKey = ['comparisons', 'unselected'] as const

/**
 * Placeholder queryFn for the disabled (incomplete/self pair) state —
 * react-query never calls a disabled query's queryFn; the throw is a
 * defensive contract statement, not a reachable path.
 */
function unreachableComparisonQueryFn(): Promise<ComparisonListResponse> {
  throw new Error('comparison list query is disabled without a complete distinct pair')
}

/**
 * Query options for the pair-scoped comparison list. A complete DISTINCT
 * pair -> the normalized pair key + `enabled: true`; an incomplete or self
 * pair -> the idle key + `enabled: false` (no fetch is issued — the UI
 * pre-mirrors the route's self-pair 422 edge before it can be hit).
 */
export function comparisonsQueryOptions(repositoryAId: string | null, repositoryBId: string | null) {
  if (repositoryAId === null || repositoryBId === null || repositoryAId === repositoryBId) {
    return {
      queryKey: comparisonsIdleQueryKey,
      queryFn: unreachableComparisonQueryFn,
      enabled: false,
    }
  }
  return {
    queryKey: comparisonsQueryKey(repositoryAId, repositoryBId),
    queryFn: () => listComparisons(repositoryAId, repositoryBId),
    enabled: true,
  }
}

/** GET /comparisons pair-scoped list query (disabled without a complete distinct pair). */
export function useComparisons(repositoryAId: string | null, repositoryBId: string | null) {
  return useQuery(comparisonsQueryOptions(repositoryAId, repositoryBId))
}

/**
 * Mutation options for POST /comparisons (the synchronous trigger): the
 * variables carry the selected pair; on success the normalized pair key is
 * invalidated (exact — the committed rows appear on refetch). The refusal
 * paths reject with the fixed messages verbatim (never-echo ruling).
 */
export function triggerComparisonMutationOptions(queryClient: QueryClient) {
  return {
    mutationFn: (trigger: ComparisonTriggerRequest) => triggerComparison(trigger),
    onSuccess: (
      _result: ComparisonTriggerResponse,
      trigger: ComparisonTriggerRequest,
    ) => {
      queryClient.invalidateQueries({
        queryKey: comparisonsQueryKey(trigger.repository_a_id, trigger.repository_b_id),
        exact: true,
      })
    },
  }
}

/**
 * POST /comparisons mutation (Flow C trigger). The page owns the pair
 * guard (the trigger button is disabled without a complete distinct
 * pair — the 422 edge is pre-mirrored in the UI) and the pair-keyed
 * trigger-result state (the envelope belongs to the selection it was
 * fired with).
 */
export function useTriggerComparison() {
  const queryClient = useQueryClient()
  return useMutation(triggerComparisonMutationOptions(queryClient))
}