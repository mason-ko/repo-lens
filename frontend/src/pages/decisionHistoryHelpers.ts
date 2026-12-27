/**
 * Pure helpers for the Decision History screen (Phase 7-7, ruling R-X1).
 *
 * The final-category badge uses the wire vocabulary as the label
 * (passthrough — the evaluationReviewHelpers convention); the color
 * families mirror the recommended-category badge (the same 6 tokens —
 * PIN/NEEDS_REVIEW blue, KEEP green, IMPROVE amber, ARCHIVE gray, DELETE
 * red — one presentation vocabulary across the two decision surfaces). The
 * source label separates the AI recommendation from the user decision
 * (FR-10 / DEVELOPMENT_PLAN :196 — "AI 추천과 사용자 결정이 구분된다").
 * Kept separate from the view for DOM-free unit testing (convention).
 */
import type { FinalCategory } from '../api/decision.ts'

/** Badge presentation for one wire-vocabulary token (label + Tailwind classes). */
export interface DecisionBadge {
  label: string
  /** Tailwind badge classes (color per token family). */
  styles: string
}

/**
 * The 6-value final-category vocabulary in wire order — every option is
 * valid on the user path including DELETE_CANDIDATE (R-D2.1 — the user
 * holds final authority; the P6-3 unreachable rule governs the AI output
 * path only). The form select offers exactly these six values (no
 * placeholder option — every user selection is a valid category, so the
 * fixed 422 is effectively unreachable from the form; the verbatim display
 * is the drift defense).
 */
export const FINAL_CATEGORY_OPTIONS: readonly FinalCategory[] = [
  'PIN_CANDIDATE',
  'KEEP',
  'IMPROVE',
  'ARCHIVE_CANDIDATE',
  'DELETE_CANDIDATE',
  'NEEDS_REVIEW',
]

/**
 * Final-category badge — the label is the wire vocabulary verbatim (the
 * 6-value FinalCategory union); the color distinguishes the outcome
 * families, mirroring the recommended-category badge palette.
 */
export function finalCategoryBadge(category: FinalCategory): DecisionBadge {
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
 * The decision-source label (FR-10 separation): `recommendation_id !== null`
 * is "추천 참조" (the decision references a recommendation row), `null` is
 * "직접 결정" (a direct decision — the P7-7 form records only these; the
 * recommendation-linked decision UX is a residual decision for a later
 * wave, per the ruling).
 */
export function decisionSourceLabel(recommendationId: string | null): string {
  return recommendationId !== null ? '추천 참조' : '직접 결정'
}

/**
 * The Decision History route for one repository (R-X3 cross-navigation
 * target): the Evaluation Review run-detail join and the Detail hub info
 * panel link here. The id is interpolated verbatim (server-issued opaque
 * UUID — the backend malformed==404 discipline is the defense; the
 * evidenceExplorerHref convention).
 */
export function decisionHistoryHref(repositoryId: string): string {
  return `/repositories/${repositoryId}/decisions`
}