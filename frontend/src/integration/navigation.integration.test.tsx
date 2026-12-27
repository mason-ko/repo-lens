// @vitest-environment jsdom
/**
 * Navigation smoke (Phase 7-8, R-Y5 OPTIONAL item — adopted because it is
 * cheap): client-side navigation between the REAL screens through the
 * actual App route table. App.test.tsx pins static route mounting via
 * renderToStaticMarkup; this pins live nav clicks in the jsdom environment
 * (Dashboard → global nav '저장소' → Explorer), which exercises the
 * router's intercept + the shared ['repositories'] query key across the
 * two surfaces. Phase 8-6 extends the smoke with the fourth nav link
 * (Dashboard → global nav '비교' → Comparison screen — the Flow C global
 * surface); the existing smoke is unmodified.
 *
 * Infrastructure per the R-Y5 rulings: per-file docblock jsdom
 * environment, fresh QueryClient (retry: false), MemoryRouter, per-file
 * stubFetch. Fixtures stand in for the backend (:198 "실제 데이터" remains
 * owner-pending — GITHUB_TOKEN absent; no fulfillment is claimed).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { jsonResponse, makeRepository } from '../test/fixtures.ts'
import App from '../App.tsx'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('App navigation smoke', () => {
  it('navigates from the Dashboard to the repositories Explorer via the global nav', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) => {
        // The only query on both surfaces: GET /repositories (the shared
        // key). The empty list is the honest state on both screens.
        if (url.endsWith('/repositories')) return jsonResponse(200, { items: [], count: 0 })
        throw new Error(`unexpected fetch: ${url}`)
      }),
    )

    render(
      <QueryClientProvider
        client={new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })}
      >
        <MemoryRouter initialEntries={['/']}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>,
    )

    // Dashboard first paint (h1 chrome + the honest empty state).
    await screen.findByRole('heading', { name: 'Dashboard', level: 1 })
    await screen.findByText(/저장소가 없습니다/)

    // Global nav → the repositories Explorer (live client-side route
    // change through the real AppShell NavLink).
    fireEvent.click(screen.getByRole('link', { name: '저장소' }))
    await screen.findByRole('heading', { name: 'RepoLens', level: 1 })
    expect(screen.getByRole('button', { name: '동기화' })).toBeTruthy()
    await screen.findByText(/저장소가 없습니다/)
  })

  it('navigates from the Dashboard to the Comparison screen via the global nav (Phase 8-6)', async () => {
    const repoB = makeRepository({
      id: '00000000-0000-4000-8000-000000000002',
      full_name: 'mason/repo-b',
      name: 'repo-b',
    })
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) => {
        // The Comparison screen's only query: GET /repositories (the
        // shared key). Two repositories keep the selection panel real;
        // the pair list query stays disabled (no selection yet).
        if (url.endsWith('/repositories')) {
          return jsonResponse(200, { items: [makeRepository(), repoB], count: 2 })
        }
        throw new Error(`unexpected fetch: ${url}`)
      }),
    )

    render(
      <QueryClientProvider
        client={new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })}
      >
        <MemoryRouter initialEntries={['/']}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>,
    )

    // Dashboard first paint.
    await screen.findByRole('heading', { name: 'Dashboard', level: 1 })

    // Global nav → the Comparison screen (live client-side route change
    // through the real AppShell NavLink — the fourth nav link).
    fireEvent.click(screen.getByRole('link', { name: '비교' }))
    await screen.findByRole('heading', { name: 'Comparison', level: 1 })
    // The trigger button is screen chrome — renders in every state.
    expect(screen.getByRole('button', { name: '비교 실행' })).toBeTruthy()
  })
})