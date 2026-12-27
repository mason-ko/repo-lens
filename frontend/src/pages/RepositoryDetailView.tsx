/**
 * Presentational repository detail view (Phase 7-5, ruling R-D3/R-D4).
 *
 * The operations hub: repository info (RepositoryOut display fields — no
 * `local_path`, per the contract) + the repository-scoped Decision History
 * link in the info-panel area (R-X3 corrected ruling — the route param is
 * the href source), the analysis runs list (service order `(started_at, id)`
 * DESC passthrough — no client re-sorting), the selected run's inline detail
 * panel (11 fields) + facts table, and the re-evaluation trigger (R-D4).
 * Props-driven so the UI states are render-testable without a DOM; run
 * selection state is owned by the page (the view receives it). The shared
 * StateViews components carry the loading/empty/error presentation.
 *
 * Availability discipline (§7.4 decision 3): fact badges never render
 * UNKNOWN as absence — see `detailHelpers.availabilityBadge`. Fact values
 * and run/repository metadata are untrusted input rendered as plain text
 * (React escapes by default; `dangerouslySetInnerHTML` is forbidden).
 */
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type {
  AnalysisRunListResponse,
  AnalysisRunOut,
  FactAvailability,
  RunFactListResponse,
  RunStatus,
} from '../api/analysis.ts'
import type { RepositoryOut } from '../api/repositories.ts'
import type { ReevaluationResponse } from '../api/reevaluation.ts'
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews.tsx'
import { decisionHistoryHref } from './decisionHistoryHelpers.ts'
import {
  availabilityBadge,
  describeTriggerError,
  formatFactValue,
  formatTriggerSummary,
  runStatusBadge,
} from './detailHelpers.ts'
import { formatDate } from './repositoriesHelpers.ts'

export interface RepositoryDetailViewProps {
  /** Route param — shown as the heading fallback while the detail loads. */
  repositoryId: string
  /** Repository detail query in flight (no data yet). */
  isLoading: boolean
  /** Repository detail query error (null when none). */
  error: Error | null
  /** Repository detail data (null while loading or failed). */
  data: RepositoryOut | null
  /** Retry the failed repository detail query. */
  onRetry: () => void
  /** Runs list query in flight. */
  runsIsLoading: boolean
  /** Runs list query error (null when none). */
  runsError: Error | null
  /** Runs list data (null while loading or failed). */
  runs: AnalysisRunListResponse | null
  /** Retry the failed runs list query. */
  onRetryRuns: () => void
  /** Selected run id (page-owned state; null until a run is selected). */
  selectedRunId: string | null
  /** Selected run detail data (null while loading/failed). */
  selectedRun: AnalysisRunOut | null
  /** Selected run detail query in flight. */
  selectedRunIsLoading: boolean
  /** Selected run detail query error (null when none). */
  selectedRunError: Error | null
  /** Retry the failed run detail query. */
  onRetryRunDetail: () => void
  /** Selected run facts data (null while loading/failed). */
  facts: RunFactListResponse | null
  /** Facts query in flight. */
  factsIsLoading: boolean
  /** Facts query error (null when none). */
  factsError: Error | null
  /** Retry the failed facts query. */
  onRetryFacts: () => void
  /** Re-evaluation trigger mutation in flight (synchronous — P3-4). */
  isTriggering: boolean
  /** Last successful trigger envelope (null when never triggered here). */
  triggerResult: ReevaluationResponse | null
  /** Last trigger failure (unknown — mapped by describeTriggerError). */
  triggerFailure: unknown
  /** Select a run (inline detail panel + facts). */
  onSelectRun: (runId: string) => void
  /** Fire the re-evaluation trigger for this repository. */
  onTrigger: () => void
}

function InfoFieldRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-start gap-3">
      <dt className="w-52 shrink-0 font-mono text-xs text-gray-500">{label}</dt>
      <dd className="min-w-0 break-all text-sm text-gray-900">{children}</dd>
    </div>
  )
}

function RunStatusBadge({ status }: { status: RunStatus }) {
  const badge = runStatusBadge(status)
  return (
    <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${badge.styles}`}>
      {badge.label}
    </span>
  )
}

function AvailabilityBadge({ availability }: { availability: FactAvailability }) {
  const badge = availabilityBadge(availability)
  return (
    <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${badge.styles}`}>
      {badge.label}
    </span>
  )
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
 * Repository info — the RepositoryOut display fields (full_name,
 * description, visibility, provider, html_url, default_branch, and the four
 * remote timestamps). `local_path` is not part of the contract and is never
 * shown; dates mirror the Explorer's `formatDate` convention.
 */
function RepositoryInfoPanel({ data }: { data: RepositoryOut }) {
  return (
    <dl className="mt-6 space-y-3">
      <InfoFieldRow label="full_name">{data.full_name}</InfoFieldRow>
      <InfoFieldRow label="description">{data.description ?? '—'}</InfoFieldRow>
      <InfoFieldRow label="visibility">
        <VisibilityBadge visibility={data.visibility} />
      </InfoFieldRow>
      <InfoFieldRow label="provider">{data.provider}</InfoFieldRow>
      <InfoFieldRow label="html_url">
        <a
          href={data.html_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-gray-900 hover:underline"
        >
          {data.html_url}
        </a>
      </InfoFieldRow>
      <InfoFieldRow label="default_branch">{data.default_branch ?? '—'}</InfoFieldRow>
      <InfoFieldRow label="created_at_remote">{formatDate(data.created_at_remote)}</InfoFieldRow>
      <InfoFieldRow label="updated_at_remote">{formatDate(data.updated_at_remote)}</InfoFieldRow>
      <InfoFieldRow label="last_commit_at_remote">
        {formatDate(data.last_commit_at_remote)}
      </InfoFieldRow>
      <InfoFieldRow label="last_synced_at">{formatDate(data.last_synced_at)}</InfoFieldRow>
    </dl>
  )
}

/** The runs list — service order passthrough, per-row detail + P7-6 links. */
function RunsTable({
  runs,
  selectedRunId,
  onSelectRun,
}: {
  runs: AnalysisRunListResponse
  selectedRunId: string | null
  onSelectRun: (runId: string) => void
}) {
  return (
    <table className="mt-4 w-full text-left text-sm">
      <thead>
        {/* R-Y6 (P7-8 usability audit): `scope="col"` — table semantics. */}
        <tr className="border-b border-gray-200 text-gray-500">
          <th scope="col" className="pb-2 pr-4 font-medium">상태</th>
          <th scope="col" className="pb-2 pr-4 font-medium">시작</th>
          <th scope="col" className="pb-2 pr-4 font-medium">커밋</th>
          <th scope="col" className="pb-2 pr-4 font-medium">오류 요약</th>
          <th scope="col" className="pb-2 font-medium">작업</th>
        </tr>
      </thead>
      <tbody>
        {runs.items.map((run) => (
          <tr
            key={run.id}
            className={`border-b border-gray-100 align-top ${
              selectedRunId === run.id ? 'bg-gray-50' : ''
            }`}
          >
            <td className="py-2 pr-4">
              <RunStatusBadge status={run.status} />
            </td>
            <td className="py-2 pr-4 text-gray-600">{formatDate(run.started_at)}</td>
            <td className="py-2 pr-4 font-mono text-xs text-gray-600">
              {run.commit_sha ?? '—'}
            </td>
            <td className="py-2 pr-4 text-gray-600">{run.error_summary ?? '—'}</td>
            <td className="py-2">
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => onSelectRun(run.id)}
                  aria-label={`${run.id} 상세 보기`}
                  className="rounded border border-gray-300 bg-white px-2 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50"
                >
                  상세
                </button>
                <Link
                  to={`/analysis-runs/${run.id}/evaluation`}
                  className="text-xs font-medium text-gray-700 hover:underline"
                >
                  Evaluation Review
                </Link>
                <Link
                  to={`/analysis-runs/${run.id}/evidence`}
                  className="text-xs font-medium text-gray-700 hover:underline"
                >
                  Evidence Explorer
                </Link>
              </div>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** The facts table — availability badges carry the §7.4 decision vocabulary. */
function FactsTable({ facts }: { facts: RunFactListResponse }) {
  return (
    <table className="mt-3 w-full text-left text-sm">
      <thead>
        {/* R-Y6 (P7-8 usability audit): `scope="col"` — table semantics. */}
        <tr className="border-b border-gray-200 text-gray-500">
          <th scope="col" className="pb-2 pr-4 font-medium">카테고리</th>
          <th scope="col" className="pb-2 pr-4 font-medium">사실 키</th>
          <th scope="col" className="pb-2 pr-4 font-medium">상태</th>
          <th scope="col" className="pb-2 pr-4 font-medium">값</th>
          <th scope="col" className="pb-2 pr-4 font-medium">출처</th>
          <th scope="col" className="pb-2 font-medium">수집</th>
        </tr>
      </thead>
      <tbody>
        {facts.items.map((fact, index) => (
          <tr
            key={`${fact.category}:${fact.fact_key}:${index}`}
            className="border-b border-gray-100 align-top"
          >
            <td className="py-2 pr-4 text-gray-600">{fact.category}</td>
            <td className="py-2 pr-4 font-mono text-xs text-gray-600">{fact.fact_key}</td>
            <td className="py-2 pr-4">
              <AvailabilityBadge availability={fact.availability} />
            </td>
            <td className="py-2 pr-4 break-all text-gray-600">{formatFactValue(fact.value)}</td>
            <td className="py-2 pr-4 text-gray-600">{fact.source_type}</td>
            <td className="py-2 text-gray-600">{formatDate(fact.collected_at)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/**
 * Selected-run inline panel: the run detail (11 fields — timestamps verbatim
 * ISO8601, status as a badge) + the facts table. Errors follow the
 * full-error-vs-stale convention of the surrounding views.
 */
function RunDetailPanel({
  selectedRun,
  selectedRunIsLoading,
  selectedRunError,
  onRetryRunDetail,
  facts,
  factsIsLoading,
  factsError,
  onRetryFacts,
}: {
  selectedRun: AnalysisRunOut | null
  selectedRunIsLoading: boolean
  selectedRunError: Error | null
  onRetryRunDetail: () => void
  facts: RunFactListResponse | null
  factsIsLoading: boolean
  factsError: Error | null
  onRetryFacts: () => void
}) {
  return (
    <section className="mt-6 rounded border border-gray-200 p-4" aria-label="실행 상세">
      <h3 className="text-base font-semibold">실행 상세</h3>
      {selectedRunError !== null && selectedRun === null ? (
        <ErrorState
          message={`실행 상세를 불러오지 못했습니다: ${selectedRunError.message}`}
          onRetry={onRetryRunDetail}
        />
      ) : selectedRunIsLoading && selectedRun === null ? (
        <LoadingState count={2} />
      ) : selectedRun !== null ? (
        <>
          {selectedRunError !== null && (
            <p role="alert" className="mt-2 text-sm text-red-700">
              실행 상세 갱신 실패: {selectedRunError.message} — 표시된 데이터는 이전 조회 결과입니다.
            </p>
          )}
          <dl className="mt-3 space-y-2">
            <InfoFieldRow label="id">{selectedRun.id}</InfoFieldRow>
            <InfoFieldRow label="repository_id">{selectedRun.repository_id}</InfoFieldRow>
            <InfoFieldRow label="status">
              <RunStatusBadge status={selectedRun.status} />
            </InfoFieldRow>
            <InfoFieldRow label="commit_sha">{selectedRun.commit_sha ?? '—'}</InfoFieldRow>
            <InfoFieldRow label="analyzer_version">{selectedRun.analyzer_version}</InfoFieldRow>
            <InfoFieldRow label="prompt_version">
              {selectedRun.prompt_version ?? '—'}
            </InfoFieldRow>
            <InfoFieldRow label="evaluation_schema_version">
              {selectedRun.evaluation_schema_version}
            </InfoFieldRow>
            <InfoFieldRow label="model_identifier">
              {selectedRun.model_identifier ?? '—'}
            </InfoFieldRow>
            <InfoFieldRow label="started_at">{selectedRun.started_at}</InfoFieldRow>
            <InfoFieldRow label="completed_at">
              {selectedRun.completed_at ?? '—'}
            </InfoFieldRow>
            <InfoFieldRow label="error_summary">
              {selectedRun.error_summary ?? '—'}
            </InfoFieldRow>
          </dl>
        </>
      ) : null}

      <h3 className="mt-6 text-base font-semibold">수집 사실</h3>
      {factsError !== null && facts === null ? (
        <ErrorState
          message={`수집 사실을 불러오지 못했습니다: ${factsError.message}`}
          onRetry={onRetryFacts}
        />
      ) : factsIsLoading && facts === null ? (
        <LoadingState count={2} />
      ) : facts !== null && facts.items.length > 0 ? (
        <>
          {factsError !== null && (
            <p role="alert" className="mt-2 text-sm text-red-700">
              사실 갱신 실패: {factsError.message} — 표시된 데이터는 이전 조회 결과입니다.
            </p>
          )}
          <FactsTable facts={facts} />
        </>
      ) : facts !== null ? (
        <EmptyState message="이 실행에서 수집된 사실이 없습니다." />
      ) : null}
    </section>
  )
}

export function RepositoryDetailView({
  repositoryId,
  isLoading,
  error,
  data,
  onRetry,
  runsIsLoading,
  runsError,
  runs,
  onRetryRuns,
  selectedRunId,
  selectedRun,
  selectedRunIsLoading,
  selectedRunError,
  onRetryRunDetail,
  facts,
  factsIsLoading,
  factsError,
  onRetryFacts,
  isTriggering,
  triggerResult,
  triggerFailure,
  onSelectRun,
  onTrigger,
}: RepositoryDetailViewProps) {
  const showFullError = error !== null && data === null
  const triggerFailureDisplay =
    triggerFailure !== null ? describeTriggerError(triggerFailure) : null

  return (
    <main className="mx-auto max-w-4xl p-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">
          {data?.full_name ?? repositoryId}
        </h1>
        <p className="mt-1 text-sm text-gray-600">
          저장소 운영 허브 — 저장소 정보, 분석 실행, 재평가 트리거.
        </p>
      </header>

      {showFullError ? (
        <ErrorState
          message={`저장소 정보를 불러오지 못했습니다: ${error.message}`}
          onRetry={onRetry}
        />
      ) : (
        <>
          {isLoading ? (
            <LoadingState />
          ) : data !== null ? (
            <>
              {error !== null && (
                <p role="alert" className="mt-3 text-sm text-red-700">
                  저장소 정보 갱신 실패: {error.message} — 표시된 데이터는 이전 조회 결과입니다.
                </p>
              )}
              <RepositoryInfoPanel data={data} />
              {/* R-X3 (corrected ruling, (c)): the repository-scoped
                  Decision History entry — the route param is the href
                  source (no extra query); the runs section keeps its
                  per-run links only. */}
              <p className="mt-3 text-sm text-gray-600">
                <Link
                  to={decisionHistoryHref(repositoryId)}
                  className="font-medium text-gray-900 hover:underline"
                >
                  결정 이력
                </Link>{' '}
                — 이 저장소의 최종 분류 결정 기록
              </p>
            </>
          ) : null}

          <section className="mt-8">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-lg font-semibold">분석 실행</h2>
              <button
                type="button"
                onClick={onTrigger}
                disabled={isTriggering}
                className="rounded bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700 disabled:opacity-50"
              >
                {isTriggering ? '재평가 실행 중…' : '재평가 트리거'}
              </button>
            </div>

            {triggerResult !== null && (
              <p role="status" className="mt-3 text-sm text-gray-600">
                {formatTriggerSummary(triggerResult)}
              </p>
            )}
            {triggerFailureDisplay !== null && (
              <div role="alert" className="mt-3 rounded border border-red-200 bg-red-50 p-3 text-sm">
                <p className="text-red-700">{triggerFailureDisplay.message}</p>
                {triggerFailureDisplay.kind === 'gate' && (
                  <p className="mt-1 text-gray-600">
                    LLM 평가 게이트 거부 —{' '}
                    <Link to="/settings" className="font-medium text-red-700 underline">
                      Settings
                    </Link>{' '}
                    화면에서 설정 값과 거부 사유를 확인하세요.
                  </p>
                )}
                {triggerFailureDisplay.kind === 'pipeline' && (
                  <p className="mt-1 text-gray-600">
                    재평가 트리거는 멱등합니다 — 다시 시도해도 안전합니다.
                  </p>
                )}
              </div>
            )}

            {runsError !== null && runs === null ? (
              <ErrorState
                message={`분석 실행 목록을 불러오지 못했습니다: ${runsError.message}`}
                onRetry={onRetryRuns}
              />
            ) : runsIsLoading ? (
              <LoadingState />
            ) : runs !== null && runs.items.length > 0 ? (
              <>
                {runsError !== null && (
                  <p role="alert" className="mt-2 text-sm text-red-700">
                    실행 목록 갱신 실패: {runsError.message} — 표시된 데이터는 이전 조회 결과입니다.
                  </p>
                )}
                <RunsTable runs={runs} selectedRunId={selectedRunId} onSelectRun={onSelectRun} />
                {selectedRunId !== null && (
                  <RunDetailPanel
                    selectedRun={selectedRun}
                    selectedRunIsLoading={selectedRunIsLoading}
                    selectedRunError={selectedRunError}
                    onRetryRunDetail={onRetryRunDetail}
                    facts={facts}
                    factsIsLoading={factsIsLoading}
                    factsError={factsError}
                    onRetryFacts={onRetryFacts}
                  />
                )}
              </>
            ) : runs !== null ? (
              <EmptyState message="분석 실행이 없습니다 — 재평가 트리거를 눌러 분석을 실행하세요." />
            ) : null}
          </section>
        </>
      )}
    </main>
  )
}