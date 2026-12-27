/**
 * Presentational repositories list view (Phase 1-4, Phase 2-2 clone UI,
 * Phase 7-5 R-D2 per-row detail link, Phase 7-8 display sort + shared
 * StateViews convergence, rulings R-Y3/R-Y7).
 *
 * Props-driven so all four UI states (loading / error / empty / list) are
 * render-testable without a DOM (react-dom/server for the view unit
 * tests; the P7-8 integration tests add the jsdom layer).
 *
 * Display sort (P7-8, R-Y3): the sort select (page-owned state —
 * controlled props) offers "서비스 순서" (the service-order passthrough,
 * the default) and "이름" (`full_name` codepoint order) — a display-layer
 * client sort authorized for this list only (the dashboardHelpers top-5
 * precedent); `sortRepositories` is applied here and the raw query data
 * stays untouched.
 *
 * StateViews convergence (P7-8, R-Y7): the former local
 * LoadingSkeleton/ErrorState/EmptyState are markup-identical to the
 * shared components (Phase 7-4 R-F4) — the local copies are removed and
 * the shared ones composed with the screen-specific messages (no
 * behavior change).
 *
 * Repository metadata (description, names, branches) is untrusted input
 * (ARCHITECTURE.md §10): it is rendered as plain text only — React escapes
 * it by default. `dangerouslySetInnerHTML` is forbidden here. Clone failure
 * messages come from the same untrusted repository content path and follow
 * the same rule.
 */
import { Link } from 'react-router'
import type { CloneResult, RepositoriesResponse, RepositoryOut, SyncResult } from '../api/repositories.ts'
import { describeCloneError, describeSyncError } from '../api/repositories.ts'
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews.tsx'
import {
  REPOSITORY_SORT_OPTIONS,
  failedIdsOf,
  formatDate,
  formatCloneSummary,
  sortRepositories,
  type RepositorySortMode,
} from './repositoriesHelpers.ts'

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
  /** Clone mutation in flight ("클론 중…" + disabled). */
  isCloning: boolean
  /** Latest clone round result (null when never cloned in this page lifetime). */
  cloneResult: CloneResult | null
  /** Request-level clone failure (unknown — mapped by describeCloneError). */
  cloneError: unknown
  /** Page-lifetime cloned ids (§7.3 decision 9 — client-side Set<id>, never persisted). */
  clonedIds: ReadonlySet<string>
  /** Workspace-relative `owner/name` path per cloned id (§7.3 decision 6). */
  clonePaths: ReadonlyMap<string, string>
  /** Clone the current selection (§7.3 decision 1 — 1–100 ids per request). */
  onClone: () => void
  /** Re-call clone with only the latest round's failed ids (§7.3 decision 8). */
  onRetryFailed: () => void
  /** Re-send the failed request-level clone call (P1-4 다시 시도 pattern). */
  onRetryClone: () => void
  /** Display sort mode (page-owned state; `service` = passthrough default). */
  sortMode: RepositorySortMode
  /** Change the display sort mode. */
  onSortModeChange: (mode: RepositorySortMode) => void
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

/**
 * Per-row local clone state (Phase 2-2): "클론됨" badge + workspace path for
 * cloned ids, and the latest-round failure (message + "재시도 가능" badge
 * when the item error is retryable — §7.3 decision 8). Absent state renders
 * as an em dash (missing data is not a negative fact, it is simply absent).
 */
function LocalStatusCell({
  repoId,
  clonedIds,
  clonePaths,
  cloneResult,
}: {
  repoId: string
  clonedIds: ReadonlySet<string>
  clonePaths: ReadonlyMap<string, string>
  cloneResult: CloneResult | null
}) {
  const isCloned = clonedIds.has(repoId)
  const localPath = clonePaths.get(repoId) ?? null
  const item = cloneResult?.results.find((result) => result.repository_id === repoId) ?? null
  const failure = item !== null && item.status === 'FAILED' ? item.error : null

  if (!isCloned && failure === null) {
    return <span className="text-gray-600">—</span>
  }
  return (
    <div className="space-y-1">
      {isCloned && (
        <span className="inline-flex flex-wrap items-center gap-1">
          <span className="inline-block rounded bg-blue-100 px-2 py-0.5 text-xs font-medium text-blue-800">
            클론됨
          </span>
          {localPath !== null && <span className="text-xs text-gray-500">{localPath}</span>}
        </span>
      )}
      {failure !== null && (
        <span className="block text-xs text-red-700">
          {failure.message}
          {failure.retryable && (
            <span className="ml-1 inline-block rounded bg-amber-100 px-1.5 py-0.5 text-xs font-medium text-amber-800">
              재시도 가능
            </span>
          )}
        </span>
      )}
    </div>
  )
}

function RepositoryTable({
  items,
  selected,
  onToggleSelection,
  clonedIds,
  clonePaths,
  cloneResult,
}: {
  items: RepositoryOut[]
  selected: ReadonlySet<string>
  onToggleSelection: (id: string) => void
  clonedIds: ReadonlySet<string>
  clonePaths: ReadonlyMap<string, string>
  cloneResult: CloneResult | null
}) {
  return (
    <table className="mt-4 w-full text-left text-sm">
      <thead>
        <tr className="border-b border-gray-200 text-gray-500">
          {/* R-Y6 (P7-8 usability audit): `scope="col"` on every column
              header — the table-semantics check item. */}
          <th scope="col" className="pb-2 pr-2" aria-label="선택" />
          <th scope="col" className="pb-2 pr-4 font-medium">저장소</th>
          <th scope="col" className="pb-2 pr-4 font-medium">구분</th>
          <th scope="col" className="pb-2 pr-4 font-medium">설명</th>
          <th scope="col" className="pb-2 pr-4 font-medium">기본 브랜치</th>
          <th scope="col" className="pb-2 pr-4 font-medium">업데이트</th>
          <th scope="col" className="pb-2 pr-4 font-medium">마지막 동기화</th>
          <th scope="col" className="pb-2 font-medium">로컬</th>
        </tr>
      </thead>
      <tbody>
        {items.map((repo) => (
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
              {/* Phase 7-5 (R-D2): per-row navigation into the detail screen. */}
              <Link
                to={`/repositories/${repo.id}`}
                className="mt-1 block text-xs text-gray-500 hover:underline"
              >
                상세
              </Link>
            </td>
            <td className="py-2 pr-4">
              <VisibilityBadge visibility={repo.visibility} />
            </td>
            <td className="py-2 pr-4 text-gray-600">{repo.description ?? '—'}</td>
            <td className="py-2 pr-4 text-gray-600">{repo.default_branch ?? '—'}</td>
            <td className="py-2 pr-4 text-gray-600">{formatDate(repo.updated_at_remote)}</td>
            <td className="py-2 pr-4 text-gray-600">{formatDate(repo.last_synced_at)}</td>
            <td className="py-2">
              <LocalStatusCell
                repoId={repo.id}
                clonedIds={clonedIds}
                clonePaths={clonePaths}
                cloneResult={cloneResult}
              />
            </td>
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
  isCloning,
  cloneResult,
  cloneError,
  clonedIds,
  clonePaths,
  onClone,
  onRetryFailed,
  onRetryClone,
  sortMode,
  onSortModeChange,
}: RepositoriesViewProps) {
  const showFullError = error !== null && data === null
  const hasItems = data !== null && data.items.length > 0
  const failedIds = failedIdsOf(cloneResult)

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
        <button
          type="button"
          onClick={onClone}
          disabled={selected.size === 0 || isCloning}
          className="rounded bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700 disabled:opacity-50"
        >
          {isCloning ? '클론 중…' : '클론'}
        </button>
        {/* P7-8 (R-Y3): display sort — 서비스 순서 (the service-order
            passthrough) is the default; controlled props (the page owns
            the state). Explicit label association (R-Y6). */}
        <div className="flex items-center gap-2">
          <label htmlFor="repositories-sort-mode" className="text-sm text-gray-600">
            정렬
          </label>
          <select
            id="repositories-sort-mode"
            value={sortMode}
            onChange={(event) => onSortModeChange(event.target.value as RepositorySortMode)}
            className="rounded border border-gray-300 bg-white px-2 py-1.5 text-sm text-gray-900"
          >
            {REPOSITORY_SORT_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
        {syncResult !== null && (
          <p role="status" className="text-sm text-gray-600">
            동기화 완료 — 가져옴 {syncResult.fetched} · 신규 {syncResult.created} · 업데이트{' '}
            {syncResult.updated} · 변경 없음 {syncResult.unchanged}
          </p>
        )}
        {cloneResult !== null && (
          <p role="status" className="text-sm text-gray-600">
            {formatCloneSummary(cloneResult)}
          </p>
        )}
        {failedIds.length > 0 && (
          <button
            type="button"
            onClick={onRetryFailed}
            disabled={isCloning}
            className="rounded border border-gray-300 bg-white px-3 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
          >
            실패 재시도
          </button>
        )}
        {syncError !== null && (
          <p role="alert" className="text-sm text-red-700">
            {describeSyncError(syncError)}
          </p>
        )}
      </div>

      {cloneError !== null && (
        <div role="alert" className="mt-3 rounded border border-red-200 bg-red-50 p-3 text-sm">
          <p className="text-red-700">{describeCloneError(cloneError)}</p>
          <button
            type="button"
            onClick={onRetryClone}
            className="mt-2 rounded bg-red-700 px-3 py-1.5 text-white hover:bg-red-800"
          >
            다시 시도
          </button>
        </div>
      )}

      {/* R-Y7 (P7-8): the shared StateViews components — the former local
          LoadingSkeleton/ErrorState/EmptyState were markup-identical (the
          message composition moves to the call site). */}
      {showFullError ? (
        <ErrorState
          message={`저장소 목록을 불러오지 못했습니다: ${error.message}`}
          onRetry={onRetry}
        />
      ) : (
        <>
          {error !== null && data !== null && (
            <p role="alert" className="mt-2 text-sm text-red-700">
              목록 갱신 실패: {error.message} — 표시된 데이터는 이전 동기화 결과입니다.
            </p>
          )}
          {isLoading ? (
            <LoadingState />
          ) : hasItems ? (
            <>
              <p className="mt-4 text-sm text-gray-500">{selected.size}개 선택됨</p>
              {/* R-Y3: the display sort is applied here — the raw query
                  data (`data.items`) stays untouched (sortRepositories
                  returns a new array). */}
              <RepositoryTable
                items={sortRepositories(data.items, sortMode)}
                selected={selected}
                onToggleSelection={onToggleSelection}
                clonedIds={clonedIds}
                clonePaths={clonePaths}
                cloneResult={cloneResult}
              />
            </>
          ) : data !== null ? (
            <EmptyState message="저장소가 없습니다 — 동기화 버튼을 눌러 GitHub 저장소 목록을 가져오세요." />
          ) : null}
        </>
      )}
    </main>
  )
}