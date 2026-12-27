/**
 * Phase 1-4: repositories page container tests via react-dom/server.
 *
 * Proves the hook wiring at the container level for the two cache-driven
 * render paths (initial pending → skeleton; cached data → table). The sync
 * mutation flow (invalidate → refetch) is proven at the observer level in
 * `src/hooks/useRepositories.test.ts`, and the error/empty/sync UI states in
 * `src/pages/RepositoriesView.test.tsx` — react-query's optimistic
 * fetch-on-mount semantics make an SSR-rendered query error state
 * non-deterministic, so error UI is asserted at the view level instead.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { repositoriesQueryKey } from '../hooks/useRepositories.ts'
import { jsonResponse, makeRepository } from '../test/fixtures.ts'
import RepositoriesPage from './RepositoriesPage.tsx'

afterEach(() => {
  vi.unstubAllGlobals()
})

function renderPage(client: QueryClient): string {
  return renderToStaticMarkup(
    <QueryClientProvider client={client}>
      <RepositoriesPage />
    </QueryClientProvider>,
  )
}

describe('RepositoriesPage container', () => {
  it('renders the loading skeleton on first paint (pending query)', () => {
    vi.stubGlobal('fetch', vi.fn(() => jsonResponse(200, { items: [], count: 0 })))
    const client = new QueryClient()

    const html = renderPage(client)

    expect(html).toContain('animate-pulse')
  })

  it('renders the repository table from cached query data', () => {
    const repo = makeRepository({ full_name: 'mason/cached-repo' })
    const client = new QueryClient()
    client.setQueryData(repositoriesQueryKey, { items: [repo], count: 1 })

    const html = renderPage(client)

    expect(html).toContain('mason/cached-repo')
    expect(html).toContain('PUBLIC')
    expect(html).not.toContain('animate-pulse')
  })

  it('renders the empty state when the cache holds an empty list', () => {
    const client = new QueryClient()
    client.setQueryData(repositoriesQueryKey, { items: [], count: 0 })

    const html = renderPage(client)

    expect(html).toContain('저장소가 없습니다')
  })
})