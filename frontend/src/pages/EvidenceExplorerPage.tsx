/**
 * Evidence explorer page container (Phase 7-6, ruling R-E3/R-E4).
 *
 * Wires the run-scoped evidence query (default parameters — the filter UI
 * is P7-8) and the validate mutation to the presentational view. The
 * `?evidence={id}` highlight parameter is read here with `useSearchParams`
 * and passed down (the view marks the matching row); the route param is
 * passed to the API verbatim — a malformed id is the backend 404
 * discipline's job ("malformed == unknown", the RepositoryDetailPage
 * convention).
 */
import { useParams, useSearchParams } from 'react-router'
import { useRunEvidence, useValidateEvidence } from '../hooks/useEvidenceExplorer.ts'
import { EvidenceExplorerView } from './EvidenceExplorerView.tsx'

function EvidenceExplorerPage() {
  const params = useParams<{ runId: string }>()
  // The route pattern guarantees the param; '' is unreachable in practice —
  // were it ever empty, the backend malformed==404 discipline surfaces it.
  const runId = params.runId ?? ''
  const [searchParams] = useSearchParams()
  const highlightEvidenceId = searchParams.get('evidence')

  const evidence = useRunEvidence(runId)
  const validate = useValidateEvidence(runId)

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
    />
  )
}

export default EvidenceExplorerPage