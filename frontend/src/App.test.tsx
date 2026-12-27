/**
 * Phase 7-4: app shell routing tests — MemoryRouter + react-dom/server
 * (no DOM; ruling R-F6 item 4). Renders the real route table for each of
 * the 7 paths + the catch-all and checks the three global nav links.
 * MemoryRouter is supported by react-router 8 (the fallback the ruling
 * allowed was not needed).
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

/**
 * The remaining placeholder routes and their screen titles
 * (DEVELOPMENT_PLAN). Phase 7-5 replaced the Dashboard (`/`) and Repository
 * Detail (`/repositories/:repositoryId`) placeholders; Phase 7-6 replaced
 * Evaluation Review and Evidence Explorer — only Decision History (P7-7)
 * remains a placeholder.
 */
const PLACEHOLDER_ROUTES: Array<[string, string]> = [
  ['/repositories/some-repository-id/decisions', 'Decision History'],
]

describe('App route table', () => {
  it('renders each placeholder route with its screen title and pending note', () => {
    for (const [path, title] of PLACEHOLDER_ROUTES) {
      const html = renderAt(path)
      expect(html).toContain(title)
      expect(html).toContain('후속 Phase 7 wave에서 구현 예정입니다.')
    }
  })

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
})