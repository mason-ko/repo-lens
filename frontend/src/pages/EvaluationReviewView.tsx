/**
 * Presentational evaluation review view (Phase 7-6, ruling R-E2; Phase
 * 7-7 Flow D extension, ruling R-X2).
 *
 * The review surface (DEVELOPMENT_PLAN Phase 7 완료 조건 :199 "추천 근거를
 * UI에서 확인 가능"): the evaluation rows (criterion verbatim, score badge
 * with the 보류 discipline — null never renders as 0, confidence badge,
 * full reasoning, limitations/missing_information lists, evidence_ids as
 * Evidence Explorer links with the `?evidence=` highlight parameter) +
 * the recommendation panel (category/confidence badges, summary +
 * rationale, run reference — and, since P7-7, the Flow D improvement-spec
 * actions: generate button / raw-markdown pre block / copy button).
 * Props-driven so the UI states are render-testable without a DOM; the
 * shared StateViews components carry the loading/empty/error presentation.
 *
 * Flow D discipline (R-X2 / PRD :57-61): the screen displays and copies
 * the spec only — it never executes the spec content and has no code-
 * modification path (step 4 — "RepoLens 자체는 코드는 수정하지 않습니다");
 * the markdown is untrusted data rendered as plain React text in a mono
 * pre block (no markdown rendering library; the FR-11 section headings
 * stay observable in the raw text).
 *
 * Cross-navigation (R-X3 as corrected by the P7-7 ruling): the header
 * carries the Decision History link built from the run-detail join
 * (`repositoryId` = AnalysisRunOut.repository_id — the link shows
 * REGARDLESS of the recommendation state, because a direct decision is
 * valid without one). While the run-detail query is pending or failed the
 * link simply hides — an auxiliary element degrades silently, with no
 * error UI of its own.
 *
 * Honesty discipline: the recommendation's absence is a separate honest
 * state ("추천 미생성" — a 200+null contract state, not an error), and an
 * empty evaluation list is not a negative fact (the empty guidance points
 * at the Detail hub for the run state). Reasoning is exposed here because
 * this is the human review surface (the P7-2 지위 — distinct from the
 * spec-generator citation ban). Repository-derived text renders as plain
 * React text (`dangerouslySetInnerHTML` forbidden).
 */
import { Link } from 'react-router'
import type {
  EvaluationConfidence,
  EvaluationListResponse,
  EvaluationOut,
  RecommendationOut,
} from '../api/evaluation.ts'
import type { RunStatus } from '../api/analysis.ts'
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews.tsx'
import { formatDate } from './repositoriesHelpers.ts'
import { decisionHistoryHref } from './decisionHistoryHelpers.ts'
import { runStatusBadge } from './detailHelpers.ts'
import {
  confidenceBadge,
  describeSpecError,
  evidenceExplorerHref,
  recommendedCategoryBadge,
  scoreBadge,
  type SpecCopyFeedback,
} from './evaluationReviewHelpers.ts'

export interface EvaluationReviewViewProps {
  /** Route param — shown as the run reference in the header. */
  runId: string
  /**
   * Run-detail join (R-X3 corrected) — AnalysisRunOut.repository_id for the
   * Decision History link; null while the run-detail query is pending or
   * failed (the link hides — silent degradation, no error UI).
   */
  repositoryId: string | null
  /**
   * Run status for the header badge (P7-8, R-Y4) — `runDetail.data?.status`
   * from the SAME run-detail join (no new query). Null/absent while the
   * join is pending or failed: the badge hides (honest null — an unknown
   * status is not rendered as any status). Context for the evaluation
   * surface: a FAILED/PENDING run's empty evaluations read as an explainable
   * state, not a mystery.
   */
  runStatus?: RunStatus | null
  /** Evaluations query in flight (no data yet). */
  isLoading: boolean
  /** Evaluations query error (null when none). */
  error: Error | null
  /** Evaluations data (null while loading or failed). */
  evaluations: EvaluationListResponse | null
  /** Retry the failed evaluations query. */
  onRetry: () => void
  /** Recommendation query in flight (no data yet). */
  recommendationIsLoading: boolean
  /** Recommendation query error (null when none). */
  recommendationError: Error | null
  /** Recommendation row (null while loading, on failure, or the 200+null state). */
  recommendation: RecommendationOut | null
  /** Retry the failed recommendation query. */
  onRetryRecommendation: () => void
  /** Spec generation mutation in flight (button disabled — R-X2). */
  isSpecPending: boolean
  /** Last successful spec markdown (null when never generated here) — Flow D. */
  specMarkdown: string | null
  /** Last spec generation failure (the 409 fixed-message verbatim path). */
  specFailure: unknown
  /** Clipboard copy feedback (page-owned local state; null = none yet). */
  copyFeedback: SpecCopyFeedback | null
  /** Generate the improvement spec for this run (Flow D step 2). */
  onGenerateSpec: () => void
  /** Copy the generated spec markdown (Flow D step 3 — page wiring). */
  onCopySpec: () => void
}

function ScoreBadge({ score }: { score: number | null }) {
  const badge = scoreBadge(score)
  return (
    <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${badge.styles}`}>
      {badge.label}
    </span>
  )
}

function ConfidenceBadge({ label }: { label: EvaluationConfidence }) {
  const badge = confidenceBadge(label)
  return (
    <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${badge.styles}`}>
      {badge.label}
    </span>
  )
}

/**
 * One evaluation row — the review surface. The score badge never renders
 * null as 0 (보류 vocabulary); empty limitations/missing_information
 * arrays omit their rows; evidence_ids link to the Evidence Explorer with
 * the highlight parameter, and an empty list is an honest "인용 Evidence
 * 없음" state (the evaluation may have been generated without grounding —
 * not a negative fact).
 */
function EvaluationRow({ evaluation, runId }: { evaluation: EvaluationOut; runId: string }) {
  return (
    <article className="mt-4 rounded border border-gray-200 p-4" aria-label={`평가 항목 ${evaluation.criterion}`}>
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="font-mono text-sm font-semibold text-gray-900">{evaluation.criterion}</h3>
        <ScoreBadge score={evaluation.score} />
        <ConfidenceBadge label={evaluation.confidence_label} />
        <span className="text-xs text-gray-500">{formatDate(evaluation.created_at)}</span>
      </div>

      <p className="mt-2 text-sm text-gray-700">{evaluation.reasoning}</p>

      {evaluation.limitations.length > 0 && (
        <div className="mt-3">
          <h4 className="text-xs font-medium text-gray-500">제한 사항</h4>
          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-gray-600">
            {evaluation.limitations.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </div>
      )}
      {evaluation.missing_information !== null && evaluation.missing_information.length > 0 && (
        <div className="mt-3">
          <h4 className="text-xs font-medium text-gray-500">누락 정보</h4>
          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-gray-600">
            {evaluation.missing_information.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-3">
        <h4 className="text-xs font-medium text-gray-500">인용 Evidence</h4>
        {evaluation.evidence_ids.length > 0 ? (
          <ul className="mt-1 space-y-0.5">
            {evaluation.evidence_ids.map((evidenceId) => (
              <li key={evidenceId}>
                <Link
                  to={evidenceExplorerHref(runId, evidenceId)}
                  className="break-all font-mono text-xs text-gray-700 hover:underline"
                >
                  {evidenceId}
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-1 text-xs text-gray-500">
            인용 Evidence 없음 — 평가가 grounding 없이 생성된 상태일 수 있습니다.
          </p>
        )}
      </div>
    </article>
  )
}

/**
 * The recommendation panel — category badge (6-value wire vocabulary) +
 * confidence badge + summary/rationale (the recommendation's reasoning
 * text) + the analysis run reference + the Flow D improvement-spec actions
 * (R-X2): the generate button (shown with the recommendation — the 409
 * refusal is the honest response path for non-generatable runs), the raw
 * markdown pre block (mono — no rendering library; the copy deliverable
 * IS raw markdown), the copy button (the page wires the clipboard), and
 * the failure/copy-feedback lines. The panel renders only for a
 * non-null recommendation, so the spec actions never appear in the
 * "추천 미생성" state.
 *
 * Flow D step 4 discipline: display/copy only — no execution of the spec
 * content and no code-modification path exists on this screen.
 */
function RecommendationPanel({
  recommendation,
  isSpecPending,
  specMarkdown,
  specFailure,
  copyFeedback,
  onGenerateSpec,
  onCopySpec,
}: {
  recommendation: RecommendationOut
  isSpecPending: boolean
  specMarkdown: string | null
  specFailure: unknown
  copyFeedback: SpecCopyFeedback | null
  onGenerateSpec: () => void
  onCopySpec: () => void
}) {
  const category = recommendedCategoryBadge(recommendation.recommended_category)
  const confidence = confidenceBadge(recommendation.overall_confidence)
  const specFailureDisplay = specFailure !== null ? describeSpecError(specFailure) : null
  return (
    <section className="mt-4 rounded border border-gray-200 p-4" aria-label="AI 추천">
      <div className="flex flex-wrap items-center gap-2">
        <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${category.styles}`}>
          {category.label}
        </span>
        <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${confidence.styles}`}>
          {confidence.label}
        </span>
        <span className="break-all font-mono text-xs text-gray-500">
          분석 run {recommendation.analysis_run_id}
        </span>
      </div>
      <p className="mt-2 text-sm font-medium text-gray-900">{recommendation.summary}</p>
      <p className="mt-1 text-sm text-gray-700">{recommendation.rationale}</p>

      <div className="mt-3 border-t border-gray-100 pt-3">
        <button
          type="button"
          onClick={onGenerateSpec}
          disabled={isSpecPending}
          className="rounded border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
        >
          {isSpecPending ? '명세서 생성 중…' : '개선 명세서 생성'}
        </button>

        {specFailureDisplay !== null && (
          <div role="alert" className="mt-2 rounded border border-red-200 bg-red-50 p-3 text-sm">
            <p className="text-red-700">{specFailureDisplay.message}</p>
            {specFailureDisplay.kind === 'conflict' && (
              <p className="mt-1 text-gray-600">
                이 run에서는 생성할 수 없습니다 — 추천 상태를 확인하세요.
              </p>
            )}
          </div>
        )}

        {specMarkdown !== null && (
          <div className="mt-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              {/* R-Y6 (P7-8 usability audit): h3 — the heading under the
                  추천 h2 must not skip a level (former h4 skipped h3). */}
              <h3 className="text-xs font-medium text-gray-500">개선 명세서 (FR-11 원문)</h3>
              <button
                type="button"
                onClick={onCopySpec}
                className="rounded border border-gray-300 bg-white px-2 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50"
              >
                복사
              </button>
            </div>
            {/* Untrusted markdown as plain text — the FR-11 section
                headings stay observable in the raw source (no rendering
                library, no dangerouslySetInnerHTML). */}
            <pre className="mt-1 overflow-x-auto whitespace-pre-wrap rounded bg-gray-50 p-2 font-mono text-xs text-gray-700">
              {specMarkdown}
            </pre>
            {copyFeedback === 'copied' && (
              <p role="status" className="mt-1 text-xs text-gray-600">
                명세서를 클립보드에 복사했습니다 — 외부 코딩 Agent에 전달하세요.
              </p>
            )}
            {copyFeedback === 'fallback' && (
              <p role="status" className="mt-1 text-xs text-gray-600">
                클립보드 복사를 사용할 수 없습니다 — 명세서 텍스트를 직접 선택해 복사하세요.
              </p>
            )}
            <p className="mt-1 text-xs text-gray-500">
              RepoLens는 코드를 수정하지 않습니다 — 명세서를 복사해 외부 코딩 Agent에 전달하세요.
            </p>
          </div>
        )}
      </div>
    </section>
  )
}

export function EvaluationReviewView({
  runId,
  repositoryId,
  runStatus = null,
  isLoading,
  error,
  evaluations,
  onRetry,
  recommendationIsLoading,
  recommendationError,
  recommendation,
  onRetryRecommendation,
  isSpecPending,
  specMarkdown,
  specFailure,
  copyFeedback,
  onGenerateSpec,
  onCopySpec,
}: EvaluationReviewViewProps) {
  // P7-8 (R-Y4): the header status badge reuses the Detail hub's
  // runStatusBadge (5-status wire vocabulary); an unresolved join (null)
  // hides the badge — honest null, never an invented status.
  const statusBadge = runStatus !== null ? runStatusBadge(runStatus) : null
  return (
    <main className="mx-auto max-w-4xl p-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Evaluation Review</h1>
        <p className="mt-1 break-all text-sm text-gray-600">
          분석 run {runId} — 평가 항목과 추천의 검토 표면.
          {statusBadge !== null && (
            <span
              className={`ml-2 inline-block rounded px-2 py-0.5 text-xs font-medium align-middle ${statusBadge.styles}`}
            >
              {statusBadge.label}
            </span>
          )}
        </p>
        {/* R-X3 cross-navigation (Flow A :43 연속 액션): the run-detail join
            resolves the repository for the Decision History link — shown
            regardless of the recommendation state (a direct decision is
            valid without one); hidden while the join is pending/failed. */}
        {repositoryId !== null && (
          <p className="mt-1 break-all text-sm text-gray-600">
            <Link
              to={decisionHistoryHref(repositoryId)}
              className="font-medium text-gray-900 hover:underline"
            >
              결정 이력
            </Link>{' '}
            — 저장소 {repositoryId}의 최종 분류 결정
          </p>
        )}
      </header>

      <section className="mt-6">
        <h2 className="text-lg font-semibold">평가 항목</h2>
        {error !== null && evaluations === null ? (
          <ErrorState
            message={`평가 목록을 불러오지 못했습니다: ${error.message}`}
            onRetry={onRetry}
          />
        ) : isLoading && evaluations === null ? (
          <LoadingState />
        ) : evaluations !== null && evaluations.items.length > 0 ? (
          <>
            {error !== null && (
              <p role="alert" className="mt-2 text-sm text-red-700">
                평가 목록 갱신 실패: {error.message} — 표시된 데이터는 이전 조회 결과입니다.
              </p>
            )}
            {evaluations.items.map((evaluation) => (
              <EvaluationRow key={evaluation.id} evaluation={evaluation} runId={runId} />
            ))}
          </>
        ) : evaluations !== null ? (
          <EmptyState message="평가 기록 없음 — run 상태는 Detail 허브에서 확인하세요." />
        ) : null}
      </section>

      <section className="mt-8">
        <h2 className="text-lg font-semibold">추천</h2>
        {recommendationError !== null && recommendation === null ? (
          <ErrorState
            message={`추천을 불러오지 못했습니다: ${recommendationError.message}`}
            onRetry={onRetryRecommendation}
          />
        ) : recommendationIsLoading && recommendation === null ? (
          <LoadingState count={1} />
        ) : recommendation !== null ? (
          <>
            {recommendationError !== null && (
              <p role="alert" className="mt-2 text-sm text-red-700">
                추천 갱신 실패: {recommendationError.message} — 표시된 데이터는 이전 조회 결과입니다.
              </p>
            )}
            <RecommendationPanel
              recommendation={recommendation}
              isSpecPending={isSpecPending}
              specMarkdown={specMarkdown}
              specFailure={specFailure}
              copyFeedback={copyFeedback}
              onGenerateSpec={onGenerateSpec}
              onCopySpec={onCopySpec}
            />
          </>
        ) : (
          <EmptyState message="추천 미생성 — 이 run에 대한 추천이 없습니다 (평가 없음·FAILED run 시 생성되지 않는 정직 상태입니다)." />
        )}
      </section>
    </main>
  )
}