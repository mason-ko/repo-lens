/**
 * Presentational settings view (Phase 7-4, ruling R-F5).
 *
 * Props-driven so the three UI states (loading / error / loaded) are
 * render-testable without a DOM (react-dom/server — the project has no
 * testing-library/jsdom and this wave forbids new dependencies), using the
 * shared StateViews components. The four non-secret LLM fields are
 * displayed verbatim (llm_enabled as a badge); the secret-boundary note
 * and the re-evaluation gating guidance (409 diagnosis when
 * `llm_enabled=False` — P7-3 contract note: the gate refusal is
 * diagnosable through this screen) follow the fields.
 */
import type { ReactNode } from 'react'
import type { LlmSettingsOut } from '../api/settings.ts'
import { ErrorState, LoadingState } from '../components/StateViews.tsx'

export interface SettingsViewProps {
  /** Initial settings load in flight (no data yet). */
  isLoading: boolean
  /** Settings query error (null when none). */
  error: Error | null
  /** Settings query data (null while loading or failed without data). */
  data: LlmSettingsOut | null
  /** Retry the failed settings query. */
  onRetry: () => void
}

const SECRET_BOUNDARY_NOTE =
  '이 화면에는 비시크릿 4필드만 표시됩니다 — llm_api_key·GitHub 토큰 등 시크릿은 API 응답에 포함되지 않으며 백엔드 .env에서만 관리됩니다.'

const GATING_GUIDANCE =
  'LLM 평가가 비활성화되어 있습니다 — 재평가 트리거는 이 상태에서 409로 거부됩니다. 거부 사유 진단은 이 화면의 설정 값으로 가능하며, 활성화하려면 백엔드 .env에서 llm_enabled를 true로 설정하세요.'

function EnabledBadge({ enabled }: { enabled: boolean }) {
  const styles = enabled ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'
  return (
    <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${styles}`}>
      {enabled ? '활성' : '비활성'}
    </span>
  )
}

function SettingsFieldRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-center gap-3">
      <dt className="w-48 shrink-0 font-mono text-xs text-gray-500">{label}</dt>
      <dd className="text-sm text-gray-900">{children}</dd>
    </div>
  )
}

export function SettingsView({ isLoading, error, data, onRetry }: SettingsViewProps) {
  const showFullError = error !== null && data === null

  return (
    <main className="mx-auto max-w-4xl p-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="mt-1 text-sm text-gray-600">LLM 설정 — 비시크릿 구성 값만 표시합니다.</p>
      </header>

      {showFullError ? (
        <ErrorState message={`LLM 설정을 불러오지 못했습니다: ${error.message}`} onRetry={onRetry} />
      ) : isLoading ? (
        <LoadingState />
      ) : data !== null ? (
        <>
          {error !== null && (
            <p role="alert" className="mt-3 text-sm text-red-700">
              설정 갱신 실패: {error.message} — 표시된 데이터는 이전 조회 결과입니다.
            </p>
          )}
          <dl className="mt-6 space-y-3">
            <SettingsFieldRow label="llm_enabled">
              <EnabledBadge enabled={data.llm_enabled} />
            </SettingsFieldRow>
            <SettingsFieldRow label="llm_model">{data.llm_model}</SettingsFieldRow>
            <SettingsFieldRow label="llm_base_url">{data.llm_base_url}</SettingsFieldRow>
            <SettingsFieldRow label="llm_timeout_seconds">{data.llm_timeout_seconds}</SettingsFieldRow>
          </dl>
          <p className="mt-6 text-xs text-gray-500">{SECRET_BOUNDARY_NOTE}</p>
          {!data.llm_enabled && (
            <div className="mt-3 rounded border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
              {GATING_GUIDANCE}
            </div>
          )}
        </>
      ) : null}
    </main>
  )
}