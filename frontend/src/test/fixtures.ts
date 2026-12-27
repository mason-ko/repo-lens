/**
 * Shared test fixtures (Phase 1-4, Phase 2-2 clone, Phase 7-4, Phase 8-6).
 * Contract-shaped values for fetch-mock and render tests — only the
 * builders the tests need exist (ruling R-F6 item 5; the P8-6 comparison
 * builders follow the same need-driven rule). Colocated under src/test/ by
 * worker decision — no test framework directory existed before this task.
 */
import type { AnalysisRunOut, RunFactOut } from '../api/analysis.ts'
import type {
  ComparisonRelationOut,
  ComparisonSkipOut,
} from '../api/comparison.ts'
import type { DecisionOut } from '../api/decision.ts'
import type { EvaluationOut, RecommendationOut } from '../api/evaluation.ts'
import type { EvidenceOut, EvidenceValidateResponse } from '../api/evidence.ts'
import type { CloneItemResult, CloneResult, RepositoryOut } from '../api/repositories.ts'
import type { LlmSettingsOut } from '../api/settings.ts'

export function makeRepository(overrides: Partial<RepositoryOut> = {}): RepositoryOut {
  return {
    id: '00000000-0000-4000-8000-000000000001',
    provider: 'GITHUB',
    external_id: 123456789,
    full_name: 'mason/repo-lens',
    name: 'repo-lens',
    description: 'Local-first repository intelligence tool',
    visibility: 'PUBLIC',
    html_url: 'https://github.com/mason/repo-lens',
    clone_url: 'https://github.com/mason/repo-lens.git',
    default_branch: 'main',
    created_at_remote: '2026-01-15T09:00:00Z',
    updated_at_remote: '2026-12-20T14:30:00Z',
    last_commit_at_remote: '2026-12-19T18:00:00Z',
    last_synced_at: '2026-12-27T08:00:00Z',
    created_at: '2026-12-27T08:00:00Z',
    updated_at: '2026-12-27T08:00:00Z',
    ...overrides,
  }
}

/** JSON Response helper for fetch mocks. */
export function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json' },
  })
}

/** A SUCCEEDED clone item (contract shape, §7.3 pinned block). */
export function makeCloneItem(overrides: Partial<CloneItemResult> = {}): CloneItemResult {
  return {
    repository_id: '00000000-0000-4000-8000-000000000001',
    status: 'SUCCEEDED',
    operation: 'clone',
    local_path: 'mason/repo-lens',
    error: null,
    ...overrides,
  }
}

/** A FAILED clone item with a retryable NETWORK error by default. */
export function makeFailedCloneItem(overrides: Partial<CloneItemResult> = {}): CloneItemResult {
  return makeCloneItem({
    status: 'FAILED',
    local_path: null,
    error: { code: 'NETWORK', message: '네트워크 오류', retryable: true },
    ...overrides,
  })
}

/**
 * A clone round result; counts default to the results array (override both
 * to exercise the contract's explicit `succeeded`/`failed` fields).
 */
export function makeCloneResult(overrides: Partial<CloneResult> = {}): CloneResult {
  const results = overrides.results ?? [makeCloneItem()]
  return {
    results,
    succeeded: results.filter((item) => item.status === 'SUCCEEDED').length,
    failed: results.filter((item) => item.status === 'FAILED').length,
    ...overrides,
  }
}

/** An `AnalysisRunOut` row (P7-1 contract shape — 11 fields, SUCCEEDED run). */
export function makeAnalysisRun(overrides: Partial<AnalysisRunOut> = {}): AnalysisRunOut {
  return {
    id: '00000000-0000-4000-8000-00000000000a',
    repository_id: '00000000-0000-4000-8000-000000000001',
    status: 'SUCCEEDED',
    commit_sha: 'a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4',
    analyzer_version: '1.0.0',
    prompt_version: '2026-12-01',
    evaluation_schema_version: '1.0.0',
    model_identifier: 'gpt-4o-mini',
    started_at: '2026-12-27T09:00:00Z',
    completed_at: '2026-12-27T09:02:00Z',
    error_summary: null,
    ...overrides,
  }
}

/** A `RunFactOut` row (P7-1 contract shape — PRESENT manifest fact). */
export function makeRunFact(overrides: Partial<RunFactOut> = {}): RunFactOut {
  return {
    category: 'manifest',
    fact_key: 'package_name',
    value: { name: 'repo-lens' },
    availability: 'PRESENT',
    source_type: 'MANIFEST',
    collected_at: '2026-12-27T09:01:00Z',
    ...overrides,
  }
}

/** An `EvaluationOut` row (P7-2 contract shape — scored, non-null columns). */
export function makeEvaluation(overrides: Partial<EvaluationOut> = {}): EvaluationOut {
  return {
    id: '00000000-0000-4000-8000-00000000000b',
    criterion: 'documentation',
    score: 72,
    confidence_label: 'HIGH',
    reasoning: 'README exists and describes the setup steps.',
    evidence_ids: ['00000000-0000-4000-8000-0000000000e1'],
    limitations: [],
    missing_information: null,
    created_at: '2026-12-27T09:03:00Z',
    ...overrides,
  }
}

/** A `RecommendationOut` row (P7-2 contract shape — KEEP recommendation). */
export function makeRecommendation(overrides: Partial<RecommendationOut> = {}): RecommendationOut {
  return {
    id: '00000000-0000-4000-8000-00000000000c',
    analysis_run_id: '00000000-0000-4000-8000-00000000000a',
    recommended_category: 'KEEP',
    summary: '저장소는 현행 상태를 유지할 수 있습니다.',
    rationale: '평가 근거 요약 — evidence ids와 함께 전달된다.',
    overall_confidence: 'MEDIUM',
    evidence_ids: ['00000000-0000-4000-8000-0000000000e1'],
    limitations: [],
    created_at: '2026-12-27T09:04:00Z',
    ...overrides,
  }
}

/**
 * An `EvidenceOut` row (P7-6 contract shape — a VALID MANIFEST evidence).
 * The id matches the `makeEvaluation`/`makeRecommendation` evidence_ids
 * default (the citation chain is coherent across fixtures).
 */
export function makeEvidence(overrides: Partial<EvidenceOut> = {}): EvidenceOut {
  return {
    id: '00000000-0000-4000-8000-0000000000e1',
    analysis_run_id: '00000000-0000-4000-8000-00000000000a',
    repository_id: '00000000-0000-4000-8000-000000000001',
    category: 'manifest',
    source_type: 'MANIFEST',
    source_path: 'package.json',
    locator_json: { package_name: 'repo-lens' },
    observation: 'package.json declares the project name repo-lens.',
    excerpt: '{ "name": "repo-lens" }',
    content_hash: 'a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90',
    collected_at: '2026-12-27T09:01:00Z',
    validity_status: 'VALID',
    ...overrides,
  }
}

/** An `EvidenceValidateResponse` (P7-6 contract shape — hash-match re-check). */
export function makeEvidenceValidateResult(
  overrides: Partial<EvidenceValidateResponse> = {},
): EvidenceValidateResponse {
  return {
    evidence_id: '00000000-0000-4000-8000-0000000000e1',
    validity_status: 'VALID',
    reason: 'content hash matches the source file',
    ...overrides,
  }
}

/** A `DecisionOut` row (P7-3 contract shape — direct decision, no reference). */
export function makeDecision(overrides: Partial<DecisionOut> = {}): DecisionOut {
  return {
    id: '00000000-0000-4000-8000-00000000000d',
    repository_id: '00000000-0000-4000-8000-000000000001',
    recommendation_id: null,
    final_category: 'KEEP',
    decision_reason: null,
    created_at: '2026-12-27T09:05:00Z',
    ...overrides,
  }
}

/** An `LlmSettingsOut` payload (P7-3 contract shape — four non-secret fields). */
export function makeLlmSettings(overrides: Partial<LlmSettingsOut> = {}): LlmSettingsOut {
  return {
    llm_enabled: true,
    llm_model: 'gpt-4o-mini',
    llm_base_url: 'http://127.0.0.1:11434/v1',
    llm_timeout_seconds: 120,
    ...overrides,
  }
}

/**
 * A `ComparisonRelationOut` row (P8-5 contract shape — the 8 public
 * fields; a PURPOSE_SIMILARITY row with an int score, the sanctioned-path
 * shape). The evidence id matches the `makeEvaluation`/`makeEvidence`
 * default (the citation chain stays coherent across fixtures); the target
 * run id is a second run of the compared pair.
 */
export function makeComparisonRelation(
  overrides: Partial<ComparisonRelationOut> = {},
): ComparisonRelationOut {
  return {
    id: '00000000-0000-4000-8000-0000000000d1',
    source_analysis_run_id: '00000000-0000-4000-8000-00000000000a',
    target_analysis_run_id: '00000000-0000-4000-8000-00000000000f',
    relation_type: 'PURPOSE_SIMILARITY',
    similarity_score: 85,
    explanation: '저장소 A와 저장소 B는 모두 로컬 우선 저장소 분석 도구로 목적이 유사합니다.',
    evidence_ids: ['00000000-0000-4000-8000-0000000000e1'],
    created_at: '2026-12-28T10:00:00Z',
    ...overrides,
  }
}

/**
 * A `ComparisonSkipOut` row (P8-5 contract shape — relation_type + reason
 * verbatim; the deferral records no row). The default is the grounding-
 * precondition skip (the purpose dimension without citable evidence).
 */
export function makeComparisonSkip(overrides: Partial<ComparisonSkipOut> = {}): ComparisonSkipOut {
  return {
    relation_type: 'PURPOSE_SIMILARITY',
    reason: 'no_citable_evidence',
    ...overrides,
  }
}