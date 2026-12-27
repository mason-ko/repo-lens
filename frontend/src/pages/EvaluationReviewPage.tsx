/**
 * Evaluation review page container (Phase 7-6, ruling R-E2; Phase 7-7
 * Flow D wiring, ruling R-X2 + the corrected R-X3 cross-navigation).
 *
 * Wires the two run-scoped queries (evaluations list + recommendation), the
 * run-detail join query, and the improvement-spec generation mutation to
 * the presentational view. The route param is passed to the API verbatim: a
 * malformed id is the backend 404 discipline's job ("malformed == unknown",
 * the fixed "analysis run not found" message) — no frontend validation is
 * invented (the RepositoryDetailPage convention). The recommendation's
 * 200+null state flows through as a null prop — the view renders the
 * honest "추천 미생성" state (not an error).
 *
 * R-X3 (as corrected): the Decision History link's repository_id comes from
 * the run-detail join — the EXPORTED `analysisRunQueryOptions` factory of
 * useRepositoryDetail.ts is reused directly (the ruling: no new hook code),
 * keyed `['analysis-runs', runId]` (the same key family the Detail hub
 * uses). While the join is pending or failed, `repositoryId` flows as null
 * and the view hides the link — silent degradation, no error UI for this
 * auxiliary element.
 *
 * Flow D copy wiring (R-X2 step 3): the clipboard call is page-owned —
 * `navigator.clipboard.writeText` with an unsupported-environment fallback
 * (plain local state, never persisted); a rejected write takes the same
 * fallback path (the guidance then points at manual text selection). The
 * copy feedback resets when a new spec is generated (stale feedback must
 * not survive a new document).
 */
import { useState } from 'react'
import { useParams } from 'react-router'
import { useQuery } from '@tanstack/react-query'
import { analysisRunQueryOptions } from '../hooks/useRepositoryDetail.ts'
import { useEvaluations, useRecommendation } from '../hooks/useEvaluationReview.ts'
import { useImprovementSpec } from '../hooks/useImprovementSpec.ts'
import type { SpecCopyFeedback } from './evaluationReviewHelpers.ts'
import { EvaluationReviewView } from './EvaluationReviewView.tsx'

function EvaluationReviewPage() {
  const params = useParams<{ runId: string }>()
  // The route pattern guarantees the param; '' is unreachable in practice —
  // were it ever empty, the backend malformed==404 discipline surfaces it.
  const runId = params.runId ?? ''
  const [copyFeedback, setCopyFeedback] = useState<SpecCopyFeedback | null>(null)

  const evaluations = useEvaluations(runId)
  const recommendation = useRecommendation(runId)
  const spec = useImprovementSpec(runId)
  // The run-detail join (R-X3 corrected) — AnalysisRunOut.repository_id for
  // the Decision History link; null data (pending/failed) hides the link.
  const runDetail = useQuery(analysisRunQueryOptions(runId))

  const handleGenerateSpec = () => {
    // A new generation invalidates any previous copy feedback (the old
    // "복사했습니다" line must not survive a new document).
    setCopyFeedback(null)
    void spec.mutate(undefined)
  }

  const handleCopySpec = () => {
    const markdown = spec.data?.markdown
    if (markdown === undefined) return
    // Unsupported environments (and rejected writes) take the fallback —
    // the guidance points at manual selection (no clipboard invented).
    const clipboard = typeof navigator === 'undefined' ? undefined : navigator.clipboard
    if (clipboard !== undefined && typeof clipboard.writeText === 'function') {
      clipboard
        .writeText(markdown)
        .then(
          () => setCopyFeedback('copied'),
          () => setCopyFeedback('fallback'),
        )
    } else {
      setCopyFeedback('fallback')
    }
  }

  return (
    <EvaluationReviewView
      runId={runId}
      repositoryId={runDetail.data?.repository_id ?? null}
      // P7-8 (R-Y4): the header status badge reuses the SAME run-detail
      // join (no new query); pending/failed → honest null (badge hides).
      runStatus={runDetail.data?.status ?? null}
      isLoading={evaluations.isPending}
      error={evaluations.error}
      evaluations={evaluations.data ?? null}
      onRetry={() => void evaluations.refetch()}
      recommendationIsLoading={recommendation.isPending}
      recommendationError={recommendation.error}
      recommendation={recommendation.data?.recommendation ?? null}
      onRetryRecommendation={() => void recommendation.refetch()}
      isSpecPending={spec.isPending}
      specMarkdown={spec.data?.markdown ?? null}
      specFailure={spec.error}
      copyFeedback={copyFeedback}
      onGenerateSpec={handleGenerateSpec}
      onCopySpec={handleCopySpec}
    />
  )
}

export default EvaluationReviewPage