/**
 * Phase 7-7 (R-X1/R-X5 item 3): decision history view render tests via
 * react-dom/server (no DOM, no testing-library — project convention; no
 * MemoryRouter — the view carries no react-router `Link`s, the W-11
 * convention). Covers the four UI states (loading/error/empty/loaded), the
 * current-decision panel (honest 200+null "아직 결정 없음" vs the loaded
 * badge/label/reason), the append-only history table (service order
 * passthrough — no re-sorting), the record-decision form (the six-option
 * select verbatim, the append-only control absence pin, the verbatim 422
 * fixed message, the pending disabled state).
 */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { ApiRequestError } from '../api/http.ts'
import type { DecisionOut } from '../api/decision.ts'
import { makeDecision } from '../test/fixtures.ts'
import { DecisionHistoryView } from './DecisionHistoryView.tsx'
import type { DecisionHistoryViewProps } from './DecisionHistoryView.tsx'

const repositoryId = '00000000-0000-4000-8000-000000000001'

const loadedCurrent = makeDecision()
const loadedHistory = { items: [loadedCurrent], count: 1 }

function viewProps(overrides: Partial<DecisionHistoryViewProps> = {}): DecisionHistoryViewProps {
  return {
    repositoryId,
    currentIsLoading: false,
    currentError: null,
    currentDecision: null,
    onRetryCurrent: () => {},
    historyIsLoading: false,
    historyError: null,
    history: null,
    onRetryHistory: () => {},
    isRecording: false,
    recordFailure: null,
    formCategory: 'NEEDS_REVIEW',
    formReason: '',
    onFormCategoryChange: () => {},
    onFormReasonChange: () => {},
    onSubmitDecision: () => {},
    ...overrides,
  }
}

function render(overrides: Partial<DecisionHistoryViewProps> = {}): string {
  return renderToStaticMarkup(<DecisionHistoryView {...viewProps(overrides)} />)
}

/** Count `<button` occurrences — the structural control census. */
function buttonCount(html: string): number {
  return (html.match(/<button/g) ?? []).length
}

describe('DecisionHistoryView states', () => {
  it('renders the loading skeletons while both queries are pending', () => {
    const html = render({ currentIsLoading: true, historyIsLoading: true })
    expect(html).toContain('Decision History')
    expect(html).toContain(repositoryId)
    expect(html).toContain('animate-pulse')
    expect(html).toContain('aria-busy="true"')
  })

  it('renders the current-decision error state with the verbatim message and retry', () => {
    const html = render({
      currentError: new ApiRequestError(404, 'HTTP_404', 'repository not found', null),
    })
    expect(html).toContain('현재 결정을 불러오지 못했습니다: repository not found')
    expect(html).toContain('다시 시도')
    expect(html).toContain('role="alert"')
  })

  it('renders the honest "아직 결정 없음" state for the 200+null current — not an error', () => {
    const html = render()
    expect(html).toContain('아직 결정 없음')
    // Absence is a state, not a failure ("결측은 부정 사실 아님").
    expect(html).not.toContain('role="alert"')
  })

  it('warns inline on a stale history refetch failure while keeping the rows visible', () => {
    const html = render({
      history: loadedHistory,
      historyError: new ApiRequestError(500, 'HTTP_500', '서버 오류', null),
    })
    expect(html).toContain('결정 이력 갱신 실패: 서버 오류')
    expect(html).toContain('이전 조회 결과입니다')
    expect(html).toContain('>KEEP</span>')
  })
})

describe('DecisionHistoryView current decision panel', () => {
  it('renders the loaded decision — badge, 직접 결정 label, em-dash reason, date', () => {
    const html = render({
      currentDecision: loadedCurrent,
      history: loadedHistory,
    })
    expect(html).toContain('>KEEP</span>')
    expect(html).toContain('직접 결정')
    // The null reason renders as an em dash (absence, not a negative fact)
    // — pinned at the panel's <p> so the header em dash cannot mask it.
    expect(html).toContain('>—</p>')
    expect(html).toContain('2026-12-27')
  })

  it('renders the 추천 참조 label + the reason text for a recommendation-referenced decision', () => {
    const referenced: DecisionOut = makeDecision({
      recommendation_id: '00000000-0000-4000-8000-00000000000c',
      decision_reason: '추천 근거와 함께 IMPROVE로 결정',
      final_category: 'IMPROVE',
    })
    const html = render({ currentDecision: referenced, history: loadedHistory })
    expect(html).toContain('추천 참조')
    expect(html).toContain('>IMPROVE</span>')
    expect(html).toContain('추천 근거와 함께 IMPROVE로 결정')
  })
})

describe('DecisionHistoryView history table', () => {
  it('renders the rows in the service order verbatim — no client re-sorting', () => {
    // (created_at, id) ASC passthrough: the older row comes first and must
    // stay first in the markup (a client re-sort would invert this).
    const older = makeDecision({
      id: '00000000-0000-4000-8000-0000000000d1',
      created_at: '2026-12-20T09:00:00Z',
      final_category: 'KEEP',
    })
    const newer = makeDecision({
      id: '00000000-0000-4000-8000-0000000000d2',
      created_at: '2026-12-25T09:00:00Z',
      final_category: 'DELETE_CANDIDATE',
      decision_reason: '오류 정리 대상',
    })
    // currentDecision stays null so the dates appear ONLY in the table —
    // the index comparison then pins the row order itself.
    const html = render({
      history: { items: [older, newer], count: 2 },
    })
    expect(html.indexOf('2026-12-20')).toBeLessThan(html.indexOf('2026-12-25'))
    expect(html).toContain('>KEEP</span>')
    expect(html).toContain('>DELETE_CANDIDATE</span>')
    expect(html).toContain('오류 정리 대상')
    // Row headers (결정일/최종 분류/출처/사유) render.
    expect(html).toContain('결정일')
    expect(html).toContain('최종 분류')
    expect(html).toContain('출처')
  })

  it('renders the honest empty-history guidance (not a negative fact)', () => {
    const html = render({ history: { items: [], count: 0 } })
    expect(html).toContain('결정 이력 없음')
    expect(html).not.toContain('role="alert"')
  })
})

describe('DecisionHistoryView record form (:200 완료 조건 경로)', () => {
  it('offers exactly the six wire categories as select options — DELETE_CANDIDATE included', () => {
    const html = render({ currentDecision: loadedCurrent, history: loadedHistory })
    expect((html.match(/<option/g) ?? []).length).toBe(6)
    for (const category of [
      'PIN_CANDIDATE',
      'KEEP',
      'IMPROVE',
      'ARCHIVE_CANDIDATE',
      'DELETE_CANDIDATE',
      'NEEDS_REVIEW',
    ]) {
      expect(html).toContain(`value="${category}"`)
      expect(html).toContain(`>${category}</option>`)
    }
    // The explicit direct-decision label (recommendation_id = null).
    expect(html).toContain('직접 결정으로 기록됩니다')
    expect(html).toContain('recommendation_id = null')
  })

  it('offers no update/delete controls — append-only is structural, not just textual', () => {
    // The loaded surface's ONLY button is the form submit: no per-row
    // edit/delete buttons, no links anywhere (the contract has no
    // update/delete route — the UI must not invent one).
    const html = render({
      currentDecision: loadedCurrent,
      history: {
        items: [makeDecision(), makeDecision({ id: '00000000-0000-4000-8000-0000000000d2' })],
        count: 2,
      },
    })
    expect(buttonCount(html)).toBe(1)
    expect(html).toContain('>결정 기록</button>')
    expect(html).not.toContain('<a ')
    expect(html).not.toContain('>수정</button>')
    expect(html).not.toContain('>삭제</button>')
  })

  it('disables the submit button while the record mutation is pending', () => {
    const html = render({ isRecording: true })
    expect(html).toContain('>결정 기록 중…</button>')
    expect(html).toContain('disabled=""')
  })

  it('shows the fixed 422 message verbatim — the submitted value is never reflected', () => {
    const html = render({
      recordFailure: new ApiRequestError(422, 'HTTP_422', 'invalid final_category', null),
    })
    expect(html).toContain('invalid final_category')
    expect(html).toContain('role="alert"')
    // The select limits the form to the six valid categories, so this is
    // the drift-defense display; the alert carries the fixed message only.
    expect(html).not.toContain('잘못된')
  })
})