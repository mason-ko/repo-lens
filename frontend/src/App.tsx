/**
 * App shell (Phase 7-4, ruling R-F3; Phase 7-5/7-6/7-7 route wiring;
 * Phase 8-6 Comparison route): owns the route table (8 screens +
 * catch-all) and the global layout (nav + <Outlet/>). The repositories
 * list moved from `/` to `/repositories` (Repository Explorer); Dashboard
 * and Repository Detail landed in P7-5; Evaluation Review and Evidence
 * Explorer landed in P7-6; Decision History landed in P7-7 — all seven
 * Phase 7 screens (DEVELOPMENT_PLAN :180-186) are real; Comparison landed
 * in P8-6 (Flow C, the eighth screen — a global-level surface per
 * ARCHITECTURE §9, not a Repository Detail sub-screen), and the shared
 * PlaceholderPage now serves only the 404 catch-all.
 * The nav carries the four global links (대시보드/저장소/설정/비교) —
 * the repository/run-scoped routes live outside the global nav (no dead
 * links are invented). Nav labels are Korean per the ruling; the 비교
 * label is the Korean rendering of the ARCHITECTURE "Comparisons"
 * vocabulary (worker decision, recorded in the Phase 8-6 report).
 */
import { NavLink, Outlet, Route, Routes } from 'react-router'
import ComparisonPage from './pages/ComparisonPage.tsx'
import DashboardPage from './pages/DashboardPage.tsx'
import DecisionHistoryPage from './pages/DecisionHistoryPage.tsx'
import EvaluationReviewPage from './pages/EvaluationReviewPage.tsx'
import EvidenceExplorerPage from './pages/EvidenceExplorerPage.tsx'
import RepositoriesPage from './pages/RepositoriesPage.tsx'
import RepositoryDetailPage from './pages/RepositoryDetailPage.tsx'
import SettingsPage from './pages/SettingsPage.tsx'
import { PlaceholderPage } from './pages/PlaceholderPage.tsx'

const NAV_LINKS = [
  { to: '/', label: '대시보드' },
  { to: '/repositories', label: '저장소' },
  { to: '/settings', label: '설정' },
  { to: '/comparisons', label: '비교' },
] as const

function navLinkClass({ isActive }: { isActive: boolean }): string {
  return `rounded px-3 py-1.5 text-sm font-medium ${
    isActive ? 'bg-gray-100 text-gray-900' : 'text-gray-500 hover:bg-gray-50 hover:text-gray-700'
  }`
}

function AppShell() {
  return (
    <div className="min-h-screen bg-white">
      <nav className="border-b border-gray-200" aria-label="주요 메뉴">
        <div className="mx-auto flex max-w-4xl gap-1 px-8 py-3">
          {NAV_LINKS.map((link) => (
            <NavLink key={link.to} to={link.to} className={navLinkClass}>
              {link.label}
            </NavLink>
          ))}
        </div>
      </nav>
      <Outlet />
    </div>
  )
}

function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/repositories" element={<RepositoriesPage />} />
        <Route path="/repositories/:repositoryId" element={<RepositoryDetailPage />} />
        <Route path="/repositories/:repositoryId/decisions" element={<DecisionHistoryPage />} />
        <Route path="/analysis-runs/:runId/evaluation" element={<EvaluationReviewPage />} />
        <Route path="/analysis-runs/:runId/evidence" element={<EvidenceExplorerPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/comparisons" element={<ComparisonPage />} />
        <Route
          path="*"
          element={
            <PlaceholderPage
              title="페이지를 찾을 수 없습니다"
              note="존재하지 않는 경로입니다 — 대시보드 또는 저장소 목록에서 다시 시작하세요."
            />
          }
        />
      </Route>
    </Routes>
  )
}

export default App