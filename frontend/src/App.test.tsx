/**
 * Phase 7-4: app shell routing tests — MemoryRouter + react-dom/server
 * (no DOM; ruling R-F6 item 4). Renders the real route table for each of
 * the 7 paths + the catch-all and checks the three global nav links.
 * MemoryRouter is supported by react-router 8 (the fallback the ruling
 * allowed was not needed). Phase 7-7: the Decision History placeholder was
 * replaced — every Phase 7 screen route now mounts a real screen (the
 * PlaceholderPage loop test is gone; the catch-all test pins that the 404
 * is the only remaining placeholder consumer). Phase 8-6: the Comparison
 * route landed — the table now mounts 8 real screens + the catch-all and
 * the nav carries the fourth global link (비교); the existing pins are
 * unmodified (the three-link toContain assertions still hold) and the new
 * pins extend them.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { jsonResponse } from './test/fixtures.ts'
import App from './App.tsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

function renderAt(path: string): string {
  vi.stubGlobal('fetch', vi.fn(() => jsonResponse(200, { items: [], count: 0 })))
  return renderToStaticMarkup(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('App route table', () => {
  it('mounts DashboardPage at / (Phase 7-5 first paint)', () => {
    const html = renderAt('/')
    expect(html).toContain('Dashboard')
    expect(html).toContain('animate-pulse')
    // CTA chrome renders in every state.
    expect(html).toContain('저장소 Explorer 열기')
  })

  it('mounts RepositoryDetailPage at /repositories/:repositoryId (Phase 7-5 first paint)', () => {
    const html = renderAt('/repositories/some-repository-id')
    // Heading falls back to the route param while the detail query is pending.
    expect(html).toContain('some-repository-id')
    expect(html).toContain('animate-pulse')
    // The re-evaluation trigger button is page chrome (R-D4) — markup-scoped.
    expect(html).toContain('>재평가 트리거</button>')
  })

  it('mounts EvaluationReviewPage at /analysis-runs/:runId/evaluation (Phase 7-6 first paint)', () => {
    const html = renderAt('/analysis-runs/some-run-id/evaluation')
    // Heading + run reference render while the queries are pending.
    expect(html).toContain('Evaluation Review')
    expect(html).toContain('some-run-id')
    expect(html).toContain('animate-pulse')
    // The placeholder pending note is gone (the route is a real screen).
    expect(html).not.toContain('후속 Phase 7 wave에서 구현 예정입니다.')
  })

  it('mounts EvidenceExplorerPage at /analysis-runs/:runId/evidence (Phase 7-6 first paint)', () => {
    const html = renderAt('/analysis-runs/some-run-id/evidence')
    expect(html).toContain('Evidence Explorer')
    expect(html).toContain('some-run-id')
    expect(html).toContain('animate-pulse')
    expect(html).not.toContain('후속 Phase 7 wave에서 구현 예정입니다.')
  })

  it('mounts DecisionHistoryPage at /repositories/:repositoryId/decisions (Phase 7-7 first paint)', () => {
    const html = renderAt('/repositories/some-repository-id/decisions')
    // Heading + repository reference render while the queries are pending.
    expect(html).toContain('Decision History')
    expect(html).toContain('some-repository-id')
    expect(html).toContain('animate-pulse')
    // The record-decision form chrome renders in every state (:200 path).
    expect(html).toContain('>결정 기록</button>')
    // The placeholder pending note is gone (the route is a real screen).
    expect(html).not.toContain('후속 Phase 7 wave에서 구현 예정입니다.')
  })

  it('mounts RepositoriesPage at /repositories (first paint)', () => {
    const html = renderAt('/repositories')
    expect(html).toContain('RepoLens')
    expect(html).toContain('animate-pulse')
  })

  it('mounts SettingsPage at /settings (first paint)', () => {
    const html = renderAt('/settings')
    expect(html).toContain('Settings')
    expect(html).toContain('animate-pulse')
  })

  it('mounts ComparisonPage at /comparisons (Phase 8-6 first paint)', () => {
    const html = renderAt('/comparisons')
    expect(html).toContain('Comparison')
    expect(html).toContain('animate-pulse')
    // The trigger button is screen chrome — renders in every state.
    expect(html).toContain('>비교 실행</button>')
    // The placeholder pending note is gone (the route is a real screen).
    expect(html).not.toContain('후속 Phase 7 wave에서 구현 예정입니다.')
  })

  it('renders the NotFound placeholder for an unmatched path', () => {
    const html = renderAt('/definitely-not-a-route')
    expect(html).toContain('페이지를 찾을 수 없습니다')
    expect(html).not.toContain('후속 Phase 7 wave에서 구현 예정입니다.')
  })
})

describe('App global nav', () => {
  it('renders the three global links (대시보드/저장소/설정)', () => {
    const html = renderAt('/')
    expect(html).toContain('href="/"')
    expect(html).toContain('>대시보드</a>')
    expect(html).toContain('href="/repositories"')
    expect(html).toContain('>저장소</a>')
    expect(html).toContain('href="/settings"')
    expect(html).toContain('>설정</a>')
  })

  it('renders the fourth global link (비교 — Phase 8-6, the Flow C surface)', () => {
    const html = renderAt('/')
    expect(html).toContain('href="/comparisons"')
    expect(html).toContain('>비교</a>')
  })
})