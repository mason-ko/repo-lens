/**
 * Phase 7-6 (R-E3/R-E6 item 5): evidence explorer pure helper tests — the
 * validity/source-type/category badge wire-vocabulary mapping, the honest
 * validate summary line (evidence_id + validity_status + reason verbatim —
 * the P7-5 W-9 convention), the locator_json pretty display, and the
 * content_hash truncation.
 */
import { describe, expect, it } from 'vitest'
import { makeEvidenceValidateResult } from '../test/fixtures.ts'
import {
  EVIDENCE_CATEGORY_OPTIONS,
  EVIDENCE_PAGE_SIZE,
  EVIDENCE_SOURCE_TYPE_OPTIONS,
  categoryBadge,
  formatLocatorJson,
  formatValidateSummary,
  sourceTypeBadge,
  truncateContentHash,
  validityBadge,
} from './evidenceExplorerHelpers.ts'

const EVIDENCE_ID = '00000000-0000-4000-8000-0000000000e1'

describe('validityBadge (7.5 decision 7 lifecycle)', () => {
  it('maps each state verbatim with its lifecycle color', () => {
    expect(validityBadge('VALID')).toEqual({ label: 'VALID', styles: 'bg-green-100 text-green-800' })
    expect(validityBadge('STALE')).toEqual({ label: 'STALE', styles: 'bg-amber-100 text-amber-800' })
    expect(validityBadge('UNAVAILABLE')).toEqual({
      label: 'UNAVAILABLE',
      styles: 'bg-red-100 text-red-800',
    })
  })
})

describe('sourceTypeBadge / categoryBadge (wire vocabulary)', () => {
  it('uses the wire token verbatim as the label for all five source types', () => {
    const sourceTypes = [
      'GITHUB_METADATA',
      'GIT_HISTORY',
      'FILE',
      'MANIFEST',
      'STATIC_ANALYSIS',
    ] as const
    for (const sourceType of sourceTypes) {
      expect(sourceTypeBadge(sourceType).label).toBe(sourceType)
    }
  })

  it('renders the category label verbatim with one neutral style (9 tokens, no color noise)', () => {
    expect(categoryBadge('manifest')).toEqual({ label: 'manifest', styles: 'bg-gray-100 text-gray-800' })
    expect(categoryBadge('git').label).toBe('git')
  })
})

describe('formatValidateSummary (P7-5 W-9 convention)', () => {
  it('summarizes with evidence_id + validity_status + reason verbatim', () => {
    expect(
      formatValidateSummary(
        makeEvidenceValidateResult({
          validity_status: 'STALE',
          reason: 'content differs from the issuance hash',
        }),
      ),
    ).toBe(`재검사 완료 — ${EVIDENCE_ID} · STALE · content differs from the issuance hash`)
  })

  it('keeps the state-maintained outcome honest (the deterministic 200 shape)', () => {
    expect(formatValidateSummary(makeEvidenceValidateResult())).toBe(
      `재검사 완료 — ${EVIDENCE_ID} · VALID · content hash matches the source file`,
    )
  })
})

describe('formatLocatorJson', () => {
  it('pretty-prints with a 2-space indent', () => {
    expect(formatLocatorJson({ package_name: 'repo-lens' })).toBe('{\n  "package_name": "repo-lens"\n}')
  })

  it('renders a null locator as an em dash (missing data is simply absent)', () => {
    expect(formatLocatorJson(null)).toBe('—')
  })
})

describe('truncateContentHash (mono 절취 표시)', () => {
  it('truncates long hashes to 12 characters + an ellipsis', () => {
    expect(truncateContentHash('a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2')).toBe('a1b2c3d4e5f6…')
  })

  it('keeps values of 12 characters or shorter verbatim', () => {
    expect(truncateContentHash('abc123')).toBe('abc123')
    expect(truncateContentHash('123456789012')).toBe('123456789012')
    expect(truncateContentHash('1234567890123')).toBe('123456789012…')
  })
})

describe('filter option vocabularies (P7-8 R-Y1)', () => {
  it('pins the 9 category options — wire order, verbatim tokens, full membership', () => {
    expect(EVIDENCE_CATEGORY_OPTIONS).toHaveLength(9)
    expect(EVIDENCE_CATEGORY_OPTIONS).toEqual([
      'structure',
      'languages',
      'manifest',
      'dependencies',
      'documentation',
      'testing',
      'ci',
      'git',
      'size',
    ])
  })

  it('pins the 5 source-type options — wire order, verbatim tokens, full membership', () => {
    expect(EVIDENCE_SOURCE_TYPE_OPTIONS).toHaveLength(5)
    expect(EVIDENCE_SOURCE_TYPE_OPTIONS).toEqual([
      'GITHUB_METADATA',
      'GIT_HISTORY',
      'FILE',
      'MANIFEST',
      'STATIC_ANALYSIS',
    ])
  })

  it('pins the page size to the backend default limit (100 — R-Y2)', () => {
    // The evidence contract :13 default — the client mirror used for the
    // prev/next step and the offset+limit>=count boundary (the page never
    // sends `limit`).
    expect(EVIDENCE_PAGE_SIZE).toBe(100)
  })
})