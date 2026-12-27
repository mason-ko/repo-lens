/**
 * Comparison API client (Phase 8-6) — the Flow C HTTP surface consumer.
 *
 * Contract (ported from the backend `app/api/routes/comparison.py` module
 * docstring :39-101 — pinned for this frontend client; do not drift):
 *
 * ```text
 * POST /comparisons
 * body: {"repository_a_id": "<uuid>", "repository_b_id": "<uuid>"}
 * 200 -> {"relations": [ComparisonRelationOut], "skips": [ComparisonSkipOut]}
 * - ComparisonRelationOut: the 8 RepositoryRelation public fields
 *   (schemas/comparison.py). ComparisonSkipOut: relation_type + reason
 *   verbatim (pinned codes - no vocabulary invented at the route).
 * - Synchronous execution: the response is the completed comparison.
 *   Zero rows + non-empty skips is the honest deferral state (completion
 *   criterion 4 - "comparisons with insufficient analysis information are
 *   deferred"), NOT an error: the 200 payload visualizes the deferrals.
 * - Self pair (repository_a_id == repository_b_id) -> 422
 *   {"detail": <fixed message>} (ruling 1: the pure edge validation runs
 *   BEFORE the R5 gate; the service self-pair guard stays as
 *   defense-in-depth).
 * - Malformed body uuid -> FastAPI standard 422 (the body validation
 *   tier - deliberately asymmetric with the routers' opaque path ids).
 * - Gate refusals: 409 {"detail": <fixed message>} (x2 - before client
 *   creation and before the service call).
 * - Unknown repository (either side) -> 404
 *   {"detail": "repository not found"} (the analysis router constant
 *   reused read-only - the P7-2 W-1 / reevaluation precedent; the
 *   service raises AnalysisRepositoryNotFoundError before any write).
 * - Re-trigger of the same run pair -> 409 {"detail": <fixed message>}
 *   (the P8-4 conflict discipline passthrough: early pair-level pre-check
 *   or the save-layer backstop; the service message cites the run ids and
 *   is NEVER echoed - fixed message only, run ids reach the server log at
 *   most; re-analysis creates new run ids -> a new pair key -> no
 *   conflict).
 * - Semantic failure (ComparisonSemanticError - LLM call, schema parsing,
 *   Evidence validation) OR a service ValueError reached after the
 *   self-pair pre-check (the same-run defensive guard / the full-form
 *   attribution validation / the persistence defensive guards - all
 *   server-side anomalies) OR an unexpected IntegrityError (the save
 *   layer already wraps commit-time violations as
 *   ComparisonConflictError) -> 502 {"detail": "comparison did not
 *   complete"} (single fixed message; logger.error carries fixed text
 *   only - never repository content, explanations, evidence excerpts, or
 *   LLM output). Zero rows persist on every failure (the P8-4
 *   atomicity ruling); an unexpected exception outside the mapped types
 *   reaches FastAPI's generic 500 per the P1 convention (no code
 *   invented; the narrow catches keep the BLE001 discipline).
 *
 * GET /comparisons?repository_a_id=<uuid>&repository_b_id=<uuid>
 * 200 -> {"items": [ComparisonRelationOut], "count": <int>}
 * - Both query ids are required (the pair-scoped minimum); malformed ->
 *   FastAPI standard 422 (the query validation tier).
 * - Either repository missing -> 404 {"detail": "repository not found"}
 *   (the trigger mirror - existence checked BEFORE run resolution).
 * - Each side resolves to its CURRENT comparable run (the P8-4
 *   run-resolution ruling mirrored: latest terminal non-FAILED,
 *   {SUCCEEDED, PARTIALLY_SUCCEEDED}, (started_at, id) DESC) and the
 *   pair-scoped rows are listed, order-agnostic (a/b swap -> identical
 *   rows; (created_at, id) ascending passthrough).
 * - A side without a comparable run -> 200 {"items": [], "count": 0}
 *   (honest: no comparison data yet - no pair key, no rows are possible;
 *   NOT a 404/409).
 * - Historical rows: rows of older run pairs remain in the database
 *   (append-only, no deletion - DATA_MODEL :183); the latest-run
 *   resolution means this route surfaces the CURRENT comparison, so rows
 *   keyed to superseded run pairs naturally fall off this surface after a
 *   re-analysis (honest - re-triggering compares the new run pair).
 * ```
 *
 * The trigger is synchronous (the R-Y4 polling-rejection discipline + the
 * P3-4 synchronous convention): the response IS the completed comparison —
 * the UI shows no progress/polling state. `explanation` and `evidence_ids`
 * carry stored comparison content/grounding — untrusted data rendered as
 * text only (never `dangerouslySetInnerHTML`, section 10). Ids are
 * server-issued opaque UUID strings interpolated verbatim (the W-7
 * precedent: the backend 404/422 discipline is the defense).
 */
import { request } from './http.ts'

/**
 * Relation type vocabulary — mirrors the backend `RelationTypeLiteral`
 * (schemas/comparison.py :64-69, the domain `RELATION_TYPES` mirror);
 * 4-value drift-pin union (the P7-1 W-4 convention).
 */
export type RelationType =
  | 'TECH_STACK_SIMILARITY'
  | 'STRUCTURE_SIMILARITY'
  | 'PURPOSE_SIMILARITY'
  | 'POSSIBLE_DUPLICATE'

/**
 * `ComparisonRelationOut` — one persisted comparison row (the 8 public
 * RepositoryRelation fields). `similarity_score` null = unevaluated, NEVER
 * zero (DATA_MODEL :102/:147 — a skipped dimension records no row; a
 * sanctioned-path row always carries an int score). `explanation` is the
 * stored text verbatim (untrusted content — text render only).
 * `evidence_ids` is the `evidence_ids_json` column verbatim (FR-08
 * per-claim grounding; ids only — no excerpts/content hashes).
 */
export interface ComparisonRelationOut {
  /** string/uuid */
  id: string
  /** string/uuid — canonical normalized order (ruling 1), NOT call order */
  source_analysis_run_id: string
  /** string/uuid */
  target_analysis_run_id: string
  relation_type: RelationType
  /** int|null — null = 미평가 (never rendered as 0) */
  similarity_score: number | null
  /** string — untrusted stored text (text render only) */
  explanation: string
  /** string[] — evidence ids verbatim (FR-08 grounding; no excerpts) */
  evidence_ids: string[]
  /** string ISO8601 (naive-UTC convention) */
  created_at: string
}

/**
 * `ComparisonSkipOut` — one honest deferral (a skipped dimension records
 * no row; deferral is a state, never a zero score). `reason` passes
 * through VERBATIM: the pinned reason-code vocabulary is app-layer
 * enforced (no_present_facts / no_citable_evidence / unparseable_values /
 * no_usable_signals / deferred_judgement) — no code invented at the API
 * layer or in the UI.
 */
export interface ComparisonSkipOut {
  relation_type: RelationType
  /** pinned reason code verbatim (plain string — the vocabulary is app-layer enforced) */
  reason: string
}

/**
 * `POST /comparisons` request body — the two compared repositories (both
 * required). The pair is unordered at the wire level (the service
 * canonicalizes the storage-key order, ruling 1), but the explanations'
 * "run A"/"run B" vocabulary describes the caller's order: side A =
 * `repository_a_id`. A self pair (a == b) is the route's fixed 422.
 */
export interface ComparisonTriggerRequest {
  /** string/uuid */
  repository_a_id: string
  /** string/uuid */
  repository_b_id: string
}

/**
 * `POST /comparisons` 200 body — the synchronous trigger result. Zero
 * rows + non-empty skips is the honest deferral state (completion
 * criterion 4), NOT an error. Error states are NOT modeled here (the
 * 404/409/422/502s are fixed-message refusals outside the 200 envelope —
 * they surface as `ApiRequestError`, see `./http.ts`).
 */
export interface ComparisonTriggerResponse {
  relations: ComparisonRelationOut[]
  skips: ComparisonSkipOut[]
}

/** `GET /comparisons` 200 body (the P1 list envelope shape). */
export interface ComparisonListResponse {
  items: ComparisonRelationOut[]
  /** = len(items) — no pagination (the pair-scoped volume is small) */
  count: number
}

/**
 * `POST /comparisons` → the completed comparison (relations + honest
 * skips). Synchronous: no background task, no polling (the R-Y4
 * discipline). The gate refusals (409 x2), the self-pair edge (422), the
 * unknown repository (404), the re-trigger conflict (409), and the
 * semantic/service failures (502) are fixed-message `ApiRequestError`s.
 */
export function triggerComparison(trigger: ComparisonTriggerRequest): Promise<ComparisonTriggerResponse> {
  return request<ComparisonTriggerResponse>('/comparisons', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({
      repository_a_id: trigger.repository_a_id,
      repository_b_id: trigger.repository_b_id,
    }),
  })
}

/**
 * `GET /comparisons?repository_a_id=<uuid>&repository_b_id=<uuid>` → the
 * current-pair relation list. Both query ids are REQUIRED (the
 * pair-scoped minimum); the serialization order is fixed (a then b —
 * the defined-parameters-only discipline has nothing to omit here). A
 * side without a comparable run is the honest 200 empty list, not an
 * error; rows of superseded run pairs fall off this surface naturally
 * (the latest-run resolution defines "the current comparison").
 */
export function listComparisons(repositoryAId: string, repositoryBId: string): Promise<ComparisonListResponse> {
  const params = new URLSearchParams()
  params.set('repository_a_id', repositoryAId)
  params.set('repository_b_id', repositoryBId)
  return request<ComparisonListResponse>(`/comparisons?${params.toString()}`)
}