/**
 * Phase 7-6 (R-E2/R-E6 item 5) + Phase 7-7 (R-X2): evaluation review pure
 * helper tests — the score 보류 discipline (null is the deferred-judgement
 * vocabulary, never 0; a real 0 is a legitimate score), the
 * confidence/recommended-category badge wire-vocabulary mapping, the
 * criterion→Evidence highlight link builder, and the Flow D spec-failure
 * mapping (the describeTriggerError convention — fixed message verbatim +
 * guidance kind).
 */
import { describe, expect, it } from 'vitest'
import { ApiRequestError } from '../api/http.ts'
import {
  confidenceBadge,
  describeSpecError,
  evidenceExplorerHref,
  recommendedCategoryBadge,
  scoreBadge,
} from './evaluationReviewHelpers.ts'

const RUN_ID = '00000000-0000-4000-8000-00000000000a'
const EVIDENCE_ID = '00000000-0000-4000-8000-0000000000e1'

describe('scoreBadge (보류 discipline — P7-2 contract 계승)', () => {
  it('renders a null score as the 보류 vocabulary — never 0', () => {
    const badge = scoreBadge(null)
    expect(badge.label).toBe('보류')
    // The zero-substitution ban, pinned: the label is not the string "0".
    expect(badge.label).not.toBe('0')
    expect(badge.styles).toBe('bg-gray-100 text-gray-700')
  })

  it('renders real scores verbatim — 0 is a legitimate score, not 보류', () => {
    expect(scoreBadge(0).label).toBe('0')
    expect(scoreBadge(72).label).toBe('72')
    expect(scoreBadge(100).label).toBe('100')
    expect(scoreBadge(0).styles).toBe('bg-blue-100 text-blue-800')
  })
})

describe('confidenceBadge (HIGH/MEDIUM/LOW wire vocabulary)', () => {
  it('maps each label verbatim with its outcome-family color', () => {
    expect(confidenceBadge('HIGH')).toEqual({ label: 'HIGH', styles: 'bg-green-100 text-green-800' })
    expect(confidenceBadge('MEDIUM')).toEqual({ label: 'MEDIUM', styles: 'bg-amber-100 text-amber-800' })
    expect(confidenceBadge('LOW')).toEqual({ label: 'LOW', styles: 'bg-red-100 text-red-800' })
  })
})

describe('recommendedCategoryBadge (6-value wire vocabulary)', () => {
  it('uses the wire token verbatim as the label', () => {
    const categories = [
      'PIN_CANDIDATE',
      'KEEP',
      'IMPROVE',
      'ARCHIVE_CANDIDATE',
      'DELETE_CANDIDATE',
      'NEEDS_REVIEW',
    ] as const
    for (const category of categories) {
      expect(recommendedCategoryBadge(category).label).toBe(category)
    }
  })

  it('distinguishes the outcome families with color', () => {
    expect(recommendedCategoryBadge('KEEP').styles).toBe('bg-green-100 text-green-800')
    expect(recommendedCategoryBadge('IMPROVE').styles).toBe('bg-amber-100 text-amber-800')
    expect(recommendedCategoryBadge('DELETE_CANDIDATE').styles).toBe('bg-red-100 text-red-800')
    expect(recommendedCategoryBadge('ARCHIVE_CANDIDATE').styles).toBe('bg-gray-100 text-gray-700')
  })
})

describe('evidenceExplorerHref (R-E2 criterion-Evidence 연결)', () => {
  it('builds the Evidence Explorer route with the ?evidence= highlight parameter', () => {
    expect(evidenceExplorerHref(RUN_ID, EVIDENCE_ID)).toBe(
      `/analysis-runs/${RUN_ID}/evidence?evidence=${EVIDENCE_ID}`,
    )
  })
})

describe('describeSpecError (R-X2 Flow D — fixed message verbatim)', () => {
  it('keeps the 409 fixed message verbatim with the conflict kind', () => {
    expect(
      describeSpecError(
        new ApiRequestError(
          409,
          'HTTP_409',
          'improvement spec cannot be generated for this run',
          null,
        ),
      ),
    ).toEqual({
      kind: 'conflict',
      message: 'improvement spec cannot be generated for this run',
    })
  })

  it('maps other statuses / non-Api errors to the generic other kind', () => {
    const notFound = describeSpecError(
      new ApiRequestError(404, 'HTTP_404', 'analysis run not found', null),
    )
    expect(notFound.kind).toBe('other')
    expect(notFound.message).toBe('analysis run not found')

    const generic = describeSpecError(new Error('boom'))
    expect(generic.kind).toBe('other')
    expect(generic.message).toBe('명세서 생성 중 알 수 없는 오류가 발생했습니다.')
  })
})