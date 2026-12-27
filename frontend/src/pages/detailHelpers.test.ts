/**
 * Phase 7-5 (R-D3/R-D4): repository detail pure helper tests — run status
 * badges (wire vocabulary), the §7.4 availability badge discipline (UNKNOWN
 * is never absence), fact value display serialization, the honest trigger
 * summary, and the trigger failure kind mapping (409 gate verbatim / 502
 * pipeline / other).
 */
import { describe, expect, it } from 'vitest'
import { ApiRequestError } from '../api/http.ts'
import { makeAnalysisRun } from '../test/fixtures.ts'
import {
  availabilityBadge,
  describeTriggerError,
  formatFactValue,
  formatTriggerSummary,
  runStatusBadge,
} from './detailHelpers.ts'

describe('runStatusBadge', () => {
  it('maps each RunStatus to its badge with the wire vocabulary as the label', () => {
    expect(runStatusBadge('SUCCEEDED')).toEqual({
      label: 'SUCCEEDED',
      styles: 'bg-green-100 text-green-800',
    })
    expect(runStatusBadge('PARTIALLY_SUCCEEDED').label).toBe('PARTIALLY_SUCCEEDED')
    expect(runStatusBadge('PARTIALLY_SUCCEEDED').styles).toBe('bg-amber-100 text-amber-800')
    expect(runStatusBadge('FAILED').styles).toBe('bg-red-100 text-red-800')
    expect(runStatusBadge('RUNNING').styles).toBe('bg-blue-100 text-blue-800')
    expect(runStatusBadge('PENDING').styles).toBe('bg-gray-100 text-gray-700')
  })
})

describe('availabilityBadge (§7.4 decision vocabulary)', () => {
  it('renders PRESENT, ABSENT and NOT_APPLICABLE with their decision labels', () => {
    expect(availabilityBadge('PRESENT').label).toBe('존재')
    expect(availabilityBadge('ABSENT').label).toBe('확실한 부재')
    expect(availabilityBadge('NOT_APPLICABLE').label).toBe('해당 없음')
  })

  it('never renders UNKNOWN as absence — a collection failure is not a negative fact', () => {
    const badge = availabilityBadge('UNKNOWN')
    expect(badge.label).toBe('수집 실패·한도·미지원')
    expect(badge.label).not.toContain('부재')
    expect(badge.styles).toBe('bg-amber-100 text-amber-800')
  })
})

describe('formatFactValue', () => {
  it('renders scalars, strings and objects verbatim (display serialization only)', () => {
    expect(formatFactValue('main')).toBe('main')
    expect(formatFactValue(42)).toBe('42')
    expect(formatFactValue(true)).toBe('true')
    expect(formatFactValue({ name: 'repo-lens' })).toBe('{"name":"repo-lens"}')
    expect(formatFactValue([1, 2])).toBe('[1,2]')
  })

  it('renders null as an em dash and falls back to the raw string when serialization fails', () => {
    expect(formatFactValue(null)).toBe('—')
    const circular: Record<string, unknown> = {}
    circular.self = circular
    expect(formatFactValue(circular)).toBe('[object Object]')
  })
})

describe('formatTriggerSummary', () => {
  it('summarizes a successful trigger and reports a FAILED run as an honest state', () => {
    const ok = formatTriggerSummary({
      run: makeAnalysisRun({ status: 'SUCCEEDED' }),
      evaluations_count: 3,
      recommendation: null,
    })
    expect(ok).toBe('재평가 완료 — 분석 실행 SUCCEEDED · 평가 3건')

    // A FAILED run is a completed trigger with a FAILED run — not an error.
    const failed = formatTriggerSummary({
      run: makeAnalysisRun({ status: 'FAILED' }),
      evaluations_count: 0,
      recommendation: null,
    })
    expect(failed).toBe('재평가 완료 — 분석 실행 FAILED · 평가 0건')
  })
})

describe('describeTriggerError', () => {
  it('keeps both 409 gate messages verbatim with the gate kind', () => {
    const enabled = describeTriggerError(
      new ApiRequestError(409, 'HTTP_409', 'reevaluation requires llm evaluation to be enabled', null),
    )
    expect(enabled).toEqual({
      kind: 'gate',
      message: 'reevaluation requires llm evaluation to be enabled',
    })

    const model = describeTriggerError(
      new ApiRequestError(409, 'HTTP_409', 'reevaluation requires llm model to be configured', null),
    )
    expect(model.kind).toBe('gate')
    expect(model.message).toBe('reevaluation requires llm model to be configured')
  })

  it('maps 502 to the pipeline kind and other statuses / non-Api errors to generic other', () => {
    const pipeline = describeTriggerError(
      new ApiRequestError(502, 'HTTP_502', 'reevaluation did not complete', null),
    )
    expect(pipeline).toEqual({ kind: 'pipeline', message: 'reevaluation did not complete' })

    const notFound = describeTriggerError(
      new ApiRequestError(404, 'HTTP_404', 'repository not found', null),
    )
    expect(notFound.kind).toBe('other')
    expect(notFound.message).toBe('repository not found')

    const generic = describeTriggerError(new Error('boom'))
    expect(generic.kind).toBe('other')
    expect(generic.message).toBe('재평가 중 알 수 없는 오류가 발생했습니다.')
  })
})