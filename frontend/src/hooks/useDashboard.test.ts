/**
 * Phase 7-5 (R-D1/R-D5): dashboard hook wiring tests.
 *
 * No DOM/testing-library in the dependency set, so the options factory is
 * driven directly through `QueryObserver` with a fetch mock (the
 * useRepositories.test.ts convention). Proves the dashboard shares the
 * Explorer's `['repositories']` query (cache sharing — no aggregate
 * endpoint exists) and resolves the list payload end to end.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { QueryClient, QueryObserver } from '@tanstack/react-query'
import { repositoriesQueryKey } from './useRepositories.ts'
import { dashboardQueryOptions } from './useDashboard.ts'
import { jsonResponse, makeRepository } from '../test/fixtures.ts'

afterEach(() => {
  vi.unstubAllGlobals()
})

/** QueryClient with retries disabled so error paths settle immediately. */
function makeClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
}

describe('useDashboard wiring (GET /repositories via the shared key)', () => {
  it('resolves pending → success with the list payload on the shared key', async () => {
    const listBody = { items: [makeRepository()], count: 1 }
    vi.stubGlobal('fetch', vi.fn(() => jsonResponse(200, listBody)))
    const client = makeClient()
    const observer = new QueryObserver(client, dashboardQueryOptions())
    const results: Array<{ isSuccess: boolean; data?: typeof listBody }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(listBody)
    // R-D5: the dashboard reuses the Explorer key — one cache, one
    // invalidation surface (the sync mutation reaches both screens).
    expect(dashboardQueryOptions().queryKey).toEqual(repositoriesQueryKey)
    expect(repositoriesQueryKey).toEqual(['repositories'])
    unsubscribe()
  })

  it('exposes the list query error when the request fails', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => jsonResponse(502, { detail: { code: 'GITHUB_UNREACHABLE', message: 'down' } })),
    )
    const client = makeClient()
    const observer = new QueryObserver(client, dashboardQueryOptions())
    const results: Array<{ isError: boolean; error?: unknown }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isError).toBe(true)
    })

    // useRepositories.test convention: extract before the cast (no unsafe
    // optional-chaining-then-property pattern).
    const error = results.at(-1)?.error
    expect((error as { code?: string }).code).toBe('GITHUB_UNREACHABLE')
    unsubscribe()
  })
})