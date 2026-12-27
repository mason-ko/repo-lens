/**
 * React Query hooks for the repositories list and sync trigger (Phase 1-4).
 *
 * Options factories are exported so tests can drive the identical wiring
 * through `QueryObserver`/`MutationObserver` without a DOM (no testing-library
 * / jsdom in the dependency set, and adding one is out of scope for this task).
 */
import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { fetchRepositories, syncRepositories } from '../api/repositories.ts'

/** Single query key for the repositories list (GET /repositories). */
export const repositoriesQueryKey = ['repositories'] as const

/** Query options for the repositories list — used by `useRepositories` and tests. */
export function repositoriesQueryOptions() {
  return {
    queryKey: repositoriesQueryKey,
    queryFn: fetchRepositories,
  }
}

/** Mutation options for POST /repositories/sync — invalidates the list on success. */
export function syncMutationOptions(queryClient: QueryClient) {
  return {
    mutationFn: syncRepositories,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: repositoriesQueryKey })
    },
  }
}

/** GET /repositories list query. */
export function useRepositories() {
  return useQuery(repositoriesQueryOptions())
}

/**
 * POST /repositories/sync mutation; on success the repositories query is
 * invalidated (refetched) and the mutation result carries the summary
 * (`fetched/created/updated/unchanged`) for the UI.
 */
export function useSyncRepositories() {
  const queryClient = useQueryClient()
  return useMutation(syncMutationOptions(queryClient))
}