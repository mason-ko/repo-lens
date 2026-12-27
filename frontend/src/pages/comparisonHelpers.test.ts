/**
 * Phase 8-6 (R-86.3/R-86.4): comparison helpers pure tests — the
 * relation-type badge vocabulary (Korean display label + the wire code
 * verbatim; POSSIBLE_DUPLICATE carries the POSSIBILITY label "중복 가능성",
 * never the assertive "중복"), the skip-reason display mapping (the five
 * pinned codes + the verbatim passthrough for an unpinned code), the
 * similarity-score 보류 discipline (null renders "보류", never 0; a real 0
 * renders 0 — the P7-6 scoreBadge convention), the trigger-summary line,
 * and `describeComparisonError` (the fixed-message verbatim + the
 * guidance-kind branches: network/gate/conflict/edge/repository/
 * incomplete/other).
 */
import { describe, expect, it } from 'vitest'
import { ApiRequestError } from '../api/http.ts'
import type { RelationType } from '../api/comparison.ts'
import {
  describeComparisonError,
  formatComparisonSummary,
  relationTypeBadge,
  similarityScoreBadge,
  skipReasonLabel,
} from './comparisonHelpers.ts'

const RELATION_TYPES: readonly RelationType[] = [
  'TECH_STACK_SIMILARITY',
  'STRUCTURE_SIMILARITY',
  'PURPOSE_SIMILARITY',
  'POSSIBLE_DUPLICATE',
]

describe('relationTypeBadge (R-86.3 — display label + verbatim code)', () => {
  it('maps the 4-value wire vocabulary to display labels with the code verbatim', () => {
    expect(relationTypeBadge('TECH_STACK_SIMILARITY').label).toBe('기술 스택 유사성')
    expect(relationTypeBadge('STRUCTURE_SIMILARITY').label).toBe('구조 유사성')
    expect(relationTypeBadge('PURPOSE_SIMILARITY').label).toBe('목적 유사성')
    for (const relationType of RELATION_TYPES) {
      const badge = relationTypeBadge(relationType)
      // The wire code stays observable verbatim beside the display label.
      expect(badge.code).toBe(relationType)
      expect(badge.styles).toBeTruthy()
    }
  })

  it('labels POSSIBLE_DUPLICATE as a POSSIBILITY — never the assertive 중복', () => {
    const badge = relationTypeBadge('POSSIBLE_DUPLICATE')
    expect(badge.label).toBe('중복 가능성')
    // The assertive judgment vocabulary is not invented in the UI (FR-08
    // :141-147 — the derivation rules are server-side, passthrough here).
    expect(badge.label).not.toBe('중복')
    expect(badge.styles).toContain('amber')
  })
})

describe('skipReasonLabel (R-86.3 — pinned codes + verbatim passthrough)', () => {
  it('maps the five pinned reason codes to display labels', () => {
    expect(skipReasonLabel('no_present_facts')).toBe('수집된 사실 없음')
    expect(skipReasonLabel('no_citable_evidence')).toBe('인용 가능한 근거 없음')
    expect(skipReasonLabel('unparseable_values')).toBe('값 해석 불가')
    expect(skipReasonLabel('no_usable_signals')).toBe('사용 가능한 신호 없음')
    expect(skipReasonLabel('deferred_judgement')).toBe('판정 보류')
  })

  it('renders an unpinned reason code verbatim — no vocabulary invented', () => {
    expect(skipReasonLabel('some_future_code')).toBe('some_future_code')
  })
})

describe('similarityScoreBadge (R-86.3 — null is 보류, never 0)', () => {
  it('renders a null score as the 보류 vocabulary — never 0', () => {
    const badge = similarityScoreBadge(null)
    expect(badge.label).toBe('보류')
    expect(badge.label).not.toBe('0')
  })

  it('renders an int score verbatim — including a real 0 (a zero is a real score)', () => {
    expect(similarityScoreBadge(85).label).toBe('85')
    expect(similarityScoreBadge(0).label).toBe('0')
  })
})

describe('formatComparisonSummary (R-86.3 — honest trigger summary)', () => {
  it('reports the relation and skip counts', () => {
    const summary = formatComparisonSummary({
      relations: [
        {
          id: '00000000-0000-4000-8000-0000000000d1',
          source_analysis_run_id: '00000000-0000-4000-8000-00000000000a',
          target_analysis_run_id: '00000000-0000-4000-8000-00000000000f',
          relation_type: 'PURPOSE_SIMILARITY',
          similarity_score: 85,
          explanation: '유사 설명',
          evidence_ids: [],
          created_at: '2026-12-28T10:00:00Z',
        },
      ],
      skips: [],
    })
    expect(summary).toBe('비교 완료 — 관계 1건 · 보류 0건')
  })

  it('reads zero rows + skips as the honest deferral state (criterion 4)', () => {
    const summary = formatComparisonSummary({ relations: [], skips: [{ relation_type: 'PURPOSE_SIMILARITY', reason: 'no_citable_evidence' }] })
    expect(summary).toBe('비교 완료 — 관계 0건 · 보류 1건')
  })
})

describe('describeComparisonError (R-86.4 — fixed message verbatim + guidance kind)', () => {
  it('maps the NETWORK_ERROR sentinel to the network kind', () => {
    const display = describeComparisonError(
      new ApiRequestError(0, 'NETWORK_ERROR', '백엔드 서버에 연결할 수 없습니다 — 서버가 실행 중인지 확인하세요.', null),
    )
    expect(display.kind).toBe('network')
    expect(display.message).toContain('백엔드 서버에 연결할 수 없습니다')
  })

  it('maps both LLM-gate 409s to the gate kind with the message verbatim', () => {
    const disabled = describeComparisonError(
      new ApiRequestError(409, 'HTTP_409', 'comparison requires llm evaluation to be enabled', null),
    )
    expect(disabled.kind).toBe('gate')
    expect(disabled.message).toBe('comparison requires llm evaluation to be enabled')

    const unset = describeComparisonError(
      new ApiRequestError(409, 'HTTP_409', 'comparison requires llm model to be configured', null),
    )
    expect(unset.kind).toBe('gate')
    expect(unset.message).toBe('comparison requires llm model to be configured')
  })

  it('maps the conflict 409 to the conflict kind (distinct from the gate 409s)', () => {
    const display = describeComparisonError(
      new ApiRequestError(409, 'HTTP_409', 'comparison already exists for the selected repositories', null),
    )
    expect(display.kind).toBe('conflict')
    expect(display.message).toBe('comparison already exists for the selected repositories')
  })

  it('maps an unrecognized 409 to the other kind — no invented distinction', () => {
    const display = describeComparisonError(
      new ApiRequestError(409, 'HTTP_409', 'some other 409', null),
    )
    expect(display.kind).toBe('other')
  })

  it('maps the self-pair 422 to the edge kind with the fixed message verbatim', () => {
    const display = describeComparisonError(
      new ApiRequestError(422, 'HTTP_422', 'comparison requires two distinct repositories', null),
    )
    expect(display.kind).toBe('edge')
    expect(display.message).toBe('comparison requires two distinct repositories')
  })

  it('maps the 404 to the repository kind verbatim', () => {
    const display = describeComparisonError(
      new ApiRequestError(404, 'HTTP_404', 'repository not found', null),
    )
    expect(display.kind).toBe('repository')
    expect(display.message).toBe('repository not found')
  })

  it('maps the 502 to the incomplete kind verbatim', () => {
    const display = describeComparisonError(
      new ApiRequestError(502, 'HTTP_502', 'comparison did not complete', null),
    )
    expect(display.kind).toBe('incomplete')
    expect(display.message).toBe('comparison did not complete')
  })

  it('falls back to the generic message for a non-ApiRequestError', () => {
    const display = describeComparisonError(new Error('boom'))
    expect(display.kind).toBe('other')
    expect(display.message).toBe('비교 트리거 중 알 수 없는 오류가 발생했습니다.')
  })
})