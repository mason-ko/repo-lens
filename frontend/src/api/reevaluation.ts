/**
 * Re-evaluation trigger API client (Phase 7-4).
 *
 * Contract (ported from the backend `app/api/routes/reevaluation.py`
 * module docstring — P7-3 ruling R-D2 pinned it for this frontend client;
 * do not drift):
 *
 * ```text
 * POST /repositories/{repository_id}/reevaluation
 * 200 -> {"run": AnalysisRunOut, "evaluations_count": <int>,
 *         "recommendation": RecommendationOut | null}
 * - AnalysisRunOut/RecommendationOut: P7-1/P7-2 shape 재사용 (공유
 *   schemas 위치 — schemas/analysis, schemas/evaluation).
 * - 동기 실행: 응답은 완료된 트리거 결과. FAILED run (분석 실패)은
 *   오류가 아니다: 200 + run.status="FAILED" + evaluations_count=0 +
 *   recommendation=null (정직 상태 — P5-5 skip 계약; grounding 없는
 *   합성은 정직 skip).
 * - recommendation null은 grounding 부재일 때 (상태, 오류 아님 —
 *   availability 철학 미러 "결측은 부정 사실 아님").
 * - 게이트 거부: 409 {"detail": <fixed message>} (위 R5 수렴 게이트 —
 *   client 생성도 호출도 안 함).
 * - unknown 또는 malformed repository_id -> 404
 *   {"detail": "repository not found"} (analysis 라우터 상수 읽기 전용
 *   재사용 — P7-2 W-1 선례; malformed == unknown).
 * - repository row 결손 (valid uuid) -> 404 동일 opaque 메시지 (서비스
 *   ``AnalysisRepositoryNotFoundError`` 매핑 — ``run_analysis``가 run
 *   생성 전에 raise).
 * - 파이프라인 실패 (``EvaluationExecutionError`` unwrapped /
 *   ``ReevaluationError`` persist wrap) 또는 합성 실패
 *   (``generate_recommendation`` — save rollback + 원본 재상승;
 *   멱등이라 재시도 안전) -> 502
 *   {"detail": "reevaluation did not complete"} (단일 fixed message —
 *   logger.error는 run id 가능, 내용 절대 금지). run/평가 row는
 *   커밋된 상태 유지 (정직 상태 — run 목록 엔드포인트로 관측 가능;
 *   응답만 실패 보고).
 * - 합성 실패의 catch 표면: 서비스 계약이 호출자 처리 타입을
 *   ``ValueError`` (중복/방어 가드) + ``IntegrityError`` (pre-check/
 *   commit race)로 한정 (P6-4 R-S4.6) — 그 둘만 502로 매핑. 그 외
 *   예기치 못한 예외는 P1 관행대로 FastAPI generic 500 (코드 발명
 *   없음; BLE001 규율).
 * ```
 *
 * The R5 convergence gate (ruling R-D2) refuses with a 409 before any
 * pipeline call when `llm_enabled=False` or `llm_model=""` — the Settings
 * screen (P7-4) is the diagnostic surface for that gate. A FAILED run is
 * an honest 200 state, not an error. The trigger is synchronous (P3-4
 * convention); the UI lives in P7-5+ — this wave ports the client only.
 */
import type { AnalysisRunOut } from './analysis.ts'
import type { RecommendationOut } from './evaluation.ts'
import { request } from './http.ts'

/**
 * `POST /repositories/{repository_id}/reevaluation` 200 body — the
 * synchronous trigger result. The schema shapes are reused from the
 * P7-1/P7-2 modules (mirroring the backend's shared-schema reuse); error
 * states are NOT modeled here (the gate 409s, the repository 404s, and
 * the pipeline 502s are fixed-message refusals outside the 200 envelope).
 */
export interface ReevaluationResponse {
  run: AnalysisRunOut
  evaluations_count: number
  /** null without grounding — a state, not an error ("결측은 부정 사실 아님"). */
  recommendation: RecommendationOut | null
}

/**
 * `POST /repositories/{repository_id}/reevaluation` → the completed
 * trigger envelope (run + evaluation count + synthesized recommendation).
 * No request body. A gate refusal (llm disabled / model unset) is a 409
 * with a fixed message; a pipeline/synthesis failure is a 502 — both
 * surface as `ApiRequestError` (see `./http.ts`).
 */
export function triggerReevaluation(repositoryId: string): Promise<ReevaluationResponse> {
  return request<ReevaluationResponse>(`/repositories/${repositoryId}/reevaluation`, {
    method: 'POST',
  })
}