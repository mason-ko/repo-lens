/**
 * Shared test fixtures (Phase 1-4, Phase 2-2 clone). Contract-shaped
 * `RepositoryOut` and clone-result values for fetch-mock and render tests.
 * Colocated under src/test/ by worker decision — no test framework directory
 * existed before this task.
 */
import type { CloneItemResult, CloneResult, RepositoryOut } from '../api/repositories.ts'

export function makeRepository(overrides: Partial<RepositoryOut> = {}): RepositoryOut {
  return {
    id: '00000000-0000-4000-8000-000000000001',
    provider: 'GITHUB',
    external_id: 123456789,
    full_name: 'mason/repo-lens',
    name: 'repo-lens',
    description: 'Local-first repository intelligence tool',
    visibility: 'PUBLIC',
    html_url: 'https://github.com/mason/repo-lens',
    clone_url: 'https://github.com/mason/repo-lens.git',
    default_branch: 'main',
    created_at_remote: '2026-01-15T09:00:00Z',
    updated_at_remote: '2026-12-20T14:30:00Z',
    last_commit_at_remote: '2026-12-19T18:00:00Z',
    last_synced_at: '2026-12-27T08:00:00Z',
    created_at: '2026-12-27T08:00:00Z',
    updated_at: '2026-12-27T08:00:00Z',
    ...overrides,
  }
}

/** JSON Response helper for fetch mocks. */
export function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json' },
  })
}

/** A SUCCEEDED clone item (contract shape, §7.3 pinned block). */
export function makeCloneItem(overrides: Partial<CloneItemResult> = {}): CloneItemResult {
  return {
    repository_id: '00000000-0000-4000-8000-000000000001',
    status: 'SUCCEEDED',
    operation: 'clone',
    local_path: 'mason/repo-lens',
    error: null,
    ...overrides,
  }
}

/** A FAILED clone item with a retryable NETWORK error by default. */
export function makeFailedCloneItem(overrides: Partial<CloneItemResult> = {}): CloneItemResult {
  return makeCloneItem({
    status: 'FAILED',
    local_path: null,
    error: { code: 'NETWORK', message: '네트워크 오류', retryable: true },
    ...overrides,
  })
}

/**
 * A clone round result; counts default to the results array (override both
 * to exercise the contract's explicit `succeeded`/`failed` fields).
 */
export function makeCloneResult(overrides: Partial<CloneResult> = {}): CloneResult {
  const results = overrides.results ?? [makeCloneItem()]
  return {
    results,
    succeeded: results.filter((item) => item.status === 'SUCCEEDED').length,
    failed: results.filter((item) => item.status === 'FAILED').length,
    ...overrides,
  }
}