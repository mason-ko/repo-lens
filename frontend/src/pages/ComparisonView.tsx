/**
 * Presentational comparison view (Phase 8-6, Flow C — PRD :51-55).
 *
 * The global-level comparison surface (ARCHITECTURE §9 — the "Comparison"
 * main content, not repository-scoped): the pair selection (two labeled
 * selects over the repositories list — side A = `repository_a_id`, which
 * the explanations' "run A"/"run B" vocabulary describes), the synchronous
 * trigger button (disabled without a complete DISTINCT pair — the route's
 * self-pair 422 edge is pre-mirrored in the UI, and the 422 display path
 * stays), and the result presentation:
 *
 * - Trigger envelope (the completed comparison — the synchronous response
 *   IS the result): the honest summary line (role=status) + the relation
 *   cards + the 보류 (deferred) dimensions section — skips exist ONLY in
 *   the trigger response (the list envelope carries none), so this is the
 *   completion-criterion-4 surface ("comparisons with insufficient
 *   analysis information are deferred": zero rows + skips is a 200 state,
 *   never an error).
 * - Current-pair list (the re-entry surface — GET /comparisons): the
 *   relation cards in the service `(created_at, id)` order (passthrough —
 *   no client re-sorting); the honest empty state covers "no comparable
 *   run yet" and "not compared yet" alike (a 200 empty, not a 404/409).
 *   Rows of superseded run pairs fall off this surface naturally (the
 *   latest-run resolution defines "the current comparison" — the UI shows
 *   the current comparison only; no historical-browsing surface is
 *   invented).
 *
 * Relation cards carry the 8 contract fields (article/dl — the EvidenceRow
 * convention; the uuid fields do not fit a readable table): the relation-
 * type badge (Korean display label + the wire code verbatim), the
 * similarity-score badge (null = "보류", never 0 — the P7-6 discipline),
 * the explanation as a PLAIN TEXT node (untrusted stored content — React
 * escapes by default; `dangerouslySetInnerHTML` is forbidden, section 10),
 * and the evidence ids as verbatim mono chips (FR-08 grounding — no deep
 * link: which run an evidence id belongs to is not modeled in the row, and
 * a guessed run would invent the cross-run attribution mapping; the
 * section note states this honestly).
 *
 * Trigger failures render as the alert box with the fixed message VERBATIM
 * + kind-specific guidance (the RepositoryDetailView gate pattern — the
 * gate kind links to Settings; the conflict/incomplete/repository/edge
 * kinds carry their honest guidance lines). Props-driven so the UI states
 * are render-testable without a DOM; the shared StateViews components
 * carry the loading/empty/error presentation.
 */
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type {
  ComparisonListResponse,
  ComparisonRelationOut,
  ComparisonTriggerResponse,
} from '../api/comparison.ts'
import type { RepositoriesResponse } from '../api/repositories.ts'
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews.tsx'
import { formatDate } from './repositoriesHelpers.ts'
import {
  describeComparisonError,
  formatComparisonSummary,
  relationTypeBadge,
  similarityScoreBadge,
  skipReasonLabel,
} from './comparisonHelpers.ts'

export interface ComparisonViewProps {
  /** Repositories list query in flight (the shared ['repositories'] key). */
  repositoriesIsLoading: boolean
  /** Repositories list query error (null when none). */
  repositoriesError: Error | null
  /** Repositories list data (null while loading or failed). */
  repositories: RepositoriesResponse | null
  /** Retry the failed repositories list query. */
  onRetryRepositories: () => void
  /** Selected side-A repository id (page-owned client-side state; null = unselected). */
  repositoryAId: string | null
  /** Selected side-B repository id (page-owned client-side state; null = unselected). */
  repositoryBId: string | null
  /** Change the side-A selection ('' maps to null — the "선택" placeholder). */
  onChangeRepositoryA: (repositoryId: string | null) => void
  /** Change the side-B selection ('' maps to null — the "선택" placeholder). */
  onChangeRepositoryB: (repositoryId: string | null) => void
  /** Current-pair comparison list query in flight (disabled without a complete distinct pair). */
  comparisonsIsLoading: boolean
  /** Current-pair comparison list query error (null when none). */
  comparisonsError: Error | null
  /** Current-pair comparison list data (null while loading, disabled, or failed). */
  comparisons: ComparisonListResponse | null
  /** Retry the failed comparison list query. */
  onRetryComparisons: () => void
  /** Comparison trigger mutation in flight (synchronous — R-Y4/P3-4; no polling state exists). */
  isTriggering: boolean
  /** Last successful trigger envelope for the CURRENT pair (null when the selection changed or never triggered). */
  triggerResult: ComparisonTriggerResponse | null
  /** Last trigger failure for the CURRENT pair (null when the selection changed). */
  triggerFailure: unknown
  /** Fire the comparison trigger for the selected pair. */
  onTrigger: () => void
}

function FieldRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-start gap-3">
      <dt className="w-52 shrink-0 font-mono text-xs text-gray-500">{label}</dt>
      <dd className="min-w-0 flex-1 text-sm text-gray-700">{children}</dd>
    </div>
  )
}

/**
 * One comparison relation card — the 8 contract fields. The explanation is
 * untrusted stored content rendered as a plain text node (no HTML
 * injection path exists); the evidence ids are verbatim mono chips (no
 * deep link — the run attribution is not modeled in the row).
 */
function RelationCard({ relation }: { relation: ComparisonRelationOut }) {
  const type = relationTypeBadge(relation.relation_type)
  const score = similarityScoreBadge(relation.similarity_score)
  return (
    <article
      className="mt-4 rounded border border-gray-200 p-4"
      aria-label={`비교 관계 ${relation.relation_type}`}
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${type.styles}`}>
          {type.label}
        </span>
        <span className="break-all font-mono text-xs text-gray-500">{type.code}</span>
        <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${score.styles}`}>
          {score.label}
        </span>
        <span className="text-xs text-gray-500">{formatDate(relation.created_at)}</span>
      </div>

      <dl className="mt-3 space-y-2">
        <FieldRow label="id">
          <span className="break-all font-mono text-xs text-gray-700">{relation.id}</span>
        </FieldRow>
        <FieldRow label="source_analysis_run_id">
          <span className="break-all font-mono text-xs text-gray-700">
            {relation.source_analysis_run_id}
          </span>
        </FieldRow>
        <FieldRow label="target_analysis_run_id">
          <span className="break-all font-mono text-xs text-gray-700">
            {relation.target_analysis_run_id}
          </span>
        </FieldRow>
        <FieldRow label="explanation">{relation.explanation}</FieldRow>
        <FieldRow label="evidence_ids">
          {relation.evidence_ids.length > 0 ? (
            <ul className="space-y-0.5">
              {relation.evidence_ids.map((evidenceId) => (
                <li key={evidenceId} className="break-all font-mono text-xs text-gray-700">
                  {evidenceId}
                </li>
              ))}
            </ul>
          ) : (
            <span className="text-xs text-gray-500">
              이 관계 행에 연결된 Evidence id가 없습니다.
            </span>
          )}
        </FieldRow>
      </dl>
    </article>
  )
}

/**
 * The pair selection panel — two labeled selects (the DecisionHistoryView
 * form convention: label/htmlFor association + the standard select class).
 * The options are the repositories' `full_name` (value = id) with the
 * "선택" placeholder; the A/B order note states the contract's caller-order
 * semantics (side A = repository_a_id).
 */
function PairSelect({
  id,
  label,
  repositories,
  value,
  onChange,
}: {
  id: string
  label: string
  repositories: RepositoriesResponse
  value: string | null
  onChange: (repositoryId: string | null) => void
}) {
  return (
    <div className="flex items-center gap-3">
      <label htmlFor={id} className="w-32 shrink-0 font-mono text-xs text-gray-500">
        {label}
      </label>
      <select
        id={id}
        value={value ?? ''}
        onChange={(event) => onChange(event.target.value === '' ? null : event.target.value)}
        className="rounded border border-gray-300 bg-white px-2 py-1.5 text-sm text-gray-900"
      >
        <option value="">선택</option>
        {repositories.items.map((repository) => (
          <option key={repository.id} value={repository.id}>
            {repository.full_name}
          </option>
        ))}
      </select>
    </div>
  )
}

export function ComparisonView({
  repositoriesIsLoading,
  repositoriesError,
  repositories,
  onRetryRepositories,
  repositoryAId,
  repositoryBId,
  onChangeRepositoryA,
  onChangeRepositoryB,
  comparisonsIsLoading,
  comparisonsError,
  comparisons,
  onRetryComparisons,
  isTriggering,
  triggerResult,
  triggerFailure,
  onTrigger,
}: ComparisonViewProps) {
  const pairComplete = repositoryAId !== null && repositoryBId !== null
  const selfPair = pairComplete && repositoryAId === repositoryBId
  const pairReady = pairComplete && !selfPair
  const failureDisplay = triggerFailure !== null ? describeComparisonError(triggerFailure) : null

  return (
    <main className="mx-auto max-w-4xl p-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Comparison</h1>
        <p className="mt-1 text-sm text-gray-600">
          저장소 쌍 비교 — 두 저장소를 선택하면 시스템이 비교하고, 모든 유사·차이 주장에 근거가
          연결됩니다. 설명의 A/B 표현은 선택 순서(A = 저장소 A)를 따릅니다.
        </p>
      </header>

      <section className="mt-6">
        <h2 className="text-lg font-semibold">저장소 쌍 선택</h2>
        {repositoriesError !== null && repositories === null ? (
          <ErrorState
            message={`저장소 목록을 불러오지 못했습니다: ${repositoriesError.message}`}
            onRetry={onRetryRepositories}
          />
        ) : repositoriesIsLoading && repositories === null ? (
          <LoadingState />
        ) : repositories !== null && repositories.items.length === 0 ? (
          <EmptyState message="저장소가 없습니다 — 저장소 Explorer에서 동기화하면 비교할 저장소를 가져올 수 있습니다." />
        ) : repositories !== null && repositories.items.length === 1 ? (
          <EmptyState message="비교에는 서로 다른 저장소 2개가 필요합니다 — 비교할 저장소를 더 동기화하세요." />
        ) : repositories !== null ? (
          <>
            <div className="mt-2 space-y-3">
              <PairSelect
                id="comparison-repository-a"
                label="저장소 A"
                repositories={repositories}
                value={repositoryAId}
                onChange={onChangeRepositoryA}
              />
              <PairSelect
                id="comparison-repository-b"
                label="저장소 B"
                repositories={repositories}
                value={repositoryBId}
                onChange={onChangeRepositoryB}
              />
            </div>
            {repositoriesError !== null && (
              <p role="alert" className="mt-2 text-sm text-red-700">
                저장소 목록 갱신 실패: {repositoriesError.message} — 표시된 데이터는 이전 조회
                결과입니다.
              </p>
            )}
          </>
        ) : null}
      </section>

      <section className="mt-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-semibold">비교 결과</h2>
          <button
            type="button"
            onClick={onTrigger}
            disabled={!pairReady || isTriggering}
            className="rounded bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700 disabled:opacity-50"
          >
            {isTriggering ? '비교 실행 중…' : '비교 실행'}
          </button>
        </div>

        {!pairReady ? (
          selfPair ? (
            <EmptyState message="서로 다른 저장소 두 개를 선택하세요 — 비교는 서로 다른 쌍만 허용합니다." />
          ) : (
            <EmptyState message="저장소 A와 저장소 B를 선택하면 비교를 실행하고 현재 비교 목록을 표시합니다." />
          )
        ) : (
          <>
            <p className="mt-2 text-xs text-gray-500">
              Evidence id는 비교 주장의 grounding 참조입니다 — id별 run 귀속은 비교 행에
              포함되지 않습니다.
            </p>

            {triggerResult !== null && (
              <p role="status" className="mt-3 text-sm text-gray-600">
                {formatComparisonSummary(triggerResult)}
              </p>
            )}
            {failureDisplay !== null && (
              <div role="alert" className="mt-3 rounded border border-red-200 bg-red-50 p-3 text-sm">
                <p className="text-red-700">{failureDisplay.message}</p>
                {failureDisplay.kind === 'gate' && (
                  <p className="mt-1 text-gray-600">
                    LLM 평가 게이트 거부 —{' '}
                    <Link to="/settings" className="font-medium text-red-700 underline">
                      Settings
                    </Link>{' '}
                    화면에서 설정 값과 거부 사유를 확인하세요.
                  </p>
                )}
                {failureDisplay.kind === 'conflict' && (
                  <p className="mt-1 text-gray-600">
                    이미 비교된 쌍입니다 — 재분석은 새 분석 run을 만들어 새 쌍으로 비교할 수
                    있습니다.
                  </p>
                )}
                {failureDisplay.kind === 'incomplete' && (
                  <p className="mt-1 text-gray-600">
                    비교가 완료되지 않았습니다 — 실패한 비교는 저장된 행이 없어(원자성) 다시
                    시도해도 안전합니다.
                  </p>
                )}
                {failureDisplay.kind === 'repository' && (
                  <p className="mt-1 text-gray-600">
                    저장소 목록이 갱신되었을 수 있습니다 — 저장소 쌍을 다시 선택하세요.
                  </p>
                )}
                {failureDisplay.kind === 'edge' && (
                  <p className="mt-1 text-gray-600">서로 다른 저장소 두 개로 쌍을 다시 선택하세요.</p>
                )}
              </div>
            )}

            {triggerResult !== null ? (
              triggerResult.relations.length > 0 ? (
                triggerResult.relations.map((relation) => (
                  <RelationCard key={relation.id} relation={relation} />
                ))
              ) : (
                <EmptyState
                  message={
                    triggerResult.skips.length > 0
                      ? '저장된 비교 행이 없습니다 — 분석 정보가 부족한 차원은 보류되었습니다.'
                      : '저장된 비교 행이 없습니다.'
                  }
                />
              )
            ) : comparisonsError !== null && comparisons === null ? (
              <ErrorState
                message={`비교 목록을 불러오지 못했습니다: ${comparisonsError.message}`}
                onRetry={onRetryComparisons}
              />
            ) : comparisonsIsLoading && comparisons === null ? (
              <LoadingState />
            ) : comparisons !== null && comparisons.items.length > 0 ? (
              <>
                {comparisonsError !== null && (
                  <p role="alert" className="mt-2 text-sm text-red-700">
                    비교 목록 갱신 실패: {comparisonsError.message} — 표시된 데이터는 이전 조회
                    결과입니다.
                  </p>
                )}
                {comparisons.items.map((relation) => (
                  <RelationCard key={relation.id} relation={relation} />
                ))}
              </>
            ) : comparisons !== null ? (
              <EmptyState message="이 저장소 쌍에는 비교 데이터가 아직 없습니다 — 비교를 실행하면 결과가 여기에 표시됩니다." />
            ) : null}

            {triggerResult !== null && triggerResult.skips.length > 0 && (
              <div className="mt-6">
                <h3 className="text-base font-semibold">보류된 비교 차원</h3>
                <ul className="mt-2 space-y-1">
                  {triggerResult.skips.map((skip, index) => {
                    const type = relationTypeBadge(skip.relation_type)
                    return (
                      <li key={index} className="flex flex-wrap items-center gap-2 text-sm">
                        <span
                          className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${type.styles}`}
                        >
                          {type.label}
                        </span>
                        <span className="break-all font-mono text-xs text-gray-500">
                          {skip.reason}
                        </span>
                        <span className="text-gray-600">{skipReasonLabel(skip.reason)}</span>
                      </li>
                    )
                  })}
                </ul>
              </div>
            )}
          </>
        )}
      </section>
    </main>
  )
}