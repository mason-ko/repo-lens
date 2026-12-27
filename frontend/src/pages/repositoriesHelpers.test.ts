/**
 * Phase 1-4: pure UI helper tests — selection toggle semantics (client-side
 * only, §7.2 decision 5) and ISO date formatting. Phase 2-2 adds the clone
 * helpers: round-result aggregation (§7.3 decision 9), failed-id extraction
 * for retry (§7.3 decision 8), and the summary string. Phase 7-8 (R-Y3)
 * adds the display sort: the service-order identity, the full_name
 * codepoint order (locale-independent determinism), and immutability.
 */
import { describe, expect, it } from 'vitest'
import {
  makeCloneItem,
  makeCloneResult,
  makeFailedCloneItem,
  makeRepository,
} from '../test/fixtures.ts'
import {
  applyCloneResult,
  failedIdsOf,
  formatDate,
  formatCloneSummary,
  sortRepositories,
  toggleSelection,
  type CloneRowState,
} from './repositoriesHelpers.ts'

const id1 = '00000000-0000-4000-8000-000000000001'
const id2 = '00000000-0000-4000-8000-000000000002'
const id3 = '00000000-0000-4000-8000-000000000003'

function emptyState(): CloneRowState {
  return { clonedIds: new Set(), clonePaths: new Map() }
}

describe('toggleSelection', () => {
  it('adds an id that is not selected', () => {
    const next = toggleSelection(new Set(['a']), 'b')
    expect(next.has('b')).toBe(true)
    expect(next.has('a')).toBe(true)
  })

  it('removes an id that is already selected', () => {
    const next = toggleSelection(new Set(['a', 'b']), 'a')
    expect(next.has('a')).toBe(false)
    expect(next.has('b')).toBe(true)
  })

  it('does not mutate the previous set (immutable state update)', () => {
    const previous = new Set(['a'])
    toggleSelection(previous, 'b')
    expect(previous.has('b')).toBe(false)
    expect(previous.size).toBe(1)
  })
})

describe('formatDate', () => {
  it('renders the ISO date part (YYYY-MM-DD)', () => {
    expect(formatDate('2026-12-20T14:30:00Z')).toBe('2026-12-20')
  })

  it('renders an em dash for null (missing data is not a negative fact)', () => {
    expect(formatDate(null)).toBe('—')
  })

  it('renders an em dash for values that are not ISO dates', () => {
    expect(formatDate('not-a-date')).toBe('—')
  })
})

describe('applyCloneResult', () => {
  it('accumulates cloned ids and paths from SUCCEEDED items', () => {
    const result = makeCloneResult({
      results: [
        makeCloneItem({ repository_id: id1, local_path: 'mason/one' }),
        makeCloneItem({ repository_id: id2, local_path: 'mason/two' }),
      ],
    })

    const next = applyCloneResult(emptyState(), result)

    expect(next.clonedIds.has(id1)).toBe(true)
    expect(next.clonedIds.has(id2)).toBe(true)
    expect(next.clonePaths.get(id1)).toBe('mason/one')
    expect(next.clonePaths.get(id2)).toBe('mason/two')
  })

  it('ignores FAILED items (no id, no path added)', () => {
    const result = makeCloneResult({
      results: [makeFailedCloneItem({ repository_id: id1 })],
    })

    const next = applyCloneResult(emptyState(), result)

    expect(next.clonedIds.size).toBe(0)
    expect(next.clonePaths.size).toBe(0)
  })

  it('never removes previous entries (a later failed update keeps badge/path)', () => {
    const prev: CloneRowState = {
      clonedIds: new Set([id1]),
      clonePaths: new Map([[id1, 'mason/one']]),
    }
    const result = makeCloneResult({
      results: [
        makeFailedCloneItem({
          repository_id: id1,
          error: { code: 'MERGE_DIVERGED', message: 'diverged', retryable: false },
        }),
      ],
    })

    const next = applyCloneResult(prev, result)

    expect(next.clonedIds.has(id1)).toBe(true)
    expect(next.clonePaths.get(id1)).toBe('mason/one')
  })

  it('skips SUCCEEDED items without a local_path (defensive)', () => {
    const result = makeCloneResult({
      results: [makeCloneItem({ repository_id: id1, local_path: null })],
    })

    const next = applyCloneResult(emptyState(), result)

    expect(next.clonedIds.size).toBe(0)
    expect(next.clonePaths.size).toBe(0)
  })

  it('does not mutate the previous state (immutable)', () => {
    const prev = emptyState()
    const result = makeCloneResult({
      results: [makeCloneItem({ repository_id: id1, local_path: 'mason/one' })],
    })

    applyCloneResult(prev, result)

    expect(prev.clonedIds.size).toBe(0)
    expect(prev.clonePaths.size).toBe(0)
  })
})

describe('failedIdsOf', () => {
  it('extracts the ids that FAILED in the round (retry selection — §7.3 decision 8)', () => {
    const result = makeCloneResult({
      results: [
        makeCloneItem({ repository_id: id1 }),
        makeFailedCloneItem({ repository_id: id2 }),
        makeFailedCloneItem({ repository_id: id3 }),
      ],
    })

    expect(failedIdsOf(result)).toEqual([id2, id3])
  })

  it('returns an empty list when every item succeeded', () => {
    const result = makeCloneResult({ results: [makeCloneItem({ repository_id: id1 })] })

    expect(failedIdsOf(result)).toEqual([])
  })

  it('returns an empty list for null (never cloned)', () => {
    expect(failedIdsOf(null)).toEqual([])
  })
})

describe('formatCloneSummary', () => {
  it('renders 클론 성공 N · 실패 N from the round counts', () => {
    const result = makeCloneResult({
      results: [
        makeCloneItem({ repository_id: id1 }),
        makeCloneItem({ repository_id: id2 }),
        makeFailedCloneItem({ repository_id: id3 }),
      ],
    })

    expect(formatCloneSummary(result)).toBe('클론 성공 2 · 실패 1')
  })

  it('renders zero counts for an empty round', () => {
    expect(formatCloneSummary(makeCloneResult({ results: [] }))).toBe('클론 성공 0 · 실패 0')
  })
})

describe('sortRepositories (P7-8 R-Y3 — display-layer sort)', () => {
  const zeta = makeRepository({ id: id1, full_name: 'zeta/org' })
  const alpha = makeRepository({ id: id2, full_name: 'alpha/org' })
  const upperCase = makeRepository({ id: id3, full_name: 'mason/Zebra' })
  const lowerCase = makeRepository({
    id: '00000000-0000-4000-8000-000000000004',
    full_name: 'mason/apple',
  })

  it('service mode is the identity — the fetch order IS the render order', () => {
    const items = [zeta, alpha]
    const sorted = sortRepositories(items, 'service')
    expect(sorted.map((repo) => repo.full_name)).toEqual(['zeta/org', 'alpha/org'])
    // A new array — the query result is never the rendered array itself.
    expect(sorted).not.toBe(items)
  })

  it('name mode orders by full_name codepoints — deterministic, locale-independent', () => {
    // Codepoint order: 'Z' (U+005A) sorts BEFORE 'a' (U+0061). A locale
    // comparison (localeCompare) orders this pair the other way in common
    // locales — the codepoint rule keeps the display order deterministic
    // (R-Y3: locale 의존 회피로 결정론 확보).
    const sorted = sortRepositories([lowerCase, upperCase], 'name')
    expect(sorted.map((repo) => repo.full_name)).toEqual(['mason/Zebra', 'mason/apple'])

    const two = sortRepositories([zeta, alpha], 'name')
    expect(two.map((repo) => repo.full_name)).toEqual(['alpha/org', 'zeta/org'])
  })

  it('never mutates the input array (either mode)', () => {
    const items = [zeta, alpha]
    sortRepositories(items, 'name')
    sortRepositories(items, 'service')
    expect(items.map((repo) => repo.full_name)).toEqual(['zeta/org', 'alpha/org'])
  })
})