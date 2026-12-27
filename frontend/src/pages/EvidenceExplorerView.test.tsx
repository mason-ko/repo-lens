/**
 * Phase 7-6 (R-E3/R-E4/R-E6 item 3): evidence explorer view render tests
 * via react-dom/server (no DOM, no testing-library — project convention).
 * Covers the four UI states (loading/error/empty/loaded), the badge/mono
 * rendering (wire vocabulary, untrusted-content escape pin — the P7-5
 * value-escape discipline), the per-row validate control (summary line +
 * pending-disabled + request-level failure alert), and the `?evidence=`
 * highlight (found marker / honest not-found note / plain list).
 *
 * Phase 7-8 (R-Y1/R-Y2) addition: the filter bar (전체 default + the
 * verbatim 9/5 wire option vocabularies) and the pagination controls
 * (prev/next boundary disabled states, the honest count-based range
 * display, controls hidden on an empty item page). The viewProps helper
 * gained the new controlled props' defaults (the P7-7 prop-wiring
 * precedent — no existing assertion was altered).
 */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { ApiRequestError } from '../api/http.ts'
import { makeEvidence, makeEvidenceValidateResult } from '../test/fixtures.ts'
import { EvidenceExplorerView } from './EvidenceExplorerView.tsx'
import type { EvidenceExplorerViewProps } from './EvidenceExplorerView.tsx'
import {
  EVIDENCE_CATEGORY_OPTIONS,
  EVIDENCE_SOURCE_TYPE_OPTIONS,
} from './evidenceExplorerHelpers.ts'

const runId = '00000000-0000-4000-8000-00000000000a'
const evidenceId = '00000000-0000-4000-8000-0000000000e1'
const secondEvidenceId = '00000000-0000-4000-8000-0000000000e2'

const evidence = makeEvidence()
const evidenceList = { items: [evidence], count: 1 }
// The full hash stays available via the row's title attribute (the
// truncation is a visual abbreviation only — fixture-derived value, no
// duplicated literal that could drift).
const fullHash = evidence.content_hash as string

/** A second row exercising the nullable fields (all null) + STALE validity. */
const sparseEvidence = makeEvidence({
  id: secondEvidenceId,
  category: 'git',
  source_type: 'GIT_HISTORY',
  source_path: null,
  locator_json: null,
  excerpt: null,
  content_hash: null,
  validity_status: 'STALE',
})

function viewProps(overrides: Partial<EvidenceExplorerViewProps> = {}): EvidenceExplorerViewProps {
  return {
    runId,
    isLoading: false,
    error: null,
    evidence: null,
    onRetry: () => {},
    highlightEvidenceId: null,
    isValidatePending: false,
    validateResult: null,
    validateFailure: null,
    onValidate: () => {},
    // P7-8 (R-Y1/R-Y2) controlled-prop defaults — wiring only, no
    // existing assertion was altered (the P7-7 precedent).
    filterCategory: null,
    filterSourceType: null,
    onFilterCategoryChange: () => {},
    onFilterSourceTypeChange: () => {},
    offset: 0,
    onPrevPage: () => {},
    onNextPage: () => {},
    ...overrides,
  }
}

function render(overrides: Partial<EvidenceExplorerViewProps> = {}): string {
  return renderToStaticMarkup(<EvidenceExplorerView {...viewProps(overrides)} />)
}

describe('EvidenceExplorerView states', () => {
  it('renders the loading skeleton while the query is pending', () => {
    const html = render({ isLoading: true })
    expect(html).toContain('Evidence Explorer')
    expect(html).toContain('animate-pulse')
    expect(html).toContain('aria-busy="true"')
  })

  it('renders the error state with the verbatim backend message and retry', () => {
    const html = render({ error: new ApiRequestError(404, 'HTTP_404', 'analysis run not found', null) })
    expect(html).toContain('Evidence 목록을 불러오지 못했습니다: analysis run not found')
    expect(html).toContain('다시 시도')
    expect(html).toContain('role="alert"')
  })

  it('renders the honest empty-list guidance (not a negative fact)', () => {
    const html = render({ evidence: { items: [], count: 0 } })
    expect(html).toContain('이 run의 Evidence 없음')
    expect(html).toContain('Detail 허브')
  })

  it('warns inline on a stale refetch failure while keeping the rows visible', () => {
    const html = render({
      evidence: evidenceList,
      error: new ApiRequestError(500, 'HTTP_500', '서버 오류', null),
    })
    expect(html).toContain('Evidence 목록 갱신 실패: 서버 오류')
    expect(html).toContain('이전 조회 결과입니다')
    expect(html).toContain('package.json')
  })
})

describe('EvidenceExplorerView evidence rows', () => {
  it('renders the badges, mono fields, full observation and the truncated hash', () => {
    const html = render({ evidence: evidenceList })

    // Badges — wire vocabulary verbatim (category/source_type/validity).
    expect(html).toContain('>manifest</span>')
    expect(html).toContain('>MANIFEST</span>')
    expect(html).toContain('>VALID</span>')
    expect(html).toContain('2026-12-27')
    // source_path / observation / excerpt / locator_json.
    expect(html).toContain('package.json')
    expect(html).toContain('package.json declares the project name repo-lens.')
    expect(html).toContain('{ &quot;name&quot;: &quot;repo-lens&quot; }')
    expect(html).toContain('&quot;package_name&quot;: &quot;repo-lens&quot;')
    // content_hash — mono 절취 표시 (12-char prefix) + full value in title.
    expect(html).toContain('a1b2c3d4e5f6…')
    expect(html).toContain(`title="${fullHash}"`)
    // The per-row validate control.
    expect(html).toContain('>재검사</button>')
  })

  it('renders repository content as escaped text only — never HTML (untrusted data)', () => {
    const html = render({
      evidence: {
        items: [
          makeEvidence({
            observation: '<script>alert("xss")</script> observation',
            excerpt: '<img src=x onerror=alert(1)>',
          }),
        ],
        count: 1,
      },
    })
    expect(html).toContain('&lt;script&gt;')
    expect(html).toContain('&lt;img src=x onerror=alert(1)&gt;')
    expect(html).not.toContain('<script>')
    expect(html).not.toContain('onerror=alert(1)>')
  })

  it('omits the excerpt row when null and renders the other null fields as em dashes', () => {
    const html = render({ evidence: { items: [sparseEvidence], count: 1 } })
    // excerpt row omitted (null이면 행 생략).
    expect(html).not.toContain('>excerpt</dt>')
    // source_path/content_hash/locator_json nulls render as em dashes
    // (missing data is simply absent — the formatDate convention).
    expect(html).toContain('>—</span>')
    expect(html).toContain('>—</pre>')
    // The sparse row's wire vocabulary still renders (GIT_HISTORY/STALE).
    expect(html).toContain('GIT_HISTORY')
    expect(html).toContain('STALE')
  })
})

describe('EvidenceExplorerView validate (R-E3)', () => {
  it('renders the honest summary line with id/status/reason verbatim and disables rows while pending', () => {
    const html = render({
      evidence: evidenceList,
      validateResult: makeEvidenceValidateResult({
        validity_status: 'STALE',
        reason: 'content differs from the issuance hash',
      }),
    })
    expect(html).toContain('role="status"')
    expect(html).toContain(
      `재검사 완료 — ${evidenceId} · STALE · content differs from the issuance hash`,
    )

    const pending = render({ evidence: evidenceList, isValidatePending: true })
    expect(pending).toContain('disabled=""')
  })

  it('renders a request-level failure through the ApiRequestError path only', () => {
    const html = render({
      evidence: evidenceList,
      validateFailure: new ApiRequestError(404, 'HTTP_404', 'evidence not found', null),
    })
    expect(html).toContain('role="alert"')
    expect(html).toContain('evidence not found')
    // No status summary line: the request failed, no outcome exists.
    expect(html).not.toContain('role="status"')
  })
})

describe('EvidenceExplorerView highlight parameter (R-E4)', () => {
  it('marks the matching row (ring + 인용됨 badge) with the top notice', () => {
    const html = render({
      evidence: { items: [evidence, sparseEvidence], count: 2 },
      highlightEvidenceId: evidenceId,
    })
    expect(html).toContain('평가에서 인용된 Evidence입니다')
    expect(html).toContain('인용됨')
    expect(html).toContain('ring-2')
    // Only the matching row is marked — one 인용됨 badge, one ring.
    expect(html.split('>인용됨</span>').length - 1).toBe(1)
    expect(html.split('ring-2').length - 1).toBe(1)
  })

  it('renders the honest not-found note without a negative assertion', () => {
    const html = render({ evidence: evidenceList, highlightEvidenceId: 'not-in-this-run' })
    expect(html).toContain('이 run 목록에서 해당 Evidence를 찾지 못했습니다')
    expect(html).toContain('페이지 한도/다른 run 가능')
    // No ring/badge is invented for a missing match.
    expect(html).not.toContain('ring-2')
    expect(html).not.toContain('인용됨')
    // The note is not a claim that the evidence does not exist anywhere.
    expect(html).not.toContain('존재하지 않습니다')
  })

  it('renders the plain list when no parameter is present (동작 불변)', () => {
    const html = render({ evidence: evidenceList, highlightEvidenceId: null })
    expect(html).not.toContain('평가에서 인용된 Evidence입니다')
    expect(html).not.toContain('찾지 못했습니다')
    expect(html).not.toContain('인용됨')
    expect(html).not.toContain('ring-2')
    expect(html).toContain('>재검사</button>')
  })
})

describe('EvidenceExplorerView filter bar (P7-8 R-Y1)', () => {
  it('renders both selects with the 전체 default, explicit labels and the verbatim 9/5 wire options', () => {
    const html = render()
    // Explicit label association (the DecisionHistoryView form convention,
    // R-Y6 label check) — React renders htmlFor as the `for` attribute.
    expect(html).toContain('for="evidence-filter-category"')
    expect(html).toContain('for="evidence-filter-source-type"')
    // 전체 default (2) + 9 categories + 5 source types = 16 options.
    expect((html.match(/<option/g) ?? []).length).toBe(16)
    expect((html.match(/>전체<\/option>/g) ?? []).length).toBe(2)
    // Wire vocabulary verbatim — the option value AND the label.
    for (const category of EVIDENCE_CATEGORY_OPTIONS) {
      expect(html).toContain(`<option value="${category}">${category}</option>`)
    }
    for (const sourceType of EVIDENCE_SOURCE_TYPE_OPTIONS) {
      expect(html).toContain(`<option value="${sourceType}">${sourceType}</option>`)
    }
  })

  it('reflects the active filter as the selected option (controlled value)', () => {
    const html = render({ filterCategory: 'manifest', filterSourceType: 'GIT_HISTORY' })
    // The selected option carries the `selected` attribute in static markup
    // (React renders value before selected — verified against react-dom/server).
    expect(html).toContain('<option value="manifest" selected="">manifest</option>')
    expect(html).toContain('<option value="GIT_HISTORY" selected="">GIT_HISTORY</option>')
  })
})

describe('EvidenceExplorerView pagination (P7-8 R-Y2)', () => {
  const twoItems = { items: [evidence, sparseEvidence], count: 250 }

  it('disables prev at offset 0 and keeps next enabled while more pages exist', () => {
    const html = render({ evidence: twoItems, offset: 0 })
    expect(html).toMatch(/<button[^>]*disabled=""[^>]*>이전 페이지<\/button>/)
    expect(html).not.toMatch(/<button[^>]*disabled=""[^>]*>다음 페이지/)
  })

  it('disables next at the count boundary (offset + page size >= count)', () => {
    // A single page: 0 + 100 >= 100 → next disabled.
    const single = render({ evidence: { items: [evidence], count: 100 } })
    expect(single).toMatch(/<button[^>]*disabled=""[^>]*>다음 페이지<\/button>/)
    // The last page of 250: 200 + 100 >= 250 → next disabled, prev enabled.
    const lastPage = render({ evidence: twoItems, offset: 200 })
    expect(lastPage).toMatch(/<button[^>]*disabled=""[^>]*>다음 페이지<\/button>/)
    expect(lastPage).not.toMatch(/<button[^>]*disabled=""[^>]*>이전 페이지/)
  })

  it('displays the honest range from the server count — not the item length', () => {
    const first = render({ evidence: twoItems, offset: 0 })
    expect(first).toContain('전체 250건 중 1–2 표시')
    const second = render({ evidence: twoItems, offset: 100 })
    expect(second).toContain('전체 250건 중 101–102 표시')
    // The denominator is `count` (250), never items.length (2).
    expect(first).not.toContain('전체 2건 중')
  })

  it('hides the controls on an empty item page — the empty state stays', () => {
    const html = render({ evidence: { items: [], count: 0 } })
    expect(html).toContain('이 run의 Evidence 없음')
    expect(html).not.toContain('이전 페이지')
    expect(html).not.toContain('다음 페이지')
  })
})