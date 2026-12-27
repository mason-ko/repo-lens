// @vitest-environment jsdom
/**
 * Flow D integration test (Phase 7-8, R-Y5 — DEVELOPMENT_PLAN :201 "주요
 * 흐름에 대한 E2E 또는 통합 UI 테스트"): the improvement-spec generation +
 * clipboard-copy path through the REAL EvaluationReviewPage. This also
 * resolves the P7-7 report residual ("clipboard behavior not unit-tested" —
 * the R-Y5 E2E area): `navigator.clipboard.writeText` is called with
 * EXACTLY the generated markdown, and the "복사했습니다" status line
 * (role=status — the dynamic area) renders. jsdom does not implement the
 * Clipboard API, so the stub is defined per test (defineProperty, reset in
 * afterEach); the absent-clipboard fallback path is pinned in the second
 * test (the manual-selection guidance — no clipboard invented).
 *
 * Infrastructure per the R-Y5 rulings: per-file docblock jsdom environment
 * (vite.config.ts untouched), a fresh QueryClient per test (retry: false),
 * MemoryRouter + the real route pattern + the real Page component, the
 * per-file stubFetch convention, fixtures.ts builders. The spec markdown
 * fixture follows the FR-11 heading shape of EvaluationReviewView.test.tsx
 * (local copy — the per-file fixture convention); the recommendation is
 * IMPROVE-category because the backend refuses other categories with a 409
 * (the stub would never serve a realistic 200 otherwise).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import {
  jsonResponse,
  makeAnalysisRun,
  makeEvaluation,
  makeRecommendation,
} from '../test/fixtures.ts'
import EvaluationReviewPage from '../pages/EvaluationReviewPage.tsx'

const runId = makeAnalysisRun().id

/** FR-11-shape spec markdown (the copy deliverable IS raw markdown —
 * the same fixture shape the view test pins). */
const specMarkdown = [
  '# 개선 작업 명세서 — mason/repo-lens',
  '',
  '- 생성 출처: RepoLens 결정적 정책',
  '- 생성 경고: AI 파생 초안 — 사용자 검토 필요',
  '',
  '## 개선 목표',
  '',
  '- documentation: 현재 score 45 — 60 이상 상승 방향',
  '',
  '## 관련 근거',
  '',
  '## 작업 범위',
  '',
  '## 금지 사항',
  '',
  '## 기대 결과',
  '',
  '## 완료 조건',
].join('\n')

function makeClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
}

function stubFetch(impl: (url: string, init?: RequestInit) => Response | Promise<Response>) {
  const fetchMock = vi.fn(impl)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

/** jsdom ships no Clipboard API — defineProperty per test (configurable,
 * writable); afterEach resets it to the absent state. */
function setClipboard(value: { writeText: (text: string) => Promise<void> } | undefined) {
  Object.defineProperty(globalThis.navigator, 'clipboard', {
    value,
    configurable: true,
    writable: true,
  })
}

/** The run-scoped stubs: run-detail join (bare), evaluations list,
 * recommendation, and the spec-generation POST. Returns a mutable counter
 * so tests can pin that exactly one POST was issued. */
function stubEvaluationRun() {
  const state = { specPosts: 0 }
  stubFetch((url, init) => {
    if (init?.method === 'POST') {
      state.specPosts += 1
      return jsonResponse(200, { markdown: specMarkdown })
    }
    if (url.endsWith('/evaluations')) {
      return jsonResponse(200, { items: [makeEvaluation()], count: 1 })
    }
    if (url.endsWith('/recommendation')) {
      return jsonResponse(200, { recommendation: makeRecommendation({ recommended_category: 'IMPROVE' }) })
    }
    if (url.endsWith(`/analysis-runs/${runId}`)) {
      return jsonResponse(200, makeAnalysisRun())
    }
    throw new Error(`unexpected fetch: ${url}`)
  })
  return state
}

function renderPage() {
  return render(
    <QueryClientProvider client={makeClient()}>
      <MemoryRouter initialEntries={[`/analysis-runs/${runId}/evaluation`]}>
        <Routes>
          <Route path="/analysis-runs/:runId/evaluation" element={<EvaluationReviewPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  setClipboard(undefined)
  vi.unstubAllGlobals()
})

describe('Flow D — 개선 명세서 생성 + 클립보드 복사 (:201 경로)', () => {
  it('generates the spec, shows the raw markdown, and copies exactly it', async () => {
    const state = stubEvaluationRun()
    const writeText = vi.fn(async () => {})
    setClipboard({ writeText })

    renderPage()
    // The recommendation panel + generate button appear once the run-scoped
    // queries land; generation is user-initiated (never on mount).
    fireEvent.click(await screen.findByRole('button', { name: '개선 명세서 생성' }))
    await waitFor(() => {
      expect(state.specPosts).toBe(1)
    })

    // The raw markdown renders in the mono pre block — the FR-11 section
    // headings stay observable in the source (no rendering library, no
    // dangerouslySetInnerHTML).
    const pre = await screen.findByText(/# 개선 작업 명세서/)
    expect(pre.textContent).toBe(specMarkdown)

    // Copy — the page-owned clipboard wiring calls writeText with EXACTLY
    // the generated markdown (the P7-7 residual, resolved).
    fireEvent.click(screen.getByRole('button', { name: '복사' }))
    await waitFor(() => {
      expect(writeText).toHaveBeenCalledTimes(1)
    })
    expect(writeText).toHaveBeenCalledWith(specMarkdown)

    // The "복사했습니다" status line (role=status — the dynamic area).
    const status = await screen.findByRole('status')
    expect(status.textContent).toContain('명세서를 클립보드에 복사했습니다')
  })

  it('falls back to manual-selection guidance when the clipboard is unavailable', async () => {
    stubEvaluationRun()
    // The absent state jsdom actually ships — no clipboard invented.
    setClipboard(undefined)

    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: '개선 명세서 생성' }))
    await screen.findByText(/# 개선 작업 명세서/)
    fireEvent.click(screen.getByRole('button', { name: '복사' }))
    const status = await screen.findByRole('status')
    expect(status.textContent).toContain('클립보드 복사를 사용할 수 없습니다')
    expect(status.textContent).toContain('직접 선택해 복사하세요')
  })
})