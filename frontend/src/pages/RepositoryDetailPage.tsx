/**
 * Repository detail page container (Phase 7-5, ruling R-D3/R-D4).
 *
 * Wires the four detail queries (repository / runs / selected run / facts)
 * and the re-evaluation trigger mutation to the presentational view. Run
 * selection is plain component state owned here (the view is props-driven —
 * never persisted, no localStorage, the RepositoriesPage convention). The
 * route param is passed to the API verbatim: a malformed id is the backend
 * 404 discipline's job ("malformed == unknown") — no frontend validation is
 * invented.
 */
import { useState } from 'react'
import { useParams } from 'react-router'
import {
  useAnalysisRuns,
  useRepositoryDetail,
  useSelectedRunDetail,
  useSelectedRunFacts,
  useTriggerReevaluation,
} from '../hooks/useRepositoryDetail.ts'
import { RepositoryDetailView } from './RepositoryDetailView.tsx'

function RepositoryDetailPage() {
  const params = useParams<{ repositoryId: string }>()
  // The route pattern guarantees the param; '' is unreachable in practice —
  // were it ever empty, the backend malformed==404 discipline surfaces it.
  const repositoryId = params.repositoryId ?? ''
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null)

  const repository = useRepositoryDetail(repositoryId)
  const runs = useAnalysisRuns(repositoryId)
  const selectedRun = useSelectedRunDetail(selectedRunId)
  const selectedFacts = useSelectedRunFacts(selectedRunId)
  const trigger = useTriggerReevaluation(repositoryId)

  return (
    <RepositoryDetailView
      repositoryId={repositoryId}
      isLoading={repository.isPending}
      error={repository.error}
      data={repository.data ?? null}
      onRetry={() => void repository.refetch()}
      runsIsLoading={runs.isPending}
      runsError={runs.error}
      runs={runs.data ?? null}
      onRetryRuns={() => void runs.refetch()}
      selectedRunId={selectedRunId}
      selectedRun={selectedRun.data ?? null}
      selectedRunIsLoading={selectedRun.isPending}
      selectedRunError={selectedRun.error}
      onRetryRunDetail={() => void selectedRun.refetch()}
      facts={selectedFacts.data ?? null}
      factsIsLoading={selectedFacts.isPending}
      factsError={selectedFacts.error}
      onRetryFacts={() => void selectedFacts.refetch()}
      isTriggering={trigger.isPending}
      triggerResult={trigger.data ?? null}
      triggerFailure={trigger.error}
      onSelectRun={setSelectedRunId}
      onTrigger={() => void trigger.mutate(undefined)}
    />
  )
}

export default RepositoryDetailPage