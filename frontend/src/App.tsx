/**
 * App shell (Phase 7-4, ruling R-F3; Phase 7-5/7-6 route wiring): owns the
 * route table (7 screens + catch-all) and the global layout (nav +
 * <Outlet/>). The repositories list moved from `/` to `/repositories`
 * (Repository Explorer); Dashboard and Repository Detail landed in P7-5;
 * Evaluation Review and Evidence Explorer landed in P7-6. The remaining
 * Phase 7 screen (P7-7: Decision History) renders the shared PlaceholderPage
 * with an honest pending note until its wave.
 * The nav carries only the three global links (대시보드/저장소/설정) —
 * run-scoped routes are reached through their parent screens (P7-5+), so
 * no dead links are invented. Placeholder titles are the
 * DEVELOPMENT_PLAN Phase 7 screen names; nav labels are Korean per the
 * ruling.
 */
import { NavLink, Outlet, Route, Routes } from 'react-router'
import DashboardPage from './pages/DashboardPage.tsx'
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
        <Route
          path="/repositories/:repositoryId/decisions"
          element={<PlaceholderPage title="Decision History" />}
        />
        <Route path="/analysis-runs/:runId/evaluation" element={<EvaluationReviewPage />} />
        <Route path="/analysis-runs/:runId/evidence" element={<EvidenceExplorerPage />} />
        <Route path="/settings" element={<SettingsPage />} />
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