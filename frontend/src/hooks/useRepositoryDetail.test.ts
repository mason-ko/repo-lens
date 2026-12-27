/**
 * Phase 7-5 (R-D3/R-D4/R-D5): repository detail hook wiring tests.
 *
 * No DOM/testing-library in the dependency set, so the options factories
 * are driven directly through `QueryObserver`/`MutationObserver` with a
 * fetch mock (the useRepositories.test.ts convention). Covers the four read
 * factories (detail/runs/run/facts — R-D5 key design + URL pinning), the
 * disabled-until-selection gate, and the re-evaluation trigger mutation
 * (success invalidation + 409 verbatim + 502 + FAILED-run 200 success path).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MutationObserver, QueryClient, QueryObserver } from '@tanstack/react-query'
import { apiBaseUrl } from '../config.ts'
import { ApiRequestError } from '../api/http.ts'
import {
  jsonResponse,
  makeAnalysisRun,
  makeRecommendation,
  makeRepository,
  makeRunFact,
} from '../test/fixtures.ts'
import {
  analysisRunQueryOptions,
  analysisRunsQueryKey,
  analysisRunsQueryOptions,
  reevaluationMutationOptions,
  repositoryDetailQueryKey,
  repositoryDetailQueryOptions,
  runFactsQueryOptions,
} from './useRepositoryDetail.ts'

const repo = makeRepository()
const run = makeAnalysisRun()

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

describe('read factories (R-D5 key design)', () => {
  it('repositoryDetailQueryOptions fetches GET /repositories/{id} on the detail key', async () => {
    stubFetch(() => jsonResponse(200, repo))
    const client = makeClient()
    const observer = new QueryObserver(client, repositoryDetailQueryOptions(repo.id))
    const results: Array<{ isSuccess: boolean; data?: typeof repo }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(repo)
    expect(repositoryDetailQueryOptions(repo.id).queryKey).toEqual(['repositories', repo.id])
    expect(repositoryDetailQueryKey(repo.id)).toEqual(['repositories', repo.id])
    unsubscribe()
  })

  it('analysisRunsQueryOptions fetches the runs list on the repository-scoped key', async () => {
    const runsBody = { items: [run], count: 1 }
    const fetchMock = stubFetch(() => jsonResponse(200, runsBody))
    const client = makeClient()
    const observer = new QueryObserver(client, analysisRunsQueryOptions(repo.id))
    const results: Array<{ isSuccess: boolean; data?: typeof runsBody }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(runsBody)
    expect(analysisRunsQueryKey(repo.id)).toEqual(['repositories', repo.id, 'analysis-runs'])
    const call = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(call[0]).toBe(`${apiBaseUrl}/repositories/${repo.id}/analysis-runs`)
    unsubscribe()
  })

  it('analysisRunQueryOptions fetches GET /analysis-runs/{id} on the run key', async () => {
    stubFetch(() => jsonResponse(200, run))
    const client = makeClient()
    const observer = new QueryObserver(client, analysisRunQueryOptions(run.id))
    const results: Array<{ isSuccess: boolean; data?: typeof run }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(run)
    expect(analysisRunQueryOptions(run.id).queryKey).toEqual(['analysis-runs', run.id])
    unsubscribe()
  })

  it('runFactsQueryOptions fetches GET /analysis-runs/{id}/facts on the facts key', async () => {
    const factsBody = { items: [makeRunFact()], count: 1 }
    const fetchMock = stubFetch(() => jsonResponse(200, factsBody))
    const client = makeClient()
    const observer = new QueryObserver(client, runFactsQueryOptions(run.id))
    const results: Array<{ isSuccess: boolean; data?: typeof factsBody }> = []
    const unsubscribe = observer.subscribe((result) => results.push(result))

    await vi.waitFor(() => {
      expect(results.at(-1)?.isSuccess).toBe(true)
    })

    expect(results.at(-1)?.data).toEqual(factsBody)
    expect(runFactsQueryOptions(run.id).queryKey).toEqual(['analysis-runs', run.id, 'facts'])
    const call = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(call[0]).toBe(`${apiBaseUrl}/analysis-runs/${run.id}/facts`)
    unsubscribe()
  })

  it('keeps the selected-run queries disabled until a run is selected (no fetch invented)', async () => {
    const fetchMock = stubFetch(() => jsonResponse(200, { items: [], count: 0 }))
    const client = makeClient()
    const runObserver = new QueryObserver(client, analysisRunQueryOptions(null))
    const factsObserver = new QueryObserver(client, runFactsQueryOptions(null))
    // Simulate the page mounting both hooks while nothing is selected.
    const unsubscribeRun = runObserver.subscribe(() => {})
    const unsubscribeFacts = factsObserver.subscribe(() => {})
    // Give any (erroneously) scheduled fetch a chance to fire.
    await new Promise((resolve) => setTimeout(resolve, 50))

    // Neither factory fetched: the placeholder keys never fire a request.
    expect(fetchMock).not.toHaveBeenCalled()
    expect(runObserver.getCurrentResult().fetchStatus).toBe('idle')
    expect(factsObserver.getCurrentResult().fetchStatus).toBe('idle')
    expect(analysisRunQueryOptions(null).enabled).toBe(false)
    expect(runFactsQueryOptions(null).enabled).toBe(false)
    unsubscribeRun()
    unsubscribeFacts()
  })
})

describe('reevaluationMutationOptions (POST /repositories/{id}/reevaluation)', () => {
  it('returns the trigger envelope and invalidates the runs list (the new run appears)', async () => {
    let runsCalls = 0
    const body = {
      run: makeAnalysisRun({ status: 'SUCCEEDED' }),
      evaluations_count: 2,
      recommendation: makeRecommendation(),
    }
    stubFetch((_url, init) => {
      if (init?.method === 'POST') return jsonResponse(200, body)
      runsCalls += 1
      return jsonResponse(200, { items: [body.run], count: 1 })
    })
    const client = makeClient()
    const queryObserver = new QueryObserver(client, analysisRunsQueryOptions(repo.id))
    const unsubscribeQuery = queryObserver.subscribe(() => {})
    await vi.waitFor(() => {
      expect(runsCalls).toBe(1)
    })

    const mutationObserver = new MutationObserver(
      client,
      reevaluationMutationOptions(repo.id, client),
    )
    const result = await mutationObserver.mutate(undefined)

    expect(result).toEqual(body)
    // onSuccess invalidated ['repositories', id, 'analysis-runs'] → refetch.
    await vi.waitFor(() => {
      expect(runsCalls).toBe(2)
    })
    unsubscribeQuery()
  })

  it('rejects with the verbatim 409 gate message (R5 convergence gate)', async () => {
    stubFetch(() =>
      jsonResponse(409, { detail: 'reevaluation requires llm evaluation to be enabled' }),
    )
    const client = makeClient()
    const mutationObserver = new MutationObserver(
      client,
      reevaluationMutationOptions(repo.id, client),
    )

    let caught: unknown
    try {
      await mutationObserver.mutate(undefined)
    } catch (error) {
      caught = error
    }

    expect(caught).toBeInstanceOf(ApiRequestError)
    expect((caught as ApiRequestError).status).toBe(409)
    expect((caught as ApiRequestError).message).toBe(
      'reevaluation requires llm evaluation to be enabled',
    )
  })

  it('rejects with the fixed 502 message (pipeline/synthesis failure)', async () => {
    stubFetch(() => jsonResponse(502, { detail: 'reevaluation did not complete' }))
    const client = makeClient()
    const mutationObserver = new MutationObserver(
      client,
      reevaluationMutationOptions(repo.id, client),
    )

    let caught: unknown
    try {
      await mutationObserver.mutate(undefined)
    } catch (error) {
      caught = error
    }

    expect(caught).toBeInstanceOf(ApiRequestError)
    expect((caught as ApiRequestError).status).toBe(502)
    expect((caught as ApiRequestError).message).toBe('reevaluation did not complete')
  })

  it('treats a FAILED run (200) as a success path — an honest state, not an error', async () => {
    const failedRun = makeAnalysisRun({ status: 'FAILED', error_summary: 'analyzer crashed' })
    const body = { run: failedRun, evaluations_count: 0, recommendation: null }
    stubFetch(() => jsonResponse(200, body))
    const client = makeClient()
    const mutationObserver = new MutationObserver(
      client,
      reevaluationMutationOptions(repo.id, client),
    )

    const result = await mutationObserver.mutate(undefined)

    expect(result).toEqual(body)
    expect(result.run.status).toBe('FAILED')
    expect(result.recommendation).toBeNull()
  })
})