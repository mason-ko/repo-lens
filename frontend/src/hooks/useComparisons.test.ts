/**
 * Phase 8-6 (R-86.2/R-86.6): comparison hook wiring tests.
 *
 * Options factories driven through `QueryObserver`/`MutationObserver` with
 * a fetch mock (the useEvidenceExplorer.test.ts convention). Covers the
 * pair-normalized list key (both selection orders share one cache entry —
 * the backend list is order-agnostic), the caller-order request
 * serialization (a → `repository_a_id`), the disabled idle state (an
 * incomplete or self pair issues NO fetch — the 422 edge is pre-mirrored),
 * the synchronous trigger mutation (envelope resolution + the normalized
 * pair-key invalidation that covers both orders), and the verbatim fixed-
 * message rejections (the never-echo ruling).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MutationObserver, QueryClient, QueryObserver } from '@tanstack/react-query'
import { apiBaseUrl } from '../config.ts'
import { ApiRequestError } from '../api/http.ts'
import {
  comparisonsQueryKey,
  comparisonsQueryOptions,
  triggerComparisonMutationOptions,
} from './useComparisons.ts'
import { jsonResponse, makeComparisonRelation, makeComparisonSkip } from '../test/fixtures.ts'

const REPO_A_ID = '00000000-0000-4000-8000-000000000001'
const REPO_B_ID = '00000000-0000-4000-8000-000000000002'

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

describe('comparisonsQueryKey (pair-normalized — R-86.2 key design)', () => {
  it('sorts the pair — both selection orders share one cache entry', () => {
    expect(comparisonsQueryKey(REPO_A_ID, REPO_B_ID)).toEqual(
      comparisonsQueryKey(REPO_B_ID, REPO_A_ID),
    )
    // The sorted (canonical) order is the key's identity.
    expect([...comparisonsQueryKey(REPO_B_ID, REPO_A_ID)]).toEqual([
      'comparisons',
      REPO_A_ID,
      REPO_B_ID,
    ])
  })
})

describe('comparisonsQueryOptions (GET /comparisons — pair-scoped list)', () => {
  it('fetches the pair list with the caller-order query serialization', async () => {
    const body = { items: [makeComparisonRelation()], count: 1 }
    const fetchMock = stubFetch(() => jsonResponse(200, body))
    const client = makeClient()
    // The caller selects (B, A): the REQUEST keeps the caller order
    // (a → repository_a_id) while the KEY stays pair-normalized.
    const observer = new QueryObserver(client, comparisonsQueryOptions(REPO_B_ID, REPO_A_ID))
    const results: Array<{ isSuccess: boolean; data?: typeof body }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(body)
    const call = fetchMock.mock.calls[0] as [string]
    expect(call[0]).toBe(
      `${apiBaseUrl}/comparisons?repository_a_id=${REPO_B_ID}&repository_b_id=${REPO_A_ID}`,
    )
    unsubscribe()
  })

  it('issues no fetch for an incomplete selection (idle key + enabled false)', async () => {
    const fetchMock = stubFetch(() => jsonResponse(200, { items: [], count: 0 }))
    const options = comparisonsQueryOptions(REPO_A_ID, null)
    expect(options.enabled).toBe(false)
    expect(options.queryKey).toEqual(['comparisons', 'unselected'])

    const client = makeClient()
    const observer = new QueryObserver(client, options)
    const unsubscribe = observer.subscribe(() => {})
    // Let any (incorrectly scheduled) fetch settle.
    await new Promise((resolve) => setTimeout(resolve, 10))
    expect(fetchMock).not.toHaveBeenCalled()
    unsubscribe()
  })

  it('issues no fetch for a self pair (the 422 edge is pre-mirrored in the UI)', async () => {
    const fetchMock = stubFetch(() => jsonResponse(200, { items: [], count: 0 }))
    const options = comparisonsQueryOptions(REPO_A_ID, REPO_A_ID)
    expect(options.enabled).toBe(false)
    expect(options.queryKey).toEqual(['comparisons', 'unselected'])

    const client = makeClient()
    const observer = new QueryObserver(client, options)
    const unsubscribe = observer.subscribe(() => {})
    await new Promise((resolve) => setTimeout(resolve, 10))
    expect(fetchMock).not.toHaveBeenCalled()
    unsubscribe()
  })
})

describe('triggerComparisonMutationOptions (POST /comparisons — synchronous)', () => {
  it('resolves the envelope and invalidates the normalized pair key (both orders)', async () => {
    const body = { relations: [makeComparisonRelation()], skips: [makeComparisonSkip()] }
    let listCalls = 0
    stubFetch((_url, init) => {
      if (init?.method === 'POST') return jsonResponse(200, body)
      listCalls += 1
      return jsonResponse(200, { items: [makeComparisonRelation()], count: 1 })
    })
    const client = makeClient()
    // The observed list uses the SWAPPED order — the pair-normalized key
    // is identical, so the trigger's invalidation must refetch it.
    const queryObserver = new QueryObserver(client, comparisonsQueryOptions(REPO_B_ID, REPO_A_ID))
    const unsubscribeQuery = queryObserver.subscribe(() => {})
    await vi.waitFor(() => {
      expect(listCalls).toBe(1)
    })

    const mutationObserver = new MutationObserver(client, triggerComparisonMutationOptions(client))
    const result = await mutationObserver.mutate({
      repository_a_id: REPO_A_ID,
      repository_b_id: REPO_B_ID,
    })

    expect(result).toEqual(body)
    // onSuccess invalidated the normalized pair key → refetch.
    await vi.waitFor(() => {
      expect(listCalls).toBe(2)
    })
    unsubscribeQuery()
  })

  it('rejects with the fixed messages verbatim (the never-echo ruling)', async () => {
    const client = makeClient()
    const mutationObserver = new MutationObserver(client, triggerComparisonMutationOptions(client))
    const pair = { repository_a_id: REPO_A_ID, repository_b_id: REPO_B_ID }

    stubFetch(() =>
      jsonResponse(409, { detail: 'comparison already exists for the selected repositories' }),
    )
    let caught: unknown
    try {
      await mutationObserver.mutate(pair)
    } catch (error) {
      caught = error
    }
    expect(caught).toBeInstanceOf(ApiRequestError)
    expect((caught as ApiRequestError).status).toBe(409)
    expect((caught as ApiRequestError).message).toBe(
      'comparison already exists for the selected repositories',
    )

    stubFetch(() => jsonResponse(422, { detail: 'comparison requires two distinct repositories' }))
    caught = undefined
    try {
      await mutationObserver.mutate(pair)
    } catch (error) {
      caught = error
    }
    expect((caught as ApiRequestError).message).toBe(
      'comparison requires two distinct repositories',
    )

    stubFetch(() => jsonResponse(502, { detail: 'comparison did not complete' }))
    caught = undefined
    try {
      await mutationObserver.mutate(pair)
    } catch (error) {
      caught = error
    }
    expect((caught as ApiRequestError).status).toBe(502)
    expect((caught as ApiRequestError).message).toBe('comparison did not complete')
  })
})