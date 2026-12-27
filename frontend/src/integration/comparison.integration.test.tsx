// @vitest-environment jsdom
/**
 * Flow C integration test (Phase 8-6, R-86): the comparison path through
 * the REAL ComparisonPage — the pair selection (the client-side selection
 * state; the trigger disabled until a complete distinct pair) → the
 * current-pair list query (the honest empty state before any comparison)
 * → the synchronous trigger (the response IS the completed comparison:
 * the summary line + relation cards + the 보류 skips section render from
 * the trigger envelope) → the pair-key invalidation refetch → the A/B
 * swap clearing the pair-scoped trigger envelope (the explanations' A/B
 * vocabulary describes the caller's order, so the list surface takes over
 * with the same normalized pair). This is the DEVELOPMENT_PLAN :201
 * "주요 흐름에 대한 E2E 또는 통합 UI 테스트" counterpart of the Flow D
 * integration (improvementSpec.integration.test.tsx).
 *
 * Infrastructure per the R-Y5 rulings: per-file docblock jsdom environment
 * (vite.config.ts untouched), a fresh QueryClient (retry: false, gcTime: 0),
 * MemoryRouter + the real route pattern + the real Page component, the
 * per-file stubFetch convention, fixtures.ts builders. The list stub serves
 * the honest empty list before the trigger and the committed row after it
 * (the trigger persists rows — the list reflects them on refetch). No real
 * endpoint is called (fixtures stand in for the backend).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import {
  jsonResponse,
  makeComparisonRelation,
  makeComparisonSkip,
  makeRepository,
} from '../test/fixtures.ts'
import ComparisonPage from '../pages/ComparisonPage.tsx'

const repoA = makeRepository()
const repoB = makeRepository({
  id: '00000000-0000-4000-8000-000000000002',
  full_name: 'mason/repo-b',
  name: 'repo-b',
})

/**
 * The committed comparison row — contract-coherent with the skip below
 * (each dimension yields EITHER a row OR a skip): the deterministic
 * TECH_STACK row + the PURPOSE grounding-precondition skip. The list stub
 * serves this same row after the trigger (the committed rows the list
 * surface reflects on refetch).
 */
const comparisonRow = makeComparisonRelation({
  relation_type: 'TECH_STACK_SIMILARITY',
  explanation: '양 저장소 모두 TypeScript + React 스택을 사용합니다.',
})

/** The synchronous trigger envelope (the completed comparison). */
const triggerEnvelope = {
  relations: [comparisonRow],
  skips: [makeComparisonSkip()],
}

function makeClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
}

function stubFetch(impl: (url: string, init?: RequestInit) => Response | Promise<Response>) {
  const fetchMock = vi.fn(impl)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

/**
 * The Flow C stubs: the repositories list (the shared key), the pair list
 * (honest empty before the trigger, the committed row after), and the
 * trigger POST. Returns mutable counters so the tests can pin the query
 * sequence (the initial list fetch + the post-trigger invalidation
 * refetch).
 */
function stubComparisonFlow() {
  const state = { posts: 0, listCalls: 0 }
  stubFetch((url, init) => {
    if (init?.method === 'POST') {
      state.posts += 1
      return jsonResponse(200, triggerEnvelope)
    }
    if (url.includes('/repositories')) {
      return jsonResponse(200, { items: [repoA, repoB], count: 2 })
    }
    if (url.includes('/comparisons?')) {
      state.listCalls += 1
      return jsonResponse(
        200,
        state.posts > 0 ? { items: [comparisonRow], count: 1 } : { items: [], count: 0 },
      )
    }
    throw new Error(`unexpected fetch: ${url}`)
  })
  return state
}

function renderPage() {
  return render(
    <QueryClientProvider client={makeClient()}>
      <MemoryRouter initialEntries={['/comparisons']}>
        <Routes>
          <Route path="/comparisons" element={<ComparisonPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('Flow C — 저장소 쌍 비교 (:201 경로)', () => {
  it('selects the pair, triggers the synchronous comparison, and reviews relations + deferrals', async () => {
    const state = stubComparisonFlow()
    renderPage()

    // The selection panel renders once the repositories list lands; the
    // incomplete selection guides (a state, not an error) and the trigger
    // stays disabled (the 422 edge is pre-mirrored in the UI).
    const selectA = await screen.findByLabelText('저장소 A')
    const selectB = screen.getByLabelText('저장소 B')
    const triggerButton = screen.getByRole('button', { name: '비교 실행' }) as HTMLButtonElement
    expect(triggerButton.disabled).toBe(true)
    expect(screen.getByText(/저장소 A와 저장소 B를 선택하면/)).toBeTruthy()

    // Complete the distinct pair — the current-pair list query activates.
    fireEvent.change(selectA, { target: { value: repoA.id } })
    fireEvent.change(selectB, { target: { value: repoB.id } })
    await screen.findByText(/비교 데이터가 아직 없습니다/)
    await waitFor(() => {
      expect(state.listCalls).toBe(1)
    })
    expect((screen.getByRole('button', { name: '비교 실행' }) as HTMLButtonElement).disabled).toBe(
      false,
    )

    // Trigger — synchronous; the response IS the completed comparison.
    fireEvent.click(screen.getByRole('button', { name: '비교 실행' }))
    await waitFor(() => {
      expect(state.posts).toBe(1)
    })

    // The envelope surface: summary line + relation cards + 보류 skips.
    await screen.findByText('비교 완료 — 관계 1건 · 보류 1건')
    expect(screen.getByText('기술 스택 유사성')).toBeTruthy()
    expect(screen.getByText('TECH_STACK_SIMILARITY')).toBeTruthy()
    expect(screen.getByText(/TypeScript \+ React 스택/)).toBeTruthy()
    expect(screen.getByText('00000000-0000-4000-8000-0000000000e1')).toBeTruthy()
    // Completion criterion 4 — the deferrals are visualized (skips exist
    // only in the trigger response).
    expect(screen.getByText('보류된 비교 차원')).toBeTruthy()
    expect(screen.getByText('no_citable_evidence')).toBeTruthy()
    expect(screen.getByText('인용 가능한 근거 없음')).toBeTruthy()
    expect(screen.getByText('목적 유사성')).toBeTruthy()

    // The pair-key invalidation: the list surface refetches the committed
    // rows (the re-entry cache stays fresh).
    await waitFor(() => {
      expect(state.listCalls).toBe(2)
    })
  })

  it('clears the pair-scoped trigger envelope on an A/B swap — the list surface takes over', async () => {
    stubComparisonFlow()
    renderPage()

    fireEvent.change(await screen.findByLabelText('저장소 A'), { target: { value: repoA.id } })
    fireEvent.change(screen.getByLabelText('저장소 B'), { target: { value: repoB.id } })
    fireEvent.click(screen.getByRole('button', { name: '비교 실행' }))
    await screen.findByText('비교 완료 — 관계 1건 · 보류 1건')

    // A/B swap — the same normalized pair, but the explanations' A/B
    // vocabulary describes the caller's order: the envelope no longer
    // belongs to the selection, so the list surface takes over with the
    // committed rows (the summary + skips lines are trigger-only).
    fireEvent.change(screen.getByLabelText('저장소 A'), { target: { value: repoB.id } })
    fireEvent.change(screen.getByLabelText('저장소 B'), { target: { value: repoA.id } })

    await screen.findByText('TECH_STACK_SIMILARITY')
    expect(screen.queryByText(/비교 완료/)).toBeNull()
    expect(screen.queryByText('보류된 비교 차원')).toBeNull()
  })
})