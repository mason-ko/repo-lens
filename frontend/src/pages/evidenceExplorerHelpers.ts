/**
 * Pure helpers for the Evidence Explorer screen (Phase 7-6, ruling R-E3).
 *
 * Badges use the wire vocabulary as the label (passthrough — the
 * detailHelpers convention); the validity badge carries the 7.5 decision 7
 * lifecycle semantics (VALID green / STALE amber / UNAVAILABLE red). The
 * validate summary line mirrors the P7-5 trigger-summary convention (W-9:
 * evidence_id + validity_status + reason verbatim — the reason is
 * fixed-vocabulary text, never repository content). Kept separate from the
 * view for DOM-free unit testing (convention).
 */
import type { EvidenceSourceType, EvidenceValidateResponse, EvidenceValidityStatus } from '../api/evidence.ts'

/** Badge presentation for one wire-vocabulary token (label + Tailwind classes). */
export interface EvidenceBadge {
  label: string
  /** Tailwind badge classes (color per token family). */
  styles: string
}

/**
 * Validity badge — the post-recheck lifecycle state (7.5 decision 7):
 * VALID green (source still matches), STALE amber (source drifted),
 * UNAVAILABLE red (source gone / not re-checkable).
 */
export function validityBadge(status: EvidenceValidityStatus): EvidenceBadge {
  switch (status) {
    case 'VALID':
      return { label: status, styles: 'bg-green-100 text-green-800' }
    case 'STALE':
      return { label: status, styles: 'bg-amber-100 text-amber-800' }
    case 'UNAVAILABLE':
      return { label: status, styles: 'bg-red-100 text-red-800' }
  }
}

/**
 * Source-type badge — the label is the wire vocabulary verbatim. The color
 * distinguishes the source families; the 5-value vocabulary reuses the
 * 5-color palette (GITHUB_METADATA and STATIC_ANALYSIS share blue — the
 * label disambiguates).
 */
export function sourceTypeBadge(sourceType: EvidenceSourceType): EvidenceBadge {
  switch (sourceType) {
    case 'GITHUB_METADATA':
      return { label: sourceType, styles: 'bg-blue-100 text-blue-800' }
    case 'GIT_HISTORY':
      return { label: sourceType, styles: 'bg-amber-100 text-amber-800' }
    case 'FILE':
      return { label: sourceType, styles: 'bg-gray-100 text-gray-700' }
    case 'MANIFEST':
      return { label: sourceType, styles: 'bg-green-100 text-green-800' }
    case 'STATIC_ANALYSIS':
      return { label: sourceType, styles: 'bg-blue-100 text-blue-800' }
  }
}

/**
 * Category badge — one neutral style for the whole 9-value fact-category
 * vocabulary: the label is the wire token verbatim and the color would be
 * noise across nine tokens (the source/validity badges carry the color
 * semantics).
 */
export function categoryBadge(category: string): EvidenceBadge {
  return { label: category, styles: 'bg-gray-100 text-gray-800' }
}

/**
 * The honest post-validate summary line (the P7-5 W-9 trigger-summary
 * convention): evidence_id + post-recheck validity_status + reason, all
 * verbatim — the re-check outcome is a deterministic 200 state (state
 * maintained + reason), not an error presentation.
 */
export function formatValidateSummary(result: EvidenceValidateResponse): string {
  return `재검사 완료 — ${result.evidence_id} · ${result.validity_status} · ${result.reason}`
}

/**
 * Pretty-print a locator_json object for the mono block (2-space indent —
 * the ledger's JSON-structure locator, DATA_MODEL :78). Server-issued JSON
 * is always serializable; the String fallback mirrors formatFactValue's
 * defensive convention.
 */
export function formatLocatorJson(locator: Record<string, unknown> | null): string {
  if (locator === null) return '—'
  try {
    return JSON.stringify(locator, null, 2)
  } catch {
    return String(locator)
  }
}

/**
 * Truncated content-hash display (mono 절취 표시): the first 12 hex
 * characters + an ellipsis when longer (sha256 hex is 64 characters — the
 * full value stays available via the row's title attribute). Shorter
 * values render verbatim.
 */
export function truncateContentHash(hash: string): string {
  return hash.length > 12 ? `${hash.slice(0, 12)}…` : hash
}