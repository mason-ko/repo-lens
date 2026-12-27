/**
 * Phase 1-4: pure UI helper tests — selection toggle semantics (client-side
 * only, §7.2 decision 5) and ISO date formatting.
 */
import { describe, expect, it } from 'vitest'
import { formatDate, toggleSelection } from './repositoriesHelpers.ts'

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