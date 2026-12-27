/**
 * Presentational evaluation review view (Phase 7-6, ruling R-E2).
 *
 * The review surface (DEVELOPMENT_PLAN Phase 7 완료 조건 :199 "추천 근거를
 * UI에서 확인 가능"): the evaluation rows (criterion verbatim, score badge
 * with the 보류 discipline — null never renders as 0, confidence badge,
 * full reasoning, limitations/missing_information lists, evidence_ids as
 * Evidence Explorer links with the `?evidence=` highlight parameter) +
 * the recommendation panel (category/confidence badges, summary +
 * rationale, run reference — no spec generation/copy button; Flow D is
 * P7-7). Props-driven so the UI states are render-testable without a DOM;
 * the shared StateViews components carry the loading/empty/error
 * presentation.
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
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews.tsx'
import { formatDate } from './repositoriesHelpers.ts'
import {
  confidenceBadge,
  evidenceExplorerHref,
  recommendedCategoryBadge,
  scoreBadge,
} from './evaluationReviewHelpers.ts'

export interface EvaluationReviewViewProps {
  /** Route param — shown as the run reference in the header. */
  runId: string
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
 * text) + the analysis run reference. No spec generation/copy button
 * (Flow D is P7-7).
 */
function RecommendationPanel({ recommendation }: { recommendation: RecommendationOut }) {
  const category = recommendedCategoryBadge(recommendation.recommended_category)
  const confidence = confidenceBadge(recommendation.overall_confidence)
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
    </section>
  )
}

export function EvaluationReviewView({
  runId,
  isLoading,
  error,
  evaluations,
  onRetry,
  recommendationIsLoading,
  recommendationError,
  recommendation,
  onRetryRecommendation,
}: EvaluationReviewViewProps) {
  return (
    <main className="mx-auto max-w-4xl p-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Evaluation Review</h1>
        <p className="mt-1 break-all text-sm text-gray-600">
          분석 run {runId} — 평가 항목과 추천의 검토 표면.
        </p>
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
            <RecommendationPanel recommendation={recommendation} />
          </>
        ) : (
          <EmptyState message="추천 미생성 — 이 run에 대한 추천이 없습니다 (평가 없음·FAILED run 시 생성되지 않는 정직 상태입니다)." />
        )}
      </section>
    </main>
  )
}