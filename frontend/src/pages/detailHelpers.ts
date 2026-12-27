/**
 * Pure helpers for the Repository Detail screen (Phase 7-5, ruling R-D3/R-D4).
 *
 * Run status badges mirror the wire vocabulary (RunStatus union — the
 * VisibilityBadge convention); fact availability badges carry the §7.4
 * decision vocabulary, where UNKNOWN ("수집 실패·한도·미지원") must never be
 * rendered as absence — a collection failure is not a negative fact.
 * Kept separate from the view for DOM-free unit testing (convention).
 */
import type { FactAvailability, RunStatus } from '../api/analysis.ts'
import type { ReevaluationResponse } from '../api/reevaluation.ts'
import { ApiRequestError } from '../api/http.ts'

/** Badge presentation for one run status (label = the wire vocabulary). */
export interface StatusBadge {
  label: string
  /** Tailwind badge classes (color per status). */
  styles: string
}

/**
 * Map a RunStatus to its badge: the label is the raw wire vocabulary
 * (SUCCEEDED/PARTIALLY_SUCCEEDED/FAILED/RUNNING/PENDING — passthrough, no
 * translation invention) and the color distinguishes the outcome families.
 */
export function runStatusBadge(status: RunStatus): StatusBadge {
  switch (status) {
    case 'SUCCEEDED':
      return { label: status, styles: 'bg-green-100 text-green-800' }
    case 'PARTIALLY_SUCCEEDED':
      return { label: status, styles: 'bg-amber-100 text-amber-800' }
    case 'FAILED':
      return { label: status, styles: 'bg-red-100 text-red-800' }
    case 'RUNNING':
      return { label: status, styles: 'bg-blue-100 text-blue-800' }
    case 'PENDING':
      return { label: status, styles: 'bg-gray-100 text-gray-700' }
  }
}

/**
 * Availability badge vocabulary (§7.4 decision 3 discipline):
 * - PRESENT → "존재" (the fact was collected).
 * - ABSENT → "확실한 부재" (a confirmed absence — a positive fact).
 * - UNKNOWN → "수집 실패·한도·미지원" (collection failure/limit/unsupported
 *   — NOT absence; the value passes through verbatim, never negated).
 * - NOT_APPLICABLE → "해당 없음" (the fact does not apply to this run).
 */
export function availabilityBadge(availability: FactAvailability): StatusBadge {
  switch (availability) {
    case 'PRESENT':
      return { label: '존재', styles: 'bg-green-100 text-green-800' }
    case 'ABSENT':
      return { label: '확실한 부재', styles: 'bg-gray-100 text-gray-800' }
    case 'UNKNOWN':
      return { label: '수집 실패·한도·미지원', styles: 'bg-amber-100 text-amber-800' }
    case 'NOT_APPLICABLE':
      return { label: '해당 없음', styles: 'bg-gray-100 text-gray-700' }
  }
}

/**
 * Render a fact value for display: scalars/strings verbatim, objects/arrays
 * as compact JSON (pure display serialization — the value is never parsed
 * into a factual claim, per the availability discipline). Null/undefined
 * renders as an em dash (missing data is not a negative fact, it is simply
 * absent — the formatDate convention); when serialization itself fails the
 * raw `String(value)` is shown instead.
 */
export function formatFactValue(value: unknown): string {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'string') return value
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  try {
    return JSON.stringify(value)
  } catch {
    return String(value)
  }
}

/**
 * The honest post-trigger summary line: run status + evaluation count. A
 * FAILED run is reported here as a completed trigger with a FAILED run —
 * an honest state (P5-5 skip contract), not an error.
 */
export function formatTriggerSummary(result: ReevaluationResponse): string {
  return `재평가 완료 — 분석 실행 ${result.run.status} · 평가 ${result.evaluations_count}건`
}

/** How the trigger failure should be presented (guidance branch selector). */
export type TriggerFailureKind = 'gate' | 'pipeline' | 'other'

/** Presentable trigger failure: the verbatim backend message + guidance kind. */
export interface TriggerFailureDisplay {
  message: string
  kind: TriggerFailureKind
}

const GENERIC_TRIGGER_FAILURE = '재평가 중 알 수 없는 오류가 발생했습니다.'

/**
 * Map a trigger failure to its presentation (R-D4):
 * - 409 (R5 convergence gate) → kind 'gate': the fixed message verbatim
 *   ("reevaluation requires llm evaluation to be enabled" / "...model to be
 *   configured") + Settings-screen diagnosis guidance.
 * - 502 (pipeline/synthesis failure) → kind 'pipeline': the fixed message
 *   verbatim ("reevaluation did not complete") + the idempotent-retry safety
 *   note (the contract guarantees retry safety for the synthesis path).
 * - other statuses / non-ApiRequestError → kind 'other': the message verbatim
 *   (or a generic fallback), with NO retry-safety claim (idempotence is only
 *   contract-guaranteed for the 502 synthesis path).
 */
export function describeTriggerError(error: unknown): TriggerFailureDisplay {
  if (error instanceof ApiRequestError) {
    const kind: TriggerFailureKind =
      error.status === 409 ? 'gate' : error.status === 502 ? 'pipeline' : 'other'
    return { message: error.message || GENERIC_TRIGGER_FAILURE, kind }
  }
  return { message: GENERIC_TRIGGER_FAILURE, kind: 'other' }
}