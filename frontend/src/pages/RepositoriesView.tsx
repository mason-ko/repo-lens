/**
 * Presentational repositories list view (Phase 1-4).
 *
 * Props-driven so all four UI states (loading / error / empty / list) are
 * render-testable without a DOM (react-dom/server) — the project has no
 * testing-library/jsdom and this task forbids new dependencies.
 *
 * Repository metadata (description, names, branches) is untrusted input
 * (ARCHITECTURE.md §10): it is rendered as plain text only — React escapes
 * it by default. `dangerouslySetInnerHTML` is forbidden here.
 */
import type { RepositoriesResponse, RepositoryOut, SyncResult } from '../api/repositories.ts'
import { describeSyncError } from '../api/repositories.ts'
import { formatDate } from './repositoriesHelpers.ts'

export interface RepositoriesViewProps {
  /** Initial list load in flight (no data yet). */
  isLoading: boolean
  /** List query error (null when none). */
  error: Error | null
  /** List query data (null while loading or failed without data). */
  data: RepositoriesResponse | null
  /** Client-side selection (§7.2 decision 5 — never persisted in Phase 1). */
  selected: ReadonlySet<string>
  onToggleSelection: (id: string) => void
  /** Retry the failed list query. */
  onRetry: () => void
  /** Sync mutation in flight. */
  isSyncing: boolean
  /** Last successful sync summary (null when never synced in this session). */
  syncResult: SyncResult | null
  /** Last sync failure (unknown — mapped by describeSyncError). */
  syncError: unknown
  onSync: () => void
}

function VisibilityBadge({ visibility }: { visibility: RepositoryOut['visibility'] }) {
  const styles =
    visibility === 'PUBLIC' ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'
  return (
    <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${styles}`}>
      {visibility}
    </span>
  )
}

function LoadingSkeleton() {
  return (
    <div className="mt-4 space-y-2" aria-busy="true">
      {[0, 1, 2].map((i) => (
        <div key={i} className="h-10 animate-pulse rounded bg-gray-100" />
      ))}
    </div>
  )
}

function ErrorState({ error, onRetry }: { error: Error; onRetry: () => void }) {
  return (
    <div role="alert" className="mt-4 rounded border border-red-200 bg-red-50 p-4 text-sm">
      <p className="text-red-800">저장소 목록을 불러오지 못했습니다: {error.message}</p>
      <button
        type="button"
        onClick={onRetry}
        className="mt-2 rounded bg-red-700 px-3 py-1.5 text-white hover:bg-red-800"
      >
        다시 시도
      </button>
    </div>
  )
}

function EmptyState() {
  return (
    <div className="mt-4 rounded border border-dashed border-gray-300 p-6 text-center text-sm text-gray-500">
      저장소가 없습니다 — 동기화 버튼을 눌러 GitHub 저장소 목록을 가져오세요.
    </div>
  )
}

function RepositoryTable({
  data,
  selected,
  onToggleSelection,
}: {
  data: RepositoriesResponse
  selected: ReadonlySet<string>
  onToggleSelection: (id: string) => void
}) {
  return (
    <table className="mt-4 w-full text-left text-sm">
      <thead>
        <tr className="border-b border-gray-200 text-gray-500">
          <th className="pb-2 pr-2" aria-label="선택" />
          <th className="pb-2 pr-4 font-medium">저장소</th>
          <th className="pb-2 pr-4 font-medium">구분</th>
          <th className="pb-2 pr-4 font-medium">설명</th>
          <th className="pb-2 pr-4 font-medium">기본 브랜치</th>
          <th className="pb-2 pr-4 font-medium">업데이트</th>
          <th className="pb-2 font-medium">마지막 동기화</th>
        </tr>
      </thead>
      <tbody>
        {data.items.map((repo) => (
          <tr key={repo.id} className="border-b border-gray-100 align-top">
            <td className="py-2 pr-2">
              <input
                type="checkbox"
                checked={selected.has(repo.id)}
                onChange={() => onToggleSelection(repo.id)}
                aria-label={`${repo.full_name} 선택`}
              />
            </td>
            <td className="py-2 pr-4">
              <a
                href={repo.html_url}
                target="_blank"
                rel="noopener noreferrer"
                className="font-medium text-gray-900 hover:underline"
              >
                {repo.full_name}
              </a>
            </td>
            <td className="py-2 pr-4">
              <VisibilityBadge visibility={repo.visibility} />
            </td>
            <td className="py-2 pr-4 text-gray-600">{repo.description ?? '—'}</td>
            <td className="py-2 pr-4 text-gray-600">{repo.default_branch ?? '—'}</td>
            <td className="py-2 pr-4 text-gray-600">{formatDate(repo.updated_at_remote)}</td>
            <td className="py-2 text-gray-600">{formatDate(repo.last_synced_at)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export function RepositoriesView({
  isLoading,
  error,
  data,
  selected,
  onToggleSelection,
  onRetry,
  isSyncing,
  syncResult,
  syncError,
  onSync,
}: RepositoriesViewProps) {
  const showFullError = error !== null && data === null
  const hasItems = data !== null && data.items.length > 0

  return (
    <main className="mx-auto max-w-4xl p-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">RepoLens</h1>
        <p className="mt-1 text-sm text-gray-600">
          저장소 목록 — GitHub에서 동기화하고 분석할 저장소를 선택하세요.
        </p>
      </header>

      <div className="mt-6 flex flex-wrap items-center gap-4">
        <button
          type="button"
          onClick={onSync}
          disabled={isSyncing}
          className="rounded bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700 disabled:opacity-50"
        >
          {isSyncing ? '동기화 중…' : '동기화'}
        </button>
        {syncResult !== null && (
          <p role="status" className="text-sm text-gray-600">
            동기화 완료 — 가져옴 {syncResult.fetched} · 신규 {syncResult.created} · 업데이트{' '}
            {syncResult.updated} · 변경 없음 {syncResult.unchanged}
          </p>
        )}
        {syncError !== null && (
          <p role="alert" className="text-sm text-red-700">
            {describeSyncError(syncError)}
          </p>
        )}
      </div>

      {showFullError ? (
        <ErrorState error={error} onRetry={onRetry} />
      ) : (
        <>
          {error !== null && data !== null && (
            <p role="alert" className="mt-2 text-sm text-red-700">
              목록 갱신 실패: {error.message} — 표시된 데이터는 이전 동기화 결과입니다.
            </p>
          )}
          {isLoading ? (
            <LoadingSkeleton />
          ) : hasItems ? (
            <>
              <p className="mt-4 text-sm text-gray-500">{selected.size}개 선택됨</p>
              <RepositoryTable data={data} selected={selected} onToggleSelection={onToggleSelection} />
            </>
          ) : data !== null ? (
            <EmptyState />
          ) : null}
        </>
      )}
    </main>
  )
}