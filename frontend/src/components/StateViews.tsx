/**
 * Shared state components (Phase 7-4, ruling R-F4) — loading / empty /
 * error presentation for every screen, inheriting the a11y and styling
 * conventions of `RepositoriesView` (`aria-busy="true"` + `animate-pulse`
 * skeleton, `role="alert"` error box with a retry control, dashed empty
 * box). Presentation-only: no data fetching, no routing — screens compose
 * these with their own state (the Settings screen is the first consumer;
 * P7-5+ screens reuse them).
 */

/**
 * Loading skeleton — placeholder rows while the query is pending.
 * `count` defaults to the 3-row RepositoriesView skeleton shape.
 */
export function LoadingState({ count = 3 }: { count?: number }) {
  return (
    <div className="mt-4 space-y-2" aria-busy="true">
      {Array.from({ length: count }, (_, i) => (
        <div key={i} className="h-10 animate-pulse rounded bg-gray-100" />
      ))}
    </div>
  )
}

/** Empty state — dashed box with screen-specific guidance text. */
export function EmptyState({ message }: { message: string }) {
  return (
    <div className="mt-4 rounded border border-dashed border-gray-300 p-6 text-center text-sm text-gray-500">
      {message}
    </div>
  )
}

/**
 * Error state — `role="alert"` box with the composed message and a retry
 * control (the RepositoriesView convention: retry re-runs the failed
 * query, it is not a new selection).
 */
export function ErrorState({
  message,
  onRetry,
  retryLabel = '다시 시도',
}: {
  message: string
  onRetry: () => void
  retryLabel?: string
}) {
  return (
    <div role="alert" className="mt-4 rounded border border-red-200 bg-red-50 p-4 text-sm">
      <p className="text-red-800">{message}</p>
      <button
        type="button"
        onClick={onRetry}
        className="mt-2 rounded bg-red-700 px-3 py-1.5 text-white hover:bg-red-800"
      >
        {retryLabel}
      </button>
    </div>
  )
}