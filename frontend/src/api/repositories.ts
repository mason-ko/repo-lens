/**
 * Repositories API client (Phase 1-4).
 *
 * Contract (pinned identically in the P1-3 backend spec and this frontend
 * module — do not drift; see PROJECT_CONTEXT.md §7.2 decisions 1–2, 6):
 *
 * ```text
 * GET /repositories
 * 200 → {"items": [RepositoryOut], "count": <int>}
 * RepositoryOut: id(string/uuid), provider("GITHUB"), external_id(int), full_name(string),
 * name(string), description(string|null), visibility("PUBLIC"|"PRIVATE"), html_url(string),
 * clone_url(string), default_branch(string|null), created_at_remote(string ISO8601|null),
 * updated_at_remote(string|null), last_commit_at_remote(string|null), last_synced_at(string|null),
 * created_at(string), updated_at(string)
 * — local_path 제외 (내부 필드, Phase 2)
 * 빈 목록: {"items": [], "count": 0}
 *
 * POST /repositories/sync
 * 200 → {"fetched": <int>, "created": <int>, "updated": <int>, "unchanged": <int>}
 * 오류 (detail = {"code": ..., "message": ..., "retry_after"?: <int|null>}):
 * - 401 {"code": "AUTH_FAILED", ...} — GitHub 401/403, GITHUB_TOKEN 미설정
 * - 429 {"code": "RATE_LIMITED", "retry_after": ...} — GitHub rate limit
 * - 502 {"code": "GITHUB_UNREACHABLE", ...} — 네트워크 오류/5xx
 *
 * POST /repositories/clone  (Phase 2-2 — backend lands in P2-3 with this same
 * pinned contract; PROJECT_CONTEXT.md §7.3 decisions 1/8/9/11)
 * body: {"repository_ids": ["<uuid>", ...]}  — 1–100 ids per request
 * 200 → {"results": [CloneItemResult], "succeeded": <int>, "failed": <int>}
 * CloneItemResult: repository_id(string/uuid), status("SUCCEEDED"|"FAILED"),
 *   operation("clone"|"update"), local_path(string|null),
 *   error(null | {"code": CloneErrorCode, "message": string, "retryable": bool})
 * CloneErrorCode: NOT_FOUND | AUTH_FAILED | GIT_NOT_FOUND | TIMEOUT | NETWORK |
 *   PATH_CONFLICT | DIRECTORY_NOT_EMPTY | MERGE_DIVERGED | INVALID_NAME | UNKNOWN
 * 부분 실패는 200 + 항목별 FAILED (요청 수준 404 없음); 요청 수준 실패
 * (fetch throw / non-2xx)는 위 ApiRequestError 정규화를 그대로 재사용.
 * ```
 *
 * The frontend never handles GitHub tokens — auth failures are surfaced as
 * guidance messages only (backend boundary, ARCHITECTURE.md §10).
 */
import { apiBaseUrl } from '../config.ts'

/** `RepositoryOut` — GET /repositories item (contract fields above; `local_path` excluded). */
export interface RepositoryOut {
  /** string/uuid */
  id: string
  /** contract value is the literal "GITHUB" */
  provider: 'GITHUB'
  /** int */
  external_id: number
  full_name: string
  name: string
  /** string|null */
  description: string | null
  /** "PUBLIC"|"PRIVATE" */
  visibility: 'PUBLIC' | 'PRIVATE'
  html_url: string
  clone_url: string
  /** string|null */
  default_branch: string | null
  /** string ISO8601|null */
  created_at_remote: string | null
  /** string ISO8601|null */
  updated_at_remote: string | null
  /** string ISO8601|null */
  last_commit_at_remote: string | null
  /** string ISO8601|null */
  last_synced_at: string | null
  /** string ISO8601 */
  created_at: string
  /** string ISO8601 */
  updated_at: string
}

/** GET /repositories 200 body: `{"items": [RepositoryOut], "count": <int>}`. */
export interface RepositoriesResponse {
  items: RepositoryOut[]
  count: number
}

/** POST /repositories/sync 200 body: `{"fetched", "created", "updated", "unchanged"}` (ints). */
export interface SyncResult {
  fetched: number
  created: number
  updated: number
  unchanged: number
}

/**
 * Clone error codes — enum pinned in PROJECT_CONTEXT.md §7.3 (mirrored in the
 * P2-2/P2-3 specs; do not drift).
 */
export type CloneErrorCode =
  | 'NOT_FOUND'
  | 'AUTH_FAILED'
  | 'GIT_NOT_FOUND'
  | 'TIMEOUT'
  | 'NETWORK'
  | 'PATH_CONFLICT'
  | 'DIRECTORY_NOT_EMPTY'
  | 'MERGE_DIVERGED'
  | 'INVALID_NAME'
  | 'UNKNOWN'

/**
 * Per-item clone error (§7.3 decisions 1/8): `retryable` drives the row-level
 * "재시도 가능" badge and the failed-retry selection.
 */
export interface CloneItemError {
  code: CloneErrorCode
  message: string
  retryable: boolean
}

/** One clone/update outcome per requested repository id. */
export interface CloneItemResult {
  /** string/uuid */
  repository_id: string
  status: 'SUCCEEDED' | 'FAILED'
  operation: 'clone' | 'update'
  /** Workspace-relative `owner/name` (§7.3 decision 6) — null when not cloned. */
  local_path: string | null
  error: CloneItemError | null
}

/** POST /repositories/clone 200 body: `{"results": [CloneItemResult], "succeeded", "failed"}`. */
export interface CloneResult {
  results: CloneItemResult[]
  succeeded: number
  failed: number
}

/**
 * Error detail shape from the backend: `{"code": ..., "message": ...,
 * "retry_after"?: <int|null>}` (FastAPI wraps it as `{"detail": {...}}`).
 */
export interface ApiErrorDetail {
  code: string
  message: string
  retry_after?: number | null
}

/**
 * Normalized API failure. `status` is the HTTP status (0 when the request
 * never reached the backend); `code` is the contract detail code, falling
 * back to a status-derived sentinel when the body is not parseable
 * (401→AUTH_FAILED, 429→RATE_LIMITED, 502→GITHUB_UNREACHABLE, else
 * `HTTP_<status>`; `NETWORK_ERROR` is a frontend-local sentinel for
 * fetch-level failures — not a backend contract code).
 */
export class ApiRequestError extends Error {
  readonly status: number
  readonly code: string
  readonly retryAfter: number | null

  constructor(status: number, code: string, message: string, retryAfter: number | null, cause?: unknown) {
    super(message, cause === undefined ? undefined : { cause })
    this.name = 'ApiRequestError'
    this.status = status
    this.code = code
    this.retryAfter = retryAfter
  }
}

const FALLBACK_CODES: Readonly<Record<number, string>> = {
  401: 'AUTH_FAILED',
  429: 'RATE_LIMITED',
  502: 'GITHUB_UNREACHABLE',
}

function fallbackCode(status: number): string {
  return FALLBACK_CODES[status] ?? `HTTP_${status}`
}

/** Parse a FastAPI-style error body; tolerates missing/unparseable detail. */
async function parseErrorDetail(response: Response): Promise<ApiErrorDetail | null> {
  try {
    const body: unknown = await response.json()
    if (typeof body !== 'object' || body === null) return null
    const detail = (body as { detail?: unknown }).detail ?? body
    if (typeof detail !== 'object' || detail === null) return null
    const { code, message, retry_after: retryAfter } = detail as Record<string, unknown>
    if (typeof code !== 'string' || typeof message !== 'string') return null
    return {
      code,
      message,
      retry_after: typeof retryAfter === 'number' ? retryAfter : null,
    }
  } catch {
    return null
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${apiBaseUrl}${path}`, init)
  } catch (cause) {
    throw new ApiRequestError(
      0,
      'NETWORK_ERROR',
      '백엔드 서버에 연결할 수 없습니다 — 서버가 실행 중인지 확인하세요.',
      null,
      cause,
    )
  }
  if (!response.ok) {
    const detail = await parseErrorDetail(response)
    throw new ApiRequestError(
      response.status,
      detail?.code ?? fallbackCode(response.status),
      detail?.message ?? `요청 실패 (HTTP ${response.status})`,
      detail?.retry_after ?? null,
    )
  }
  return (await response.json()) as T
}

/** `GET /repositories` → `{"items": [RepositoryOut], "count": <int>}`. */
export function fetchRepositories(): Promise<RepositoriesResponse> {
  return request<RepositoriesResponse>('/repositories')
}

/** `POST /repositories/sync` → `{"fetched", "created", "updated", "unchanged"}`. */
export function syncRepositories(): Promise<SyncResult> {
  return request<SyncResult>('/repositories/sync', { method: 'POST' })
}

/**
 * `POST /repositories/clone` → `{"results", "succeeded", "failed"}`.
 * 1–100 ids per request (§7.3 decision 1). Partial failure arrives as 200 +
 * per-item FAILED — it is not a request-level error; request-level failures
 * (fetch throw / non-2xx) reuse the `ApiRequestError` normalization above.
 */
export function cloneRepositories(repositoryIds: string[]): Promise<CloneResult> {
  return request<CloneResult>('/repositories/clone', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ repository_ids: repositoryIds }),
  })
}

/**
 * Human-readable guidance for a sync failure, keyed by contract error code
 * (PROJECT_CONTEXT.md §7.2 decision 6). Mentions GITHUB_TOKEN only as
 * configuration guidance — the frontend never reads or sends tokens.
 */
export function describeSyncError(error: unknown): string {
  if (error instanceof ApiRequestError) {
    switch (error.code) {
      case 'AUTH_FAILED':
        return 'GitHub 인증에 실패했습니다 — GITHUB_TOKEN이 설정되지 않았거나 유효하지 않을 수 있습니다. 백엔드 .env의 토큰 설정을 확인하세요.'
      case 'RATE_LIMITED':
        return error.retryAfter !== null
          ? `GitHub API 요청 한도를 초과했습니다 — ${error.retryAfter}초 후 다시 시도하세요.`
          : 'GitHub API 요청 한도를 초과했습니다 — 잠시 후 다시 시도하세요.'
      case 'GITHUB_UNREACHABLE':
        return 'GitHub에 연결할 수 없습니다 — 네트워크 연결 상태를 확인하세요.'
      case 'NETWORK_ERROR':
        return error.message
      default:
        return error.message || '동기화 중 오류가 발생했습니다.'
    }
  }
  return '동기화 중 알 수 없는 오류가 발생했습니다.'
}

/**
 * Human-readable guidance for a request-level clone failure (fetch throw /
 * non-2xx), mirroring the `describeSyncError` convention. Per-item clone
 * errors carry their own contract `message` and are rendered as-is; clone
 * request-level codes are not pinned (the endpoint lands in P2-3), so unknown
 * codes pass the backend message through.
 */
export function describeCloneError(error: unknown): string {
  if (error instanceof ApiRequestError) {
    return error.message || '클론 중 오류가 발생했습니다.'
  }
  return '클론 중 알 수 없는 오류가 발생했습니다.'
}