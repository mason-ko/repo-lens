/**
 * Comparison page container (Phase 8-6, Flow C — ARCHITECTURE §9 global
 * screen; no route params).
 *
 * Wires the repositories list (the shared `['repositories']` key through
 * the existing `useRepositories` hook — no new query is invented), the
 * pair-scoped comparison list query, and the synchronous trigger mutation
 * to the presentational view. The pair selection is plain component state
 * owned here (client-side only — never persisted, no localStorage; the
 * PROJECT_CONTEXT §7.2 decision 5 / §7.3 decision 9 selection precedent).
 *
 * Trigger-result state discipline (worker decision, recorded in the task
 * report): the mutation envelope is stored together with the pair it was
 * fired with, and the view receives it ONLY while the current selection
 * still matches that pair (order-sensitive — the explanations' A/B
 * vocabulary describes the caller's order, so an A/B swap falls back to
 * the list surface). The mismatch check is a derived render-time value —
 * no effect cascade, no stale fetch. On trigger success the normalized
 * pair key is invalidated (the mutation options), so the list surface
 * stays fresh for re-entry.
 */
import { useState } from 'react'
import { useRepositories } from '../hooks/useRepositories.ts'
import { useComparisons, useTriggerComparison } from '../hooks/useComparisons.ts'
import { ComparisonView } from './ComparisonView.tsx'

/** The pair a trigger envelope was fired with (order-sensitive). */
interface TriggeredPair {
  repositoryAId: string
  repositoryBId: string
}

function ComparisonPage() {
  const repositories = useRepositories()
  const [repositoryAId, setRepositoryAId] = useState<string | null>(null)
  const [repositoryBId, setRepositoryBId] = useState<string | null>(null)

  const comparisons = useComparisons(repositoryAId, repositoryBId)
  const trigger = useTriggerComparison()
  const [triggeredPair, setTriggeredPair] = useState<TriggeredPair | null>(null)

  const handleTrigger = () => {
    // The button is disabled without a complete distinct pair (the 422
    // edge is pre-mirrored in the UI); the guard keeps the mutation
    // variables total.
    if (repositoryAId === null || repositoryBId === null) return
    setTriggeredPair({ repositoryAId, repositoryBId })
    trigger.mutate({ repository_a_id: repositoryAId, repository_b_id: repositoryBId })
  }

  // The trigger envelope belongs to the CURRENT selection only while the
  // pair matches (a selection change — including an A/B swap — clears the
  // derived result; the list surface takes over).
  const pairMatches =
    triggeredPair !== null &&
    triggeredPair.repositoryAId === repositoryAId &&
    triggeredPair.repositoryBId === repositoryBId

  return (
    <ComparisonView
      repositoriesIsLoading={repositories.isPending}
      repositoriesError={repositories.error}
      repositories={repositories.data ?? null}
      onRetryRepositories={() => void repositories.refetch()}
      repositoryAId={repositoryAId}
      repositoryBId={repositoryBId}
      onChangeRepositoryA={setRepositoryAId}
      onChangeRepositoryB={setRepositoryBId}
      comparisonsIsLoading={comparisons.isPending}
      comparisonsError={comparisons.error}
      comparisons={comparisons.data ?? null}
      onRetryComparisons={() => void comparisons.refetch()}
      isTriggering={trigger.isPending}
      triggerResult={pairMatches ? (trigger.data ?? null) : null}
      triggerFailure={pairMatches ? trigger.error : null}
      onTrigger={handleTrigger}
    />
  )
}

export default ComparisonPage