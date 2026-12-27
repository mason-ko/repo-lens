// @vitest-environment jsdom
/**
 * Evidence pagination integration (Phase 7-8, R-Y1/R-Y2 — :192): the
 * server-side filter parameter wiring and prev/next offset stepping
 * through the REAL EvidenceExplorerPage, plus the runId-change offset
 * reset with filter persistence (R-Y1.4/R-Y2.3) through an actual
 * client-side navigation — the route param change does not remount the
 * page (the same route element is reused), so the reset is effect-driven;
 * this test is the end-to-end pin for that ruling.
 *
 * Infrastructure per the R-Y5 rulings: per-file docblock jsdom
 * environment, fresh QueryClient per test (retry: false), MemoryRouter +
 * the real route pattern + the real Page component, per-file stubFetch,
 * fixtures.ts builders. The SAME two-item page fixture (count 250)
 * serves both runs — this test pins parameter/reset WIRING, not
 * run-scoped data coherence (the hook unit tests own that); the large
 * count makes the boundary/range arithmetic observable without 250
 * fixtures (2 items → range 1–2; after stepping → 101–102).
 */
import { useEffect } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useNavigate, type NavigateFunction } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { jsonResponse, makeEvidence } from '../test/fixtures.ts'
import EvidenceExplorerPage from '../pages/EvidenceExplorerPage.tsx'

const RUN_A = '00000000-0000-4000-8000-00000000000a'
const RUN_B = '00000000-0000-4000-8000-00000000000b'

/** Captures the router's navigate() for the runId-change step (the
 * component under test reuses the same route element — no remount).
 * The capture happens in an effect (the render-time reassignment of the
 * module-level variable would trip react/globals). */
let navigateRef: NavigateFunction | null = null
function NavigateCapture() {
  const navigate = useNavigate()
  useEffect(() => {
    navigateRef = navigate
  }, [navigate])
  return null
}

function makeClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
}

/** Records every fetch URL; serves the same fixed evidence page. */
function stubEvidenceFetch(): string[] {
  const urls: string[] = []
  const fetchMock = vi.fn((url: string) => {
    urls.push(url)
    return jsonResponse(200, {
      items: [
        makeEvidence(),
        makeEvidence({ id: '00000000-0000-4000-8000-0000000000e2' }),
      ],
      count: 250,
    })
  })
  vi.stubGlobal('fetch', fetchMock)
  return urls
}

function renderPage(runId: string) {
  return render(
    <QueryClientProvider client={makeClient()}>
      <MemoryRouter initialEntries={[`/analysis-runs/${runId}/evidence`]}>
        <NavigateCapture />
        <Routes>
          <Route path="/analysis-runs/:runId/evidence" element={<EvidenceExplorerPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  navigateRef = null
  vi.unstubAllGlobals()
})

describe('Evidence Explorer — filters + pagination wiring (:192)', () => {
  it('steps the offset server-side and resets it on runId change (filters persist)', async () => {
    const urls = stubEvidenceFetch()

    renderPage(RUN_A)
    // First page of the (fixed) 250-count ledger: honest range 1–2.
    await screen.findByText('전체 250건 중 1–2 표시')
    // Prev is disabled at offset 0 (the boundary discipline — the plain
    // DOM property; no jest-dom in the devDeps, per the R-Y5 ruling).
    expect((screen.getByRole('button', { name: '이전 페이지' }) as HTMLButtonElement).disabled).toBe(
      true,
    )

    // Set the category filter → a NEW server-side query surface (the
    // request carries category=manifest; offset stays omitted at 0). The
    // new key is pending meanwhile — the loading state replaces the rows,
    // so wait for the rendered filtered page before touching the controls.
    fireEvent.change(screen.getByLabelText('category'), { target: { value: 'manifest' } })
    await waitFor(() => {
      expect(
        urls.some((u) => u.includes(RUN_A) && u.includes('category=manifest') && !u.includes('offset')),
      ).toBe(true)
    })
    await screen.findByText('전체 250건 중 1–2 표시')

    // Next page → offset=100 on the wire (limit is never sent — the fixed
    // backend default); the range display steps honestly.
    fireEvent.click(screen.getByRole('button', { name: '다음 페이지' }))
    await waitFor(() => {
      expect(
        urls.some((u) => u.includes(RUN_A) && u.includes('category=manifest') && u.includes('offset=100')),
      ).toBe(true)
    })
    await screen.findByText('전체 250건 중 101–102 표시')

    // Navigate to another run through the SAME route element (no remount —
    // the effect-driven reset is what this pins, R-Y2.3).
    act(() => {
      navigateRef?.(`/analysis-runs/${RUN_B}/evidence`)
    })
    // Offset resets for the new run: a RUN_B request carries the filter but
    // NO offset. (The page resets via render-time state adjustment — the
    // transient render pass is discarded before commit, so no stale-offset
    // fetch for RUN_B is ever issued; the assertion pins the reset request.)
    await waitFor(() => {
      expect(
        urls.some((u) => u.includes(RUN_B) && u.includes('category=manifest') && !u.includes('offset')),
      ).toBe(true)
    })
    // Filters PERSIST across the run change (R-Y1.4 — the same vocabulary
    // space; the select still shows the manifest filter).
    expect((screen.getByLabelText('category') as HTMLSelectElement).value).toBe('manifest')
    // The settled UI shows the new run's first page.
    await screen.findByText('전체 250건 중 1–2 표시')
  })

  it('resets a stepped offset when a filter changes (R-Y1.4)', async () => {
    const urls = stubEvidenceFetch()

    renderPage(RUN_A)
    await screen.findByText('전체 250건 중 1–2 표시')
    fireEvent.click(screen.getByRole('button', { name: '다음 페이지' }))
    await waitFor(() => {
      expect(urls.some((u) => u.includes('offset=100'))).toBe(true)
    })
    await screen.findByText('전체 250건 중 101–102 표시')

    // A filter change is a new query surface — the old page position is
    // meaningless, so the handler resets the offset in the same update:
    // the next request carries the filter and NO offset.
    fireEvent.change(screen.getByLabelText('source_type'), { target: { value: 'MANIFEST' } })
    await waitFor(() => {
      expect(
        urls.some((u) => u.includes('source_type=MANIFEST') && !u.includes('offset')),
      ).toBe(true)
    })
    await screen.findByText('전체 250건 중 1–2 표시')
  })
})