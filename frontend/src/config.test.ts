// Phase 0 smoke test (P0-6): verifies the config module resolves the API base
// URL. Minimal by design - feature-level tests land with later phases.
//
// The stub + resetModules + dynamic import re-evaluates src/config.ts with
// VITE_API_BASE_URL removed, exercising the `??` fallback branch. In CI
// (no .env committed - it is gitignored) the variable is already unset, so
// the assertion holds deterministically in both environments.
import { describe, expect, it, vi } from 'vitest'

describe('api config', () => {
  it('falls back to the local backend URL when VITE_API_BASE_URL is unset', async () => {
    vi.stubEnv('VITE_API_BASE_URL', undefined)
    vi.resetModules()
    const { apiBaseUrl } = await import('./config')

    expect(apiBaseUrl).toBe('http://127.0.0.1:8000')

    vi.unstubAllEnvs()
  })
})