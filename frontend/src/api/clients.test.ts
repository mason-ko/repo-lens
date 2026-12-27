/**
 * Phase 7-4: the five Phase 7 API client modules (analysis / evaluation /
 * decision / reevaluation / settings — ruling R-F2); Phase 8-6 adds the
 * comparison client (the Flow C surface — the sixth pinned client). Pins
 * each fetch function's path/method/body and response parsing against the
 * backend router contracts (fetch-mock based, mirroring
 * repositories.test.ts — no backend, no network). The contract blocks live
 * in each module's docstring (ported from the backend routers); these
 * tests pin the client surface against them.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiBaseUrl } from '../config.ts'
import {
  getAnalysisRun,
  getRepository,
  listAnalysisRuns,
  listRunFacts,
} from './analysis.ts'
import { listComparisons, triggerComparison } from './comparison.ts'
import { getRecommendation, listEvaluations, postImprovementSpec } from './evaluation.ts'
import { getCurrentDecision, listDecisionHistory, recordDecision } from './decision.ts'
import { triggerReevaluation } from './reevaluation.ts'
import { getLlmSettings } from './settings.ts'
import {
  makeAnalysisRun,
  makeComparisonRelation,
  makeComparisonSkip,
  makeDecision,
  makeEvaluation,
  makeLlmSettings,
  makeRecommendation,
  makeRepository,
  makeRunFact,
  jsonResponse,
} from '../test/fixtures.ts'

const REPO_ID = '00000000-0000-4000-8000-000000000001'
const RUN_ID = '00000000-0000-4000-8000-00000000000a'

afterEach(() => {
  vi.unstubAllGlobals()
})

function stubFetch(impl: (url: string, init?: RequestInit) => Promise<Response> | Response) {
  const fetchMock = vi.fn(impl)
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

describe('analysis client (P7-1 contract)', () => {
  it('getRepository/getAnalysisRun request the pinned paths and parse the shapes', async () => {
    const repo = makeRepository()
    const run = makeAnalysisRun()
    const fetchMock = stubFetch((url) => {
      if (url === `${apiBaseUrl}/repositories/${REPO_ID}`) return jsonResponse(200, repo)
      if (url === `${apiBaseUrl}/analysis-runs/${RUN_ID}`) return jsonResponse(200, run)
      throw new Error(`unexpected URL: ${url}`)
    })

    const detail = await getRepository(REPO_ID)
    const runDetail = await getAnalysisRun(RUN_ID)

    expect(detail).toEqual(repo)
    expect(runDetail).toEqual(run)
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      `${apiBaseUrl}/repositories/${REPO_ID}`,
      `${apiBaseUrl}/analysis-runs/${RUN_ID}`,
    ])
  })

  it('listAnalysisRuns/listRunFacts request the pinned paths and parse the envelopes', async () => {
    const runList = { items: [makeAnalysisRun()], count: 1 }
    const factList = { items: [makeRunFact()], count: 1 }
    const fetchMock = stubFetch((url) => {
      if (url === `${apiBaseUrl}/repositories/${REPO_ID}/analysis-runs`) {
        return jsonResponse(200, runList)
      }
      if (url === `${apiBaseUrl}/analysis-runs/${RUN_ID}/facts`) return jsonResponse(200, factList)
      throw new Error(`unexpected URL: ${url}`)
    })

    const runs = await listAnalysisRuns(REPO_ID)
    const facts = await listRunFacts(RUN_ID)

    expect(runs).toEqual(runList)
    expect(facts).toEqual(factList)
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      `${apiBaseUrl}/repositories/${REPO_ID}/analysis-runs`,
      `${apiBaseUrl}/analysis-runs/${RUN_ID}/facts`,
    ])
  })
})

describe('evaluation client (P7-2 contract)', () => {
  it('listEvaluations parses the envelope; postImprovementSpec POSTs bodyless and parses the markdown', async () => {
    const evalList = { items: [makeEvaluation()], count: 1 }
    const fetchMock = stubFetch((_url, init) => {
      if (init?.method === 'POST') return jsonResponse(200, { markdown: '# 개선 명세서\n- 항목' })
      return jsonResponse(200, evalList)
    })

    const evaluations = await listEvaluations(RUN_ID)
    const spec = await postImprovementSpec(RUN_ID)

    expect(evaluations).toEqual(evalList)
    expect(spec.markdown).toContain('개선 명세서')
    const postCall = fetchMock.mock.calls.find(([, init]) => init?.method === 'POST')
    // Bodyless generate-only POST (the contract has no request body).
    expect(postCall?.[0]).toBe(`${apiBaseUrl}/analysis-runs/${RUN_ID}/improvement-spec`)
    expect(postCall?.[1]).toEqual({ method: 'POST' })
  })

  it('getRecommendation parses {"recommendation"} including the 200+null state', async () => {
    let calls = 0
    const fetchMock = stubFetch((url) => {
      expect(url).toBe(`${apiBaseUrl}/analysis-runs/${RUN_ID}/recommendation`)
      calls += 1
      return calls === 1
        ? jsonResponse(200, { recommendation: makeRecommendation() })
        : jsonResponse(200, { recommendation: null })
    })

    const withRecommendation = await getRecommendation(RUN_ID)
    expect(withRecommendation.recommendation?.recommended_category).toBe('KEEP')

    // Absence is a 200 state, not a 404 ("결측은 부정 사실 아님").
    const withoutRecommendation = await getRecommendation(RUN_ID)
    expect(withoutRecommendation.recommendation).toBeNull()
    expect(calls).toBe(2)
    expect(fetchMock.mock.calls).toHaveLength(2)
  })
})

describe('decision client (P7-3 contract)', () => {
  it('recordDecision POSTs the {"final_category", "recommendation_id", "decision_reason"} body', async () => {
    const decision = makeDecision()
    const fetchMock = stubFetch(() => jsonResponse(200, decision))
    const body = {
      final_category: 'KEEP' as const,
      recommendation_id: null,
      decision_reason: '직접 결정',
    }

    const result = await recordDecision(REPO_ID, body)

    expect(result).toEqual(decision)
    expect(fetchMock).toHaveBeenCalledWith(`${apiBaseUrl}/repositories/${REPO_ID}/decisions`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(body),
    })
  })

  it('getCurrentDecision parses {"decision"} (200+null state) and listDecisionHistory parses the envelope', async () => {
    let currentCalls = 0
    stubFetch((url) => {
      if (url === `${apiBaseUrl}/repositories/${REPO_ID}/decisions/current`) {
        currentCalls += 1
        return currentCalls === 1
          ? jsonResponse(200, { decision: makeDecision() })
          : jsonResponse(200, { decision: null })
      }
      if (url === `${apiBaseUrl}/repositories/${REPO_ID}/decisions/history`) {
        return jsonResponse(200, { items: [makeDecision()], count: 1 })
      }
      throw new Error(`unexpected URL: ${url}`)
    })

    const current = await getCurrentDecision(REPO_ID)
    expect(current.decision?.final_category).toBe('KEEP')

    // No history is a 200 + null state, not a 404 (the P7-2 mirror).
    const noHistory = await getCurrentDecision(REPO_ID)
    expect(noHistory.decision).toBeNull()

    const history = await listDecisionHistory(REPO_ID)
    expect(history.count).toBe(1)
    expect(history.items[0]).toEqual(makeDecision())
  })
})

describe('reevaluation client (P7-3 contract)', () => {
  it('triggerReevaluation POSTs bodyless and parses the run/count/recommendation envelope', async () => {
    const body = {
      run: makeAnalysisRun(),
      evaluations_count: 1,
      recommendation: makeRecommendation(),
    }
    const fetchMock = stubFetch(() => jsonResponse(200, body))

    const result = await triggerReevaluation(REPO_ID)

    expect(result).toEqual(body)
    expect(fetchMock).toHaveBeenCalledWith(`${apiBaseUrl}/repositories/${REPO_ID}/reevaluation`, {
      method: 'POST',
    })
  })
})

describe('settings client (P7-3 contract)', () => {
  it('getLlmSettings requests /settings/llm and parses the four non-secret fields', async () => {
    const settings = makeLlmSettings()
    const fetchMock = stubFetch(() => jsonResponse(200, settings))

    const result = await getLlmSettings()

    expect(result).toEqual(settings)
    expect(result.llm_enabled).toBe(true)
    expect(result.llm_timeout_seconds).toBe(120)
    expect(fetchMock).toHaveBeenCalledWith(`${apiBaseUrl}/settings/llm`, undefined)
  })
})

describe('comparison client (P8-5 contract)', () => {
  const REPO_B_ID = '00000000-0000-4000-8000-000000000002'

  it('triggerComparison POSTs the pair body and parses the relations+skips envelope', async () => {
    const body = {
      relations: [makeComparisonRelation()],
      skips: [makeComparisonSkip()],
    }
    const fetchMock = stubFetch(() => jsonResponse(200, body))
    const trigger = { repository_a_id: REPO_ID, repository_b_id: REPO_B_ID }

    const result = await triggerComparison(trigger)

    expect(result).toEqual(body)
    expect(fetchMock).toHaveBeenCalledWith(`${apiBaseUrl}/comparisons`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(trigger),
    })
  })

  it('listComparisons GETs /comparisons with both required query ids (fixed a-then-b order)', async () => {
    const list = { items: [makeComparisonRelation()], count: 1 }
    const fetchMock = stubFetch(() => jsonResponse(200, list))

    const result = await listComparisons(REPO_ID, REPO_B_ID)

    expect(result).toEqual(list)
    expect(fetchMock).toHaveBeenCalledWith(
      `${apiBaseUrl}/comparisons?repository_a_id=${REPO_ID}&repository_b_id=${REPO_B_ID}`,
      undefined,
    )
  })

  it('listComparisons resolves the honest 200 empty list (a side without a comparable run)', async () => {
    stubFetch(() => jsonResponse(200, { items: [], count: 0 }))

    const result = await listComparisons(REPO_ID, REPO_B_ID)

    // An empty pair list is a 200 state, not a 404/409 ("결측은 부정 사실 아님").
    expect(result).toEqual({ items: [], count: 0 })
  })
})