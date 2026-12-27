/**
 * Phase 7-4: settings hook wiring tests.
 *
 * No DOM/testing-library in the dependency set (new deps are out of
 * scope), so the options factory the hook uses is driven directly through
 * `QueryObserver` with a fetch mock — the useRepositories.test.ts
 * convention. Proves the pending → success/error states end to end.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { QueryClient, QueryObserver } from '@tanstack/react-query'
import { ApiRequestError } from '../api/http.ts'
import { jsonResponse, makeLlmSettings } from '../test/fixtures.ts'
import { settingsQueryKey, settingsQueryOptions } from './useSettings.ts'

afterEach(() => {
  vi.unstubAllGlobals()
})

/** QueryClient with retries disabled so error paths settle immediately. */
function makeClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
}

describe('useLlmSettings wiring (GET /settings/llm)', () => {
  it('resolves pending → success with the four-field payload', async () => {
    const settings = makeLlmSettings()
    vi.stubGlobal('fetch', vi.fn(() => jsonResponse(200, settings)))
    const client = makeClient()
    const observer = new QueryObserver(client, settingsQueryOptions())
    const results: Array<{ isSuccess: boolean; data?: typeof settings }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(settings)
    unsubscribe()
  })

  it('exposes an ApiRequestError when the settings request fails', async () => {
    vi.stubGlobal('fetch', vi.fn(() => jsonResponse(500, { detail: 'internal error' })))
    const client = makeClient()
    const observer = new QueryObserver(client, settingsQueryOptions())
    const results: Array<{ isError: boolean; error?: unknown }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isError).toBe(true)
    })

    const error = results.at(-1)?.error
    expect(error).toBeInstanceOf(ApiRequestError)
    expect((error as ApiRequestError).status).toBe(500)
    // The string detail passes through verbatim (the Phase 7 convention).
    expect((error as ApiRequestError).message).toBe('internal error')
    expect(settingsQueryKey).toEqual(['settings', 'llm'])
    unsubscribe()
  })
})