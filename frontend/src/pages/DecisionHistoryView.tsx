/**
 * Presentational decision history view (Phase 7-7, ruling R-X1).
 *
 * The :200 완료 조건 path ("사용자가 최종 분류를 변경 가능"): the current
 * decision panel (the most recent valid decision — final-category badge,
 * source label, reason, date; the honest "아직 결정 없음" state when the
 * 200+null contract says there is none — not a 404, not an error), the
 * append-only history table (service `(created_at, id)` ASC passthrough —
 * no client re-sorting, and NO update/delete controls anywhere on this
 * screen: the contract has no such route and the UI must not invent one),
 * and the record-decision form (the 6-value final-category select — every
 * option valid on the user path incl. DELETE_CANDIDATE (R-D2.1), the
 * optional reason, and the explicit "직접 결정" label — recommendation_id
 * is recorded as null; the recommendation-linked decision UX is a residual
 * decision).
 *
 * Props-driven (the form state is owned by the page — controlled props) so
 * the UI states are render-testable without a DOM; the shared StateViews
 * components carry the loading/empty/error presentation. The fixed 422
 * message ("invalid final_category") renders verbatim in the alert — the
 * select limits the form to the six valid categories, so the display is
 * the drift defense (the submitted value is never reflected). Reasoning/
 * reason text is untrusted repository-adjacent input rendered as plain
 * React text (`dangerouslySetInnerHTML` forbidden).
 */
import type { DecisionHistoryResponse, DecisionOut, FinalCategory } from '../api/decision.ts'
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews.tsx'
import { formatDate } from './repositoriesHelpers.ts'
import {
  FINAL_CATEGORY_OPTIONS,
  decisionSourceLabel,
  finalCategoryBadge,
} from './decisionHistoryHelpers.ts'

const GENERIC_RECORD_FAILURE = '결정 기록 중 알 수 없는 오류가 발생했습니다.'

export interface DecisionHistoryViewProps {
  /** Route param — shown as the repository reference in the header. */
  repositoryId: string
  /** Current-decision query in flight (no data yet). */
  currentIsLoading: boolean
  /** Current-decision query error (null when none). */
  currentError: Error | null
  /** Current decision (null while loading, on failure, or the 200+null state). */
  currentDecision: DecisionOut | null
  /** Retry the failed current-decision query. */
  onRetryCurrent: () => void
  /** History query in flight (no data yet). */
  historyIsLoading: boolean
  /** History query error (null when none). */
  historyError: Error | null
  /** History data (null while loading or failed). */
  history: DecisionHistoryResponse | null
  /** Retry the failed history query. */
  onRetryHistory: () => void
  /** Record-decision mutation in flight. */
  isRecording: boolean
  /** Last record failure (the 422 fixed-message verbatim path). */
  recordFailure: unknown
  /** Form: selected final category (page-owned state). */
  formCategory: FinalCategory
  /** Form: decision reason text (page-owned state). */
  formReason: string
  /** Change the selected final category. */
  onFormCategoryChange: (category: FinalCategory) => void
  /** Change the decision reason text. */
  onFormReasonChange: (reason: string) => void
  /** Submit the record-decision form. */
  onSubmitDecision: () => void
}

function FinalCategoryBadge({ category }: { category: FinalCategory }) {
  const badge = finalCategoryBadge(category)
  return (
    <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${badge.styles}`}>
      {badge.label}
    </span>
  )
}

/**
 * One history row — append-only: no update/delete controls (the contract
 * has no such route; the UI offers none either). The reason renders as an
 * em dash when null (missing data is absence, not a negative fact).
 */
function DecisionRow({ decision }: { decision: DecisionOut }) {
  return (
    <tr className="border-b border-gray-100 align-top">
      <td className="py-2 pr-4 text-gray-600">{formatDate(decision.created_at)}</td>
      <td className="py-2 pr-4">
        <FinalCategoryBadge category={decision.final_category} />
      </td>
      <td className="py-2 pr-4 text-gray-600">
        {decisionSourceLabel(decision.recommendation_id)}
      </td>
      <td className="py-2 text-gray-600">{decision.decision_reason ?? '—'}</td>
    </tr>
  )
}

export function DecisionHistoryView({
  repositoryId,
  currentIsLoading,
  currentError,
  currentDecision,
  onRetryCurrent,
  historyIsLoading,
  historyError,
  history,
  onRetryHistory,
  isRecording,
  recordFailure,
  formCategory,
  formReason,
  onFormCategoryChange,
  onFormReasonChange,
  onSubmitDecision,
}: DecisionHistoryViewProps) {
  return (
    <main className="mx-auto max-w-4xl p-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Decision History</h1>
        <p className="mt-1 break-all text-sm text-gray-600">
          저장소 {repositoryId} — 사용자 최종 결정의 현재 상태와 append-only 이력.
        </p>
      </header>

      <section className="mt-6">
        <h2 className="text-lg font-semibold">현재 결정</h2>
        {currentError !== null && currentDecision === null ? (
          <ErrorState
            message={`현재 결정을 불러오지 못했습니다: ${currentError.message}`}
            onRetry={onRetryCurrent}
          />
        ) : currentIsLoading && currentDecision === null ? (
          <LoadingState count={1} />
        ) : currentDecision !== null ? (
          <>
            {currentError !== null && (
              <p role="alert" className="mt-2 text-sm text-red-700">
                현재 결정 갱신 실패: {currentError.message} — 표시된 데이터는 이전 조회 결과입니다.
              </p>
            )}
            <article className="mt-4 rounded border border-gray-200 p-4" aria-label="현재 결정">
              <div className="flex flex-wrap items-center gap-2">
                <FinalCategoryBadge category={currentDecision.final_category} />
                <span className="text-xs font-medium text-gray-700">
                  {decisionSourceLabel(currentDecision.recommendation_id)}
                </span>
                <span className="text-xs text-gray-500">
                  {formatDate(currentDecision.created_at)}
                </span>
              </div>
              <p className="mt-2 text-sm text-gray-700">
                {currentDecision.decision_reason ?? '—'}
              </p>
            </article>
          </>
        ) : (
          <EmptyState message="아직 결정 없음 — 이 저장소에 대한 사용자 최종 결정이 아직 없습니다. 아래 폼에서 결정할 수 있습니다." />
        )}
      </section>

      <section className="mt-8">
        <h2 className="text-lg font-semibold">결정 이력</h2>
        {historyError !== null && history === null ? (
          <ErrorState
            message={`결정 이력을 불러오지 못했습니다: ${historyError.message}`}
            onRetry={onRetryHistory}
          />
        ) : historyIsLoading && history === null ? (
          <LoadingState />
        ) : history !== null && history.items.length > 0 ? (
          <>
            {historyError !== null && (
              <p role="alert" className="mt-2 text-sm text-red-700">
                결정 이력 갱신 실패: {historyError.message} — 표시된 데이터는 이전 조회 결과입니다.
              </p>
            )}
            <table className="mt-4 w-full text-left text-sm">
              <thead>
                {/* R-Y6 (P7-8 usability audit): `scope="col"` — table semantics. */}
                <tr className="border-b border-gray-200 text-gray-500">
                  <th scope="col" className="pb-2 pr-4 font-medium">결정일</th>
                  <th scope="col" className="pb-2 pr-4 font-medium">최종 분류</th>
                  <th scope="col" className="pb-2 pr-4 font-medium">출처</th>
                  <th scope="col" className="pb-2 font-medium">사유</th>
                </tr>
              </thead>
              <tbody>
                {history.items.map((decision) => (
                  <DecisionRow key={decision.id} decision={decision} />
                ))}
              </tbody>
            </table>
          </>
        ) : history !== null ? (
          <EmptyState message="결정 이력 없음 — 아래 폼에서 첫 결정을 기록하세요." />
        ) : null}
      </section>

      <section className="mt-8">
        <h2 className="text-lg font-semibold">최종 분류 결정 기록</h2>
        <p className="mt-1 text-sm text-gray-600">
          직접 결정으로 기록됩니다 (recommendation 참조 없음 — recommendation_id = null). 이 결정
          이력은 append-only입니다 — 기록한 결정은 수정·삭제할 수 없습니다.
        </p>
        {recordFailure !== null && (
          <div role="alert" className="mt-3 rounded border border-red-200 bg-red-50 p-3 text-sm">
            <p className="text-red-700">
              {recordFailure instanceof Error ? recordFailure.message : GENERIC_RECORD_FAILURE}
            </p>
          </div>
        )}
        <form
          className="mt-4 space-y-3"
          onSubmit={(event) => {
            event.preventDefault()
            onSubmitDecision()
          }}
        >
          <div className="flex items-center gap-3">
            <label
              htmlFor="decision-final-category"
              className="w-32 shrink-0 font-mono text-xs text-gray-500"
            >
              최종 분류
            </label>
            <select
              id="decision-final-category"
              value={formCategory}
              onChange={(event) => onFormCategoryChange(event.target.value as FinalCategory)}
              className="rounded border border-gray-300 bg-white px-2 py-1.5 text-sm text-gray-900"
            >
              {FINAL_CATEGORY_OPTIONS.map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>
          </div>
          <div className="flex items-center gap-3">
            <label
              htmlFor="decision-reason"
              className="w-32 shrink-0 font-mono text-xs text-gray-500"
            >
              결정 사유
            </label>
            <input
              id="decision-reason"
              type="text"
              value={formReason}
              onChange={(event) => onFormReasonChange(event.target.value)}
              placeholder="선택 사항"
              className="flex-1 rounded border border-gray-300 bg-white px-2 py-1.5 text-sm text-gray-900"
            />
          </div>
          <button
            type="submit"
            disabled={isRecording}
            className="rounded bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700 disabled:opacity-50"
          >
            {isRecording ? '결정 기록 중…' : '결정 기록'}
          </button>
        </form>
      </section>
    </main>
  )
}