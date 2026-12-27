/**
 * Phase 1-4: repositories hook wiring tests.
 *
 * No DOM/testing-library in the dependency set (new deps are out of scope),
 * so the same options factories the hooks use are driven directly through
 * `QueryObserver`/`MutationObserver` with a fetch mock. This proves the
 * query states and the sync → invalidate → refetch flow end to end.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MutationObserver, QueryClient, QueryObserver } from '@tanstack/react-query'
import { ApiRequestError } from '../api/repositories.ts'
import { jsonResponse, makeRepository } from '../test/fixtures.ts'
import { repositoriesQueryKey, repositoriesQueryOptions, syncMutationOptions } from './useRepositories.ts'

const repo = makeRepository()
const listBody = { items: [repo], count: 1 }
const syncBody = { fetched: 2, created: 2, updated: 0, unchanged: 0 }

afterEach(() => {
  vi.unstubAllGlobals()
})

/** QueryClient with retries disabled so error paths settle immediately. */
function makeClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
}

function stubFetch(impl: (url: string, init?: RequestInit) => Response | Promise<Response>) {
  const fetchMock = vi.fn(impl)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('useRepositories wiring (GET /repositories)', () => {
  it('resolves pending → success with the contract payload', async () => {
    stubFetch(() => jsonResponse(200, listBody))
    const client = makeClient()
    const observer = new QueryObserver(client, repositoriesQueryOptions())
    const results: Array<{ isSuccess: boolean; data?: typeof listBody }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(listBody)
    unsubscribe()
  })

  it('exposes an ApiRequestError when the list request fails', async () => {
    stubFetch(() => jsonResponse(502, { detail: { code: 'GITHUB_UNREACHABLE', message: 'down' } }))
    const client = makeClient()
    const observer = new QueryObserver(client, repositoriesQueryOptions())
    const results: Array<{ isError: boolean; error?: unknown }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isError).toBe(true)
    })

    const error = results.at(-1)?.error
    expect(error).toBeInstanceOf(ApiRequestError)
    expect((error as ApiRequestError).code).toBe('GITHUB_UNREACHABLE')
    unsubscribe()
  })
})

describe('useSyncRepositories wiring (POST /repositories/sync)', () => {
  it('returns the summary and invalidates the repositories query (refetch)', async () => {
    let listCalls = 0
    stubFetch((_url, init) => {
      if (init?.method === 'POST') return jsonResponse(200, syncBody)
      listCalls += 1
      return jsonResponse(200, listBody)
    })
    const client = makeClient()
    const queryObserver = new QueryObserver(client, repositoriesQueryOptions())
    const unsubscribeQuery = queryObserver.subscribe(() => {})
    await vi.waitFor(() => {
      expect(listCalls).toBe(1)
    })

    const mutationObserver = new MutationObserver(client, syncMutationOptions(client))
    const result = await mutationObserver.mutate(undefined)

    expect(result).toEqual(syncBody)
    // onSuccess invalidated ['repositories'] → the subscribed query refetched.
    await vi.waitFor(() => {
      expect(listCalls).toBe(2)
    })

    unsubscribeQuery()
  })

  it('rejects with the API error so the UI can map it per code', async () => {
    stubFetch(() => jsonResponse(401, { detail: { code: 'AUTH_FAILED', message: 'no token' } }))
    const client = makeClient()
    const mutationObserver = new MutationObserver(client, syncMutationOptions(client))

    let caught: unknown
    try {
      await mutationObserver.mutate(undefined)
    } catch (error) {
      caught = error
    }

    expect(caught).toBeInstanceOf(ApiRequestError)
    expect((caught as ApiRequestError).code).toBe('AUTH_FAILED')
  })

  it('keeps the shared query key stable for invalidation', () => {
    expect(repositoriesQueryKey).toEqual(['repositories'])
  })
})