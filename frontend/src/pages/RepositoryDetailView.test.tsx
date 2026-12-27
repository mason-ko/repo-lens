/**
 * Phase 7-5 (R-D3/R-D4): repository detail view render tests via
 * react-dom/server (no DOM, no testing-library — project convention).
 * Covers the four UI states (loading/error/empty runs/loaded), the
 * runs-list error state, the trigger states (loading disabled / 409 gate
 * verbatim + Settings link / 502 idempotent-retry note / FAILED-run honest
 * summary), run selection (the 11-field detail panel + facts table with
 * the §7.4 availability badge vocabulary), and the repository-scoped
 * Decision History link (P7-7, R-X3 corrected ruling). Renders inside
 * MemoryRouter — the view carries react-router `Link`s (per-run P7-6
 * links, Settings gate guidance, the Decision History link).
 */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { ApiRequestError } from '../api/http.ts'
import { makeAnalysisRun, makeRepository, makeRunFact } from '../test/fixtures.ts'
import { RepositoryDetailView } from './RepositoryDetailView.tsx'
import type { RepositoryDetailViewProps } from './RepositoryDetailView.tsx'

const repo = makeRepository()
const run = makeAnalysisRun()
const failedRun = makeAnalysisRun({
  id: '00000000-0000-4000-8000-00000000000b',
  status: 'FAILED',
  completed_at: null,
  error_summary: 'analyzer crashed',
})
const runsData = { items: [run, failedRun], count: 2 }

const presentFact = makeRunFact({
  category: 'manifest',
  fact_key: 'package_name',
  value: { name: 'repo-lens' },
  availability: 'PRESENT',
  source_type: 'MANIFEST',
})
const absentFact = makeRunFact({
  category: 'ci',
  fact_key: 'workflow_file',
  value: null,
  availability: 'ABSENT',
  source_type: 'FILE',
})
const unknownFact = makeRunFact({
  category: 'git',
  fact_key: 'tag_count',
  value: null,
  availability: 'UNKNOWN',
  source_type: 'GIT_HISTORY',
})
const factsData = { items: [presentFact, absentFact, unknownFact], count: 3 }

function viewProps(overrides: Partial<RepositoryDetailViewProps> = {}): RepositoryDetailViewProps {
  return {
    repositoryId: repo.id,
    isLoading: false,
    error: null,
    data: null,
    onRetry: () => {},
    runsIsLoading: false,
    runsError: null,
    runs: null,
    onRetryRuns: () => {},
    selectedRunId: null,
    selectedRun: null,
    selectedRunIsLoading: false,
    selectedRunError: null,
    onRetryRunDetail: () => {},
    facts: null,
    factsIsLoading: false,
    factsError: null,
    onRetryFacts: () => {},
    isTriggering: false,
    triggerResult: null,
    triggerFailure: null,
    onSelectRun: () => {},
    onTrigger: () => {},
    ...overrides,
  }
}

function render(overrides: Partial<RepositoryDetailViewProps> = {}): string {
  return renderToStaticMarkup(
    <MemoryRouter>
      <RepositoryDetailView {...viewProps(overrides)} />
    </MemoryRouter>,
  )
}

describe('RepositoryDetailView states', () => {
  it('renders the loading skeletons while the detail and runs queries are pending', () => {
    const html = render({ isLoading: true, runsIsLoading: true })
    expect(html).toContain('animate-pulse')
    expect(html).toContain('aria-busy="true"')
  })

  it('renders the full error state when the repository detail fails (one error, not two)', () => {
    const html = render({
      error: new ApiRequestError(404, 'HTTP_404', 'repository not found', null),
    })
    expect(html).toContain('저장소 정보를 불러오지 못했습니다')
    expect(html).toContain('repository not found')
    expect(html).toContain('다시 시도')
    expect(html).toContain('role="alert"')
    // The runs section (heading + trigger button) is hidden behind the
    // full error — one error presentation, not two. (Markup-scoped: the
    // page subtitle mentions the same words.)
    expect(html).not.toContain('>분석 실행</h2>')
    expect(html).not.toContain('>재평가 트리거</button>')
  })

  it('renders the runs error state inline while the repository info stays visible', () => {
    const html = render({
      data: repo,
      runsError: new ApiRequestError(500, 'HTTP_500', '서버 오류', null),
    })
    expect(html).toContain('mason/repo-lens')
    expect(html).toContain('분석 실행 목록을 불러오지 못했습니다')
    expect(html).toContain('서버 오류')
    expect(html).toContain('다시 시도')
  })

  it('renders the empty-runs guidance with the trigger button available', () => {
    const html = render({ data: repo, runs: { items: [], count: 0 } })
    expect(html).toContain('분석 실행이 없습니다')
    // Markup-scoped button assertion (the subtitle mentions the words too).
    expect(html).toContain('>재평가 트리거</button>')
    expect(html).toContain('mason/repo-lens')
  })
})

describe('RepositoryDetailView loaded content', () => {
  it('renders the repository info fields and the runs table with badges, links and controls', () => {
    const html = render({ data: repo, runs: runsData })

    // Repository info — display fields (no local_path, per the contract).
    expect(html).toContain('full_name')
    expect(html).toContain('mason/repo-lens')
    expect(html).toContain('PUBLIC')
    expect(html).toContain('main')
    expect(html).toContain('Local-first repository intelligence tool')
    expect(html).toContain('href="https://github.com/mason/repo-lens"')
    expect(html).toContain('last_synced_at')
    expect(html).toContain('2026-12-27')

    // Runs table — status badges use the wire vocabulary; service order kept.
    expect(html).toContain('SUCCEEDED')
    expect(html).toContain('FAILED')
    expect(html).toContain('bg-green-100')
    expect(html).toContain('bg-red-100')
    expect(html).toContain(run.commit_sha as string)
    expect(html).toContain('analyzer crashed')
    expect(html.indexOf('SUCCEEDED')).toBeLessThan(html.indexOf('analyzer crashed'))

    // Per-run controls: detail button + P7-6 screen links (not dead links).
    expect(html).toContain(`aria-label="${run.id} 상세 보기"`)
    expect(html).toContain(`aria-label="${failedRun.id} 상세 보기"`)
    expect(html).toContain(`href="/analysis-runs/${run.id}/evaluation"`)
    expect(html).toContain(`href="/analysis-runs/${run.id}/evidence"`)
    expect(html).toContain(`href="/analysis-runs/${failedRun.id}/evaluation"`)
    expect(html).toContain('Evaluation Review')
    expect(html).toContain('Evidence Explorer')
  })

  it('renders the repository-scoped Decision History link in the info-panel area (R-X3 corrected)', () => {
    const html = render({ data: repo, runs: runsData })
    // The href source is the route param (no extra query — the ruling).
    expect(html).toContain(`href="/repositories/${repo.id}/decisions"`)
    expect(html).toContain('>결정 이력</a>')

    // Hidden until the detail resolves (the info-panel area is its home).
    const loading = render({ isLoading: true })
    expect(loading).not.toContain('/decisions"')
  })
})

describe('RepositoryDetailView re-evaluation trigger (R-D4)', () => {
  it('disables the button and shows progress while the synchronous trigger runs', () => {
    const html = render({ data: repo, runs: runsData, isTriggering: true })
    expect(html).toContain('재평가 실행 중…')
    expect(html).toContain('disabled=""')
  })

  it('shows the 409 gate message verbatim with Settings-screen guidance', () => {
    const html = render({
      data: repo,
      runs: runsData,
      triggerFailure: new ApiRequestError(
        409,
        'HTTP_409',
        'reevaluation requires llm evaluation to be enabled',
        null,
      ),
    })
    expect(html).toContain('reevaluation requires llm evaluation to be enabled')
    expect(html).toContain('role="alert"')
    // Gate diagnosis lives on the Settings screen (P7-3 contract note).
    expect(html).toContain('href="/settings"')
    expect(html).toContain('Settings')
  })

  it('shows the fixed 502 message with the idempotent-retry safety note', () => {
    const html = render({
      data: repo,
      runs: runsData,
      triggerFailure: new ApiRequestError(502, 'HTTP_502', 'reevaluation did not complete', null),
    })
    expect(html).toContain('reevaluation did not complete')
    expect(html).toContain('멱등합니다')
    expect(html).toContain('다시 시도해도 안전합니다')
  })

  it('reports a FAILED-run trigger result as an honest success state, not an error', () => {
    const html = render({
      data: repo,
      runs: runsData,
      triggerResult: {
        run: makeAnalysisRun({ status: 'FAILED' }),
        evaluations_count: 0,
        recommendation: null,
      },
    })
    expect(html).toContain('role="status"')
    expect(html).toContain('재평가 완료 — 분석 실행 FAILED · 평가 0건')
    // No trigger alert: a FAILED run is a state, not a failure.
    expect(html).not.toContain('reevaluation did not complete')
  })
})

describe('RepositoryDetailView run selection', () => {
  it('renders the selected run detail panel (11 fields) and the facts table', () => {
    const html = render({
      data: repo,
      runs: runsData,
      selectedRunId: run.id,
      selectedRun: run,
      facts: factsData,
    })

    // Run detail panel — every contract field, timestamps verbatim ISO8601.
    expect(html).toContain('실행 상세')
    expect(html).toContain('repository_id')
    expect(html).toContain('analyzer_version')
    expect(html).toContain('prompt_version')
    expect(html).toContain('evaluation_schema_version')
    expect(html).toContain('model_identifier')
    expect(html).toContain('started_at')
    expect(html).toContain('completed_at')
    expect(html).toContain('error_summary')
    expect(html).toContain(run.started_at)
    expect(html).toContain('gpt-4o-mini')

    // Facts table — §7.4 availability vocabulary per row (PRESENT/ABSENT/
    // UNKNOWN); values pass through verbatim, null as an em dash.
    expect(html).toContain('수집 사실')
    expect(html).toContain('package_name')
    expect(html).toContain('workflow_file')
    expect(html).toContain('tag_count')
    expect(html).toContain('존재')
    expect(html).toContain('확실한 부재')
    expect(html).toContain('수집 실패·한도·미지원')
    // Untrusted fact value: JSON display serialization, HTML-escaped by React.
    expect(html).toContain('{&quot;name&quot;:&quot;repo-lens&quot;}')
    expect(html).toContain('MANIFEST')
    expect(html).toContain('GIT_HISTORY')
  })

  it('renders the facts empty guidance inside the selected-run panel', () => {
    const html = render({
      data: repo,
      runs: runsData,
      selectedRunId: run.id,
      selectedRun: run,
      facts: { items: [], count: 0 },
    })
    expect(html).toContain('실행 상세')
    expect(html).toContain('이 실행에서 수집된 사실이 없습니다.')
  })
})