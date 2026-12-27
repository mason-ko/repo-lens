/**
 * Decision history page container (Phase 7-7, ruling R-X1).
 *
 * Wires the two repository-scoped queries (current decision + history) and
 * the append-only record-decision mutation to the presentational view. The
 * form state is plain component state owned here (the view is controlled —
 * the RepositoryDetailPage convention; never persisted, no localStorage).
 * The submitted body records `recommendation_id: null` — a direct decision
 * (the explicit form label states this; the recommendation-linked decision
 * UX is a residual decision, and the route param is passed to the API
 * verbatim: a malformed id is the backend 404 discipline's job
 * ("malformed == unknown") — no frontend validation is invented.
 */
import { useState } from 'react'
import { useParams } from 'react-router'
import type { DecisionRequest, FinalCategory } from '../api/decision.ts'
import { useCurrentDecision, useDecisionHistory, useRecordDecision } from '../hooks/useDecisionHistory.ts'
import { DecisionHistoryView } from './DecisionHistoryView.tsx'

// The select offers exactly the six valid categories (no placeholder
// option), so a default is required; NEEDS_REVIEW is the neutral
// vocabulary token — the pre-selection never implies an action category
// (worker decision, recorded in the task report).
const DEFAULT_FORM_CATEGORY: FinalCategory = 'NEEDS_REVIEW'

function DecisionHistoryPage() {
  const params = useParams<{ repositoryId: string }>()
  // The route pattern guarantees the param; '' is unreachable in practice —
  // were it ever empty, the backend malformed==404 discipline surfaces it.
  const repositoryId = params.repositoryId ?? ''
  const [formCategory, setFormCategory] = useState<FinalCategory>(DEFAULT_FORM_CATEGORY)
  const [formReason, setFormReason] = useState('')

  const current = useCurrentDecision(repositoryId)
  const history = useDecisionHistory(repositoryId)
  const record = useRecordDecision(repositoryId)

  const handleSubmitDecision = () => {
    // The reason is optional: blank (or whitespace-only) records null —
    // absence is not a negative fact (the em-dash display convention).
    const reason = formReason.trim()
    const decision: DecisionRequest = {
      final_category: formCategory,
      recommendation_id: null,
      decision_reason: reason === '' ? null : reason,
    }
    record.mutate(decision)
  }

  return (
    <DecisionHistoryView
      repositoryId={repositoryId}
      currentIsLoading={current.isPending}
      currentError={current.error}
      currentDecision={current.data?.decision ?? null}
      onRetryCurrent={() => void current.refetch()}
      historyIsLoading={history.isPending}
      historyError={history.error}
      history={history.data ?? null}
      onRetryHistory={() => void history.refetch()}
      isRecording={record.isPending}
      recordFailure={record.error}
      formCategory={formCategory}
      formReason={formReason}
      onFormCategoryChange={setFormCategory}
      onFormReasonChange={setFormReason}
      onSubmitDecision={handleSubmitDecision}
    />
  )
}

export default DecisionHistoryPage