/**
 * React Query hooks for the repositories list and sync trigger (Phase 1-4).
 *
 * Options factories are exported so tests can drive the identical wiring
 * through `QueryObserver`/`MutationObserver` without a DOM (no testing-library
 * / jsdom in the dependency set, and adding one is out of scope for this task).
 */
import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import {
  cloneRepositories,
  fetchRepositories,
  syncRepositories,
  type CloneResult,
} from '../api/repositories.ts'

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

/**
 * Mutation options for POST /repositories/clone (§7.3 decision 1 — the list
 * query is NOT invalidated: §7.3 decision 11 keeps GET /repositories
 * unchanged, so per-row clone state lives in clone responses only).
 * `onCloned` receives each round's result so the caller can accumulate the
 * page-lifetime client-side clone state (§7.3 decision 9 — never persisted).
 * Partial failure (200 + per-item FAILED) is a success path, not a
 * request-level error.
 */
export function cloneMutationOptions(onCloned?: (result: CloneResult) => void) {
  return {
    mutationFn: cloneRepositories,
    onSuccess: (result: CloneResult) => {
      onCloned?.(result)
    },
  }
}

/**
 * POST /repositories/clone mutation; `onCloned` accumulates cloned ids and
 * local paths after each round, and the mutation result carries the round
 * summary (`succeeded/failed` + per-item results) for the UI.
 */
export function useCloneRepositories(onCloned?: (result: CloneResult) => void) {
  return useMutation(cloneMutationOptions(onCloned))
}