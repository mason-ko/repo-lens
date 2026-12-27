/**
 * Pure helpers for the Evaluation Review screen (Phase 7-6, ruling R-E2).
 *
 * The score badge carries the 보류 discipline: a null score is a deferred
 * judgement ("보류"), never substituted with zero (the P7-2 contract /
 * DATA_MODEL :102 — NULL is not a 0-point evaluation). Confidence and
 * recommended-category badges use the wire vocabulary as the label
 * (passthrough, no translation invention — the detailHelpers convention).
 * Kept separate from the view for DOM-free unit testing (convention).
 */
import type {
  EvaluationConfidence,
  RecommendedCategory,
  RecommendationConfidence,
} from '../api/evaluation.ts'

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