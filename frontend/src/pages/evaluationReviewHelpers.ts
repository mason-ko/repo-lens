/**
 * Pure helpers for the Evaluation Review screen (Phase 7-6, ruling R-E2;
 * Phase 7-7 Flow D extension, ruling R-X2).
 *
 * The score badge carries the 보류 discipline: a null score is a deferred
 * judgement ("보류"), never substituted with zero (the P7-2 contract /
 * DATA_MODEL :102 — NULL is not a 0-point evaluation). Confidence and
 * recommended-category badges use the wire vocabulary as the label
 * (passthrough, no translation invention — the detailHelpers convention).
 * `describeSpecError` maps the improvement-spec generation failure the
 * same way `describeTriggerError` maps the re-evaluation failure (the
 * fixed-message-verbatim + guidance-kind convention). Kept separate from
 * the view for DOM-free unit testing (convention).
 */
import type {
  EvaluationConfidence,
  RecommendedCategory,
  RecommendationConfidence,
} from '../api/evaluation.ts'
import { ApiRequestError } from '../api/http.ts'

/** Badge presentation for one wire-vocabulary token (label + Tailwind classes). */
export interface ReviewBadge {
  label: string
  /** Tailwind badge classes (color per token family). */
  styles: string
}

/**
 * Score badge: a scored evaluation shows the number verbatim; a null score
 * shows the "보류" vocabulary — never 0 (the P7-2 contract 계승; a zero is
 * a real score, a null is a deferred judgement).
 */
export function scoreBadge(score: number | null): ReviewBadge {
  if (score === null) {
    return { label: '보류', styles: 'bg-gray-100 text-gray-700' }
  }
  return { label: String(score), styles: 'bg-blue-100 text-blue-800' }
}

/**
 * Confidence badge (evaluation and recommendation domains share the
 * HIGH/MEDIUM/LOW label vocabulary): HIGH green, MEDIUM amber, LOW red.
 */
export function confidenceBadge(label: EvaluationConfidence | RecommendationConfidence): ReviewBadge {
  switch (label) {
    case 'HIGH':
      return { label, styles: 'bg-green-100 text-green-800' }
    case 'MEDIUM':
      return { label, styles: 'bg-amber-100 text-amber-800' }
    case 'LOW':
      return { label, styles: 'bg-red-100 text-red-800' }
  }
}

/**
 * Recommended-category badge — the label is the wire vocabulary verbatim
 * (the 6-value RecommendedCategory union); the color distinguishes the
 * outcome families (PIN/NEEDS_REVIEW blue, KEEP green, IMPROVE amber,
 * ARCHIVE gray, DELETE red).
 */
export function recommendedCategoryBadge(category: RecommendedCategory): ReviewBadge {
  switch (category) {
    case 'PIN_CANDIDATE':
      return { label: category, styles: 'bg-blue-100 text-blue-800' }
    case 'KEEP':
      return { label: category, styles: 'bg-green-100 text-green-800' }
    case 'IMPROVE':
      return { label: category, styles: 'bg-amber-100 text-amber-800' }
    case 'ARCHIVE_CANDIDATE':
      return { label: category, styles: 'bg-gray-100 text-gray-700' }
    case 'DELETE_CANDIDATE':
      return { label: category, styles: 'bg-red-100 text-red-800' }
    case 'NEEDS_REVIEW':
      return { label: category, styles: 'bg-blue-100 text-blue-800' }
  }
}

/**
 * The criterion→Evidence link target (R-E2/R-E4): the Evidence Explorer
 * route for the run with the `?evidence={id}` highlight parameter — the
 * page reads the parameter and marks the matching row.
 */
export function evidenceExplorerHref(runId: string, evidenceId: string): string {
  return `/analysis-runs/${runId}/evidence?evidence=${evidenceId}`
}

/** How the improvement-spec generation failure should be presented. */
export type SpecFailureKind = 'conflict' | 'other'

/** Presentable spec failure: the verbatim backend message + guidance kind. */
export interface SpecFailureDisplay {
  message: string
  kind: SpecFailureKind
}

/**
 * Clipboard copy feedback for the generated spec (R-X2 — page-owned local
 * state): "copied" after a successful `navigator.clipboard.writeText`,
 * "fallback" when the clipboard is unavailable or the write was rejected
 * (the guidance then points at manual text selection).
 */
export type SpecCopyFeedback = 'copied' | 'fallback'

const GENERIC_SPEC_FAILURE = '명세서 생성 중 알 수 없는 오류가 발생했습니다.'

/**
 * Map a spec-generation failure to its presentation (R-X2):
 * - 409 → kind 'conflict': the single fixed message verbatim
 *   ("improvement spec cannot be generated for this run") + the guidance
 *   that this run cannot generate a spec — check the recommendation state.
 *   The refusal cause is never reflected, and the single fixed message
 *   forbids inventing refusal-reason distinctions (no per-cause wording).
 * - other statuses / non-ApiRequestError → kind 'other': the message
 *   verbatim (or a generic fallback), with NO guidance (no cause is
 *   documented beyond the fixed messages).
 */
export function describeSpecError(error: unknown): SpecFailureDisplay {
  if (error instanceof ApiRequestError) {
    const kind: SpecFailureKind = error.status === 409 ? 'conflict' : 'other'
    return { message: error.message || GENERIC_SPEC_FAILURE, kind }
  }
  return { message: GENERIC_SPEC_FAILURE, kind: 'other' }
}