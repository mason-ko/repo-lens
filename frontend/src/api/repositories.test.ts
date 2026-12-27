/**
 * Phase 1-4: repositories API client tests — fetch mock based (no backend,
 * no network). Verifies the pinned contract shapes, error detail mapping
 * (401/429/502) and sync guidance messages.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiBaseUrl } from '../config.ts'
import {
  ApiRequestError,
  cloneRepositories,
  describeCloneError,
  describeSyncError,
  fetchRepositories,
  syncRepositories,
} from './repositories.ts'
import type { CloneResult, RepositoryOut, SyncResult } from './repositories.ts'
import { jsonResponse, makeCloneItem, makeCloneResult, makeFailedCloneItem, makeRepository } from '../test/fixtures.ts'

const repo: RepositoryOut = makeRepository()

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

describe('fetchRepositories (GET /repositories)', () => {
  it('requests the contract URL and parses {"items", "count"}', async () => {
    const fetchMock = stubFetch(() => jsonResponse(200, { items: [repo], count: 1 }))

    const result = await fetchRepositories()

    expect(fetchMock).toHaveBeenCalledWith(`${apiBaseUrl}/repositories`, undefined)
    expect(result.count).toBe(1)
    expect(result.items[0]).toEqual(repo)
  })

  it('parses the empty list shape {"items": [], "count": 0}', async () => {
    stubFetch(() => jsonResponse(200, { items: [], count: 0 }))

    const result = await fetchRepositories()

    expect(result).toEqual({ items: [], count: 0 })
  })

  it('maps a 401 detail body to ApiRequestError AUTH_FAILED', async () => {
    stubFetch(() =>
      jsonResponse(401, { detail: { code: 'AUTH_FAILED', message: 'GITHUB_TOKEN invalid' } }),
    )

    const error = await captureError(fetchRepositories())

    expect(error.status).toBe(401)
    expect(error.code).toBe('AUTH_FAILED')
    expect(error.message).toBe('GITHUB_TOKEN invalid')
    expect(error.retryAfter).toBeNull()
  })

  it('maps a 429 detail body with retry_after', async () => {
    stubFetch(() =>
      jsonResponse(429, { detail: { code: 'RATE_LIMITED', message: 'slow down', retry_after: 42 } }),
    )

    const error = await captureError(fetchRepositories())

    expect(error.status).toBe(429)
    expect(error.code).toBe('RATE_LIMITED')
    expect(error.retryAfter).toBe(42)
  })

  it('maps a 502 detail body to GITHUB_UNREACHABLE', async () => {
    stubFetch(() =>
      jsonResponse(502, { detail: { code: 'GITHUB_UNREACHABLE', message: 'network failure' } }),
    )

    const error = await captureError(fetchRepositories())

    expect(error.status).toBe(502)
    expect(error.code).toBe('GITHUB_UNREACHABLE')
  })

  it('accepts a detail object without the FastAPI wrapper', async () => {
    stubFetch(() => jsonResponse(429, { code: 'RATE_LIMITED', message: 'raw', retry_after: null }))

    const error = await captureError(fetchRepositories())

    expect(error.code).toBe('RATE_LIMITED')
    expect(error.retryAfter).toBeNull()
  })

  it('falls back to status-derived codes when the body is unparseable', async () => {
    stubFetch(() => new Response('<html>boom</html>', { status: 500 }))
    const error500 = await captureError(fetchRepositories())
    expect(error500.code).toBe('HTTP_500')

    vi.unstubAllGlobals()
    stubFetch(() => new Response('unauthorized', { status: 401 }))
    const error401 = await captureError(fetchRepositories())
    expect(error401.code).toBe('AUTH_FAILED')
  })

  it('raises NETWORK_ERROR when fetch itself fails (backend down)', async () => {
    stubFetch(() => Promise.reject(new TypeError('Failed to fetch')))

    const error = await captureError(fetchRepositories())

    expect(error.status).toBe(0)
    expect(error.code).toBe('NETWORK_ERROR')
    expect(error.message).toContain('백엔드')
  })
})

describe('syncRepositories (POST /repositories/sync)', () => {
  it('POSTs to the contract URL and returns the summary counts', async () => {
    const summary: SyncResult = { fetched: 12, created: 3, updated: 5, unchanged: 4 }
    const fetchMock = stubFetch(() => jsonResponse(200, summary))

    const result = await syncRepositories()

    expect(fetchMock).toHaveBeenCalledWith(`${apiBaseUrl}/repositories/sync`, { method: 'POST' })
    expect(result).toEqual(summary)
  })

  it('surfaces sync failures as ApiRequestError', async () => {
    stubFetch(() =>
      jsonResponse(401, { detail: { code: 'AUTH_FAILED', message: 'token missing' } }),
    )

    const error = await captureError(syncRepositories())

    expect(error.code).toBe('AUTH_FAILED')
  })
})

describe('cloneRepositories (POST /repositories/clone)', () => {
  const otherRepo = makeRepository({
    id: '00000000-0000-4000-8000-000000000002',
    full_name: 'mason/other',
  })

  it('POSTs the contract URL with {"repository_ids"} and parses the response', async () => {
    const body: CloneResult = makeCloneResult()
    const fetchMock = stubFetch(() => jsonResponse(200, body))

    const result = await cloneRepositories([repo.id])

    expect(fetchMock).toHaveBeenCalledWith(`${apiBaseUrl}/repositories/clone`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ repository_ids: [repo.id] }),
    })
    expect(result).toEqual(body)
  })

  it('resolves partial failure as 200 + per-item FAILED (no request-level error)', async () => {
    const body = makeCloneResult({
      results: [makeCloneItem(), makeFailedCloneItem({ repository_id: otherRepo.id })],
    })
    stubFetch(() => jsonResponse(200, body))

    const result = await cloneRepositories([repo.id, otherRepo.id])

    expect(result.succeeded).toBe(1)
    expect(result.failed).toBe(1)
    expect(result.results[1].status).toBe('FAILED')
    expect(result.results[1].local_path).toBeNull()
    expect(result.results[1].error?.code).toBe('NETWORK')
    expect(result.results[1].error?.retryable).toBe(true)
  })

  it('normalizes request-level non-2xx (FastAPI validation array detail) via ApiRequestError', async () => {
    stubFetch(() => jsonResponse(422, { detail: [{ msg: 'field required' }] }))

    const error = await captureError(cloneRepositories([repo.id]))

    expect(error.status).toBe(422)
    expect(error.code).toBe('HTTP_422')
    expect(error.message).toBe('요청 실패 (HTTP 422)')
  })

  it('raises NETWORK_ERROR when fetch itself fails (backend down)', async () => {
    stubFetch(() => Promise.reject(new TypeError('Failed to fetch')))

    const error = await captureError(cloneRepositories([repo.id]))

    expect(error.status).toBe(0)
    expect(error.code).toBe('NETWORK_ERROR')
  })
})

describe('describeCloneError', () => {
  it('passes through the normalized message for request-level failures', () => {
    const message = describeCloneError(
      new ApiRequestError(0, 'NETWORK_ERROR', '백엔드 서버에 연결할 수 없습니다', null),
    )
    expect(message).toContain('백엔드')
  })

  it('falls back to a generic message when the error carries none', () => {
    expect(describeCloneError(new ApiRequestError(500, 'HTTP_500', '', null))).toContain('클론 중')
  })

  it('handles non-ApiRequestError values', () => {
    expect(describeCloneError('boom')).toContain('알 수 없는')
    expect(describeCloneError(null)).toContain('알 수 없는')
  })
})

describe('describeSyncError', () => {
  it('guides token configuration for AUTH_FAILED without handling tokens', () => {
    const message = describeSyncError(
      new ApiRequestError(401, 'AUTH_FAILED', 'github 401', null),
    )
    expect(message).toContain('GITHUB_TOKEN')
    expect(message).toContain('확인')
  })

  it('includes retry_after seconds for RATE_LIMITED', () => {
    const message = describeSyncError(
      new ApiRequestError(429, 'RATE_LIMITED', 'rate limited', 90),
    )
    expect(message).toContain('한도')
    expect(message).toContain('90초')
  })

  it('falls back to a generic wait message when retry_after is absent', () => {
    const message = describeSyncError(new ApiRequestError(429, 'RATE_LIMITED', 'rate limited', null))
    expect(message).toContain('잠시 후')
  })

  it('explains connectivity for GITHUB_UNREACHABLE', () => {
    const message = describeSyncError(
      new ApiRequestError(502, 'GITHUB_UNREACHABLE', 'upstream down', null),
    )
    expect(message).toContain('연결할 수 없습니다')
  })

  it('passes through the backend message for unknown codes', () => {
    const message = describeSyncError(new ApiRequestError(500, 'HTTP_500', '서버 오류', null))
    expect(message).toBe('서버 오류')
  })

  it('handles non-ApiRequestError values', () => {
    expect(describeSyncError('boom')).toContain('알 수 없는')
    expect(describeSyncError(null)).toContain('알 수 없는')
  })
})