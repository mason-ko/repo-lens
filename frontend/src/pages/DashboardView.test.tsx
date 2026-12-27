/**
 * Phase 7-5 (R-D1): dashboard view render tests via react-dom/server (no
 * DOM, no testing-library — project convention). Covers the four UI states
 * (loading/error/empty/loaded), the stale-refetch warning (the W-4
 * precedent), the client-side summary (total/synced stats + top-5 recency
 * order), and the Explorer/Settings CTA chrome. Renders inside MemoryRouter
 * — the CTA links are react-router `Link`s.
 */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { ApiRequestError } from '../api/http.ts'
import { makeRepository } from '../test/fixtures.ts'
import { DashboardView } from './DashboardView.tsx'
import type { DashboardViewProps } from './DashboardView.tsx'

const newest = makeRepository({
  id: '00000000-0000-4000-8000-000000000001',
  full_name: 'mason/newest',
  last_synced_at: '2026-12-27T10:00:00Z',
})
const older = makeRepository({
  id: '00000000-0000-4000-8000-000000000002',
  full_name: 'mason/older',
  last_synced_at: null,
  updated_at: '2026-12-20T10:00:00Z',
})
const listData = { items: [newest, older], count: 2 }

function viewProps(overrides: Partial<DashboardViewProps> = {}): DashboardViewProps {
  return {
    isLoading: false,
    error: null,
    data: null,
    onRetry: () => {},
    ...overrides,
  }
}

function render(overrides: Partial<DashboardViewProps> = {}): string {
  return renderToStaticMarkup(
    <MemoryRouter>
      <DashboardView {...viewProps(overrides)} />
    </MemoryRouter>,
  )
}

describe('DashboardView states', () => {
  it('renders the loading state while the list query is pending', () => {
    const html = render({ isLoading: true })
    expect(html).toContain('animate-pulse')
    expect(html).toContain('aria-busy="true"')
  })

  it('renders the error state with message and retry control', () => {
    const html = render({
      error: new ApiRequestError(502, 'GITHUB_UNREACHABLE', '요청 실패 (HTTP 502)', null),
    })
    expect(html).toContain('불러오지 못했습니다')
    expect(html).toContain('HTTP 502')
    expect(html).toContain('다시 시도')
    expect(html).toContain('role="alert"')
  })

  it('keeps a stale summary visible with an inline warning when a refetch fails', () => {
    const html = render({
      error: new ApiRequestError(500, 'HTTP_500', '서버 오류', null),
      data: listData,
    })
    expect(html).toContain('목록 갱신 실패')
    expect(html).toContain('mason/newest')
    expect(html).not.toContain('다시 시도')
  })

  it('renders the empty-list guidance (sync happens in the Explorer)', () => {
    const html = render({ data: { items: [], count: 0 } })
    expect(html).toContain('저장소가 없습니다')
    expect(html).toContain('동기화')
    expect(html).toContain('Explorer')
  })
})

describe('DashboardView loaded summary', () => {
  it('renders the total and synced stat counts', () => {
    const html = render({ data: listData })
    expect(html).toContain('저장소')
    expect(html).toContain('>2개<')
    expect(html).toContain('동기화됨')
    expect(html).toContain('>1개<')
  })

  it('renders the top-5 recency list ordered by last_synced_at ?? updated_at DESC', () => {
    const html = render({ data: listData })
    expect(html).toContain('최근 동기화 상위 5건')
    // Newest first: mason/newest (2026-12-27) precedes mason/older (2026-12-20).
    expect(html.indexOf('mason/newest')).toBeLessThan(html.indexOf('mason/older'))
    expect(html).toContain('2026-12-27')
    expect(html).toContain('2026-12-20')
  })

  it('renders the Explorer and Settings CTA links in every state', () => {
    for (const html of [render({ isLoading: true }), render({ data: listData })]) {
      expect(html).toContain('href="/repositories"')
      expect(html).toContain('href="/settings"')
      expect(html).toContain('저장소 Explorer 열기')
      expect(html).toContain('Settings 열기')
    }
  })
})