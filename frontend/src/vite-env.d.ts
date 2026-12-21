/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Backend API base URL (FastAPI). Defined in frontend/.env — see frontend/.env.example. */
  readonly VITE_API_BASE_URL?: string
}