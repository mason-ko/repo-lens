/**
 * Phase 1-4: repositories view render tests via react-dom/server (no DOM,
 * no testing-library — new dependencies are out of scope). Covers the four
 * UI states (loading/error/empty/list), visibility badge mapping, sync
 * summary + per-code error guidance, and selection rendering.
 *
 * Phase 7-5 (R-D2) update: renders inside MemoryRouter — the new per-row
 * detail link (`Link` to `/repositories/{id}`) requires router context. The
 * render helper is the only existing-test change; no assertion was altered.
 *
 * Phase 7-8 (R-Y3/R-Y7) update: the viewProps helper gained the display
 * sort props' defaults (wiring only — the P7-7 precedent; no existing
 * assertion was altered — the R-Y7 StateViews convergence is markup
 * identical, so the state pins below stay green). New: the sort select
 * chrome + the service-passthrough/name-mode render order.
 */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { ApiRequestError } from '../api/repositories.ts'
import { makeCloneItem, makeCloneResult, makeFailedCloneItem, makeRepository } from '../test/fixtures.ts'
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
    isCloning: false,
    cloneResult: null,
    cloneError: null,
    clonedIds: new Set<string>(),
    clonePaths: new Map<string, string>(),
    onClone: () => {},
    onRetryFailed: () => {},
    onRetryClone: () => {},
    // P7-8 (R-Y3) controlled-prop defaults — wiring only.
    sortMode: 'service',
    onSortModeChange: () => {},
    ...overrides,
  }
}

function render(overrides: Partial<RepositoriesViewProps> = {}): string {
  return renderToStaticMarkup(
    <MemoryRouter>
      <RepositoriesView {...viewProps(overrides)} />
    </MemoryRouter>,
  )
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

describe('RepositoriesView clone bar', () => {
  it('disables the clone button when the selection is empty and enables it otherwise', () => {
    // [buttons] = [동기화, 클론] — the clone button is the second one.
    const empty = render({ data: listData }).split('<button').slice(1)
    expect(empty[1]).toContain('disabled=""')
    expect(empty[1]).toContain('>클론</button>')

    const withSelection = render({ data: listData, selected: new Set([publicRepo.id]) })
      .split('<button')
      .slice(1)
    // The Tailwind class `disabled:opacity-50` is always present; the
    // attribute is what changes with the selection.
    expect(withSelection[1]).not.toContain('disabled=""')
    expect(withSelection[1]).toContain('>클론</button>')
  })

  it('shows 클론 중… and disables the clone button while cloning', () => {
    const html = render({ data: listData, isCloning: true, selected: new Set([publicRepo.id]) })
    expect(html).toContain('클론 중…')
    const buttons = html.split('<button').slice(1)
    expect(buttons[1]).toContain('disabled=""')
  })

  it('shows the 클론 성공 N · 실패 N summary after a round', () => {
    const html = render({
      data: listData,
      cloneResult: makeCloneResult({
        results: [
          makeCloneItem({ repository_id: publicRepo.id }),
          makeCloneItem({ repository_id: privateRepo.id }),
          makeFailedCloneItem({ repository_id: '00000000-0000-4000-8000-000000000003' }),
        ],
      }),
    })
    expect(html).toContain('클론 성공 2 · 실패 1')
    expect(html).toContain('role="status"')
  })

  it('shows the 실패 재시도 button only when the round has failed items', () => {
    const withFailures = render({
      data: listData,
      cloneResult: makeCloneResult({
        results: [makeCloneItem({ repository_id: publicRepo.id }), makeFailedCloneItem({ repository_id: privateRepo.id })],
      }),
    })
    expect(withFailures).toContain('실패 재시도')

    const allSucceeded = render({
      data: listData,
      cloneResult: makeCloneResult({ results: [makeCloneItem({ repository_id: publicRepo.id })] }),
    })
    expect(allSucceeded).not.toContain('실패 재시도')
  })

  it('shows the request-level clone error with a 다시 시도 control (P1-4 pattern)', () => {
    const html = render({
      data: listData,
      cloneError: new ApiRequestError(0, 'NETWORK_ERROR', '백엔드 서버에 연결할 수 없습니다', null),
    })
    expect(html).toContain('백엔드 서버에 연결할 수 없습니다')
    expect(html).toContain('다시 시도')
    expect(html).toContain('role="alert"')
  })
})

describe('RepositoriesView clone row state', () => {
  it('renders the 클론됨 badge and the workspace path for cloned ids', () => {
    const html = render({
      data: listData,
      clonedIds: new Set([publicRepo.id]),
      // Sentinel path proves the value comes from clonePaths, not full_name
      // (production paths mirror full_name per §7.3 decision 2).
      clonePaths: new Map([[publicRepo.id, 'mason/cloned-target']]),
    })
    expect(html).toContain('클론됨')
    expect(html).toContain('mason/cloned-target')
    // The uncloned row shows the em dash, never "null".
    expect(html).not.toContain('null')
  })

  it('renders the failure message and 재시도 가능 badge for a retryable item', () => {
    const html = render({
      data: listData,
      cloneResult: makeCloneResult({
        results: [
          makeFailedCloneItem({
            repository_id: publicRepo.id,
            error: { code: 'NETWORK', message: '네트워크 시간 초과', retryable: true },
          }),
        ],
      }),
    })
    expect(html).toContain('네트워크 시간 초과')
    expect(html).toContain('재시도 가능')
  })

  it('omits the 재시도 가능 badge when the item error is not retryable', () => {
    const html = render({
      data: listData,
      cloneResult: makeCloneResult({
        results: [
          makeFailedCloneItem({
            repository_id: publicRepo.id,
            error: { code: 'PATH_CONFLICT', message: '이미 존재합니다', retryable: false },
          }),
        ],
      }),
    })
    expect(html).toContain('이미 존재합니다')
    expect(html).not.toContain('재시도 가능')
  })

  it('shows badge and path together with a later failure (update diverged)', () => {
    const html = render({
      data: listData,
      clonedIds: new Set([publicRepo.id]),
      clonePaths: new Map([[publicRepo.id, 'mason/repo-lens']]),
      cloneResult: makeCloneResult({
        results: [
          makeFailedCloneItem({
            repository_id: publicRepo.id,
            operation: 'update',
            error: { code: 'MERGE_DIVERGED', message: '분기 발생', retryable: false },
          }),
        ],
      }),
    })
    expect(html).toContain('클론됨')
    expect(html).toContain('mason/repo-lens')
    expect(html).toContain('분기 발생')
    expect(html).not.toContain('재시도 가능')
  })
})

describe('RepositoriesView detail navigation (Phase 7-5 R-D2)', () => {
  it('renders a per-row detail link to /repositories/{id} alongside the unchanged html_url link', () => {
    const html = render({ data: listData })

    // Every row links into the detail screen (react-router Link → anchor).
    expect(html).toContain(`href="/repositories/${publicRepo.id}"`)
    expect(html).toContain(`href="/repositories/${privateRepo.id}"`)
    expect(html).toContain('>상세</a>')

    // The pre-existing external link behavior is untouched (R-D2: 목록 불변).
    expect(html).toContain('href="https://github.com/mason/repo-lens"')
    expect(html).toContain('target="_blank"')
  })
})

describe('RepositoriesView display sort (P7-8 R-Y3)', () => {
  // Fixtures whose FETCH order differs from name order, so the mode is
  // observable (ids distinct — the row keys are ids).
  const zeta = makeRepository({
    id: '00000000-0000-4000-8000-000000000011',
    full_name: 'zeta/org',
  })
  const alpha = makeRepository({
    id: '00000000-0000-4000-8000-000000000012',
    full_name: 'alpha/org',
  })
  const unordered = { items: [zeta, alpha], count: 2 }

  it('renders the fetch order by default — service passthrough, no re-sorting', () => {
    const html = render({ data: unordered, sortMode: 'service' })
    // Index pin: the fetch order (zeta first) IS the render order.
    expect(html.indexOf('zeta/org')).toBeLessThan(html.indexOf('alpha/org'))
  })

  it('orders rows by full_name in name mode', () => {
    const html = render({ data: unordered, sortMode: 'name' })
    expect(html.indexOf('alpha/org')).toBeLessThan(html.indexOf('zeta/org'))
  })

  it('renders the sort select with Korean display labels and the service default', () => {
    const html = render({ data: listData })
    // Explicit label association (R-Y6) + the display-vocabulary options.
    expect(html).toContain('for="repositories-sort-mode"')
    expect(html).toContain('<option value="service" selected="">서비스 순서</option>')
    expect(html).toContain('<option value="name">이름</option>')
  })
})