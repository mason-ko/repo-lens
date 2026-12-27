/**
 * Phase 7-6 (R-E2/R-E5/R-E6 item 2): evaluation review hook wiring tests.
 *
 * No DOM/testing-library in the dependency set, so the options factories
 * are driven directly through `QueryObserver` with a fetch mock (the
 * useRepositoryDetail.test.ts convention). Covers the two read factories
 * (key design + URL pinning + parsing) and the recommendation's 200+null
 * contract state (absence resolves as data, not an error).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { QueryClient, QueryObserver } from '@tanstack/react-query'
import { apiBaseUrl } from '../config.ts'
import {
  evaluationsQueryKey,
  evaluationsQueryOptions,
  recommendationQueryKey,
  recommendationQueryOptions,
} from './useEvaluationReview.ts'
import { jsonResponse, makeEvaluation, makeRecommendation } from '../test/fixtures.ts'

const RUN_ID = '00000000-0000-4000-8000-00000000000a'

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

describe('read factories (R-E5 key design)', () => {
  it('evaluationsQueryOptions fetches GET /analysis-runs/{id}/evaluations on the evaluations key', async () => {
    const body = { items: [makeEvaluation()], count: 1 }
    const fetchMock = stubFetch(() => jsonResponse(200, body))
    const client = makeClient()
    const observer = new QueryObserver(client, evaluationsQueryOptions(RUN_ID))
    const results: Array<{ isSuccess: boolean; data?: typeof body }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(body)
    expect(evaluationsQueryKey(RUN_ID)).toEqual(['analysis-runs', RUN_ID, 'evaluations'])
    expect(evaluationsQueryOptions(RUN_ID).queryKey).toEqual(['analysis-runs', RUN_ID, 'evaluations'])
    const call = fetchMock.mock.calls[0] as [string]
    expect(call[0]).toBe(`${apiBaseUrl}/analysis-runs/${RUN_ID}/evaluations`)
    unsubscribe()
  })

  it('recommendationQueryOptions resolves the 200+null state as data — absence is not an error', async () => {
    let calls = 0
    const fetchMock = stubFetch((url) => {
      expect(url).toBe(`${apiBaseUrl}/analysis-runs/${RUN_ID}/recommendation`)
      calls += 1
      return calls === 1
        ? jsonResponse(200, { recommendation: makeRecommendation() })
        : jsonResponse(200, { recommendation: null })
    })

    // First resolution: the recommendation row.
    const firstClient = makeClient()
    const firstObserver = new QueryObserver(firstClient, recommendationQueryOptions(RUN_ID))
    const firstResults: Array<{ isSuccess: boolean; data?: { recommendation: unknown } }> = []
    const unsubscribeFirst = firstObserver.subscribe((result) => firstResults.push(result))
    await vi.waitFor(() => {
      expect(firstResults.at(-1)?.isSuccess).toBe(true)
    })
    expect(firstResults.at(-1)?.data?.recommendation).not.toBeNull()
    unsubscribeFirst()

    // Second resolution (fresh client): 200+null resolves as success data.
    const secondClient = makeClient()
    const secondObserver = new QueryObserver(secondClient, recommendationQueryOptions(RUN_ID))
    const secondResults: Array<{ isSuccess: boolean; isError: boolean; data?: { recommendation: unknown } }> = []
    const unsubscribeSecond = secondObserver.subscribe((result) => secondResults.push(result))
    await vi.waitFor(() => {
      expect(secondResults.at(-1)?.isSuccess).toBe(true)
    })
    expect(secondResults.at(-1)?.isError).toBe(false)
    expect(secondResults.at(-1)?.data?.recommendation).toBeNull()
    unsubscribeSecond()

    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(recommendationQueryKey(RUN_ID)).toEqual(['analysis-runs', RUN_ID, 'recommendation'])
    expect(recommendationQueryOptions(RUN_ID).queryKey).toEqual(['analysis-runs', RUN_ID, 'recommendation'])
  })
})