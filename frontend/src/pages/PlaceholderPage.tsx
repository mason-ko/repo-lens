/**
 * Shared placeholder page (Phase 7-4, ruling R-F3) — the Phase 7 screens
 * that land in later waves (P7-5~P7-7) render this until their wave.
 * The note states the pending status honestly; each route is replaced by
 * its screen component when that wave implements it. Also serves the
 * catch-all (404) route with its own title/note.
 */
export interface PlaceholderPageProps {
  /** Screen name (DEVELOPMENT_PLAN Phase 7 screen list). */
  title: string
  /** Honest status note — defaults to the pending-wave statement. */
  note?: string
}

export function PlaceholderPage({
  title,
  note = '후속 Phase 7 wave에서 구현 예정입니다.',
}: PlaceholderPageProps) {
  return (
    <main className="mx-auto max-w-4xl p-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        <p className="mt-1 text-sm text-gray-600">{note}</p>
      </header>
    </main>
  )
}