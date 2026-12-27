/**
 * Phase 7-7 (R-X1/R-X5 item 4): decision history pure helper tests — the
 * final-category badge wire-vocabulary mapping (6 values incl.
 * DELETE_CANDIDATE — R-D2.1), the select options constant, and the
 * decision-source label (FR-10 separation — "직접 결정" vs "추천 참조").
 */
import { describe, expect, it } from 'vitest'
import {
  FINAL_CATEGORY_OPTIONS,
  decisionHistoryHref,
  decisionSourceLabel,
  finalCategoryBadge,
} from './decisionHistoryHelpers.ts'

describe('finalCategoryBadge (6-value wire vocabulary)', () => {
  it('uses the wire token verbatim as the label — DELETE_CANDIDATE included (R-D2.1)', () => {
    for (const category of FINAL_CATEGORY_OPTIONS) {
      expect(finalCategoryBadge(category).label).toBe(category)
    }
    // The user-path validity pin: DELETE_CANDIDATE is a first-class option.
    expect(finalCategoryBadge('DELETE_CANDIDATE').label).toBe('DELETE_CANDIDATE')
  })

  it('distinguishes the outcome families with the shared badge palette', () => {
    expect(finalCategoryBadge('KEEP').styles).toBe('bg-green-100 text-green-800')
    expect(finalCategoryBadge('IMPROVE').styles).toBe('bg-amber-100 text-amber-800')
    expect(finalCategoryBadge('DELETE_CANDIDATE').styles).toBe('bg-red-100 text-red-800')
    expect(finalCategoryBadge('ARCHIVE_CANDIDATE').styles).toBe('bg-gray-100 text-gray-700')
    expect(finalCategoryBadge('PIN_CANDIDATE').styles).toBe('bg-blue-100 text-blue-800')
    expect(finalCategoryBadge('NEEDS_REVIEW').styles).toBe('bg-blue-100 text-blue-800')
  })
})

describe('FINAL_CATEGORY_OPTIONS (the form select vocabulary)', () => {
  it('lists exactly the six wire categories in wire order — every user path valid', () => {
    expect(FINAL_CATEGORY_OPTIONS).toEqual([
      'PIN_CANDIDATE',
      'KEEP',
      'IMPROVE',
      'ARCHIVE_CANDIDATE',
      'DELETE_CANDIDATE',
      'NEEDS_REVIEW',
    ])
    expect(FINAL_CATEGORY_OPTIONS).toHaveLength(6)
  })
})

describe('decisionSourceLabel (FR-10 — AI 추천과 사용자 결정 분리)', () => {
  it('labels a null recommendation reference as 직접 결정', () => {
    expect(decisionSourceLabel(null)).toBe('직접 결정')
  })

  it('labels a present recommendation reference as 추천 참조', () => {
    expect(decisionSourceLabel('00000000-0000-4000-8000-00000000000c')).toBe('추천 참조')
  })
})

describe('decisionHistoryHref (R-X3 cross-navigation target)', () => {
  it('builds the Decision History route for a repository id (verbatim interpolation)', () => {
    expect(decisionHistoryHref('00000000-0000-4000-8000-000000000001')).toBe(
      '/repositories/00000000-0000-4000-8000-000000000001/decisions',
    )
  })
})