/**
 * React Query hook for the Flow D improvement-spec generation mutation
 * (Phase 7-7, ruling R-X2) — POST /analysis-runs/{runId}/improvement-spec.
 *
 * The generation is a pure server-side combination (no side effect — the
 * P7-2 R-E2.3 lineage), so the mutation carries NO query invalidation: the
 * result markdown is displayed for the user to copy to an external coding
 * Agent (Flow D step 3 — RepoLens itself does not modify code, step 4; the
 * screen displays/copies only). The options factory is exported for
 * DOM-free `MutationObserver` tests (the useEvidenceExplorer.ts
 * convention).
 *
 * Contract discipline (api/evaluation.ts — do not drift): every refusal
 * (missing recommendation / non-IMPROVE / empty evaluations / no targets)
 * rejects with the single fixed 409 message verbatim ("improvement spec
 * cannot be generated for this run" — the internal cause is never
 * reflected; a single fixed message forbids inventing refusal-reason
 * distinctions, so the view's guidance points at the recommendation state
 * only). An unknown/malformed run rejects with the opaque 404.
 */
import { useMutation } from '@tanstack/react-query'
import { postImprovementSpec } from '../api/evaluation.ts'

/**
 * Mutation options for POST /analysis-runs/{runId}/improvement-spec — the
 * bodyless generate-only request; the success result carries the FR-11
 * markdown for the display/copy surface.
 */
export function specMutationOptions(runId: string) {
  return {
    mutationFn: () => postImprovementSpec(runId),
  }
}

/**
 * POST /analysis-runs/{runId}/improvement-spec mutation (Flow D); the page
 * owns the copy-feedback state (the clipboard wiring —
 * `navigator.clipboard.writeText` with an unsupported-environment fallback —
 * is the page's per R-X2).
 */
export function useImprovementSpec(runId: string) {
  return useMutation(specMutationOptions(runId))
}