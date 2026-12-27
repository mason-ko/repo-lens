/**
 * Phase 7-7 (R-X1/R-X5 item 2): decision history hook wiring tests.
 *
 * No DOM/testing-library in the dependency set, so the options factories
 * are driven directly through `QueryObserver`/`MutationObserver` with a
 * fetch mock (the useEvidenceExplorer.test.ts convention). Covers the two
 * read factories (key design + URL pinning + the honest 200+null current
 * state + the ASC history passthrough) and the record mutation (body +
 * BOTH-key invalidation + the verbatim 422 rejection — the submitted
 * value is never reflected).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MutationObserver, QueryClient, QueryObserver } from '@tanstack/react-query'
import { apiBaseUrl } from '../config.ts'
import { ApiRequestError } from '../api/http.ts'
import type { DecisionRequest } from '../api/decision.ts'
import {
  currentDecisionQueryKey,
  currentDecisionQueryOptions,
  decisionsQueryKey,
  decisionsQueryOptions,
  recordDecisionMutationOptions,
} from './useDecisionHistory.ts'
import { jsonResponse, makeDecision } from '../test/fixtures.ts'

const REPO_ID = '00000000-0000-4000-8000-000000000001'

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

describe('read factories (R-X1 key design)', () => {
  it('decisionsQueryOptions fetches GET /repositories/{id}/decisions/history — ASC passthrough', async () => {
    // The service order is (created_at, id) ASC — the client renders the
    // envelope order verbatim (no re-sorting; oldest fixture row first).
    const oldest = makeDecision({ id: '00000000-0000-4000-8000-0000000000d1', created_at: '2026-12-20T09:00:00Z' })
    const newest = makeDecision({ id: '00000000-0000-4000-8000-0000000000d2', created_at: '2026-12-25T09:00:00Z' })
    const body = { items: [oldest, newest], count: 2 }
    const fetchMock = stubFetch(() => jsonResponse(200, body))
    const client = makeClient()
    const observer = new QueryObserver(client, decisionsQueryOptions(REPO_ID))
    const results: Array<{ isSuccess: boolean; data?: typeof body }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(body)
    expect(decisionsQueryKey(REPO_ID)).toEqual(['repositories', REPO_ID, 'decisions'])
    expect(decisionsQueryOptions(REPO_ID).queryKey).toEqual(['repositories', REPO_ID, 'decisions'])
    const call = fetchMock.mock.calls[0] as [string]
    expect(call[0]).toBe(`${apiBaseUrl}/repositories/${REPO_ID}/decisions/history`)
    unsubscribe()
  })

  it('currentDecisionQueryOptions resolves the 200+null state as data — absence is not an error', async () => {
    stubFetch((url) => {
      expect(url).toBe(`${apiBaseUrl}/repositories/${REPO_ID}/decisions/current`)
      return jsonResponse(200, { decision: null })
    })
    const client = makeClient()
    const observer = new QueryObserver(client, currentDecisionQueryOptions(REPO_ID))
    const results: Array<{ isSuccess: boolean; isError: boolean; data?: { decision: unknown } }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.isError).toBe(false)
    expect(results.at(-1)?.data?.decision).toBeNull()
    expect(currentDecisionQueryKey(REPO_ID)).toEqual(['repositories', REPO_ID, 'decisions', 'current'])
    expect(currentDecisionQueryOptions(REPO_ID).queryKey).toEqual([
      'repositories',
      REPO_ID,
      'decisions',
      'current',
    ])
    unsubscribe()
  })
})

describe('recordDecisionMutationOptions (POST /repositories/{id}/decisions)', () => {
  it('POSTs the decision body and invalidates BOTH the history and current keys', async () => {
    const recorded = makeDecision({ final_category: 'IMPROVE', decision_reason: '문서 보강 필요' })
    let historyCalls = 0
    let currentCalls = 0
    const fetchMock = stubFetch((url, init) => {
      if (init?.method === 'POST') return jsonResponse(200, recorded)
      if (url === `${apiBaseUrl}/repositories/${REPO_ID}/decisions/history`) {
        historyCalls += 1
        return jsonResponse(200, { items: [makeDecision()], count: 1 })
      }
      if (url === `${apiBaseUrl}/repositories/${REPO_ID}/decisions/current`) {
        currentCalls += 1
        return jsonResponse(200, { decision: makeDecision() })
      }
      throw new Error(`unexpected URL: ${url}`)
    })
    const client = makeClient()

    // Observe both keys so the invalidation is observable as refetches.
    const historyObserver = new QueryObserver(client, decisionsQueryOptions(REPO_ID))
    const unsubscribeHistory = historyObserver.subscribe(() => {})
    const currentObserver = new QueryObserver(client, currentDecisionQueryOptions(REPO_ID))
    const unsubscribeCurrent = currentObserver.subscribe(() => {})
    await vi.waitFor(() => {
      expect(historyCalls).toBe(1)
      expect(currentCalls).toBe(1)
    })

    const request: DecisionRequest = {
      final_category: 'IMPROVE',
      recommendation_id: null,
      decision_reason: '문서 보강 필요',
    }
    const mutationObserver = new MutationObserver(
      client,
      recordDecisionMutationOptions(REPO_ID, client),
    )
    const result = await mutationObserver.mutate(request)

    expect(result).toEqual(recorded)
    const postCall = fetchMock.mock.calls.find(([_url, init]) => init?.method === 'POST')
    expect(postCall?.[0]).toBe(`${apiBaseUrl}/repositories/${REPO_ID}/decisions`)
    expect(JSON.parse(String(postCall?.[1]?.body))).toEqual(request)
    // onSuccess invalidated both keys (exact — the current key is a prefix
    // extension of the history key, so each invalidation refetches exactly
    // its own query once).
    await vi.waitFor(() => {
      expect(historyCalls).toBe(2)
      expect(currentCalls).toBe(2)
    })
    unsubscribeHistory()
    unsubscribeCurrent()
  })

  it('rejects with the verbatim 422 fixed message — the submitted value is never reflected', async () => {
    stubFetch(() => jsonResponse(422, { detail: 'invalid final_category' }))
    const client = makeClient()
    const mutationObserver = new MutationObserver(
      client,
      recordDecisionMutationOptions(REPO_ID, client),
    )

    let caught: unknown
    try {
      await mutationObserver.mutate({
        final_category: 'NOT_A_CATEGORY',
        recommendation_id: null,
        decision_reason: null,
      })
    } catch (error) {
      caught = error
    }

    expect(caught).toBeInstanceOf(ApiRequestError)
    expect((caught as ApiRequestError).status).toBe(422)
    // The fixed message verbatim; the invalid input value is absent
    // (the value-reflection ban — the drift-defense display contract).
    expect((caught as ApiRequestError).message).toBe('invalid final_category')
    expect((caught as ApiRequestError).message).not.toContain('NOT_A_CATEGORY')
  })
})