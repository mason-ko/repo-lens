import { apiBaseUrl } from './config.ts'

function App() {
  return (
    <main className="mx-auto max-w-2xl p-8">
      <h1 className="text-2xl font-semibold tracking-tight">RepoLens</h1>
      <p className="mt-2 text-sm text-gray-600">
        Frontend scaffold (Phase 0). Product dashboard screens land in Phase 7.
      </p>
      <p className="mt-1 text-xs text-gray-500">
        API base URL: <code>{apiBaseUrl}</code>
      </p>
    </main>
  )
}

export default App