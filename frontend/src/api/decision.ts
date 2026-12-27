/**
 * User decision API client (Phase 7-4).
 *
 * Contract (ported from the backend `app/api/routes/decision.py` module
 * docstring — P7-3 ruling R-D1 pinned it for this frontend client; do not
 * drift):
 *
 * ```text
 * POST /repositories/{repository_id}/decisions
 * body: {"final_category": str, "recommendation_id": str|null,
 *        "decision_reason": str|null}
 * 200 -> DecisionOut
 * DecisionOut: id(string/uuid, opaque), repository_id(string/uuid, opaque),
 *   recommendation_id(string/uuid|null — None=직접 결정),
 *   final_category("PIN_CANDIDATE"|"KEEP"|"IMPROVE"|"ARCHIVE_CANDIDATE"|
 *   "DELETE_CANDIDATE"|"NEEDS_REVIEW"), decision_reason(string|null),
 *   created_at(string ISO8601)
 * - 기록: append-only 신규 row (record_decision — 1 commit은 서비스
 *   책임). 사용자 경로는 6개 카테고리 전부 유효 (R-D2.1 —
 *   DELETE_CANDIDATE는 사용자 결정 경로; P6-3 도달불가 규율은 AI
 *   출력 경로에만 적용).
 * - repository 결손 -> 404 opaque (라우터 사전 조회 — FK 미강제 한계
 *   방어, P7-2 W-6 선례; 서비스 예외가 아님 — record_decision은
 *   repository 확인이 없다).
 * - 잘못된 category -> 422 {"detail": "invalid final_category"}
 *   (fixed message — 서비스 validator ValueError 매핑; 입력 값은
 *   절대 미반영, opaque).
 * - recommendation_id: 존재 사전 조회 없음 (R-D2.3 계승 — FK 선언이
 *   제약을 운반; 문서화된 한계: SQLite FK PRAGMA는 기본 off).
 *   malformed uuid-form 문자열 -> FastAPI 표준 request validation
 *   422 (pydantic — P4-1/P4-3 request-input 관행).
 *
 * GET /repositories/{repository_id}/decisions/current
 * 200 -> {"decision": DecisionOut | null}
 * - 이력 없음은 오류가 아니라 상태: 200 + null (P7-2 recommendation
 *   미러 — "결측은 부정 사실 아님"). 404 아님.
 * - 현재 결정 = 가장 최근의 유효한 결정 (get_current_decision —
 *   (created_at, id) 내림차순 첫 행; DATA_MODEL :137).
 * - repository 결손 -> 404 opaque (사전 조회; 동일 메시지).
 *
 * GET /repositories/{repository_id}/decisions/history
 * 200 -> {"items": [DecisionOut], "count": <int>}
 * - 순서: 서비스 passthrough — list_decision_history의 (created_at, id)
 *   오름차순 그대로 (정렬 재발명 금지 — ruling R-D1; id tie-break는
 *   P6-5 선례).
 * - 빈 목록: {"items": [], "count": 0} (P1/P7-1/P7-2 envelope shape).
 * - repository 스코프: 다른 repository의 결정은 섞이지 않는다.
 * - repository 결손 -> 404 opaque (사전 조회; 동일 메시지).
 *
 * (세 엔드포인트 모두: unknown 또는 malformed repository_id -> 404
 * {"detail": "repository not found"} — opaque; malformed == unknown,
 * P4-3 decision 1 패턴; analysis 라우터 상수 읽기 전용 재사용 —
 * P7-2 W-1 선례.)
 * ```
 *
 * Separation discipline (ruling R-D1/R-D5): this surface never writes
 * recommendations — `recommendation_id` is a read-only reference, and the
 * append-only history is never updated or deleted here (the UI records
 * decisions; P7-7 owns the decision-history screen). Ids are server-issued
 * opaque UUID strings interpolated into the path verbatim (the backend 404
 * discipline is the defense).
 */
import { request } from './http.ts'

/**
 * Final category vocabulary — mirrors the backend `RECOMMENDED_CATEGORIES`
 * Literal. All six categories are valid on the user path including
 * DELETE_CANDIDATE (R-D2.1 — the user holds final authority; the P6-3
 * unreachable rule governs the AI output path only).
 */
export type FinalCategory =
  | 'PIN_CANDIDATE'
  | 'KEEP'
  | 'IMPROVE'
  | 'ARCHIVE_CANDIDATE'
  | 'DELETE_CANDIDATE'
  | 'NEEDS_REVIEW'

/**
 * `DecisionOut` — one UserDecision row (6 fields; no grade-family field).
 * `recommendation_id`/`decision_reason` are nullable passthroughs
 * (`None` is the stored NULL, never fabricated). Ids are opaque strings.
 */
export interface DecisionOut {
  /** string/uuid, opaque */
  id: string
  /** string/uuid, opaque */
  repository_id: string
  /** string/uuid|null — None=직접 결정 */
  recommendation_id: string | null
  final_category: FinalCategory
  /** string|null */
  decision_reason: string | null
  /** string ISO8601 */
  created_at: string
}

/**
 * `POST /repositories/{repository_id}/decisions` request body (the
 * backend `DecisionRequest`). `final_category` is a plain string on the
 * wire — an invalid value maps to the route's fixed 422 ("invalid
 * final_category"; the submitted value is never reflected).
 * `recommendation_id` is a uuid-form string|null reference with NO
 * existence pre-lookup (R-D2.3 lineage); `decision_reason` is optional.
 */
export interface DecisionRequest {
  final_category: string
  recommendation_id: string | null
  decision_reason: string | null
}

/** `GET /repositories/{id}/decisions/current` 200 body. */
export interface DecisionResponse {
  /** null when the repository has no decision history — a state, not an error. */
  decision: DecisionOut | null
}

/** `GET /repositories/{id}/decisions/history` 200 body (the list envelope). */
export interface DecisionHistoryResponse {
  items: DecisionOut[]
  count: number
}

/**
 * `POST /repositories/{repository_id}/decisions` → `DecisionOut` —
 * records one append-only decision row. An invalid category is a 422
 * with the fixed message (opaque); a missing repository is a 404.
 */
export function recordDecision(
  repositoryId: string,
  decision: DecisionRequest,
): Promise<DecisionOut> {
  return request<DecisionOut>(`/repositories/${repositoryId}/decisions`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({
      final_category: decision.final_category,
      recommendation_id: decision.recommendation_id,
      decision_reason: decision.decision_reason,
    }),
  })
}

/**
 * `GET /repositories/{repository_id}/decisions/current` → `{"decision":
 * DecisionOut | null}` — the most recent valid decision; no history is a
 * 200 + null state, not a 404.
 */
export function getCurrentDecision(repositoryId: string): Promise<DecisionResponse> {
  return request<DecisionResponse>(`/repositories/${repositoryId}/decisions/current`)
}

/**
 * `GET /repositories/{repository_id}/decisions/history` → decision list
 * in the service's `(created_at, id)` ascending order (the append-only
 * history order IS the contract — no client-side re-sort).
 */
export function listDecisionHistory(repositoryId: string): Promise<DecisionHistoryResponse> {
  return request<DecisionHistoryResponse>(`/repositories/${repositoryId}/decisions/history`)
}