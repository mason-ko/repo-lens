/**
 * Phase 7-6 (R-E2/R-E6 item 2) + Phase 7-7 (R-X2 Flow D extension):
 * evaluation review view render tests via react-dom/server (no DOM, no
 * testing-library — project convention). Covers the four UI states
 * (loading/error/empty/loaded), the score 보류 discipline (null renders
 * "보류", never 0; a real 0 renders 0), the reasoning exposure, the
 * criterion→Evidence highlight links, the honest empty-evidence_ids
 * state, the recommendation panel (including the 200+null "추천 미생성"
 * honest state — not an error), and the Flow D spec actions (generate
 * button visibility branch, raw-markdown pre display, copy button +
 * feedback lines, the 409 fixed-message verbatim + guidance, pending
 * disabled). Renders inside MemoryRouter — the view carries react-router
 * `Link`s (the evidence links).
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

/**
 * A realistic FR-11 spec markdown (the backend generator's section order
 * and weak-row line shape — the raw text stays observable in the pre
 * block, no rendering library).
 */
const specMarkdown = [
  '# 개선 작업 명세서 — mason/repo-lens',
  '',
  '- 생성 출처: RepoLens 결정적 정책',
  '- 생성 경고: AI 파생 초안 — 사용자 검토 필요',
  '',
  '## 개선 목표',
  '',
  '- documentation: 현재 score 45 — 60 이상 상승 방향',
  '',
  '## 관련 근거',
  '',
  '## 작업 범위',
  '',
  '## 금지 사항',
  '',
  '## 기대 결과',
  '',
  '## 완료 조건',
].join('\n')

function viewProps(overrides: Partial<EvaluationReviewViewProps> = {}): EvaluationReviewViewProps {
  return {
    runId,
    repositoryId: null,
    isLoading: false,
    error: null,
    evaluations: null,
    onRetry: () => {},
    recommendationIsLoading: false,
    recommendationError: null,
    recommendation: null,
    onRetryRecommendation: () => {},
    isSpecPending: false,
    specMarkdown: null,
    specFailure: null,
    copyFeedback: null,
    onGenerateSpec: () => {},
    onCopySpec: () => {},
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
    // The Flow D spec button now exists (P7-6 pinned its absence; P7-7
    // ruling R-X2 owns the generate/copy surface — the recommendation is
    // non-null here, so the button renders).
    expect(html).toContain('>개선 명세서 생성</button>')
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

describe('EvaluationReviewView cross-navigation link (R-X3 corrected)', () => {
  const repoId = '00000000-0000-4000-8000-000000000001'

  it('shows the Decision History link once the run-detail join resolves — regardless of the recommendation', () => {
    const withJoin = render({ evaluations: evaluationList, recommendation, repositoryId: repoId })
    expect(withJoin).toContain(`href="/repositories/${repoId}/decisions"`)
    expect(withJoin).toContain('>결정 이력</a>')

    // The corrected ruling: a direct decision is valid WITHOUT a
    // recommendation — the link shows in the 미생성 state too (the Flow D
    // spec button keeps its recommendation-non-null condition separately).
    const noRecommendation = render({
      evaluations: evaluationList,
      recommendation: null,
      repositoryId: repoId,
    })
    expect(noRecommendation).toContain('추천 미생성')
    expect(noRecommendation).toContain(`href="/repositories/${repoId}/decisions"`)
    expect(noRecommendation).not.toContain('개선 명세서 생성')
  })

  it('hides the link while the run-detail query is pending or failed (silent degradation)', () => {
    // repositoryId null = the join has not resolved (pending/failed) — the
    // auxiliary link hides with no error UI of its own.
    const html = render({ evaluations: evaluationList, recommendation })
    expect(html).not.toContain('/decisions"')
  })
})

describe('EvaluationReviewView Flow D spec actions (R-X2)', () => {
  it('shows the generate button only with a recommendation (absent in the 미생성 state)', () => {
    const withRecommendation = render({ evaluations: evaluationList, recommendation })
    expect(withRecommendation).toContain('>개선 명세서 생성</button>')

    // The absence state carries no spec actions (the button is the
    // recommendation-panel surface — R-X2 "non-null일 때만").
    const absent = render({ evaluations: evaluationList, recommendation: null })
    expect(absent).toContain('추천 미생성')
    expect(absent).not.toContain('개선 명세서 생성')
    expect(absent).not.toContain('>복사</button>')
  })

  it('disables the generate button while the spec mutation is pending', () => {
    const html = render({
      evaluations: evaluationList,
      recommendation,
      isSpecPending: true,
    })
    expect(html).toContain('>명세서 생성 중…</button>')
    expect(html).toContain('disabled=""')
  })

  it('renders the generated spec as raw markdown in a mono pre block with the copy button', () => {
    const html = render({
      evaluations: evaluationList,
      recommendation,
      specMarkdown,
    })
    // The copy deliverable IS raw markdown — FR-11 headings observable in
    // the source text (no rendering library, per R-X2).
    expect(html).toContain('<pre')
    expect(html).toContain('font-mono')
    expect(html).toContain('# 개선 작업 명세서 — mason/repo-lens')
    for (const heading of ['## 개선 목표', '## 관련 근거', '## 작업 범위', '## 금지 사항', '## 기대 결과', '## 완료 조건']) {
      expect(html).toContain(heading)
    }
    // The copy button (Flow D step 3) + the boundary note (step 4).
    expect(html).toContain('>복사</button>')
    expect(html).toContain('RepoLens는 코드를 수정하지 않습니다')
  })

  it('shows the 409 fixed message verbatim with the recommendation-state guidance', () => {
    const html = render({
      evaluations: evaluationList,
      recommendation,
      specFailure: new ApiRequestError(
        409,
        'HTTP_409',
        'improvement spec cannot be generated for this run',
        null,
      ),
    })
    expect(html).toContain('improvement spec cannot be generated for this run')
    expect(html).toContain('이 run에서는 생성할 수 없습니다 — 추천 상태를 확인하세요.')
    expect(html).toContain('role="alert"')
    // The single fixed message forbids inventing refusal-reason
    // distinctions — no per-cause wording is added.
    expect(html).not.toContain('IMPROVE 아님')
    expect(html).not.toContain('evaluations 비어')
  })

  it('renders the copy feedback lines (copied status / unsupported fallback)', () => {
    const copied = render({
      evaluations: evaluationList,
      recommendation,
      specMarkdown,
      copyFeedback: 'copied',
    })
    expect(copied).toContain('명세서를 클립보드에 복사했습니다')
    expect(copied).toContain('role="status"')

    const fallback = render({
      evaluations: evaluationList,
      recommendation,
      specMarkdown,
      copyFeedback: 'fallback',
    })
    expect(fallback).toContain('클립보드 복사를 사용할 수 없습니다')
    expect(fallback).toContain('직접 선택해 복사하세요')
  })
})

describe('EvaluationReviewView run status badge (P7-8 R-Y4)', () => {
  it('renders the run status badge in the header when the join resolves', () => {
    // The badge reuses the Detail hub's runStatusBadge — the FAILED wire
    // token verbatim + its color family. Context for a FAILED run's empty
    // evaluations (the honest-state reading aid).
    const html = render({
      evaluations: { items: [], count: 0 },
      recommendation,
      runStatus: 'FAILED',
    })
    expect(html).toContain('>FAILED</span>')
    expect(html).toContain('bg-red-100')
  })

  it('hides the badge while the run-detail join is pending or failed (honest null)', () => {
    // runStatus absent/null — an unresolved status is never rendered as
    // any status (the auxiliary-element silent-degradation convention).
    const html = render({
      evaluations: { items: [], count: 0 },
      recommendation,
    })
    expect(html).not.toContain('>FAILED</span>')
    expect(html).not.toContain('>PENDING</span>')
  })
})