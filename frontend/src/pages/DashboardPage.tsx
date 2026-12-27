/**
 * Dashboard page container (Phase 7-5, ruling R-D1).
 *
 * Wires the dashboard query hook (the shared `['repositories']` list query —
 * no aggregate endpoint exists, the summary is derived client-side) to the
 * presentational view. Read-only screen: no mutations, so no invalidation
 * wiring (the SettingsPage convention).
 */
import { useDashboard } from '../hooks/useDashboard.ts'
import { DashboardView } from './DashboardView.tsx'

function DashboardPage() {
  const dashboard = useDashboard()

  return (
    <DashboardView
      isLoading={dashboard.isPending}
      error={dashboard.error}
      data={dashboard.data ?? null}
      onRetry={() => void dashboard.refetch()}
    />
  )
}

export default DashboardPage