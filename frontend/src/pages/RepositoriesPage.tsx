/**
 * Repositories page container (Phase 1-4, Phase 2-2 clone wiring; Phase
 * 7-8 display sort state, ruling R-Y3).
 *
 * Wires the react-query hooks to the presentational view. Selection state is
 * plain component state — client-side only per PROJECT_CONTEXT.md §7.2
 * decision 5 / §7.3 decision 9 (never persisted, no localStorage). Clone
 * state accumulates the same way: §7.3 decision 11 keeps GET /repositories
 * unchanged (no `local_path` in the list contract), so per-row clone state
 * (cloned ids + local paths) comes from clone responses and lives for the
 * page lifetime only (§7.3 decision 9). The display sort mode (P7-8) is
 * page state like the selection — the service order remains the query's
 * passthrough; the mode only selects the view-layer ordering.
 */
import { useState } from 'react'
import { useCloneRepositories, useRepositories, useSyncRepositories } from '../hooks/useRepositories.ts'
import {
  applyCloneResult,
  failedIdsOf,
  toggleSelection,
  type CloneRowState,
  type RepositorySortMode,
} from './repositoriesHelpers.ts'
import { RepositoriesView } from './RepositoriesView.tsx'

function RepositoriesPage() {
  const repositories = useRepositories()
  const sync = useSyncRepositories()
  const [selected, setSelected] = useState<Set<string>>(() => new Set())
  const [cloneState, setCloneState] = useState<CloneRowState>(() => ({
    clonedIds: new Set(),
    clonePaths: new Map(),
  }))
  // P7-8 (R-Y3): display sort mode — `service` (the passthrough default)
  // or `name`; view-layer only, never persisted.
  const [sortMode, setSortMode] = useState<RepositorySortMode>('service')
  // Ids of the last clone request — the request-level "다시 시도" re-sends
  // the same ids (P1-4 pattern: retry the failed request, not a new selection).
  const [lastCloneIds, setLastCloneIds] = useState<string[]>([])

  const clone = useCloneRepositories((result) => {
    setCloneState((prev) => applyCloneResult(prev, result))
  })

  const startClone = (ids: string[]) => {
    setLastCloneIds(ids)
    clone.mutate(ids)
  }

  return (
    <RepositoriesView
      isLoading={repositories.isPending}
      error={repositories.error}
      data={repositories.data ?? null}
      selected={selected}
      onToggleSelection={(id) => setSelected((prev) => toggleSelection(prev, id))}
      onRetry={() => void repositories.refetch()}
      isSyncing={sync.isPending}
      syncResult={sync.data ?? null}
      syncError={sync.error}
      onSync={() => void sync.mutate()}
      isCloning={clone.isPending}
      cloneResult={clone.data ?? null}
      cloneError={clone.error}
      clonedIds={cloneState.clonedIds}
      clonePaths={cloneState.clonePaths}
      onClone={() => startClone([...selected])}
      onRetryFailed={() => startClone(failedIdsOf(clone.data ?? null))}
      onRetryClone={() => startClone(lastCloneIds)}
      sortMode={sortMode}
      onSortModeChange={setSortMode}
    />
  )
}

export default RepositoriesPage