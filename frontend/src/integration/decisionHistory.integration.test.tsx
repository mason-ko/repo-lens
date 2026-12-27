// @vitest-environment jsdom
/**
 * Flow A integration test (Phase 7-8, R-Y5 — DEVELOPMENT_PLAN :201 "주요
 * 흐름에 대한 E2E 또는 통합 UI 테스트"): the decision path through the REAL
 * DecisionHistoryPage — empty history → category select + reason input →
 * submit → the POST body pinned (recommendation_id null / final_category /
 * decision_reason) → the invalidation refetch showing the new decision in
 * the current panel and the append-only history (narrative order).
 *
 * Infrastructure (R-Y5 rulings): jsdom via the per-file docblock (the
 * existing suite stays on the node environment — vite.config.ts untouched);
 * a fresh QueryClient per test (retry: false); MemoryRouter + the real
 * route pattern + the real Page component; the per-file stubFetch
 * convention; fixtures.ts builders. The stub is STATEFUL — the recorded
 * decision feeds the refetched current/history responses, so the
 * append-only narrative (POST before refetch, new row appended) is
 * observable rather than asserted from a fixed fixture.
 *
 * Fixtures stand in for the backend (:198 "실제 데이터" remains owner-
 * pending — GITHUB_TOKEN absent; no fulfillment is claimed here).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import type { DecisionOut, DecisionRequest, FinalCategory } from '../api/decision.ts'
import { jsonResponse, makeDecision, makeRepository } from '../test/fixtures.ts'
import DecisionHistoryPage from '../pages/DecisionHistoryPage.tsx'

const repositoryId = makeRepository().id

function makeClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
}

function stubFetch(impl: (url: string, init?: RequestInit) => Response | Promise<Response>) {
  const fetchMock = vi.fn(impl)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

function renderPage() {
  return render(
    <QueryClientProvider client={makeClient()}>
      <MemoryRouter initialEntries={[`/repositories/${repositoryId}/decisions`]}>
        <Routes>
          <Route path="/repositories/:repositoryId/decisions" element={<DecisionHistoryPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('Flow A — record a final-category decision (:200 경로)', () => {
  it('submits the direct-decision body and shows the new decision after the refetch', async () => {
    // Stateful stub: the POST records the decision; the current/history
    // GETs serve what has been recorded (the append-only narrative).
    const recorded: DecisionOut[] = []
    const postBodies: DecisionRequest[] = []
    stubFetch((url, init) => {
      if (init?.method === 'POST') {
        const body = JSON.parse(String(init.body)) as DecisionRequest
        postBodies.push(body)
        const decision = makeDecision({
          final_category: body.final_category as FinalCategory,
          decision_reason: body.decision_reason,
        })
        recorded.push(decision)
        return jsonResponse(200, decision)
      }
      if (url.endsWith('/decisions/current')) {
        return jsonResponse(200, { decision: recorded.at(-1) ?? null })
      }
      if (url.endsWith('/decisions/history')) {
        return jsonResponse(200, { items: [...recorded], count: recorded.length })
      }
      throw new Error(`unexpected fetch: ${url}`)
    })

    renderPage()
    // The honest empty start: no decision, no history (200+null states).
    await screen.findByText(/아직 결정 없음/)
    await screen.findByText(/결정 이력 없음/)

    // Form input: the category select + the reason field.
    fireEvent.change(screen.getByLabelText('최종 분류'), { target: { value: 'IMPROVE' } })
    fireEvent.change(screen.getByLabelText('결정 사유'), {
      target: { value: '문서화 보강이 필요합니다' },
    })
    fireEvent.click(screen.getByRole('button', { name: '결정 기록' }))

    // POST body pin — the direct-decision shape (recommendation_id null).
    await waitFor(() => {
      expect(postBodies).toHaveLength(1)
    })
    expect(postBodies[0]).toEqual({
      final_category: 'IMPROVE',
      recommendation_id: null,
      decision_reason: '문서화 보강이 필요합니다',
    })

    // Success → invalidation refetch: the new decision appears in the
    // current panel (직접 결정 source label) and is APPENDED to the
    // history (the empty guidance is gone, the row renders).
    const currentPanel = await screen.findByLabelText('현재 결정')
    expect(currentPanel.textContent).toContain('IMPROVE')
    expect(currentPanel.textContent).toContain('직접 결정')
    expect(currentPanel.textContent).toContain('문서화 보강이 필요합니다')
    expect(screen.queryByText(/결정 이력 없음/)).toBeNull()
    expect(screen.getByRole('table').textContent).toContain('IMPROVE')
    expect(screen.getByRole('table').textContent).toContain('문서화 보강이 필요합니다')
  })

  it('records a blank reason as null (absence is not a negative fact)', async () => {
    const postBodies: DecisionRequest[] = []
    stubFetch((url, init) => {
      if (init?.method === 'POST') {
        postBodies.push(JSON.parse(String(init.body)) as DecisionRequest)
        return jsonResponse(200, makeDecision({ final_category: 'KEEP' }))
      }
      if (url.endsWith('/decisions/current')) return jsonResponse(200, { decision: null })
      if (url.endsWith('/decisions/history')) return jsonResponse(200, { items: [], count: 0 })
      throw new Error(`unexpected fetch: ${url}`)
    })

    renderPage()
    await screen.findByText(/아직 결정 없음/)

    // Only the category changes (from the NEEDS_REVIEW default); the
    // reason stays blank.
    fireEvent.change(screen.getByLabelText('최종 분류'), { target: { value: 'KEEP' } })
    fireEvent.click(screen.getByRole('button', { name: '결정 기록' }))

    await waitFor(() => {
      expect(postBodies).toHaveLength(1)
    })
    expect(postBodies[0]).toEqual({
      final_category: 'KEEP',
      recommendation_id: null,
      decision_reason: null,
    })
  })
})