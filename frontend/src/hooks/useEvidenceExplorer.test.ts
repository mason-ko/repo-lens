/**
 * Phase 7-6 (R-E3/R-E5/R-E6 item 3): evidence explorer hook wiring tests.
 *
 * Options factories driven through `QueryObserver`/`MutationObserver` with
 * a fetch mock (the useRepositoryDetail.test.ts convention). Covers the
 * evidence list factory (key design + default-parameter URL + parsing) and
 * the validate mutation (success outcome + list invalidation, and the
 * verbatim 404 rejection — request-level failures only, since every
 * re-check failure mode is a deterministic 200 outcome server-side).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MutationObserver, QueryClient, QueryObserver } from '@tanstack/react-query'
import { apiBaseUrl } from '../config.ts'
import { ApiRequestError } from '../api/http.ts'
import {
  evidenceQueryKey,
  evidenceQueryOptions,
  validateMutationOptions,
} from './useEvidenceExplorer.ts'
import { jsonResponse, makeEvidence, makeEvidenceValidateResult } from '../test/fixtures.ts'

const RUN_ID = '00000000-0000-4000-8000-00000000000a'
const EVIDENCE_ID = '00000000-0000-4000-8000-0000000000e1'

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

describe('evidence read factory (R-E5 key design)', () => {
  it('evidenceQueryOptions fetches GET /analysis-runs/{id}/evidence with default parameters', async () => {
    const body = { items: [makeEvidence()], count: 1 }
    const fetchMock = stubFetch(() => jsonResponse(200, body))
    const client = makeClient()
    const observer = new QueryObserver(client, evidenceQueryOptions(RUN_ID))
    const results: Array<{ isSuccess: boolean; data?: typeof body }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(body)
    expect(evidenceQueryKey(RUN_ID)).toEqual(['analysis-runs', RUN_ID, 'evidence'])
    expect(evidenceQueryOptions(RUN_ID).queryKey).toEqual(['analysis-runs', RUN_ID, 'evidence'])
    // Default parameters — the bare path carries no query string (filters
    // are the P7-8 client surface).
    const call = fetchMock.mock.calls[0] as [string]
    expect(call[0]).toBe(`${apiBaseUrl}/analysis-runs/${RUN_ID}/evidence`)
    unsubscribe()
  })
})

describe('evidenceQueryOptions filter/pagination surface (P7-8 R-Y1.3/R-Y2)', () => {
  it('serializes defined filter parameters verbatim into the URL', async () => {
    const fetchMock = stubFetch(() => jsonResponse(200, { items: [], count: 0 }))
    const client = makeClient()
    const observer = new QueryObserver(
      client,
      evidenceQueryOptions(RUN_ID, { category: 'manifest', source_type: 'MANIFEST' }),
    )
    const unsubscribe = observer.subscribe(() => {})
    await vi.waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(1)
    })
    const call = fetchMock.mock.calls[0] as [string]
    expect(call[0]).toBe(
      `${apiBaseUrl}/analysis-runs/${RUN_ID}/evidence?category=manifest&source_type=MANIFEST`,
    )
    unsubscribe()
  })

  it('serializes the offset (pagination) into the URL and the 4th key element', async () => {
    const fetchMock = stubFetch(() => jsonResponse(200, { items: [], count: 0 }))
    const client = makeClient()
    const options = evidenceQueryOptions(RUN_ID, { offset: 100 })
    expect(options.queryKey).toEqual(['analysis-runs', RUN_ID, 'evidence', { offset: 100 }])
    const observer = new QueryObserver(client, options)
    const unsubscribe = observer.subscribe(() => {})
    await vi.waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(1)
    })
    const call = fetchMock.mock.calls[0] as [string]
    expect(call[0]).toBe(`${apiBaseUrl}/analysis-runs/${RUN_ID}/evidence?offset=100`)
    unsubscribe()
  })

  it('normalizes the 4th key element: defined parameters only, fixed key order', () => {
    // The caller's literal order must not affect the cache identity — the
    // serializer fixes the order (category → source_type → offset → limit)
    // and omits undefined parameters (the defined-only discipline).
    const options = evidenceQueryOptions(RUN_ID, { offset: 200, category: 'git' })
    const keyParams = (options.queryKey as readonly unknown[])[3] as Record<string, unknown>
    expect(Object.keys(keyParams)).toEqual(['category', 'offset'])
    expect(keyParams).toEqual({ category: 'git', offset: 200 })
    // Undefined parameters are absent — not `undefined`-valued keys.
    expect('source_type' in keyParams).toBe(false)
    expect('limit' in keyParams).toBe(false)
  })
})

describe('validateMutationOptions (POST /evidence/{id}/validate)', () => {
  it('returns the outcome and invalidates the evidence list (the transition is reflected)', async () => {
    const outcome = makeEvidenceValidateResult({
      validity_status: 'STALE',
      reason: 'content differs from the issuance hash',
    })
    let listCalls = 0
    stubFetch((_url, init) => {
      if (init?.method === 'POST') return jsonResponse(200, outcome)
      listCalls += 1
      return jsonResponse(200, { items: [makeEvidence()], count: 1 })
    })
    const client = makeClient()
    const queryObserver = new QueryObserver(client, evidenceQueryOptions(RUN_ID))
    const unsubscribeQuery = queryObserver.subscribe(() => {})
    await vi.waitFor(() => {
      expect(listCalls).toBe(1)
    })

    const mutationObserver = new MutationObserver(
      client,
      validateMutationOptions(RUN_ID, client),
    )
    const result = await mutationObserver.mutate(EVIDENCE_ID)

    expect(result).toEqual(outcome)
    // onSuccess invalidated ['analysis-runs', runId, 'evidence'] → refetch.
    await vi.waitFor(() => {
      expect(listCalls).toBe(2)
    })
    unsubscribeQuery()
  })

  it('rejects with the verbatim 404 message for an unknown/malformed evidence id', async () => {
    stubFetch(() => jsonResponse(404, { detail: 'evidence not found' }))
    const client = makeClient()
    const mutationObserver = new MutationObserver(
      client,
      validateMutationOptions(RUN_ID, client),
    )

    let caught: unknown
    try {
      await mutationObserver.mutate('not-a-uuid')
    } catch (error) {
      caught = error
    }

    expect(caught).toBeInstanceOf(ApiRequestError)
    expect((caught as ApiRequestError).status).toBe(404)
    expect((caught as ApiRequestError).message).toBe('evidence not found')
  })

  it('treats every re-check failure mode as a 200 success path (state maintained + reason)', async () => {
    // The deterministic-outcome contract: a not-subject source (e.g.
    // GITHUB_METADATA) re-checks to state maintained + reason — 200, not
    // an error (the view renders it through the status summary line).
    stubFetch(() =>
      jsonResponse(200, {
        evidence_id: EVIDENCE_ID,
        validity_status: 'VALID',
        reason: 're-check not possible: no source path recorded',
      }),
    )
    const client = makeClient()
    const mutationObserver = new MutationObserver(
      client,
      validateMutationOptions(RUN_ID, client),
    )

    const result = await mutationObserver.mutate(EVIDENCE_ID)

    expect(result.validity_status).toBe('VALID')
    expect(result.reason).toBe('re-check not possible: no source path recorded')
  })

  it('invalidation covers the filtered (4-element) keys — the 3-element prefix match (R-Y1.3)', async () => {
    // P7-8: the observed query is the filtered variant (4th key element);
    // the mutation's invalidation stays the unmodified 3-element key —
    // react-query's non-exact prefix match must still refetch it.
    let listCalls = 0
    stubFetch((_url, init) => {
      if (init?.method === 'POST') return jsonResponse(200, makeEvidenceValidateResult())
      listCalls += 1
      return jsonResponse(200, { items: [makeEvidence()], count: 1 })
    })
    const client = makeClient()
    const queryObserver = new QueryObserver(
      client,
      evidenceQueryOptions(RUN_ID, { category: 'manifest', offset: 100 }),
    )
    const unsubscribeQuery = queryObserver.subscribe(() => {})
    await vi.waitFor(() => {
      expect(listCalls).toBe(1)
    })

    const mutationObserver = new MutationObserver(
      client,
      validateMutationOptions(RUN_ID, client),
    )
    await mutationObserver.mutate(EVIDENCE_ID)

    await vi.waitFor(() => {
      expect(listCalls).toBe(2)
    })
    unsubscribeQuery()
  })
})