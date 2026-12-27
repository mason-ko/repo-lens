/**
 * Phase 1-4: repositories view render tests via react-dom/server (no DOM,
 * no testing-library — new dependencies are out of scope). Covers the four
 * UI states (loading/error/empty/list), visibility badge mapping, sync
 * summary + per-code error guidance, and selection rendering.
 */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { ApiRequestError } from '../api/repositories.ts'
import { makeRepository } from '../test/fixtures.ts'
import { RepositoriesView } from './RepositoriesView.tsx'
import type { RepositoriesViewProps } from './RepositoriesView.tsx'

const publicRepo = makeRepository()
const privateRepo = makeRepository({
  id: '00000000-0000-4000-8000-000000000002',
  full_name: 'mason/secret-plan',
  description: null,
  visibility: 'PRIVATE',
  default_branch: null,
  updated_at_remote: null,
})
const listData = { items: [publicRepo, privateRepo], count: 2 }

function viewProps(overrides: Partial<RepositoriesViewProps> = {}): RepositoriesViewProps {
  return {
    isLoading: false,
    error: null,
    data: null,
    selected: new Set<string>(),
    onToggleSelection: () => {},
    onRetry: () => {},
    isSyncing: false,
    syncResult: null,
    syncError: null,
    onSync: () => {},
    ...overrides,
  }
}

function render(overrides: Partial<RepositoriesViewProps> = {}): string {
  return renderToStaticMarkup(<RepositoriesView {...viewProps(overrides)} />)
}

describe('RepositoriesView states', () => {
  it('renders the loading skeleton while the list is pending', () => {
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

  it('keeps a stale list visible with an inline warning when a refetch fails', () => {
    const html = render({
      error: new ApiRequestError(500, 'HTTP_500', '서버 오류', null),
      data: listData,
    })
    expect(html).toContain('목록 갱신 실패')
    expect(html).toContain('mason/repo-lens')
  })

  it('renders the empty-list guidance', () => {
    const html = render({ data: { items: [], count: 0 } })
    expect(html).toContain('저장소가 없습니다')
    expect(html).toContain('동기화')
  })
})

describe('RepositoriesView list rendering', () => {
  it('renders rows with links, badges, description, branch and dates', () => {
    const html = render({ data: listData })

    // full_name links open html_url in a new tab
    expect(html).toContain('href="https://github.com/mason/repo-lens"')
    expect(html).toContain('target="_blank"')
    expect(html).toContain('rel="noopener noreferrer"')
    expect(html).toContain('mason/repo-lens')

    // visibility badges distinguish PUBLIC vs PRIVATE (Phase 1 작업 3)
    expect(html).toContain('PUBLIC')
    expect(html).toContain('PRIVATE')
    expect(html).toContain('bg-green-100')
    expect(html).toContain('bg-amber-100')

    // description / branch / dates, with em dash for null values
    expect(html).toContain('Local-first repository intelligence tool')
    expect(html).toContain('—')
    expect(html).not.toContain('null')
    expect(html).toContain('2026-12-20')
  })

  it('renders untrusted description text escaped, never as HTML (ARCHITECTURE §10)', () => {
    const hostile = makeRepository({ description: '<img src=x onerror=alert(1)>' })
    const html = render({ data: { items: [hostile], count: 1 } })
    expect(html).not.toContain('<img')
    expect(html).toContain('&lt;img')
  })
})

describe('RepositoriesView selection', () => {
  it('shows the selected count and checked state per row', () => {
    const html = render({ data: listData, selected: new Set([publicRepo.id]) })
    expect(html).toContain('1개 선택됨')

    const rows = html.split('<tr').slice(1) // [header, publicRepo, privateRepo]
    expect(rows[1]).toContain('checked=""')
    expect(rows[2]).not.toContain('checked')
  })

  it('shows zero selection count for an empty selection', () => {
    const html = render({ data: listData })
    expect(html).toContain('0개 선택됨')
  })
})

describe('RepositoriesView sync bar', () => {
  it('shows the summary counts after a successful sync', () => {
    const html = render({
      data: listData,
      syncResult: { fetched: 12, created: 3, updated: 5, unchanged: 4 },
    })
    expect(html).toContain('동기화 완료')
    expect(html).toContain('가져옴 12')
    expect(html).toContain('신규 3')
    expect(html).toContain('업데이트 5')
    expect(html).toContain('변경 없음 4')
  })

  it('disables the button and shows progress while syncing', () => {
    const html = render({ isSyncing: true })
    expect(html).toContain('동기화 중…')
    expect(html).toContain('disabled=""')
  })

  it('guides token configuration on AUTH_FAILED', () => {
    const html = render({
      syncError: new ApiRequestError(401, 'AUTH_FAILED', 'github 401', null),
    })
    expect(html).toContain('GITHUB_TOKEN')
  })

  it('shows retry_after guidance on RATE_LIMITED', () => {
    const html = render({
      syncError: new ApiRequestError(429, 'RATE_LIMITED', 'rate limited', 30),
    })
    expect(html).toContain('30초')
  })

  it('shows connectivity guidance on GITHUB_UNREACHABLE', () => {
    const html = render({
      syncError: new ApiRequestError(502, 'GITHUB_UNREACHABLE', 'down', null),
    })
    expect(html).toContain('연결할 수 없습니다')
  })
})