/**
 * React Query hooks for the LLM settings (Phase 7-4).
 *
 * Options factories are exported so tests can drive the identical wiring
 * through `QueryObserver` without a DOM (the useRepositories.ts convention
 * — no testing-library/jsdom in the dependency set, and adding one is out
 * of scope). Read-only screen: no mutations, so no invalidation wiring.
 */
import { useQuery } from '@tanstack/react-query'
import { getLlmSettings } from '../api/settings.ts'

/** Single query key for the LLM settings (GET /settings/llm). */
export const settingsQueryKey = ['settings', 'llm'] as const

/** Query options for the LLM settings — used by `useLlmSettings` and tests. */
export function settingsQueryOptions() {
  return {
    queryKey: settingsQueryKey,
    queryFn: getLlmSettings,
  }
}

/** GET /settings/llm query — the four non-secret LLM configuration fields. */
export function useLlmSettings() {
  return useQuery(settingsQueryOptions())
}