/**
 * Pure helpers for the Comparison screen (Phase 8-6, Flow C).
 *
 * Display-vocabulary discipline (worker decision, recorded in the task
 * report): the relation-type and skip-reason badges carry a Korean display
 * label AND the wire code value verbatim side by side — the code is never
 * translated away (the contract vocabulary stays observable). POSSIBLE_
 * DUPLICATE's display label is the POSSIBILITY vocabulary "중복 가능성" —
 * never the assertive "중복" (FR-08 :141-147: the UI must not strengthen a
 * derived possibility row into a duplicate judgment; the derivation rules
 * are enforced server-side in P8-2/P8-4 and pass through here unchanged).
 *
 * The similarity-score badge carries the 보류 discipline (the P7-6
 * scoreBadge convention): a null score renders "보류", never 0 (DATA_MODEL
 * :102/:147 — a zero is a real score, a null is unevaluated). The skip
 * reason codes pass through verbatim with a display label for the five
 * pinned codes; an unpinned code renders verbatim (no vocabulary invented
 * in the UI).
 *
 * `describeComparisonError` maps the trigger failure the way
 * `describeTriggerError` maps the re-evaluation failure (the fixed-message
 * verbatim + guidance-kind convention); the fixed messages themselves are
 * NEVER translated or reworded (R-86.4 — the Korean guidance is an added
 * line, the backend message stays verbatim). Kept separate from the view
 * for DOM-free unit testing (convention).
 */
import type { ComparisonTriggerResponse, RelationType } from '../api/comparison.ts'
import { ApiRequestError } from '../api/http.ts'

/** Badge presentation for one wire-vocabulary token (display label + verbatim code + classes). */
export interface ComparisonBadge {
  /** Korean display label (the wire code stays visible beside it). */
  label: string
  /** the wire code value verbatim — never translated away. */
  code: string
  /** Tailwind badge classes (color per family). */
  styles: string
}

/**
 * Relation-type badge — the 4-value wire vocabulary (the backend
 * `RelationTypeLiteral` mirror). The three similarity dimensions share the
 * blue family (the sourceTypeBadge precedent — labels disambiguate);
 * POSSIBLE_DUPLICATE carries the amber caution family (a possibility
 * needing review — the label is "중복 가능성", never the assertive
 * "중복").
 */
export function relationTypeBadge(relationType: RelationType): ComparisonBadge {
  switch (relationType) {
    case 'TECH_STACK_SIMILARITY':
      return { label: '기술 스택 유사성', code: relationType, styles: 'bg-blue-100 text-blue-800' }
    case 'STRUCTURE_SIMILARITY':
      return { label: '구조 유사성', code: relationType, styles: 'bg-blue-100 text-blue-800' }
    case 'PURPOSE_SIMILARITY':
      return { label: '목적 유사성', code: relationType, styles: 'bg-blue-100 text-blue-800' }
    case 'POSSIBLE_DUPLICATE':
      return { label: '중복 가능성', code: relationType, styles: 'bg-amber-100 text-amber-800' }
  }
}

/**
 * Skip-reason display label for the five pinned reason codes (the
 * app-layer vocabulary — `no_present_facts` / `no_citable_evidence` /
 * `unparseable_values` / `no_usable_signals` / `deferred_judgement`). An
 * unpinned code renders VERBATIM (the reason is a plain string on the
 * wire; no vocabulary is invented in the UI).
 */
export function skipReasonLabel(reason: string): string {
  switch (reason) {
    case 'no_present_facts':
      return '수집된 사실 없음'
    case 'no_citable_evidence':
      return '인용 가능한 근거 없음'
    case 'unparseable_values':
      return '값 해석 불가'
    case 'no_usable_signals':
      return '사용 가능한 신호 없음'
    case 'deferred_judgement':
      return '판정 보류'
    default:
      return reason
  }
}

/** Badge presentation for the similarity score (label + Tailwind classes). */
export interface SimilarityBadge {
  label: string
  styles: string
}

/**
 * Similarity-score badge: a scored row shows the int verbatim; a null
 * score shows the "보류" vocabulary — never 0 (the P7-6 scoreBadge
 * convention 계승; a zero is a real score, a null is unevaluated).
 */
export function similarityScoreBadge(score: number | null): SimilarityBadge {
  if (score === null) {
    return { label: '보류', styles: 'bg-gray-100 text-gray-700' }
  }
  return { label: String(score), styles: 'bg-blue-100 text-blue-800' }
}

/**
 * The honest post-trigger summary line (the formatTriggerSummary /
 * formatCloneSummary convention): relation-row count + deferred-dimension
 * count. Zero rows + non-empty skips reads as the honest deferral state
 * (completion criterion 4), not a failure.
 */
export function formatComparisonSummary(result: ComparisonTriggerResponse): string {
  return `비교 완료 — 관계 ${result.relations.length}건 · 보류 ${result.skips.length}건`
}

/** How the comparison trigger failure should be presented (guidance branch selector). */
export type ComparisonFailureKind =
  | 'gate'
  | 'conflict'
  | 'edge'
  | 'repository'
  | 'incomplete'
  | 'network'
  | 'other'

/** Presentable trigger failure: the verbatim backend message + guidance kind. */
export interface ComparisonFailureDisplay {
  message: string
  kind: ComparisonFailureKind
}

const GENERIC_COMPARISON_FAILURE = '비교 트리거 중 알 수 없는 오류가 발생했습니다.'

/**
 * The fixed refusal messages (the P8-5 route contract — verbatim pinned
 * vocabulary; the 409 branch matches on them because the gate and the
 * conflict refusals share status 409 and the contract carries no error
 * codes). The messages are displayed VERBATIM — never translated or
 * reworded (R-86.4); the Korean guidance lines are added beside them.
 */
const MSG_LLM_DISABLED = 'comparison requires llm evaluation to be enabled'
const MSG_LLM_MODEL_UNSET = 'comparison requires llm model to be configured'
const MSG_CONFLICT = 'comparison already exists for the selected repositories'

/**
 * Map a comparison trigger failure to its presentation (R-86.4):
 * - NETWORK_ERROR (status 0) → kind 'network': the http.ts connectivity
 *   message verbatim + the connection-check guidance family.
 * - 409 gate (the two LLM-config fixed messages) → kind 'gate': the
 *   message verbatim + Settings-screen diagnosis guidance (the
 *   RepositoryDetailView gate pattern).
 * - 409 conflict ("comparison already exists ...") → kind 'conflict': the
 *   message verbatim + the honest re-trigger guidance (a re-analysis
 *   creates new run ids → a new pair → no conflict; the route docstring
 *   vocabulary family).
 * - 422 edge (self pair / malformed uuid) → kind 'edge': the fixed
 *   message verbatim + the distinct-pair guidance (the UI pre-mirrors the
 *   edge; this path stays for any 422 that reaches the client).
 * - 404 → kind 'repository': "repository not found" verbatim + the
 *   selection-refresh guidance (the repository list may be stale).
 * - 502 → kind 'incomplete': "comparison did not complete" verbatim +
 *   the retry-safety note (the P8-4 atomicity ruling: zero rows persist
 *   on every failure, so retrying writes nothing twice).
 * - other statuses / non-ApiRequestError → kind 'other': the message
 *   verbatim (or the generic fallback), with NO invented guidance.
 */
export function describeComparisonError(error: unknown): ComparisonFailureDisplay {
  if (error instanceof ApiRequestError) {
    const message = error.message || GENERIC_COMPARISON_FAILURE
    if (error.code === 'NETWORK_ERROR' || error.status === 0) {
      return { message, kind: 'network' }
    }
    if (error.status === 409) {
      if (error.message === MSG_LLM_DISABLED || error.message === MSG_LLM_MODEL_UNSET) {
        return { message, kind: 'gate' }
      }
      if (error.message === MSG_CONFLICT) {
        return { message, kind: 'conflict' }
      }
      return { message, kind: 'other' }
    }
    if (error.status === 422) {
      return { message, kind: 'edge' }
    }
    if (error.status === 404) {
      return { message, kind: 'repository' }
    }
    if (error.status === 502) {
      return { message, kind: 'incomplete' }
    }
    return { message, kind: 'other' }
  }
  return { message: GENERIC_COMPARISON_FAILURE, kind: 'other' }
}