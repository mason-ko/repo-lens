/**
 * Phase 7-5 (R-D1): dashboard summary helpers — pure-function tests (no
 * DOM). The honest version: counts + top-5 recency derived client-side from
 * the repositories list (no aggregate endpoint exists).
 */
import { describe, expect, it } from 'vitest'
import { makeRepository } from '../test/fixtures.ts'
import { recentSyncKey, summarizeRepositories } from './dashboardHelpers.ts'

const id = (n: number): string => `00000000-0000-4000-8000-00000000000${n}`

describe('recentSyncKey', () => {
  it('uses last_synced_at when synced and falls back to updated_at', () => {
    const synced = makeRepository({ last_synced_at: '2026-12-27T08:00:00Z' })
    const unsynced = makeRepository({
      last_synced_at: null,
      updated_at: '2026-12-20T14:30:00Z',
    })
    expect(recentSyncKey(synced)).toBe('2026-12-27T08:00:00Z')
    expect(recentSyncKey(unsynced)).toBe('2026-12-20T14:30:00Z')
  })
})

describe('summarizeRepositories', () => {
  it('counts total and synced repositories (synced = last_synced_at != null)', () => {
    const summary = summarizeRepositories({
      items: [makeRepository(), makeRepository({ id: id(2), last_synced_at: null })],
      count: 2,
    })
    expect(summary.total).toBe(2)
    expect(summary.synced).toBe(1)
  })

  it('ranks recent syncs by last_synced_at ?? updated_at DESC and slices the top 5', () => {
    const items = [
      // Key 2026-12-22 — the 6th, must fall outside the top-5 slice.
      makeRepository({ id: id(6), last_synced_at: '2026-12-22T00:00:00Z' }),
      // Key 2026-12-27 — newest (synced).
      makeRepository({ id: id(1), last_synced_at: '2026-12-27T00:00:00Z' }),
      // Key 2026-12-26 via the updated_at fallback (never synced).
      makeRepository({ id: id(2), last_synced_at: null, updated_at: '2026-12-26T00:00:00Z' }),
      makeRepository({ id: id(3), last_synced_at: '2026-12-25T00:00:00Z' }),
      makeRepository({ id: id(4), last_synced_at: '2026-12-24T00:00:00Z' }),
      makeRepository({ id: id(5), last_synced_at: '2026-12-23T00:00:00Z' }),
    ]

    const summary = summarizeRepositories({ items, count: items.length })

    expect(summary.recentSyncs.map((repo) => repo.id)).toEqual([id(1), id(2), id(3), id(4), id(5)])
    expect(summary.recentSyncs).toHaveLength(5)
  })

  it('does not mutate the input list (the sort works on a copy)', () => {
    const items = [
      makeRepository({ id: id(1), last_synced_at: '2026-12-27T00:00:00Z' }),
      makeRepository({ id: id(2), last_synced_at: '2026-12-20T00:00:00Z' }),
    ]

    summarizeRepositories({ items, count: 2 })

    expect(items.map((repo) => repo.id)).toEqual([id(1), id(2)])
  })

  it('yields zero counts and an empty list for an empty payload', () => {
    const summary = summarizeRepositories({ items: [], count: 0 })
    expect(summary.total).toBe(0)
    expect(summary.synced).toBe(0)
    expect(summary.recentSyncs).toEqual([])
  })
})