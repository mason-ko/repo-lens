# Project Context

## 1. Project identity

- **Name:** RepoLens (Repository Intelligence)
- **One-line description:** A local-first AI tool that analyzes multiple Git repositories and explains their technical characteristics, implementation completeness, maintenance value, and portfolio value with evidence, helping decide what to keep, improve, archive, or delete.
- **Current phase:** Design — design documents (PRD, Architecture, Data Model, Development Plan) are placed and internally consistent; `docs/DEVELOPMENT_PLAN.md` Phase 0 has not started.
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
