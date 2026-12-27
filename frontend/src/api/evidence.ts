/**
 * Evidence read/re-check API client (Phase 7-6).
 *
 * Contract (ported from the backend `app/api/schemas/evidence.py` module
 * docstring :9-50 + the `app/api/routes/evidence.py` module discipline —
 * P7-6 ruling R-E1 pinned it for this frontend client; do not drift):
 *
 * ```text
 * GET /analysis-runs/{run_id}/evidence
 *     Query: category (optional — one of the 9 fact categories),
 *            source_type (optional — one of the 5 evidence source types),
 *            offset (int >= 0, default 0),
 *            limit (int 1..200, default 100)
 *     200 -> {"items": [EvidenceOut], "count": <int>}
 *     EvidenceOut: the 12 DATA_MODEL Evidence fields (:72-83) —
 *         id(string, opaque), analysis_run_id(string, opaque),
 *         repository_id(string, opaque), category(string),
 *         source_type("GITHUB_METADATA"|"GIT_HISTORY"|"FILE"|"MANIFEST"|
 *                     "STATIC_ANALYSIS"),
 *         source_path(string|null), locator_json(object|null),
 *         observation(string), excerpt(string|null),
 *         content_hash(string|null), collected_at(string ISO8601),
 *         validity_status("VALID"|"STALE"|"UNAVAILABLE")
 *     - run_id is an opaque path parameter: a malformed or unknown run id
 *       -> 404 {"detail": "analysis run not found"} (no format enforcement
 *       — the 404 is the defense, decision 4; malformed == unknown);
 *       evidence never mixes across analysis runs (DATA_MODEL :127).
 *     - filters outside the domain constant subsets -> 422 (pydantic
 *       Literal mirrors); limit outside 1..200 or offset < 0 -> 422
 *       (pydantic Query bounds — this is also where SQLite's negative-LIMIT
 *       semantics are blocked, the P4-1 handover note). Out-of-subset
 *       filters (valid Literal values matching nothing) pass through with
 *       0 results — the P4-1 helper is a deliberate pass-through.
 *     - count = the total rows matching the run scope + filters BEFORE
 *       offset/limit are applied (the pagination signal; len(items) <=
 *       limit).
 *
 * POST /evidence/{evidence_id}/validate
 *     200 -> {"evidence_id": string, "validity_status": <after re-check>,
 *             "reason": string}
 *     - evidence_id is an opaque path parameter: malformed or unknown id
 *       -> 404 {"detail": "evidence not found"} (decision 4).
 *     - validity_status is the post-recheck state (7.5 decision 7
 *       lifecycle); reason is fixed-vocabulary text — never repository
 *       content, never a token (AGENTS.md safety).
 *     - every re-check failure mode maps to a deterministic outcome
 *       (state maintained + reason — the service contract; never a 500
 *       from the re-check path). The only write is the validity_status
 *       transition (decision 10 — GitHub writes remain forbidden in the
 *       MVP; Evidence content is immutable).
 * ```
 *
 * The P7-6 screen uses the lookup's default parameters (limit 100, no
 * filters) — the category/source_type/offset/limit query surface is
 * client-prepared only; the filter UI is a P7-8 task (ruling R-E1). Ids
 * are server-issued opaque UUID strings interpolated into the path
 * verbatim (the W-7 precedent: the backend 404 discipline is the defense;
 * no `encodeURIComponent` is invented). `observation`/`excerpt` carry
 * repository content — untrusted data rendered as text only (never
 * `dangerouslySetInnerHTML`, AGENTS.md safety).
 */
import { request } from './http.ts'

/**
 * Evidence source type vocabulary — mirrors the backend
 * `EvidenceSourceTypeLiteral` (DATA_MODEL :76, test-pinned against
 * `EVIDENCE_SOURCE_TYPES`); drift-pin union.
 */
export type EvidenceSourceType =
  | 'GITHUB_METADATA'
  | 'GIT_HISTORY'
  | 'FILE'
  | 'MANIFEST'
  | 'STATIC_ANALYSIS'

/**
 * Evidence validity vocabulary — mirrors the backend
 * `EvidenceValidityStatusLiteral` (DATA_MODEL :83, test-pinned against
 * `EVIDENCE_VALIDITY_STATUSES`); drift-pin union.
 */
export type EvidenceValidityStatus = 'VALID' | 'STALE' | 'UNAVAILABLE'

/**
 * Evidence category vocabulary for the request filter — mirrors the
 * backend `EvidenceCategoryLiteral` (the 9 fact categories, 7.5 decision
 * 3). The output side types `category` as a plain string (the fact
 * vocabulary is shared with facts; the 9-value Literal guards the request
 * filter only — backend schema note).
 */
export type EvidenceCategory =
  | 'structure'
  | 'languages'
  | 'manifest'
  | 'dependencies'
  | 'documentation'
  | 'testing'
  | 'ci'
  | 'git'
  | 'size'

/**
 * `EvidenceOut` — one Evidence row (the 12 DATA_MODEL fields, serialized
 * in full — the evidence ledger's read surface). Ids are opaque strings
 * (7.5 decision 4). `observation`/`excerpt` are repository content —
 * untrusted, text-render-only.
 */
export interface EvidenceOut {
  /** string/uuid, opaque */
  id: string
  /** string/uuid, opaque */
  analysis_run_id: string
  /** string/uuid, opaque */
  repository_id: string
  /** string — the shared fact-category vocabulary (backend types it str) */
  category: string
  source_type: EvidenceSourceType
  /** string|null */
  source_path: string | null
  /** object|null (DATA_MODEL :78 — JSON-structure locator) */
  locator_json: Record<string, unknown> | null
  /** string — untrusted repository content (text render only) */
  observation: string
  /** string|null — untrusted repository content (text render only) */
  excerpt: string | null
  /** string|null */
  content_hash: string | null
  /** string ISO8601 */
  collected_at: string
  validity_status: EvidenceValidityStatus
}

/** `GET /analysis-runs/{id}/evidence` 200 body (the P1 list envelope shape). */
export interface EvidenceListResponse {
  items: EvidenceOut[]
  /** total matching the run scope + filters before offset/limit */
  count: number
}

/** `POST /evidence/{id}/validate` 200 body — the deterministic re-check outcome. */
export interface EvidenceValidateResponse {
  /** string/uuid, opaque (echoed verbatim) */
  evidence_id: string
  /** the post-recheck validity state (7.5 decision 7 lifecycle) */
  validity_status: EvidenceValidityStatus
  /** fixed-vocabulary reason — never repository content, never a token */
  reason: string
}

/**
 * Lookup query parameters — all optional (the backend defaults: offset 0,
 * limit 100). Out-of-Literal/out-of-bounds values are rejected server-side
 * (422); the client passes what it is given (the P7-6 screen uses the
 * defaults — the filter UI is P7-8).
 */
export interface ListRunEvidenceQuery {
  category?: EvidenceCategory
  source_type?: EvidenceSourceType
  /** int >= 0 (default 0) */
  offset?: number
  /** int 1..200 (default 100) */
  limit?: number
}

/** Build the lookup query string from the defined parameters only. */
function buildEvidenceQuery(query: ListRunEvidenceQuery | undefined): string {
  if (query === undefined) return ''
  const params = new URLSearchParams()
  if (query.category !== undefined) params.set('category', query.category)
  if (query.source_type !== undefined) params.set('source_type', query.source_type)
  if (query.offset !== undefined) params.set('offset', String(query.offset))
  if (query.limit !== undefined) params.set('limit', String(query.limit))
  const serialized = params.toString()
  return serialized === '' ? '' : `?${serialized}`
}

/**
 * `GET /analysis-runs/{run_id}/evidence` → the evidence list for the run
 * (default parameters when no query is given). Bodyless; `count` is the
 * pre-pagination match total.
 */
export function listRunEvidence(
  runId: string,
  query?: ListRunEvidenceQuery,
): Promise<EvidenceListResponse> {
  return request<EvidenceListResponse>(`/analysis-runs/${runId}/evidence${buildEvidenceQuery(query)}`)
}

/**
 * `POST /evidence/{evidence_id}/validate` → the deterministic re-check
 * outcome. Bodyless (generate-only re-check); every failure mode is a 200
 * with state maintained + reason — request-level failures (e.g. the 404
 * "evidence not found") arrive as `ApiRequestError`.
 */
export function validateEvidence(evidenceId: string): Promise<EvidenceValidateResponse> {
  return request<EvidenceValidateResponse>(`/evidence/${evidenceId}/validate`, {
    method: 'POST',
  })
}