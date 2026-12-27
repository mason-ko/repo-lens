/**
 * Evaluation review page container (Phase 7-6, ruling R-E2).
 *
 * Wires the two run-scoped queries (evaluations list + recommendation) to
 * the presentational view. The route param is passed to the API verbatim:
 * a malformed id is the backend 404 discipline's job ("malformed ==
 * unknown", the fixed "analysis run not found" message) — no frontend
 * validation is invented (the RepositoryDetailPage convention). The
 * recommendation's 200+null state flows through as a null prop — the view
 * renders the honest "추천 미생성" state (not an error).
 */
import { useParams } from 'react-router'
import { useEvaluations, useRecommendation } from '../hooks/useEvaluationReview.ts'
import { EvaluationReviewView } from './EvaluationReviewView.tsx'

function EvaluationReviewPage() {
  const params = useParams<{ runId: string }>()
  // The route pattern guarantees the param; '' is unreachable in practice —
  // were it ever empty, the backend malformed==404 discipline surfaces it.
  const runId = params.runId ?? ''

  const evaluations = useEvaluations(runId)
  const recommendation = useRecommendation(runId)

  return (
    <EvaluationReviewView
      runId={runId}
      isLoading={evaluations.isPending}
      error={evaluations.error}
      evaluations={evaluations.data ?? null}
      onRetry={() => void evaluations.refetch()}
      recommendationIsLoading={recommendation.isPending}
      recommendationError={recommendation.error}
      recommendation={recommendation.data?.recommendation ?? null}
      onRetryRecommendation={() => void recommendation.refetch()}
    />
  )
}

export default EvaluationReviewPage