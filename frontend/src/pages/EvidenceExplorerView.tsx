/**
 * Presentational evidence explorer view (Phase 7-6, ruling R-E3/R-E4).
 *
 * The evidence ledger's read surface for one analysis run: category /
 * source_type / validity badges (wire vocabulary), source_path (mono),
 * the full observation, the excerpt (mono block — row omitted when null),
 * locator_json (pretty mono), the truncated content_hash (full value in
 * the title attribute), collected_at, and a per-row 재검사 (validate)
 * control whose successful outcome renders as the honest `role="status"`
 * summary line (evidence_id + validity_status + reason verbatim — the
 * P7-5 W-9 trigger-summary convention; every re-check failure mode is a
 * deterministic 200 outcome server-side, so only request-level failures
 * take the alert path).
 *
 * Highlight (R-E4): the `?evidence={id}` parameter marks the matching row
 * (ring + "인용됨" badge) with a one-line notice; a parameter that matches
 * nothing renders an honest not-found note (page limit / other run
 * possible — no negative assertion). No parameter renders the plain list.
 *
 * Safety: observation/excerpt are repository content — untrusted data
 * rendered as plain React text only (`dangerouslySetInnerHTML` forbidden,
 * the P7-5 value-escape pin discipline). Props-driven; StateViews carry
 * the loading/empty/error presentation.
 */
import type { ReactNode } from 'react'
import type {
  EvidenceListResponse,
  EvidenceOut,
  EvidenceValidateResponse,
} from '../api/evidence.ts'
import { EmptyState, ErrorState, LoadingState } from '../components/StateViews.tsx'
import { formatDate } from './repositoriesHelpers.ts'
import {
  categoryBadge,
  formatLocatorJson,
  formatValidateSummary,
  sourceTypeBadge,
  truncateContentHash,
  validityBadge,
} from './evidenceExplorerHelpers.ts'

const GENERIC_VALIDATE_FAILURE = '재검사 요청 중 알 수 없는 오류가 발생했습니다.'

export interface EvidenceExplorerViewProps {
  /** Route param — shown as the run reference in the header. */
  runId: string
  /** Evidence list query in flight (no data yet). */
  isLoading: boolean
  /** Evidence list query error (null when none). */
  error: Error | null
  /** Evidence list data (null while loading or failed). */
  evidence: EvidenceListResponse | null
  /** Retry the failed evidence list query. */
  onRetry: () => void
  /** The `?evidence={id}` highlight parameter (null when absent). */
  highlightEvidenceId: string | null
  /** Validate mutation in flight (all row buttons disabled). */
  isValidatePending: boolean
  /** Last successful validate envelope (null when never validated here). */
  validateResult: EvidenceValidateResponse | null
  /** Last validate failure (request level — the ApiRequestError path). */
  validateFailure: unknown
  /** Fire the validate re-check for one evidence row. */
  onValidate: (evidenceId: string) => void
}

function FieldRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-start gap-3">
      <dt className="w-32 shrink-0 font-mono text-xs text-gray-500">{label}</dt>
      <dd className="min-w-0 flex-1 text-sm text-gray-700">{children}</dd>
    </div>
  )
}

/**
 * One evidence row. Repository content (observation/excerpt) renders as
 * plain text — React escapes by default; no HTML injection path exists.
 */
function EvidenceRow({
  item,
  isHighlighted,
  isValidatePending,
  onValidate,
}: {
  item: EvidenceOut
  isHighlighted: boolean
  isValidatePending: boolean
  onValidate: (evidenceId: string) => void
}) {
  const category = categoryBadge(item.category)
  const sourceType = sourceTypeBadge(item.source_type)
  const validity = validityBadge(item.validity_status)
  return (
    <article
      aria-label={`Evidence ${item.id}`}
      className={`mt-4 rounded border p-4 ${
        isHighlighted ? 'border-blue-300 ring-2 ring-blue-200' : 'border-gray-200'
      }`}
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${category.styles}`}>
          {category.label}
        </span>
        <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${sourceType.styles}`}>
          {sourceType.label}
        </span>
        <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${validity.styles}`}>
          {validity.label}
        </span>
        {isHighlighted && (
          <span className="inline-block rounded bg-blue-100 px-2 py-0.5 text-xs font-medium text-blue-800">
            인용됨
          </span>
        )}
        <span className="text-xs text-gray-500">{formatDate(item.collected_at)}</span>
        <button
          type="button"
          onClick={() => onValidate(item.id)}
          disabled={isValidatePending}
          className="ml-auto rounded border border-gray-300 bg-white px-2 py-1 text-xs font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
        >
          재검사
        </button>
      </div>

      <dl className="mt-3 space-y-2">
        <FieldRow label="source_path">
          <span className="break-all font-mono text-xs text-gray-700">
            {item.source_path ?? '—'}
          </span>
        </FieldRow>
        <FieldRow label="observation">{item.observation}</FieldRow>
        {item.excerpt !== null && (
          <FieldRow label="excerpt">
            <pre className="mt-0.5 overflow-x-auto rounded bg-gray-50 p-2 font-mono text-xs text-gray-700">
              {item.excerpt}
            </pre>
          </FieldRow>
        )}
        <FieldRow label="locator_json">
          <pre className="mt-0.5 overflow-x-auto rounded bg-gray-50 p-2 font-mono text-xs text-gray-700">
            {formatLocatorJson(item.locator_json)}
          </pre>
        </FieldRow>
        <FieldRow label="content_hash">
          {item.content_hash !== null ? (
            <span className="break-all font-mono text-xs text-gray-700" title={item.content_hash}>
              {truncateContentHash(item.content_hash)}
            </span>
          ) : (
            <span className="font-mono text-xs text-gray-700">—</span>
          )}
        </FieldRow>
      </dl>
    </article>
  )
}

export function EvidenceExplorerView({
  runId,
  isLoading,
  error,
  evidence,
  onRetry,
  highlightEvidenceId,
  isValidatePending,
  validateResult,
  validateFailure,
  onValidate,
}: EvidenceExplorerViewProps) {
  const highlighted =
    highlightEvidenceId !== null && evidence !== null
      ? (evidence.items.find((item) => item.id === highlightEvidenceId) ?? null)
      : null
  const highlightMissed =
    highlightEvidenceId !== null && evidence !== null && highlighted === null

  return (
    <main className="mx-auto max-w-4xl p-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Evidence Explorer</h1>
        <p className="mt-1 break-all text-sm text-gray-600">
          분석 run {runId} — Evidence 원장 (관찰·출처·유효성 재검사).
        </p>
      </header>

      <section className="mt-6">
        <h2 className="text-lg font-semibold">Evidence 목록</h2>

        {validateResult !== null && (
          <p role="status" className="mt-2 break-all text-sm text-gray-600">
            {formatValidateSummary(validateResult)}
          </p>
        )}
        {validateFailure !== null && (
          <p role="alert" className="mt-2 text-sm text-red-700">
            {validateFailure instanceof Error ? validateFailure.message : GENERIC_VALIDATE_FAILURE}
          </p>
        )}

        {/* R-E4 honest not-found note — a loaded list (or the empty state)
            without the highlighted id; never a negative assertion about the
            evidence itself (page limit / other run possible). */}
        {highlightMissed && (
          <p className="mt-2 text-sm text-gray-600">
            이 run 목록에서 해당 Evidence를 찾지 못했습니다 — 페이지 한도/다른 run 가능
          </p>
        )}

        {error !== null && evidence === null ? (
          <ErrorState
            message={`Evidence 목록을 불러오지 못했습니다: ${error.message}`}
            onRetry={onRetry}
          />
        ) : isLoading && evidence === null ? (
          <LoadingState />
        ) : evidence !== null && evidence.items.length > 0 ? (
          <>
            {error !== null && (
              <p role="alert" className="mt-2 text-sm text-red-700">
                Evidence 목록 갱신 실패: {error.message} — 표시된 데이터는 이전 조회 결과입니다.
              </p>
            )}
            {highlighted !== null && (
              <p className="mt-2 text-sm text-gray-600">평가에서 인용된 Evidence입니다</p>
            )}
            {evidence.items.map((item) => (
              <EvidenceRow
                key={item.id}
                item={item}
                isHighlighted={highlighted !== null && highlighted.id === item.id}
                isValidatePending={isValidatePending}
                onValidate={onValidate}
              />
            ))}
          </>
        ) : evidence !== null ? (
          <EmptyState message="이 run의 Evidence 없음 — run 상태와 수집 사실은 Detail 허브에서 확인하세요." />
        ) : null}
      </section>
    </main>
  )
}