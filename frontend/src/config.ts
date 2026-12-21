/**
 * Frontend runtime configuration, read from Vite env (import.meta.env).
 * Values come from frontend/.env (see frontend/.env.example).
 * Phase 0 scaffold: the API client itself lands with Phase 1+ features.
 */
export const apiBaseUrl: string =
  import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'