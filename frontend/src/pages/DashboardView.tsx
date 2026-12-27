/**
 * Presentational dashboard view (Phase 7-5, ruling R-D1).
 *
 * Props-driven so the four UI states (loading / error / empty / loaded) are
 * render-testable without a DOM (react-dom/server — project convention),
 * using the shared StateViews components, plus the stale-refetch inline
 * warning the two existing views carry (the SettingsView W-4 precedent).
 * The summary is derived client-side
 * from the repositories list (no aggregate endpoint exists — the honest
 * version): total count, synced count (`last_synced_at != null`), and the
 * top 5 by recency (`last_synced_at ?? updated_at` DESC). Explorer/Settings
 * CTA links are page chrome (rendered in every state). Repository metadata
 * is untrusted input rendered as plain text (React escapes by default).
 */
import { Link } from 'react-router'
import type { RepositoriesResponse } from '../api/repositories.ts'
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews.tsx'
import { recentSyncKey, summarizeRepositories } from './dashboardHelpers.ts'
import { formatDate } from './repositoriesHelpers.ts'

export interface DashboardViewProps {
  /** List query in flight (no data yet). */
  isLoading: boolean
  /** List query error (null when none). */
  error: Error | null
  /** List query data (null while loading or failed). */
  data: RepositoriesResponse | null
  /** Retry the failed list query. */
  onRetry: () => void
}

const EMPTY_MESSAGE =
  '저장소가 없습니다 — 저장소 Explorer에서 동기화 버튼을 눌러 GitHub 저장소 목록을 가져오세요.'

export function DashboardView({ isLoading, error, data, onRetry }: DashboardViewProps) {
  const summary = data !== null ? summarizeRepositories(data) : null
  const showFullError = error !== null && data === null

  return (
    <main className="mx-auto max-w-4xl p-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-600">저장소 요약과 최근 동기화 현황.</p>
      </header>

      {showFullError ? (
        <ErrorState message={`저장소 목록을 불러오지 못했습니다: ${error.message}`} onRetry={onRetry} />
      ) : (
        <>
          {error !== null && data !== null && (
            <p role="alert" className="mt-3 text-sm text-red-700">
              목록 갱신 실패: {error.message} — 표시된 데이터는 이전 조회 결과입니다.
            </p>
          )}
          {isLoading ? (
            <LoadingState />
          ) : data !== null && data.items.length === 0 ? (
            <EmptyState message={EMPTY_MESSAGE} />
          ) : summary !== null ? (
            <section className="mt-6">
              <div className="grid grid-cols-2 gap-4">
                <div className="rounded border border-gray-200 p-4">
                  <p className="text-xs text-gray-500">저장소</p>
                  <p className="mt-1 text-2xl font-semibold">{summary.total}개</p>
                </div>
                <div className="rounded border border-gray-200 p-4">
                  <p className="text-xs text-gray-500">동기화됨</p>
                  <p className="mt-1 text-2xl font-semibold">{summary.synced}개</p>
                </div>
              </div>

              <h2 className="mt-8 text-lg font-semibold">최근 동기화 상위 5건</h2>
              <ul className="mt-3 space-y-2 text-sm">
                {summary.recentSyncs.map((repo) => (
                  <li
                    key={repo.id}
                    className="flex items-center justify-between rounded border border-gray-100 px-3 py-2"
                  >
                    <span className="font-medium text-gray-900">{repo.full_name}</span>
                    <span className="text-gray-500">{formatDate(recentSyncKey(repo))}</span>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}
        </>
      )}

      <div className="mt-8 flex gap-3">
        <Link
          to="/repositories"
          className="rounded bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700"
        >
          저장소 Explorer 열기
        </Link>
        <Link
          to="/settings"
          className="rounded border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
        >
          Settings 열기
        </Link>
      </div>
    </main>
  )
}