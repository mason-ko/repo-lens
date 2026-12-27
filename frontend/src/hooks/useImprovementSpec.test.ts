/**
 * Phase 7-7 (R-X2/R-X5): improvement-spec mutation wiring tests.
 *
 * The factory is driven through `MutationObserver` with a fetch mock (the
 * useEvidenceExplorer.test.ts convention). Covers the bodyless POST + the
 * markdown result, and the two verbatim rejection paths — the single
 * fixed 409 refusal message (no cause reflection, no invented
 * refusal-reason distinctions) and the opaque 404 run message.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { MutationObserver, QueryClient } from '@tanstack/react-query'
import { apiBaseUrl } from '../config.ts'
import { ApiRequestError } from '../api/http.ts'
import { specMutationOptions } from './useImprovementSpec.ts'
import { jsonResponse } from '../test/fixtures.ts'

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

describe('specMutationOptions (POST /analysis-runs/{id}/improvement-spec)', () => {
  it('POSTs bodyless and resolves the FR-11 markdown result', async () => {
    const markdown = '# 개선 작업 명세서 — mason/repo-lens\n\n## 개선 목표\n'
    const fetchMock = stubFetch(() => jsonResponse(200, { markdown }))
    const client = makeClient()
    const mutationObserver = new MutationObserver(client, specMutationOptions(RUN_ID))

    const result = await mutationObserver.mutate(undefined)

    expect(result).toEqual({ markdown })
    expect(fetchMock).toHaveBeenCalledWith(`${apiBaseUrl}/analysis-runs/${RUN_ID}/improvement-spec`, {
      method: 'POST',
    })
  })

  it('rejects with the verbatim single fixed 409 message (no cause reflection)', async () => {
    stubFetch(() => jsonResponse(409, { detail: 'improvement spec cannot be generated for this run' }))
    const client = makeClient()
    const mutationObserver = new MutationObserver(client, specMutationOptions(RUN_ID))

    let caught: unknown
    try {
      await mutationObserver.mutate(undefined)
    } catch (error) {
      caught = error
    }

    expect(caught).toBeInstanceOf(ApiRequestError)
    expect((caught as ApiRequestError).status).toBe(409)
    expect((caught as ApiRequestError).message).toBe(
      'improvement spec cannot be generated for this run',
    )
  })

  it('rejects with the opaque 404 run message for an unknown run', async () => {
    stubFetch(() => jsonResponse(404, { detail: 'analysis run not found' }))
    const client = makeClient()
    const mutationObserver = new MutationObserver(client, specMutationOptions(RUN_ID))

    let caught: unknown
    try {
      await mutationObserver.mutate(undefined)
    } catch (error) {
      caught = error
    }

    expect(caught).toBeInstanceOf(ApiRequestError)
    expect((caught as ApiRequestError).status).toBe(404)
    expect((caught as ApiRequestError).message).toBe('analysis run not found')
  })
})