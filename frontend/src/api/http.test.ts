/**
 * Phase 7-4: shared HTTP plumbing tests (api/http.ts — extracted from
 * repositories.ts, ruling R-F1). Pins the error-detail conventions at the
 * plumbing level: plain-string detail (the Phase 7 fixed messages) passes
 * through verbatim as the message with the status-derived fallback code,
 * the object detail path (the P1 sync/clone vocabulary) is unchanged, and
 * the network/fallback normalization is preserved.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { getAnalysisRun } from './analysis.ts'
import { triggerReevaluation } from './reevaluation.ts'
import { cloneRepositories, syncRepositories } from './repositories.ts'
import { getLlmSettings } from './settings.ts'
import { ApiRequestError } from './http.ts'
import { jsonResponse } from '../test/fixtures.ts'

afterEach(() => {
  vi.unstubAllGlobals()
})

function stubFetch(impl: (url: string, init?: RequestInit) => Promise<Response> | Response) {
  const fetchMock = vi.fn(impl)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

async function captureError(promise: Promise<unknown>): Promise<ApiRequestError> {
  try {
    await promise
  } catch (error) {
    expect(error).toBeInstanceOf(ApiRequestError)
    return error as ApiRequestError
  }
  throw new Error('expected the request to reject')
}

describe('parseErrorDetail via request — plain-string detail (Phase 7 fixed messages)', () => {
  it('uses a string detail verbatim as the message with the fallback code', async () => {
    stubFetch(() => jsonResponse(404, { detail: 'repository not found' }))
    const notFound = await captureError(getAnalysisRun('00000000-0000-4000-8000-00000000000a'))
    expect(notFound.status).toBe(404)
    expect(notFound.message).toBe('repository not found')
    expect(notFound.code).toBe('HTTP_404')
    expect(notFound.retryAfter).toBeNull()

    // The R5 gate refusal shape (409 fixed message) follows the same path.
    stubFetch(() => jsonResponse(409, { detail: 'reevaluation requires llm evaluation to be enabled' }))
    const gated = await captureError(triggerReevaluation('00000000-0000-4000-8000-000000000001'))
    expect(gated.status).toBe(409)
    expect(gated.message).toBe('reevaluation requires llm evaluation to be enabled')
    expect(gated.code).toBe('HTTP_409')
  })
})

describe('parseErrorDetail via request — object detail unchanged (P1 sync/clone regression)', () => {
  it('keeps the object-detail vocabulary and the non-detail array fallback', async () => {
    stubFetch(() => jsonResponse(401, { detail: { code: 'AUTH_FAILED', message: 'token missing' } }))
    const syncError = await captureError(syncRepositories())
    expect(syncError.code).toBe('AUTH_FAILED')
    expect(syncError.message).toBe('token missing')

    // A FastAPI validation array detail is not an object detail: the
    // generic message + status fallback are unchanged (P1 behavior).
    stubFetch(() => jsonResponse(422, { detail: [{ msg: 'field required' }] }))
    const cloneError = await captureError(cloneRepositories(['00000000-0000-4000-8000-000000000001']))
    expect(cloneError.code).toBe('HTTP_422')
    expect(cloneError.message).toBe('요청 실패 (HTTP 422)')
  })
})

describe('request normalization', () => {
  it('raises status 0 + NETWORK_ERROR when fetch itself fails (backend down)', async () => {
    stubFetch(() => Promise.reject(new TypeError('Failed to fetch')))

    const error = await captureError(getLlmSettings())

    expect(error.status).toBe(0)
    expect(error.code).toBe('NETWORK_ERROR')
    expect(error.message).toContain('백엔드')
  })

  it('falls back to the status-derived code and generic message for unparseable bodies', async () => {
    stubFetch(() => new Response('<html>boom</html>', { status: 500 }))

    const error = await captureError(getLlmSettings())

    expect(error.code).toBe('HTTP_500')
    expect(error.message).toBe('요청 실패 (HTTP 500)')
    expect(error.retryAfter).toBeNull()
  })

  it('parses retry_after from an object detail', async () => {
    stubFetch(() =>
      jsonResponse(429, { detail: { code: 'RATE_LIMITED', message: 'slow down', retry_after: 42 } }),
    )

    const error = await captureError(syncRepositories())

    expect(error.code).toBe('RATE_LIMITED')
    expect(error.retryAfter).toBe(42)
  })
})