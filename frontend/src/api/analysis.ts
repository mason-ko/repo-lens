/**
 * Analysis read API client (Phase 7-4).
 *
 * Contract (ported from the backend `app/api/routes/analysis.py` module
 * docstring — P7-1 ruling R-A4 pinned it for this frontend client; do not
 * drift):
 *
 * ```text
 * GET /repositories/{repository_id}
 * 200 -> RepositoryOut (P1 shape 그대로 재사용 — local_path 제외, §7.2)
 * 오류: unknown 또는 malformed repository_id -> 404
 *   {"detail": "repository not found"}
 *   (opaque — 존재 노출 금지; malformed == unknown, P4-3 decision 1 패턴)
 *
 * GET /repositories/{repository_id}/analysis-runs
 * 200 -> {"items": [AnalysisRunOut], "count": <int>}
 * AnalysisRunOut: id(string/uuid, opaque), repository_id(string/uuid, opaque),
 *   status("PENDING"|"RUNNING"|"SUCCEEDED"|"PARTIALLY_SUCCEEDED"|"FAILED"),
 *   commit_sha(string|null), analyzer_version(string),
 *   prompt_version(string|null), evaluation_schema_version(string),
 *   model_identifier(string|null), started_at(string ISO8601),
 *   completed_at(string ISO8601|null), error_summary(string|null)
 * - 정렬: (started_at, id) 내림차순 — 최신 먼저 (UI 관행; P6-3
 *   get_current_decision 역순 결정성 선례). tie는 id 내림차순.
 * - 페이지네이션 없음 (MVP — 재평가 트리거는 사용자 액션이라 run 볼륨이
 *   작다; 근거 없는 인프라 금지, AGENTS).
 * - repository 스코프: 다른 repository의 run은 섞이지 않는다.
 * - 빈 목록: {"items": [], "count": 0} (repositories 목록 shape 미러).
 * - unknown 또는 malformed repository_id -> 404 (위와 동일한 opaque message).
 *
 * GET /analysis-runs/{run_id}
 * 200 -> AnalysisRunOut (전 필드 — repository_id 포함, 화면 조인용)
 * 오류: unknown 또는 malformed run_id -> 404
 *   {"detail": "analysis run not found"}
 *   (opaque passthrough — evidence.py 패턴 문자 그대로; malformed == unknown)
 *
 * GET /analysis-runs/{run_id}/facts
 * 200 -> {"items": [RunFactOut], "count": <int>}
 * RunFactOut: category(string — 9개 fact category 중 하나), fact_key(string),
 *   value(파싱된 JSON — 서버측 value_json 파싱; dict/list/scalar),
 *   availability("PRESENT"|"ABSENT"|"UNKNOWN"|"NOT_APPLICABLE"),
 *   source_type("FILE"|"MANIFEST"|"GIT_HISTORY"|"STATIC_ANALYSIS"),
 *   collected_at(string ISO8601)
 * - 정렬: (category, fact_key) 오름차순 — 결정론적 그룹핑.
 * - value_json 손상 -> 500 {"detail": "fact value could not be parsed"}
 *   (opaque — 손상 데이터를 UI에 새지 않게; logger.error는 값 내용 미포함).
 * - availability 규율 passthrough: ABSENT/UNKNOWN 값은 절대 파싱·변형·
 *   부정 사실화 금지 (§7.4 decision 3).
 * - unknown 또는 malformed run_id -> 404 (GET /analysis-runs/{run_id}와 동일).
 * ```
 *
 * `RepositoryOut` is reused by type import from `./repositories.ts` (the P1
 * shape is the single source — no duplicate definition). The fixed 404/500
 * messages arrive as plain-string error details (see `./http.ts`). Ids are
 * server-issued opaque UUID strings interpolated into the path verbatim —
 * a malformed id is treated exactly like an unknown one (the backend 404
 * discipline is the defense; no client-side encoding is invented).
 */
import { request } from './http.ts'
import type { RepositoryOut } from './repositories.ts'

/** Run status vocabulary — mirrors the backend `RUN_STATUSES` Literal (P7-1). */
export type RunStatus = 'PENDING' | 'RUNNING' | 'SUCCEEDED' | 'PARTIALLY_SUCCEEDED' | 'FAILED'

/** Fact category vocabulary — mirrors the backend `FACT_CATEGORIES` Literal (9 values). */
export type FactCategory =
  | 'structure'
  | 'languages'
  | 'manifest'
  | 'dependencies'
  | 'documentation'
  | 'testing'
  | 'ci'
  | 'git'
  | 'size'

/** Fact availability vocabulary — mirrors the backend `FACT_AVAILABILITY` Literal. */
export type FactAvailability = 'PRESENT' | 'ABSENT' | 'UNKNOWN' | 'NOT_APPLICABLE'

/** Fact source type vocabulary — mirrors the backend `FACT_SOURCE_TYPES` Literal. */
export type FactSourceType = 'FILE' | 'MANIFEST' | 'GIT_HISTORY' | 'STATIC_ANALYSIS'

/**
 * `AnalysisRunOut` — the run detail and run list item (contract fields
 * above; `repository_id` included for the screen join, ruling R-A2.3).
 * Ids are opaque strings (the P4-3 EvidenceOut discipline).
 */
export interface AnalysisRunOut {
  /** string/uuid, opaque */
  id: string
  /** string/uuid, opaque */
  repository_id: string
  status: RunStatus
  /** string|null */
  commit_sha: string | null
  analyzer_version: string
  /** string|null */
  prompt_version: string | null
  evaluation_schema_version: string
  /** string|null */
  model_identifier: string | null
  /** string ISO8601 */
  started_at: string
  /** string ISO8601|null */
  completed_at: string | null
  /** string|null */
  error_summary: string | null
}

/**
 * `RunFactOut` — one fact row. `value` is the server-parsed `value_json`
 * (dict/list/scalar — availability discipline: an ABSENT/UNKNOWN row's
 * value passes through verbatim, never transformed into a negative fact).
 */
export interface RunFactOut {
  category: FactCategory
  fact_key: string
  /** parsed JSON — dict/list/scalar (untrusted repository content: render as text only) */
  value: unknown
  availability: FactAvailability
  source_type: FactSourceType
  /** string ISO8601 */
  collected_at: string
}

/** `GET /repositories/{id}/analysis-runs` 200 body (the P1 list envelope shape). */
export interface AnalysisRunListResponse {
  items: AnalysisRunOut[]
  count: number
}

/** `GET /analysis-runs/{id}/facts` 200 body (the same envelope). */
export interface RunFactListResponse {
  items: RunFactOut[]
  count: number
}

/** `GET /repositories/{repository_id}` → `RepositoryOut` (the P1 shape reused). */
export function getRepository(repositoryId: string): Promise<RepositoryOut> {
  return request<RepositoryOut>(`/repositories/${repositoryId}`)
}

/**
 * `GET /repositories/{repository_id}/analysis-runs` → run list, ordered
 * `(started_at, id)` descending — newest first (contract passthrough).
 */
export function listAnalysisRuns(repositoryId: string): Promise<AnalysisRunListResponse> {
  return request<AnalysisRunListResponse>(`/repositories/${repositoryId}/analysis-runs`)
}

/** `GET /analysis-runs/{run_id}` → `AnalysisRunOut` (every field). */
export function getAnalysisRun(runId: string): Promise<AnalysisRunOut> {
  return request<AnalysisRunOut>(`/analysis-runs/${runId}`)
}

/**
 * `GET /analysis-runs/{run_id}/facts` → fact list, ordered
 * `(category, fact_key)` ascending — deterministic grouping.
 */
export function listRunFacts(runId: string): Promise<RunFactListResponse> {
  return request<RunFactListResponse>(`/analysis-runs/${runId}/facts`)
}