/**
 * Phase 7-6 (R-E2/R-E6 item 2): evaluation review view render tests via
 * react-dom/server (no DOM, no testing-library — project convention).
 * Covers the four UI states (loading/error/empty/loaded), the score 보류
 * discipline (null renders "보류", never 0; a real 0 renders 0), the
 * reasoning exposure, the criterion→Evidence highlight links, the honest
 * empty-evidence_ids state, and the recommendation panel (including the
 * 200+null "추천 미생성" honest state — not an error). Renders inside
 * MemoryRouter — the view carries react-router `Link`s (the evidence
 * links).
 */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { ApiRequestError } from '../api/http.ts'
import { makeEvaluation, makeRecommendation } from '../test/fixtures.ts'
import { EvaluationReviewView } from './EvaluationReviewView.tsx'
import type { EvaluationReviewViewProps } from './EvaluationReviewView.tsx'

const runId = '00000000-0000-4000-8000-00000000000a'
const evidenceIdOne = '00000000-0000-4000-8000-0000000000e1'
const evidenceIdTwo = '00000000-0000-4000-8000-0000000000e2'

const evaluation = makeEvaluation()
const evaluationList = { items: [evaluation], count: 1 }
const recommendation = makeRecommendation()

function viewProps(overrides: Partial<EvaluationReviewViewProps> = {}): EvaluationReviewViewProps {
  return {
    runId,
    isLoading: false,
    error: null,
    evaluations: null,
    onRetry: () => {},
    recommendationIsLoading: false,
    recommendationError: null,
    recommendation: null,
    onRetryRecommendation: () => {},
    ...overrides,
  }
}

function render(overrides: Partial<EvaluationReviewViewProps> = {}): string {
  return renderToStaticMarkup(
    <MemoryRouter>
      <EvaluationReviewView {...viewProps(overrides)} />
    </MemoryRouter>,
  )
}

describe('EvaluationReviewView states', () => {
  it('renders the loading skeletons while both queries are pending', () => {
    const html = render({ isLoading: true, recommendationIsLoading: true })
    expect(html).toContain('Evaluation Review')
    expect(html).toContain('animate-pulse')
    expect(html).toContain('aria-busy="true"')
  })

  it('renders the error state with the verbatim backend message and retry', () => {
    const html = render({ error: new ApiRequestError(404, 'HTTP_404', 'analysis run not found', null) })
    expect(html).toContain('평가 목록을 불러오지 못했습니다: analysis run not found')
    expect(html).toContain('다시 시도')
    expect(html).toContain('role="alert"')
  })

  it('renders the honest empty-list guidance (not a negative fact)', () => {
    const html = render({ evaluations: { items: [], count: 0 } })
    expect(html).toContain('평가 기록 없음 — run 상태는 Detail 허브에서 확인하세요.')
    // The recommendation section keeps its own honest state independently.
    expect(html).toContain('추천 미생성')
  })

  it('warns inline on a stale refetch failure while keeping the rows visible', () => {
    const html = render({
      evaluations: evaluationList,
      error: new ApiRequestError(500, 'HTTP_500', '서버 오류', null),
    })
    expect(html).toContain('평가 목록 갱신 실패: 서버 오류')
    expect(html).toContain('이전 조회 결과입니다')
    expect(html).toContain('documentation')
  })
})

describe('EvaluationReviewView evaluation rows', () => {
  it('renders the criterion, score/confidence badges, full reasoning and the evidence links', () => {
    const twoEvidence = makeEvaluation({ evidence_ids: [evidenceIdOne, evidenceIdTwo] })
    const html = render({
      evaluations: { items: [twoEvidence], count: 1 },
      recommendation,
    })

    // Criterion wire identifier verbatim + score/confidence badges + date.
    expect(html).toContain('>documentation</h3>')
    expect(html).toContain('>72</span>')
    expect(html).toContain('>HIGH</span>')
    expect(html).toContain('2026-12-27')
    // Reasoning — the review surface exposes it in full (P7-2 지위).
    expect(html).toContain('README exists and describes the setup steps.')
    // criterion-Evidence 연결 (:193) — highlight-parameter links per id.
    expect(html).toContain(`href="/analysis-runs/${runId}/evidence?evidence=${evidenceIdOne}"`)
    expect(html).toContain(`href="/analysis-runs/${runId}/evidence?evidence=${evidenceIdTwo}"`)
    // No spec generation/copy button (Flow D is P7-7).
    expect(html).not.toContain('명세서')
  })

  it('renders a null score as 보류 — never as 0 — while a real 0 stays a score', () => {
    const deferred = render({
      evaluations: { items: [makeEvaluation({ score: null })], count: 1 },
    })
    expect(deferred).toContain('>보류</span>')
    // The zero-substitution ban, pinned at the markup level: no 0 badge.
    expect(deferred).not.toContain('>0</span>')

    const zero = render({ evaluations: { items: [makeEvaluation({ score: 0 })], count: 1 } })
    expect(zero).toContain('>0</span>')
    expect(zero).not.toContain('보류')
  })

  it('renders limitations/missing_information when present and omits empty rows', () => {
    const withLists = render({
      evaluations: {
        items: [makeEvaluation({ limitations: ['커버리지 한계'], missing_information: ['CI 정보 부재'] })],
        count: 1,
      },
    })
    expect(withLists).toContain('제한 사항')
    expect(withLists).toContain('커버리지 한계')
    expect(withLists).toContain('누락 정보')
    expect(withLists).toContain('CI 정보 부재')

    // The default fixture has limitations [] and missing_information null —
    // both rows are omitted (빈 배열이면 행 생략).
    const plain = render({ evaluations: evaluationList })
    expect(plain).not.toContain('제한 사항')
    expect(plain).not.toContain('누락 정보')
  })

  it('shows the honest no-citation state for empty evidence_ids (not a negative fact)', () => {
    const html = render({
      evaluations: { items: [makeEvaluation({ evidence_ids: [] })], count: 1 },
    })
    expect(html).toContain('인용 Evidence 없음')
    expect(html).toContain('grounding 없이 생성된 상태')
    // No evidence link is invented for the empty list.
    expect(html).not.toContain(`/analysis-runs/${runId}/evidence?evidence=`)
  })
})

describe('EvaluationReviewView recommendation panel', () => {
  it('renders the category/confidence badges, summary, rationale and run reference', () => {
    const html = render({ evaluations: evaluationList, recommendation })
    expect(html).toContain('>KEEP</span>')
    expect(html).toContain('>MEDIUM</span>')
    expect(html).toContain('저장소는 현행 상태를 유지할 수 있습니다.')
    expect(html).toContain('평가 근거 요약')
    expect(html).toContain(`분석 run ${recommendation.analysis_run_id}`)
  })

  it('renders the 200+null absence as the honest "추천 미생성" state — not an error', () => {
    const html = render({ evaluations: evaluationList, recommendation: null })
    expect(html).toContain('추천 미생성')
    // No alert: absence is a state, not a failure ("결측은 부정 사실 아님").
    expect(html).not.toContain('role="alert"')
  })

  it('renders the recommendation query error separately from the absence state', () => {
    const html = render({
      evaluations: evaluationList,
      recommendationError: new ApiRequestError(404, 'HTTP_404', 'analysis run not found', null),
    })
    expect(html).toContain('추천을 불러오지 못했습니다: analysis run not found')
    expect(html).toContain('다시 시도')
    // The error takes precedence over the absence presentation.
    expect(html).not.toContain('추천 미생성')
  })
})