/**
 * Phase 7-6: evidence client contract tests (ruling R-E1/R-E6 item 1).
 * Pins listRunEvidence's path/query-string surface (defaults = bare path;
 * only defined parameters serialize) and validateEvidence's bodyless POST
 * against the backend router contract (the docstring block ported into
 * evidence.ts — fetch-mock based, mirroring clients.test.ts: no backend,
 * no network). Also pins the opaque 404 discipline (malformed == unknown,
 * fixed messages verbatim).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiBaseUrl } from '../config.ts'
import { ApiRequestError } from './http.ts'
import { listRunEvidence, validateEvidence } from './evidence.ts'
import { jsonResponse, makeEvidence, makeEvidenceValidateResult } from '../test/fixtures.ts'

const RUN_ID = '00000000-0000-4000-8000-00000000000a'
const EVIDENCE_ID = '00000000-0000-4000-8000-0000000000e1'

afterEach(() => {
  vi.unstubAllGlobals()
})

function stubFetch(impl: (url: string, init?: RequestInit) => Response | Promise<Response>) {
  const fetchMock = vi.fn(impl)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('evidence client (P7-6 contract)', () => {
  it('listRunEvidence requests the bare path (default parameters) and parses the envelope', async () => {
    const body = { items: [makeEvidence()], count: 1 }
    const fetchMock = stubFetch((url) => {
      expect(url).toBe(`${apiBaseUrl}/analysis-runs/${RUN_ID}/evidence`)
      return jsonResponse(200, body)
    })

    const result = await listRunEvidence(RUN_ID)

    expect(result).toEqual(body)
    // Bodyless GET — no init object is passed.
    expect(fetchMock.mock.calls[0]?.[1]).toBeUndefined()
  })

  it('listRunEvidence serializes only the defined query parameters (P7-8 filter surface)', async () => {
    const fetchMock = stubFetch(() => jsonResponse(200, { items: [], count: 0 }))

    await listRunEvidence(RUN_ID, { category: 'manifest', source_type: 'FILE', offset: 10, limit: 50 })
    await listRunEvidence(RUN_ID, { category: 'manifest' })

    // Partial queries omit the undefined parameters entirely (no empty
    // `offset=`/`limit=` noise on the wire).
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      `${apiBaseUrl}/analysis-runs/${RUN_ID}/evidence?category=manifest&source_type=FILE&offset=10&limit=50`,
      `${apiBaseUrl}/analysis-runs/${RUN_ID}/evidence?category=manifest`,
    ])
  })

  it('validateEvidence POSTs bodyless to the pinned path and parses the outcome', async () => {
    const outcome = makeEvidenceValidateResult({
      validity_status: 'STALE',
      reason: 'content differs from the issuance hash',
    })
    const fetchMock = stubFetch(() => jsonResponse(200, outcome))

    const result = await validateEvidence(EVIDENCE_ID)

    expect(result).toEqual(outcome)
    expect(fetchMock).toHaveBeenCalledWith(`${apiBaseUrl}/evidence/${EVIDENCE_ID}/validate`, {
      method: 'POST',
    })
  })

  it('maps unknown/malformed ids to the fixed 404 messages verbatim (opaque discipline)', async () => {
    stubFetch((_url, init) =>
      init?.method === 'POST'
        ? jsonResponse(404, { detail: 'evidence not found' })
        : jsonResponse(404, { detail: 'analysis run not found' }),
    )

    let runCaught: unknown
    try {
      await listRunEvidence('not-a-uuid')
    } catch (error) {
      runCaught = error
    }
    expect(runCaught).toBeInstanceOf(ApiRequestError)
    expect((runCaught as ApiRequestError).status).toBe(404)
    expect((runCaught as ApiRequestError).message).toBe('analysis run not found')

    let evidenceCaught: unknown
    try {
      await validateEvidence('not-a-uuid')
    } catch (error) {
      evidenceCaught = error
    }
    expect(evidenceCaught).toBeInstanceOf(ApiRequestError)
    expect((evidenceCaught as ApiRequestError).status).toBe(404)
    expect((evidenceCaught as ApiRequestError).message).toBe('evidence not found')
  })
})