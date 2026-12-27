# Project Context

## 1. Project identity

- **Name:** RepoLens (Repository Intelligence)
- **One-line description:** A local-first AI tool that analyzes multiple Git repositories and explains their technical characteristics, implementation completeness, maintenance value, and portfolio value with evidence, helping decide what to keep, improve, archive, or delete.
- **Current phase:** Implementation — design documents are placed and internally consistent; Phase 0 (project foundation) is complete and verified (QA APPROVED + CI first run green, 2026-12-21); Phase 1 (GitHub Repository Discovery) is in progress per `docs/DEVELOPMENT_PLAN.md`.
- **Primary owner:** The product owner (repository user) reviews and approves; implementation is done by a local AI coding agent following `docs/DEVELOPMENT_PLAN.md` and the RepoLens rules in `AGENTS.md`.

## 2. Goal and users

- **Problem being solved:** Developers accumulate many experimental, unfinished, duplicate, and real-use repositories over time and struggle to judge which to publish as portfolio, which to keep or archive, what is worth improving, which projects overlap, and what technologies and structures each repository actually uses. RepoLens collects the facts and evidence needed for these judgments and presents AI interpretation in a human-reviewable form.
- **Intended users/operators:** Developers with multiple repositories on a personal GitHub account; developers organizing personal projects and portfolios; developers managing many repositories who want to map their technology stack and project relationships. Single user, local application.
- **Expected outcome:** Evidence-backed analysis and recommendations (classification: `PIN_CANDIDATE` / `KEEP` / `IMPROVE` / `ARCHIVE_CANDIDATE` / `DELETE_CANDIDATE` / `NEEDS_REVIEW`) plus user decision history and improvement spec sheets, with the user making all final decisions. See the 10 MVP success criteria in `docs/PRD.md` §5.

## 3. Scope

### In scope

MVP core is Phase 0–6 of `docs/DEVELOPMENT_PLAN.md`, followed by product UI (Phase 7), comparison (Phase 8), and stabilization/open-source preparation (Phase 9):

- GitHub repository discovery and metadata collection (PAT-based, pagination, public/private distinction)
- Managed local workspace: clone/update only user-selected repositories
- Deterministic static analysis (structure, language share, manifests, docs, tests, CI, Git history) with `PRESENT`/`ABSENT`/`UNKNOWN`/`NOT_APPLICABLE` semantics
- Evidence ledger linking every major claim to verifiable sources
- LLM evaluation with strict schema validation and Evidence ID reference validation
- Recommendation classification, confidence separate from score, user decision history
- Repository comparison with evidence (tech stack, dependencies, structure, purpose)
- Dashboard-first product UI (desktop-first; not a chatbot)
- Improvement task spec sheets generated as Markdown

Note: the dashboard (PRD FR-09; README initial development scope) and the repository-comparison criterion (PRD §5 #8) are delivered in Phase 7–8; in `docs/DEVELOPMENT_PLAN.md`, 'core MVP' refers to Phase 0–6.

### Out of scope

- Automatic code modification or execution; code-modification agents, Sandbox, autonomous coding
- Automatic repository deletion or archiving
- Security certification or guarantees; security audit features
- Chatbot main UI (natural-language queries at most a later auxiliary feature)
- General-purpose development agent platform; multi-agent features
- GitHub write operations in the MVP
- Model retraining from user decisions in the MVP

## 4. Constraints

- **Technology decisions:** Recommended stack per `docs/ARCHITECTURE.md` §3 — Backend: Python, FastAPI, Pydantic, SQLAlchemy 2.x, Alembic, pytest; Frontend: React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query; Storage: SQLite plus a dedicated local workspace; GitHub: REST API with PAT; Git: CLI executed via subprocess argument arrays (never `shell=True`); LLM: OpenAI-compatible Chat Completions adapter with a local endpoint as the default example. Exact versions are pinned in Phase 0 via lockfiles.
- **Runtime/platform:** Local-first, single-user, desktop-first; modular monolith (no microservices, message brokers, or Kubernetes).
- **Performance/reliability:** Bulk analysis runs as asynchronous background jobs with DB-stored state; per-step persistence avoids full re-runs; analyzer/prompt/schema versions recorded per AnalysisRun for reproducibility.
- **Security/privacy:** GitHub tokens kept in environment variables or OS secure storage and never logged; private source code is not transmitted to external LLM endpoints unless the user explicitly enables it; repository content is treated as untrusted data; path traversal and symlink escape are defended; repository scripts and binaries are never executed.
- **Budget/time constraints:** Not specified in the design documents; work proceeds one Phase at a time per `docs/DEVELOPMENT_PLAN.md` (Phase 0–9; Phase 0–6 is the core MVP).
- **Compatibility constraints:** LLM provider and inference server must be swappable (no dependence on proprietary engine features); future extension (e.g., an improvement agent or Sandbox) must reuse the current analysis engine and Evidence model without rewriting core domain logic.

## 5. Acceptance expectations

A change is acceptable when:
- It satisfies the task's explicit acceptance criteria.
- Relevant automated checks have been run and reported.
- Documentation is updated when behavior or operation changes.
- Known limitations and follow-up work are disclosed.

## 6. Project-specific references

- Architecture: `docs/ARCHITECTURE.md`
- Requirements: `docs/PRD.md`
- Design references: `docs/DATA_MODEL.md`, `docs/DEVELOPMENT_PLAN.md`, `prompts/IMPLEMENTATION_WORKFLOW.md`, RepoLens rules in `AGENTS.md`
- External systems: GitHub REST API (PAT authentication), OpenAI-compatible LLM endpoint (local by default), Git CLI

## 7. Decisions

Record durable decisions here or link to a dedicated decision log. Do not use chat history as the only record.

| Date | Decision | Rationale | Owner |
|---|---|---|---|
| 2026-12-21 | AGENTS.md layer separation: keep all Orca orchestration rules; integrate RepoLens product rules as new sections; state precedence (orchestration format follows `.orca/`, task content follows RepoLens rules) | The repository runs on Orca dispatch while the ZIP design documents assume a single local coding agent + product owner; layer separation preserves both with minimal change (placement plan §3.1) | Coordinator |
| 2026-12-21 | README.md merge approach: preserve template operating sections, add a RepoLens identity section at top, update the Repository map tree | Wholesale replacement would lose Orca template operating docs (placement plan §3.2; executed by the parallel README worker) | Coordinator |
| 2026-12-21 | .gitignore merge approach: append-only — preserve all existing rules (especially `.orca/local|cache|tmp/`, `.env`, `!.env.example`); add ZIP patterns as a new commented group after de-duplication | The ZIP .gitignore lacks Orca runtime ignores; replacing would break state isolation (placement plan §3.3; executed by the parallel README/.gitignore worker) | Coordinator |
| 2026-12-21 | `repository-intelligence-project.zip` handling deferred to the user: commit vs delete after extraction is a user decision; workers do not commit, move, or delete it | User file outside worker scope (placement plan §4) | User (via Coordinator) |
| 2026-12-27 | Phase 0 closed as verified: QA APPROVED (`.orca/state/reports/task_e6f4570e785e-qa.md`), checkpoint push (16 commits, `96d318e..ab67814`), CI first run green (20/20 steps) | All Phase 0 completion criteria re-executed with captured evidence; user-authorized push | Coordinator |
| 2026-12-27 | N1 schema mappings and observations O-A–O-E (P0-A report) deferred to the phases that implement the affected entities; no design-document edits now | User delegated disposition (2026-12-27); the items are detail-level gaps, not contradictions — resolving them at implementation time avoids speculative schema changes | Coordinator (user-delegated) |
| 2026-12-27 | Keep httpx==0.29.0 for the Phase 1 GitHub client and tests; httpx2 migration re-evaluated in Phase 2 | The Starlette testclient deprecation warning is cosmetic; Phase 1 introduces real HTTP client usage — decide again when clone/fetch infrastructure lands | Coordinator (user-delegated) |
| 2026-12-27 | alembic artifacts stay under ruff coverage (manual cleanup convention); ruff default ruleset kept | P0-6 established both; no configuration change needed | Coordinator (user-delegated) |

### 7.1 Phase 0 stack decisions (2026-12-21)

Durable stack decisions confirmed before Phase 0 implementation starts. Corresponds to `docs/DEVELOPMENT_PLAN.md` Phase 0 tasks 2–3. Full version matrix and compatibility evidence: `.orca/state/reports/task_109e9dc86b0f-architect.md` (surveyed 2026-12-21).

1. **Python 3.13.5** — the venv is created explicitly with `py -3.13 -m venv .venv`; the PATH `python` (3.11.9) is not used.
2. **Node 26 LTS** — upgrade to 26.15.1 (user-confirmed 2026-12-21; the actual upgrade is executed by separate task P0-B).
3. **React Router 8.5.5** — its `engines node >=22.22.0` requirement is satisfied by Node 26 (user-confirmed 2026-12-21).
4. **Package managers** — backend: pip + venv; frontend: npm (bundled with Node).
5. **Backend lint/format** — ruff 0.17.8.
6. **Frontend test runner** — vitest.
7. **Repository structure** — single repository with a two-package `backend/` + `frontend/` layout.
8. **pytest 9.x ecosystem compatibility check** — deferred to the P0-6 execution point.
9. **TypeScript version** — deferred to the P0-4 scaffolding point (survey matrix baseline: TypeScript 7.1.2 stable).

**Lockfile strategy** (Coordinator convention): backend pins exact versions in `pyproject.toml`; frontend commits `package-lock.json`.

### 7.2 Phase 1 integration decisions (2026-12-27)

Coordinator decisions for GitHub Repository Discovery (user delegated autonomous progress on 2026-12-27). Recorded before implementation so task specs and code share one contract.

1. **API routes**: `GET /repositories` (list) and `POST /repositories/sync` (trigger discovery) — no `/api` prefix, consistent with the existing `/health`. Response shapes and error codes are pinned identically in the P1-3 and P1-4 task specs (single mirrored contract).
2. **RepositoryOut fields**: DATA_MODEL `Repository` fields minus `local_path` (internal, Phase 2); timestamps as ISO 8601 strings.
3. **Sync execution**: synchronous request-scoped execution (no queue) — MVP scale is a single account listing; ARCHITECTURE §8 background jobs arrive with Phase 2 clone operations.
4. **CORS**: allow `http://localhost:5173` and `http://127.0.0.1:5173` (dev only), no credentials — required for the Phase 1 UI to call the local API.
5. **Selection semantics**: the Phase 1 UI keeps selection client-side only; persistence starts in Phase 2 (DATA_MODEL has no `selected` field).
6. **Error mapping**: GitHub auth/permission → 401 `AUTH_FAILED`; rate limit → 429 `RATE_LIMITED` (+ `retry_after`); network/5xx → 502 `GITHUB_UNREACHABLE`; empty `GITHUB_TOKEN` → 401 with a not-configured message. Tokens never appear in responses or logs.
7. **Testing strategy**: fixture JSON + httpx `MockTransport` (no new dependencies); a real-account run is pending until the user sets `GITHUB_TOKEN` in `.env` — the completion criterion "collect the repository list from the real account" stays open until then.
8. **GitHub endpoint**: `GET https://api.github.com/user/repos` with `per_page=100` and stable `sort=full_name` pagination; the `private` boolean maps to `visibility` (`true` → `PRIVATE`, otherwise `PUBLIC`).
