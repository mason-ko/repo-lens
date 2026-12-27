/**
 * Evaluation/recommendation/improvement-spec API client (Phase 7-4).
 *
 * Contract (ported from the backend `app/api/routes/evaluation.py` module
 * docstring — P7-2 ruling R-E2 pinned it for this frontend client; do not
 * drift):
 *
 * ```text
 * GET /analysis-runs/{run_id}/evaluations
 * 200 -> {"items": [EvaluationOut], "count": <int>}
 * EvaluationOut: id(string/uuid, opaque), criterion(string),
 *   score(int|null — None=보류, 0 치환 금지),
 *   confidence_label("HIGH"|"MEDIUM"|"LOW"), reasoning(string),
 *   evidence_ids(list[string]), limitations(list[string]),
 *   missing_information(list[string]|null), created_at(string ISO8601)
 * - 순서: 서비스 passthrough — list_evaluations의 (created_at, id)
 *   오름차순 그대로 (정렬 재발명 금지; 화면은 flat 서비스 순서 렌더
 *   ruling — W-12: criterion 그룹핑은 고려했으나 MVP에서 불필요;
 *   run당 criterion 유일성은 데이터 계층 미강제 — 관측, 오너 큐).
 * - 빈 목록: {"items": [], "count": 0} (P1/P7-1 envelope shape 동일).
 * - unknown 또는 malformed run_id -> 404
 *   {"detail": "analysis run not found"} (analysis.py 상수 재사용).
 *
 * GET /analysis-runs/{run_id}/recommendation
 * 200 -> {"recommendation": RecommendationOut | null}
 * RecommendationOut: id(string/uuid, opaque), analysis_run_id(string/uuid,
 *   opaque), recommended_category("PIN_CANDIDATE"|"KEEP"|"IMPROVE"|
 *   "ARCHIVE_CANDIDATE"|"DELETE_CANDIDATE"|"NEEDS_REVIEW"),
 *   summary(string), rationale(string),
 *   overall_confidence("HIGH"|"MEDIUM"|"LOW"),
 *   evidence_ids(list[string]), limitations(list[string]),
 *   created_at(string ISO8601)
 * - 추천 부재는 오류가 아니라 상태: 200 + {"recommendation": null}
 *   (get_recommendation 0..1; availability 철학 미러 — "결측은 부정
 *   사실 아님"). 404 아님.
 * - unknown 또는 malformed run_id -> 404 (run 존재 확인용 — 추천의
 *   유무와 무관하게 동일; 위와 동일한 opaque message).
 *
 * POST /analysis-runs/{run_id}/improvement-spec
 * 200 -> {"markdown": <str>}
 * - 조립: run -> repository (FK full_name) + recommendation
 *   (get_recommendation) + evaluations (list_evaluations) ->
 *   generate_improvement_spec_markdown (순수 함수; 파일 쓰기 없음 —
 *   Flow D 복사 경계는 Phase 7 UI).
 * - 생성 경고 문구(Flow D 경계)는 생성기 출법에 포함 — 그대로 전달.
 * - 거부 (recommendation 없음 / IMPROVE 아님 / evaluations 비어있음 /
 *   target 없음 = 생성기 ValueError 계열 전부):
 *   409 {"detail": "improvement spec cannot be generated for this run"}
 *   (단일 fixed message — 내부 메시지 미반영; 원인은 recommendation
 *   엔드포인트로 진단).
 * - unknown 또는 malformed run_id -> 404 (위와 동일한 opaque message —
 *   run 존재 확인).
 * ```
 *
 * The spec POST is generate-only on the backend (no request body, no LLM
 * call); the markdown is the Flow D copy boundary — the UI renders it for
 * the user to copy to an external coding Agent. Ids are server-issued
 * opaque UUID strings interpolated into the path verbatim (the backend 404
 * discipline is the defense).
 */
import { request } from './http.ts'

/**
 * Recommended category vocabulary — mirrors the backend
 * `RECOMMENDED_CATEGORIES` Literal (DATA_MODEL :118-124, PRD FR-06).
 */
export type RecommendedCategory =
  | 'PIN_CANDIDATE'
  | 'KEEP'
  | 'IMPROVE'
  | 'ARCHIVE_CANDIDATE'
  | 'DELETE_CANDIDATE'
  | 'NEEDS_REVIEW'

/**
 * Evaluation confidence vocabulary — mirrors the backend
 * `EVALUATION_CONFIDENCE_LABELS` Literal. An independent mirror from the
 * recommendation confidence below (domain autonomy — the two domain
 * constants are separate by design even though their values coincide).
 */
export type EvaluationConfidence = 'HIGH' | 'MEDIUM' | 'LOW'

/**
 * Recommendation confidence vocabulary — mirrors the backend
 * `RECOMMENDATION_CONFIDENCE_LABELS` Literal (the independent
 * recommendation-domain constant).
 */
export type RecommendationConfidence = 'HIGH' | 'MEDIUM' | 'LOW'

/**
 * `EvaluationOut` — one review row. `score` is a nullable passthrough
 * (`None` is a deferred 보류 judgement, never substituted with zero);
 * `reasoning` is exposed because the Evaluation Review is a human review
 * surface (ruling R-E3); `missing_information` is nullable (the R3
 * column). Ids are opaque strings.
 */
export interface EvaluationOut {
  /** string/uuid, opaque */
  id: string
  criterion: string
  /** int|null — None=보류, 0 치환 금지 */
  score: number | null
  confidence_label: EvaluationConfidence
  reasoning: string
  evidence_ids: string[]
  limitations: string[]
  /** list[string]|null (the R3 column) */
  missing_information: string[] | null
  /** string ISO8601 */
  created_at: string
}

/** `RecommendationOut` — the AI interpretation row (0..1 per run). */
export interface RecommendationOut {
  /** string/uuid, opaque */
  id: string
  /** string/uuid, opaque */
  analysis_run_id: string
  recommended_category: RecommendedCategory
  summary: string
  rationale: string
  overall_confidence: RecommendationConfidence
  evidence_ids: string[]
  limitations: string[]
  /** string ISO8601 */
  created_at: string
}

/** `GET /analysis-runs/{id}/evaluations` 200 body (the P1 list envelope shape). */
export interface EvaluationListResponse {
  items: EvaluationOut[]
  count: number
}

/**
 * `GET /analysis-runs/{id}/recommendation` 200 body. `recommendation` is
 * `null` when the run has no recommendation — a 0..1 relation state, not
 * an error (ruling R-E2; "결측은 부정 사실 아님").
 */
export interface RecommendationResponse {
  recommendation: RecommendationOut | null
}

/**
 * `POST /analysis-runs/{id}/improvement-spec` 200 body. `markdown` is the
 * FR-11 improvement-spec text (Korean body) the user copies to an
 * external coding Agent (Flow D — RepoLens itself does not modify code);
 * the generator's warning line passes through verbatim.
 */
export interface ImprovementSpecResponse {
  markdown: string
}

/**
 * `GET /analysis-runs/{run_id}/evaluations` → evaluation list in the
 * service's `(created_at, id)` ascending order (no client-side re-sort —
 * flat service-order rendering is the ruled product surface (W-12);
 * criterion grouping was considered and ruled out for the MVP; per-run
 * criterion uniqueness is not enforced by the data layer — an
 * observation for the owner queue).
 */
export function listEvaluations(runId: string): Promise<EvaluationListResponse> {
  return request<EvaluationListResponse>(`/analysis-runs/${runId}/evaluations`)
}

/**
 * `GET /analysis-runs/{run_id}/recommendation` → `{"recommendation":
 * RecommendationOut | null}` — absence is a 200 state, not a 404.
 */
export function getRecommendation(runId: string): Promise<RecommendationResponse> {
  return request<RecommendationResponse>(`/analysis-runs/${runId}/recommendation`)
}

/**
 * `POST /analysis-runs/{run_id}/improvement-spec` → `{"markdown"}`. No
 * request body (generate-only). A refusal (missing recommendation,
 * non-IMPROVE, empty evaluations, no targets) is a 409 with the single
 * fixed message — the cause is diagnosed via the recommendation endpoint.
 */
export function postImprovementSpec(runId: string): Promise<ImprovementSpecResponse> {
  return request<ImprovementSpecResponse>(`/analysis-runs/${runId}/improvement-spec`, {
    method: 'POST',
  })
}