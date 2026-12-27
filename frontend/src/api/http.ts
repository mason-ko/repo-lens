/**
 * Shared API HTTP plumbing (Phase 7-4) — extracted from `repositories.ts`
 * (ruling R-F1): `request`, the error-detail parser, and `ApiRequestError`
 * are shared by every API client module (repositories + the Phase 7
 * analysis/evaluation/decision/reevaluation/settings clients). The
 * repositories contract docstring stays the P1 source of truth; this module
 * is plumbing only.
 *
 * Error detail conventions (both shapes reach `parseErrorDetail`):
 * - Object detail `{"code", "message", "retry_after"?}` — the P1
 *   sync/clone contract vocabulary (AUTH_FAILED / RATE_LIMITED /
 *   GITHUB_UNREACHABLE / ...); FastAPI wraps it as `{"detail": {...}}`
 *   and the unwrapped object form is also accepted (P1 convention).
 * - Plain string detail `{"detail": "<message>"}` — the Phase 7 fixed
 *   messages ("repository not found", "analysis run not found", ...);
 *   the message is used verbatim and the code falls back to the
 *   status-derived sentinel (the P1 table / `HTTP_<status>`).
 */
import { apiBaseUrl } from '../config.ts'

/**
 * Error detail shape from the backend: `{"code": ..., "message": ...,
 * "retry_after"?: <int|null>}` (FastAPI wraps it as `{"detail": {...}}`).
 * A plain-string detail (Phase 7 fixed messages) is normalized into this
 * shape by `parseErrorDetail`: the string becomes `message` verbatim and
 * `code` falls back to the status-derived sentinel.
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

/**
 * Parse a FastAPI-style error body; tolerates missing/unparseable detail.
 * A plain-string `detail` (the Phase 7 fixed-message convention) becomes
 * the message verbatim with the status-derived fallback code; the object
 * detail path (the P1 sync/clone vocabulary) is unchanged.
 */
async function parseErrorDetail(response: Response): Promise<ApiErrorDetail | null> {
  try {
    const body: unknown = await response.json()
    if (typeof body !== 'object' || body === null) return null
    const detail = (body as { detail?: unknown }).detail ?? body
    if (typeof detail === 'string') {
      return { code: fallbackCode(response.status), message: detail, retry_after: null }
    }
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

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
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