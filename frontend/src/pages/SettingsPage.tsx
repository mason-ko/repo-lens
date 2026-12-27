/**
 * Settings page container (Phase 7-4).
 *
 * Wires the react-query settings hook to the presentational view. Read-only
 * screen (ruling R-D3): the four non-secret LLM configuration fields from
 * GET /settings/llm — no mutation, so no invalidation wiring. The secret
 * boundary (no llm_api_key / GitHub token) is enforced backend-side and
 * pinned by the contract; the view only ever receives the four fields.
 */
import { useLlmSettings } from '../hooks/useSettings.ts'
import { SettingsView } from './SettingsView.tsx'

function SettingsPage() {
  const settings = useLlmSettings()

  return (
    <SettingsView
      isLoading={settings.isPending}
      error={settings.error}
      data={settings.data ?? null}
      onRetry={() => void settings.refetch()}
    />
  )
}

export default SettingsPage