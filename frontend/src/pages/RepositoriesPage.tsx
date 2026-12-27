/**
 * Repositories page container (Phase 1-4, DEVELOPMENT_PLAN Phase 1 작업 7).
 *
 * Wires the react-query hooks to the presentational view. Selection state is
 * plain component state — client-side only per PROJECT_CONTEXT.md §7.2
 * decision 5 (persistence starts in Phase 2; never write it to storage).
 */
import { useState } from 'react'
import { useRepositories, useSyncRepositories } from '../hooks/useRepositories.ts'
import { toggleSelection } from './repositoriesHelpers.ts'
import { RepositoriesView } from './RepositoriesView.tsx'

function RepositoriesPage() {
  const repositories = useRepositories()
  const sync = useSyncRepositories()
  const [selected, setSelected] = useState<Set<string>>(() => new Set())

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
    />
  )
}

export default RepositoriesPage