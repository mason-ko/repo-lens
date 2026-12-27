/**
 * Evidence explorer page container (Phase 7-6, ruling R-E3/R-E4; Phase
 * 7-8 filter/pagination state, ruling R-Y1/R-Y2).
 *
 * Wires the run-scoped evidence query (P7-8: server-side category/
 * source_type filters + offset pagination — the page owns the state and
 * the view is controlled, the DecisionHistoryPage convention) and the
 * validate mutation to the presentational view. State discipline:
 *
 * - Filter change → offset reset (R-Y1.4/R-Y2): a new filter is a new
 *   server-side query surface, so the old page position is meaningless —
 *   the handlers reset the offset in the same update.
 * - runId change → offset reset ONLY (R-Y2.3): the route param change
 *   does not guarantee a remount (the same route element is reused), so
 *   the run-dependent offset resets via render-time state adjustment (the
 *   canonical React "adjust state when a prop changes" pattern — no effect
 *   cascade, and no transient stale-offset fetch: the adjustment re-renders
 *   before commit, so the query never sees the new runId with the old
 *   offset). The filters PERSIST across run changes (R-Y1.4 — the same
 *   vocabulary space applies to every run; worker decision, recorded in
 *   the task report).
 * - Query building: the "전체" (null) filter maps to an OMITTED request
 *   parameter (the defined-parameters-only serialization discipline), and
 *   offset 0 is likewise omitted (the backend default) — the fully
 *   default state calls the query with no query object, keeping the P7-6
 *   3-element cache key. `limit` is never sent (fixed backend default —
 *   EVIDENCE_PAGE_SIZE mirrors it client-side).
 *
 * The `?evidence={id}` highlight parameter is read here with
 * `useSearchParams` and passed down (the view marks the matching row);
 * the route param is passed to the API verbatim — a malformed id is the
 * backend 404 discipline's job ("malformed == unknown", the
 * RepositoryDetailPage convention).
 */
import { useState } from 'react'
import { useParams, useSearchParams } from 'react-router'
import type { EvidenceCategory, EvidenceSourceType, ListRunEvidenceQuery } from '../api/evidence.ts'
import { useRunEvidence, useValidateEvidence } from '../hooks/useEvidenceExplorer.ts'
import { EVIDENCE_PAGE_SIZE } from './evidenceExplorerHelpers.ts'
import { EvidenceExplorerView } from './EvidenceExplorerView.tsx'

/**
 * The request query for the current filter/pagination state — defined
 * parameters only (the "전체"/offset-0 omissions; `limit` is never sent —
 * the fixed backend default). Returns undefined in the fully default
 * state so the hook keeps the P7-6 3-element cache key.
 */
function buildEvidenceListQuery(
  filterCategory: EvidenceCategory | null,
  filterSourceType: EvidenceSourceType | null,
  offset: number,
): ListRunEvidenceQuery | undefined {
  const query: ListRunEvidenceQuery = {}
  if (filterCategory !== null) query.category = filterCategory
  if (filterSourceType !== null) query.source_type = filterSourceType
  if (offset > 0) query.offset = offset
  return Object.keys(query).length > 0 ? query : undefined
}

function EvidenceExplorerPage() {
  const params = useParams<{ runId: string }>()
  // The route pattern guarantees the param; '' is unreachable in practice —
  // were it ever empty, the backend malformed==404 discipline surfaces it.
  const runId = params.runId ?? ''
  const [searchParams] = useSearchParams()
  const highlightEvidenceId = searchParams.get('evidence')

  // P7-8 (R-Y1/R-Y2): filter state persists across run changes (the same
  // vocabulary space — worker decision); the offset is run-dependent and
  // resets below.
  const [filterCategory, setFilterCategory] = useState<EvidenceCategory | null>(null)
  const [filterSourceType, setFilterSourceType] = useState<EvidenceSourceType | null>(null)
  const [offset, setOffset] = useState(0)

  // R-Y2.3: the route param change does not guarantee a remount (the same
  // route element is reused across /analysis-runs/{runId}/evidence), so the
  // run-dependent offset resets via render-time state adjustment — React
  // re-runs the component with the new values before commit (no transient
  // stale-offset fetch; the effect-based variant would fire one). Filters
  // intentionally persist (R-Y1.4). On mount the guard is a no-op.
  const [offsetResetForKey, setOffsetResetForKey] = useState(runId)
  if (offsetResetForKey !== runId) {
    setOffsetResetForKey(runId)
    setOffset(0)
  }

  const evidence = useRunEvidence(runId, buildEvidenceListQuery(filterCategory, filterSourceType, offset))
  const validate = useValidateEvidence(runId)

  // R-Y1.4/R-Y2: a filter change resets the offset in the same update.
  const handleFilterCategoryChange = (category: EvidenceCategory | null) => {
    setFilterCategory(category)
    setOffset(0)
  }
  const handleFilterSourceTypeChange = (sourceType: EvidenceSourceType | null) => {
    setFilterSourceType(sourceType)
    setOffset(0)
  }
  const handlePrevPage = () => setOffset((prev) => Math.max(0, prev - EVIDENCE_PAGE_SIZE))
  const handleNextPage = () => setOffset((prev) => prev + EVIDENCE_PAGE_SIZE)

  return (
    <EvidenceExplorerView
      runId={runId}
      isLoading={evidence.isPending}
      error={evidence.error}
      evidence={evidence.data ?? null}
      onRetry={() => void evidence.refetch()}
      highlightEvidenceId={highlightEvidenceId}
      isValidatePending={validate.isPending}
      validateResult={validate.data ?? null}
      validateFailure={validate.error}
      onValidate={(evidenceId) => void validate.mutate(evidenceId)}
      filterCategory={filterCategory}
      filterSourceType={filterSourceType}
      onFilterCategoryChange={handleFilterCategoryChange}
      onFilterSourceTypeChange={handleFilterSourceTypeChange}
      offset={offset}
      onPrevPage={handlePrevPage}
      onNextPage={handleNextPage}
    />
  )
}

export default EvidenceExplorerPage