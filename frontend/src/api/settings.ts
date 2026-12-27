/**
 * Settings API client (Phase 7-4).
 *
 * Contract (ported from the backend `app/api/routes/settings.py` module
 * docstring — P7-3 ruling R-D3 pinned it for this frontend client; do not
 * drift):
 *
 * ```text
 * GET /settings/llm
 * 200 -> {"llm_enabled": bool, "llm_model": str, "llm_base_url": str,
 *         "llm_timeout_seconds": int}
 * - 비시크릿 4필드 (config.py :35-39) verbatim passthrough.
 * - 오류 경로 없음: 순수 settings 읽기 (DB/외부 호출 없음 — 예기치 못한
 *   실패는 P1 관행대로 FastAPI generic 500; 코드 발명 없음).
 * ```
 *
 * Non-secret fields only (ruling R-D3 — ARCHITECTURE section 10 /
 * AGENTS.md safety): `llm_api_key` is NEVER included in the response,
 * and GitHub token presence is not exposed either. The endpoint is a
 * plain read with no gating — `llm_enabled=False` is a valid display
 * state; the re-evaluation trigger's 409 gate is the enforcement point,
 * and this screen is its diagnostic surface (ruling R-D3).
 */
import { request } from './http.ts'

/**
 * `LlmSettingsOut` — the four non-secret LLM configuration fields,
 * passing through verbatim (config.py :35-39). The secret fields
 * (`llm_api_key`, `github_token`) are absent by contract.
 */
export interface LlmSettingsOut {
  llm_enabled: boolean
  llm_model: string
  llm_base_url: string
  llm_timeout_seconds: number
}

/** `GET /settings/llm` → the four non-secret LLM configuration fields. */
export function getLlmSettings(): Promise<LlmSettingsOut> {
  return request<LlmSettingsOut>('/settings/llm')
}