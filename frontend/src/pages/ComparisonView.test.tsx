/**
 * Phase 8-6 (R-86.3/R-86.4): comparison view render tests via
 * react-dom/server (no DOM, no testing-library — project convention).
 * Renders inside MemoryRouter — the view carries a react-router `Link`
 * (the Settings guidance on the gate failure; the EvaluationReviewView
 * precedent). Covers the repository-list states (loading/error/empty/
 * single), the pair-selection guidance (incomplete + self-pair — the 422
 * edge pre-mirror, trigger disabled), the trigger envelope surface
 * (summary line, relation cards with the 8 contract fields, the 보류
 * skips section, the zero-row deferral state), the current-pair list
 * surface (rows / honest empty / error / stale-refetch warning), the
 * score 보류 discipline (null never 0; a real 0 stays a score), the
 * untrusted-explanation escape pin (text-only rendering), the verbatim
 * skip reason codes, the POSSIBLE_DUPLICATE possibility vocabulary, and
 * the trigger-failure guidance branches (gate → Settings link, conflict,
 * incomplete, repository, edge — fixed messages verbatim).
 */
import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { ApiRequestError } from '../api/http.ts'
import type { ComparisonListResponse, ComparisonTriggerResponse } from '../api/comparison.ts'
import type { RepositoryOut } from '../api/repositories.ts'
import {
  makeComparisonRelation,
  makeComparisonSkip,
  makeRepository,
} from '../test/fixtures.ts'
import { ComparisonView } from './ComparisonView.tsx'
import type { ComparisonViewProps } from './ComparisonView.tsx'

const REPO_A_ID = '00000000-0000-4000-8000-000000000001'
const REPO_B_ID = '00000000-0000-4000-8000-000000000002'

const repoA: RepositoryOut = makeRepository()
const repoB: RepositoryOut = makeRepository({
  id: REPO_B_ID,
  full_name: 'mason/repo-b',
  name: 'repo-b',
})

const twoRepositories = { items: [repoA, repoB], count: 2 }
const emptyComparisonList: ComparisonListResponse = { items: [], count: 0 }

/**
 * A contract-coherent trigger envelope: each dimension yields EITHER a row
 * OR a skip (the orchestration partition), so the relation and the skip
 * carry different relation types — the deterministic TECH_STACK row + the
 * PURPOSE grounding-precondition skip (the common honest narrative).
 */
const triggerResult: ComparisonTriggerResponse = {
  relations: [
    makeComparisonRelation({
      relation_type: 'TECH_STACK_SIMILARITY',
      explanation: '양 저장소 모두 TypeScript + React 스택을 사용합니다.',
    }),
  ],
  skips: [makeComparisonSkip()],
}

function viewProps(overrides: Partial<ComparisonViewProps> = {}): ComparisonViewProps {
  return {
    repositoriesIsLoading: false,
    repositoriesError: null,
    repositories: twoRepositories,
    onRetryRepositories: () => {},
    repositoryAId: REPO_A_ID,
    repositoryBId: REPO_B_ID,
    onChangeRepositoryA: () => {},
    onChangeRepositoryB: () => {},
    comparisonsIsLoading: false,
    comparisonsError: null,
    comparisons: emptyComparisonList,
    onRetryComparisons: () => {},
    isTriggering: false,
    triggerResult: null,
    triggerFailure: null,
    onTrigger: () => {},
    ...overrides,
  }
}

function render(overrides: Partial<ComparisonViewProps> = {}): string {
  return renderToStaticMarkup(
    <MemoryRouter>
      <ComparisonView {...viewProps(overrides)} />
    </MemoryRouter>,
  )
}

describe('ComparisonView repository selection states', () => {
  it('renders the loading skeletons while the repositories query is pending', () => {
    const html = render({ repositoriesIsLoading: true, repositories: null })
    expect(html).toContain('Comparison')
    expect(html).toContain('animate-pulse')
    expect(html).toContain('aria-busy="true"')
  })

  it('renders the repositories error state with the verbatim message and retry', () => {
    const html = render({
      repositoriesError: new ApiRequestError(500, 'HTTP_500', '서버 오류', null),
      repositories: null,
    })
    expect(html).toContain('저장소 목록을 불러오지 못했습니다: 서버 오류')
    expect(html).toContain('다시 시도')
    expect(html).toContain('role="alert"')
  })

  it('renders the honest empty-list state for zero repositories — not an error', () => {
    const html = render({ repositories: { items: [], count: 0 } })
    expect(html).toContain('저장소가 없습니다')
    expect(html).not.toContain('role="alert"')
  })

  it('renders the selection-incomplete guidance for a single repository — not an error', () => {
    const html = render({ repositories: { items: [repoA], count: 1 } })
    expect(html).toContain('서로 다른 저장소 2개가 필요합니다')
    expect(html).not.toContain('role="alert"')
  })

  it('renders both selects with the repository options when two exist', () => {
    const html = render()
    expect(html).toContain('저장소 A')
    expect(html).toContain('저장소 B')
    expect(html).toContain('mason/repo-lens')
    expect(html).toContain('mason/repo-b')
    // The A/B order note states the contract's caller-order semantics.
    expect(html).toContain('A = 저장소 A')
  })
})

describe('ComparisonView pair gating (R-86.2 — the 422 edge pre-mirror)', () => {
  it('guides the incomplete selection and disables the trigger button', () => {
    const html = render({ repositoryBId: null })
    expect(html).toContain('저장소 A와 저장소 B를 선택하면')
    expect(html).toContain('disabled=""')
    expect(html).toContain('>비교 실행</button>')
  })

  it('guides the self pair (a == b) and disables the trigger button', () => {
    const html = render({ repositoryBId: REPO_A_ID })
    expect(html).toContain('서로 다른 저장소 두 개를 선택하세요')
    expect(html).toContain('disabled=""')
    // Guidance is a state, not an error.
    expect(html).not.toContain('role="alert"')
  })

  it('enables the trigger button for a complete distinct pair', () => {
    const html = render()
    // The disabled attribute is absent when the pair is ready (the Tailwind
    // class `disabled:opacity-50` is always present — the RepositoriesView
    // pin convention: the attribute, not the class).
    expect(html).not.toContain('disabled=""')
  })

  it('renders the pending trigger label while the mutation is in flight', () => {
    const html = render({ isTriggering: true })
    expect(html).toContain('>비교 실행 중…</button>')
    expect(html).toContain('disabled=""')
  })
})

describe('ComparisonView trigger envelope surface (R-86.3)', () => {
  it('renders the summary line, the relation card fields, and the 보류 skips section', () => {
    const html = render({ triggerResult })
    expect(html).toContain('비교 완료 — 관계 1건 · 보류 1건')
    // The 8 contract fields on the card (TECH_STACK row).
    expect(html).toContain('TECH_STACK_SIMILARITY')
    expect(html).toContain('기술 스택 유사성')
    expect(html).toContain('>85</span>')
    expect(html).toContain('2026-12-28')
    expect(html).toContain('00000000-0000-4000-8000-00000000000a')
    expect(html).toContain('00000000-0000-4000-8000-00000000000f')
    expect(html).toContain('TypeScript + React 스택')
    expect(html).toContain('00000000-0000-4000-8000-0000000000e1')
    // The skips section — the PURPOSE skip: the relation-type badge + the
    // reason code VERBATIM (the pinned-vocabulary requirement) + the
    // display label.
    expect(html).toContain('보류된 비교 차원')
    expect(html).toContain('no_citable_evidence')
    expect(html).toContain('인용 가능한 근거 없음')
    expect(html).toContain('목적 유사성')
  })

  it('renders the zero-row deferral state as an honest state — not an error', () => {
    const html = render({
      triggerResult: { relations: [], skips: [makeComparisonSkip()] },
    })
    expect(html).toContain('분석 정보가 부족한 차원은 보류되었습니다')
    expect(html).toContain('보류된 비교 차원')
    expect(html).not.toContain('role="alert"')
  })

  it('renders a null similarity score as 보류 — never as 0 — while a real 0 stays a score', () => {
    const deferred = render({
      comparisons: { items: [makeComparisonRelation({ similarity_score: null })], count: 1 },
    })
    expect(deferred).toContain('>보류</span>')
    // The zero-substitution ban, pinned at the markup level: no 0 badge.
    expect(deferred).not.toContain('>0</span>')

    const zero = render({
      comparisons: { items: [makeComparisonRelation({ similarity_score: 0 })], count: 1 },
    })
    expect(zero).toContain('>0</span>')
    expect(zero).not.toContain('보류')
  })

  it('labels POSSIBLE_DUPLICATE with the possibility vocabulary — never the assertive 중복', () => {
    const html = render({
      comparisons: {
        items: [makeComparisonRelation({ relation_type: 'POSSIBLE_DUPLICATE' })],
        count: 1,
      },
    })
    expect(html).toContain('중복 가능성')
    expect(html).toContain('POSSIBLE_DUPLICATE')
    // The assertive judgment word never appears as the row label.
    expect(html).not.toContain('>중복</span>')
  })

  it('renders untrusted explanation content as escaped text only — never HTML', () => {
    const html = render({
      comparisons: {
        items: [
          makeComparisonRelation({
            explanation: '<script>alert("xss")</script> 설명 <img src=x onerror=alert(1)>',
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

  it('renders the honest note for a row without evidence ids', () => {
    const html = render({
      comparisons: { items: [makeComparisonRelation({ evidence_ids: [] })], count: 1 },
    })
    expect(html).toContain('이 관계 행에 연결된 Evidence id가 없습니다.')
  })
})

describe('ComparisonView current-pair list surface (R-86.3)', () => {
  it('renders the list rows in the service order passthrough', () => {
    const relation = makeComparisonRelation({ relation_type: 'TECH_STACK_SIMILARITY' })
    const html = render({ comparisons: { items: [relation], count: 1 } })
    expect(html).toContain('기술 스택 유사성')
    expect(html).toContain('TECH_STACK_SIMILARITY')
    expect(html).not.toContain('role="alert"')
  })

  it('renders the honest empty state for no comparison data — not an error', () => {
    const html = render()
    expect(html).toContain('비교 데이터가 아직 없습니다')
    expect(html).not.toContain('role="alert"')
  })

  it('renders the list error state with the verbatim message and retry', () => {
    const html = render({
      comparisonsError: new ApiRequestError(404, 'HTTP_404', 'repository not found', null),
      comparisons: null,
    })
    expect(html).toContain('비교 목록을 불러오지 못했습니다: repository not found')
    expect(html).toContain('다시 시도')
  })

  it('warns inline on a stale list refetch failure while keeping the rows visible', () => {
    const html = render({
      comparisons: { items: [makeComparisonRelation()], count: 1 },
      comparisonsError: new ApiRequestError(500, 'HTTP_500', '서버 오류', null),
    })
    expect(html).toContain('비교 목록 갱신 실패: 서버 오류')
    expect(html).toContain('이전 조회 결과입니다')
    expect(html).toContain('PURPOSE_SIMILARITY')
  })
})

describe('ComparisonView trigger failure guidance (R-86.4)', () => {
  it('renders the gate refusal verbatim with the Settings guidance link', () => {
    const html = render({
      triggerFailure: new ApiRequestError(
        409,
        'HTTP_409',
        'comparison requires llm evaluation to be enabled',
        null,
      ),
    })
    expect(html).toContain('comparison requires llm evaluation to be enabled')
    expect(html).toContain('LLM 평가 게이트 거부')
    expect(html).toContain('href="/settings"')
    expect(html).toContain('role="alert"')
  })

  it('renders the conflict refusal verbatim with the re-analysis guidance', () => {
    const html = render({
      triggerFailure: new ApiRequestError(
        409,
        'HTTP_409',
        'comparison already exists for the selected repositories',
        null,
      ),
    })
    expect(html).toContain('comparison already exists for the selected repositories')
    expect(html).toContain('재분석은 새 분석 run을 만들어')
  })

  it('renders the 502 refusal verbatim with the retry-safety guidance', () => {
    const html = render({
      triggerFailure: new ApiRequestError(502, 'HTTP_502', 'comparison did not complete', null),
    })
    expect(html).toContain('comparison did not complete')
    expect(html).toContain('다시 시도해도 안전합니다')
  })

  it('renders the 404 refusal verbatim with the selection-refresh guidance', () => {
    const html = render({
      triggerFailure: new ApiRequestError(404, 'HTTP_404', 'repository not found', null),
    })
    expect(html).toContain('repository not found')
    expect(html).toContain('저장소 쌍을 다시 선택하세요')
  })

  it('renders the self-pair 422 verbatim with the distinct-pair guidance', () => {
    const html = render({
      triggerFailure: new ApiRequestError(
        422,
        'HTTP_422',
        'comparison requires two distinct repositories',
        null,
      ),
    })
    expect(html).toContain('comparison requires two distinct repositories')
    expect(html).toContain('서로 다른 저장소 두 개로 쌍을 다시 선택하세요')
  })
})