# Project Context

## 1. Project identity

- **Name:** RepoLens (Repository Intelligence)
- **One-line description:** A local-first AI tool that analyzes multiple Git repositories and explains their technical characteristics, implementation completeness, maintenance value, and portfolio value with evidence, helping decide what to keep, improve, archive, or delete.
- **Current phase:** Implementation — design documents are placed and internally consistent; Phase 0 (project foundation) is complete and verified (QA APPROVED + CI first run green, 2026-12-21); Phase 1 (GitHub Repository Discovery), Phase 2 (Local Repository Manager), Phase 3 (Static Analysis Engine), Phase 4 (Evidence Engine), and Phase 5 (LLM Adapter and Evaluation) are complete and verified (QA APPROVED + CI green for all, 2026-12-27); Phase 6 (Recommendation & Decision) is starting per `docs/DEVELOPMENT_PLAN.md`.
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

### 7.3 Phase 2 integration decisions (2026-12-27)

Coordinator decisions for the Local Repository Manager (user delegated autonomous progress on 2026-12-27). Recorded before implementation so task specs and code share one contract.

1. **Clone execution model**: synchronous batch request-scoped (`POST /repositories/clone`, 1–100 ids per request) — same precedent as §7.2 decision 3. The §8 job-state DB machinery (PENDING/RUNNING/SUCCEEDED/...) is deferred to the Phase 3 analysis pipeline, where step resumption on retry is a real need; this supersedes §7.2 decision 3's expectation that background jobs arrive with Phase 2 clone operations. Phase 2 task 5 ("store progress state and errors") is fulfilled by persisting `local_path` (success state) plus per-item error classification returned in the API response. **DATA_MODEL gap flagged for product-owner review**: no clone-job/error entity exists, so a persisted error history would require a new table — an architecture/scope decision that is deliberately not invented here.
2. **Workspace layout**: `workspace/<owner>/<name>` mirrors GitHub structure and avoids cross-owner collisions. Each segment is validated against `^[A-Za-z0-9._-]+$` with `.`/`..` rejected; the resolved real path must stay inside the workspace root (traversal and symlink-escape defense, ARCHITECTURE §10).
3. **Clone URL construction**: the URL is built from validated `full_name` segments (`https://github.com/<owner>/<name>.git`); the API-provided `clone_url` is never passed to git (untrusted-input defense). `default_branch` is validated with the same segment regex before being used as a git argument.
4. **Private-clone auth**: the token is passed to the subprocess via `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_0`/`GIT_CONFIG_VALUE_0` env vars (`http.extraheader`) — never in argv (visible in process listings), never persisted into `.git/config`, never logged. `GIT_TERMINAL_PROMPT=0` guarantees fail-fast instead of a credential prompt. `PRIVATE` + empty token → per-item `AUTH_FAILED` pre-check without subprocess (consistent with P1-2). `PUBLIC` clones run anonymously.
5. **Duplicate prevention and update**: `local_path` non-null and the directory exists → update (`git fetch --prune origin` then `git merge --ff-only origin/<default_branch>`); otherwise clone. Git's own existing-directory rejection maps to `PATH_CONFLICT`/`DIRECTORY_NOT_EMPTY`. Concurrent duplicate requests are tolerated at MVP scale (git's directory check prevents corruption); locking remains a carryover.
6. **local_path persistence**: store the workspace-relative POSIX path (`owner/name`) in the existing nullable column — portable across machines; resolve and re-validate on every use.
7. **Timeouts**: module constants — clone 300s, fetch/merge 120s (no new config keys; no infrastructure without demonstrated need). Timeout kills the process and yields a retryable per-item `TIMEOUT`.
8. **Retry semantics**: per-item `error.retryable` — `true` for `NETWORK`/`TIMEOUT`/`AUTH_FAILED` (after token setup); `false` for `GIT_NOT_FOUND`/`INVALID_NAME`/`PATH_CONFLICT`/`DIRECTORY_NOT_EMPTY`/`MERGE_DIVERGED`/`NOT_FOUND`. Retry = the user re-triggers the same idempotent endpoint (clone for missing, update for existing). No automatic retry queue.
9. **Selection persistence**: still client-side only — the clone flow (select → POST ids) needs no cross-reload persistence; refines §7.2 decision 5, deferral continues.
10. **httpx2 carryover**: keep `httpx==0.29.0` — Phase 2 infrastructure is the git CLI (subprocess), and the sole pytest warning originates from Starlette's TestClient (external constraint); re-evaluate when FastAPI/Starlette ships httpx2 support.
11. **GET /repositories contract unchanged** (16 fields): clone state is surfaced in clone responses and tracked client-side afterward; adding `local_path` to the list contract is deferred (would break the P1-4-pinned exact-field tests for marginal Phase 2 value).

Error-code enum (pinned in the P2-2/P2-3 specs): `NOT_FOUND`, `AUTH_FAILED`, `GIT_NOT_FOUND`, `TIMEOUT`, `NETWORK`, `PATH_CONFLICT`, `DIRECTORY_NOT_EMPTY`, `MERGE_DIVERGED`, `INVALID_NAME`, `UNKNOWN`. Batch semantics: unknown repository ids become per-item `FAILED`/`NOT_FOUND` (no request-level 404); the response is `{"results": [...], "succeeded": N, "failed": M}`.

### 7.4 Phase 3 integration decisions (2026-12-27)

Coordinator decisions for the Static Analysis Engine (user delegated autonomous progress on 2026-12-27). Recorded before implementation so task specs and code share one contract.

1. **Scope**: analysis engine (domain entities + migrations, infrastructure analyzers, application service, validation) — **no new API endpoints** (DEVELOPMENT_PLAN Phase 3 tasks 1–10 are all engine; the trigger API/UI arrives with Phase 7 — recorded carryover). Validation of "analyze at least 5 repositories" = 5+ synthetic fixture repositories in integration tests plus original-data cross-checks.
2. **Language support scope (baseline)**: Python + JavaScript + TypeScript first — extension-based language detection for these plus common data/config languages, and dependency parsing for `pyproject.toml`/`requirements.txt`/`setup.py` and `package.json`. Other ecosystems (go.mod, Cargo.toml, pom.xml, build.gradle, Gemfile, composer.json, *.csproj) get **existence-only manifest detection** with dependency facts marked `UNKNOWN` (honest non-collection, never `ABSENT`). The plan's note "decide scope from the ecosystems of actually held repositories" cannot run yet (GITHUB_TOKEN pending — no real repos visible); the baseline is recorded as revisable when real repos appear.
3. **Availability discipline (FR-03 + completion criterion)**: `ABSENT` = definitive non-existence after a completed scan; `UNKNOWN` = collection attempted but failed, blocked, out of scope, or truncated; `NOT_APPLICABLE` = not applicable to this repository (e.g. git facts for an empty repository). A collection failure is never mapped to `ABSENT`.
4. **Analysis limits (module constants — no config keys)**: content-read cap 1 MiB per file (larger files are counted in statistics but not parsed; related facts `UNKNOWN`), file-count cap 10,000 for the tree scan (cap hit → truncation recorded and affected statistics `UNKNOWN`), standard exclusion directories (`.git`, `node_modules`, `dist`, `build`, `venv`, `.venv`, `__pycache__`, `vendor`, `target`, `.next`, coverage/cache dirs), symlinks are not followed outside the repository root during traversal, binary files (NUL sniff or extension list) are counted but not content-parsed.
5. **Git history collection**: via the P2-1 runner (`run_git`, cwd = the local clone path), read-only commands only (`rev-parse HEAD`, current-branch query, `log --max-count=20` bounded output) — git history never executes repository code. HEAD sha feeds `AnalysisRun.commit_sha`.
6. **Execution model**: synchronous service call (Phase 1/2 precedent); `AnalysisRun.status` uses the §8 enum subset PENDING/RUNNING/SUCCEEDED/PARTIALLY_SUCCEEDED/FAILED (CANCELLED unused in MVP) with `error_summary` on failure/partial; re-trigger creates a new run (append-only history). Per-fact isolation: an analyzer exception yields an `UNKNOWN` fact plus a warning log and the run continues.
7. **Fact categories** (9): `structure`, `languages`, `manifest`, `dependencies`, `documentation`, `testing`, `ci`, `git`, `size`; unique constraint `(analysis_run_id, category, fact_key)` per DATA_MODEL.
8. **Version fields**: `analyzer_version` constant `1.0.0`; `evaluation_schema_version` placeholder `1` (consumed in Phase 5); `prompt_version`/`model_identifier` stay NULL until the evaluation phase.
9. **Repository source**: analysis consumes Phase 2 `local_path` clones inside the managed workspace (boundary discipline carries over); a repository without a local clone fails the run with an `error_summary` (no API error codes in this phase).
10. **Wave structure**: P3-1 domain+migrations ∥ P3-2 scanner core (tree/stats/languages/limits) → P3-3 detectors (manifest/deps/docs/tests/CI) + git history → P3-4 service orchestration + 5-fixture validation → P3-5 docs → P3-6 QA gate.
11. **AnalysisRun.commit_sha is nullable** (String 40, None allowed) — the run lifecycle (decision 6: PENDING at creation) precedes git-history collection (decision 5), and decision 9's no-local-clone failure path can never produce a HEAD sha; a sentinel value would fabricate a false fact. DATA_MODEL's field list implies non-nullable; this deviation is deliberate, raised by the P3-1 worker as a blocking question and ruled by the Coordinator on 2026-12-27. DATA_MODEL.md itself is not modified.

### 7.5 Phase 4 integration decisions (2026-12-27)

Coordinator decisions for the Evidence Engine (user delegated autonomous progress on 2026-12-27). Recorded before implementation so task specs and code share one contract.

1. **Scope**: Evidence Engine (DEVELOPMENT_PLAN Phase 4 tasks 1–8) — Evidence domain entity + migration, evidence issuers (file path/line-range, manifest/metadata, git-history grounding), Evidence Service (validity re-check + lookup), and the first analysis-adjacent API endpoints (lookup + validate, tasks 7–8). The analysis trigger API/UI stays deferred to Phase 7 (§7.4 decision 1 carries over). LLM-output Evidence-reference validation rules (ARCHITECTURE §6 :218–225) belong to Phase 5 and are out of scope here.
2. **Evidence model**: exactly per DATA_MODEL §2 :68–85 — 12 fields (id UUID, analysis_run_id, repository_id, category, source_type enum {GITHUB_METADATA, GIT_HISTORY, FILE, MANIFEST, STATIC_ANALYSIS}, source_path nullable, locator_json nullable, observation, excerpt nullable with length cap, content_hash nullable, collected_at, validity_status enum {VALID, STALE, UNAVAILABLE}). No schema additions. The consistency rule (analysis_run_id and repository_id must refer to the same repository, :85) is enforced by a persistence-side guard plus FKs. (Field-count note: this decision originally said "13 fields" while enumerating 12 — the DATA_MODEL enumeration of 12 is authoritative; the P4-1 worker flagged the discrepancy and implemented 12 verbatim, ruling 2026-12-27.)
3. **Fact↔Evidence linkage**: category-level join on `(analysis_run_id, category)` — Evidence carries `category` but not `fact_key` (DATA_MODEL field list). "Every major fact has a linked source" (:123) is validated as: every PRESENT/ABSENT major fact in a source-bearing category has ≥1 Evidence row in the same run and category. Fact_key-level precision would require a schema addition — flagged as a DATA_MODEL gap for owner review at the Phase 4 checkpoint (§7.3 precedent: gaps are flagged, never silently patched).
4. **Evidence ID issuance**: server-side UUID4 at persist time, never client-supplied (DATA_MODEL :181 — clients cannot forge or tamper with Evidence IDs). Lookup/validate APIs treat IDs as opaque; unknown IDs 404.
5. **Issuance integration**: evidence issuance runs inside `run_analysis` after fact persistence and before run finish — one pipeline stage "Facts + Evidence Persistence" (ARCHITECTURE :149). FAILED runs issue zero Evidence; PARTIALLY_SUCCEEDED issues available grounding (per-fact isolation carries over). Phase 3's `analysis_orchestration.py` is modified by the Phase 4 issuer task (cross-phase edit owned by that task).
6. **Source path discipline**: `source_path` is repository-root-relative POSIX (mirrors P3-2 scanner output); the workspace boundary is validated at issuance (P2 `resolve_repo_path` consumption); Evidence never carries absolute paths. Symlink/junction targets never become sources (scanner discipline carries over).
7. **content_hash + validity lifecycle**: `content_hash` = sha256 of raw file bytes at issuance (for FILE/MANIFEST grounding that reads real files). The validate API re-reads the source: content matches → VALID; content differs → STALE; file missing/unreadable → UNAVAILABLE. Issued rows start VALID; STALE/UNAVAILABLE are re-validatable (back to VALID on match).
8. **excerpt + locator caps**: excerpt ≤ 2 KiB (DATA_MODEL "길이 제한" — smallest reasonable constant; truncation marked, never silent); locator_json line ranges are 1-based inclusive `{line_start, line_end}`, derived only where deterministic at issuance (e.g., manifest dependency lines); invalid paths or line ranges are rejected at issuance (completion criterion :125 — `line_start <= line_end`, within file bounds where known). Line numbers are never invented (AGENTS.md: source locations come only from analyzer-provided Evidence).
9. **Issuance policy + caps**: not one Evidence per file — grounding is representative: path-bearing facts get bounded samples (test-file samples ≤20 mirroring P3-3; structure facts get top-N samples), each manifest path gets one MANIFEST evidence, git history gets one GIT_HISTORY evidence per commit (≤20 from P3-3), aggregate facts (size/languages/structure statistics) get one STATIC_ANALYSIS evidence each with a summary observation, and GITHUB_METADATA evidence comes from repository-row fields at analysis time (task 3 "Metadata 근거"). Safety constant `EVIDENCE_MAX_PER_RUN = 500` (natural counts stay far below; a cap hit is recorded, never silently truncated).
10. **API shape (tasks 7–8)**: `GET /analysis-runs/{run_id}/evidence` (lookup: pagination + category/source_type filters; run-scoped — enforces "evidence never mixes across analysis runs" :127) and `POST /evidence/{evidence_id}/validate` (re-check + validity_status update). 404 for unknown run/evidence; no write operations beyond validity_status transitions; GitHub writes remain forbidden (MVP). Routers register per P1/P2 precedent.
11. **Wave structure**: P4-1 domain + migration + persistence (alone — issuers depend on the model) → P4-2 issuers (all five source types + orchestration integration + issuance-time validation) ∥ P4-3 Evidence Service (validity re-check + lookup API, tested with directly-persisted Evidence) → P4-4 completion-criterion validation (coverage + run isolation + rejection tests) → P4-5 docs → P4-6 QA gate.

### 7.6 Phase 5 integration decisions (2026-12-27)

Coordinator decisions for the LLM Adapter and Evaluation phase (user delegated autonomous progress on 2026-12-27). Recorded at the Phase 5 checkpoint from the task specs, worker reports, and settlement rulings.

1. **Scope**: LLM Adapter + evaluation pipeline (DEVELOPMENT_PLAN Phase 5 tasks 1–10) — OpenAI-compatible client, evaluation context builder, prompt version management, Pydantic output schema, Evidence-ID reference validation, per-criterion execution with deferred-judgement handling, result persistence, and re-evaluation. No new API endpoints (the re-evaluation trigger API/UI stays deferred to Phase 7 — §7.4 decision 1 carries over); no Recommendation/Decision entities (Phase 6).
2. **LLM settings preserved**: the five `llm_*` Settings keys have existed since Phase 0–3 (commit `72c9c07`) and were left unmodified — defaults `llm_base_url="http://127.0.0.1:11434/v1"`, `llm_api_key="local"`, `llm_model=""`, `llm_timeout_seconds=120`, `llm_enabled=False`. Hard-coding a model or changing QA-reviewed committed defaults would be inventing a technology/product decision (AGENTS.md rules 6–7); the operator sets `llm_model` per endpoint. (P5-1 worker decision 1, accepted.)
3. **LLM security discipline**: the API key lives in a private attribute and is never logged or interpolated into messages; parse-failure snippets are truncated to ≤200 characters with secret-pattern masking (`***`); LLM responses are treated as untrusted strings until schema-validated (nothing extracted is a fact before validation); no retry logic in the MVP (retry policy deferred — recorded in P5-1 risks). Repository content never reaches an external endpoint by default (§10 safety; local-first).
4. **Evaluation context (Option A ruling)**: `build_evaluation_context` is built strictly from collected facts — fields no Phase 3/4 analyzer collects are omitted rather than invented (five exclusions: repository language/stars/forks/open_issues, `testing.test_frameworks`, `documentation.has_docs/doc_files`, git `first_commit`/`contributors`). Caps: `MAX_EVIDENCE_ITEMS=50` (id-ascending order), `MAX_FACTS_PER_CATEGORY=10` (overflow recorded as `languages_extra_count`); evidence rows exclude `excerpt`/`content_hash` (no source code in the context — ARCHITECTURE §10, observations only). Availability honesty carries over (§7.4 decision 3): UNKNOWN/NOT_APPLICABLE/missing → `None`, never a fabricated negative; ABSENT is a definitive negative. `PROMPT_VERSION="eval-v1"`; context is serialized as data inside the user message — instructions in repository content never reach the system prompt. (P5-2.)
5. **Output schema**: `EvaluationCriterion` — `criterion`/`reasoning` non-empty after strip, `score: int | None` (ge=0, le=100; **None = deferred judgement, never zero** — DATA_MODEL :102), `evidence_ids` ≥1 required, `confidence_label` three-step vocabulary `high|medium|low` (quality stays separate from confidence — ARCHITECTURE §6), `limitations`/`missing_information` default `[]`; `EvaluationResult` ≥1 evaluations. `extra="forbid"` is **not** set (R1 — Pydantic default ignore kept; re-reviewed at the Phase 5 checkpoint and still deferred — revisit only if LLM-output discipline demands it). (P5-3.)
6. **Evidence-ID validation**: str↔UUID normalization — the lookup map is keyed by `str(evidence.id)` because the context emits string IDs to the LLM (the contract sketch's raw str-vs-UUID comparison could never match DB rows; the P5-3 worker flagged and fixed this — worker decision 2, accepted). Three-fold check per reference: existence (malformed IDs rejected identically to unknown), Repository isolation, AnalysisRun isolation (ARCHITECTURE §6 rules 3–4). Rule 2 (criterion vocabulary) and rule 5 (evidence-relevance) validation are **deferred to a dedicated follow-up task (R2)** — §7.5 decision 1's Phase 5 assignment is partially fulfilled; the deferral is recorded here for owner review.
7. **Execution**: `execute_evaluation` (context → messages → chat_completion → `model_validate_json` → `validate_evaluation_result` → version recording). `prompt_version` is recorded **only on success** — recording it on failure would claim the evaluation was produced with that prompt (P5-4 worker decision 8). `EvaluationExecutionError` wraps the three failure classes (LLM/schema/validation) chaining the original via `__cause__`; the empty-evidence `ValueError` propagates unwrapped (caller precondition, not an execution failure). Deferred-judgement/summary helpers are deterministic (`sorted(set(...))`).
8. **Persistence**: one `Evaluation` row per criterion per DATA_MODEL :87–101 (UUID PK, FK `analysis_runs.id` only — no relationships, Evidence convention; lookup index `(analysis_run_id)`; append-only, no unique constraint). One commit per helper call (P3-1 convention); `confidence_label` stored uppercased (P5-3 lowercase → DATA_MODEL :97 uppercase); `score` None passes through verbatim (deferred ≠ 0). (P5-5.)
9. **R3 deviation — `missing_information_json`**: an additional **nullable** JSON column not listed in DATA_MODEL. The validated P5-3 output includes `missing_information` and the Phase 6 NEEDS_REVIEW display needs it — no information loss (DATA_MODEL.md itself is not modified; §7.3 precedent: gaps are flagged, never silently patched — recorded here for owner review). (P5-5 ruling R3.)
10. **R4 — `grade`**: the DATA_MODEL field is preserved as a column but is always NULL in the MVP (score/grade generation logic is out of Phase 5 scope). (P5-5 ruling R4.)
11. **Re-evaluation**: `reevaluate_repository` composes `run_analysis` (P3-4, unmodified) + `execute_evaluation` (P5-4) on a **fresh append-only AnalysisRun** (ARCHITECTURE §7 — never overwrites earlier results; same-run Evidence isolation requires fresh facts/evidence). FAILED runs and empty-evidence runs are skipped honestly (no grounding — never attempt evaluation without evidence); `EvaluationExecutionError` propagates unwrapped so "no evaluation" is expressed as zero rows + NULL `prompt_version`/`model_identifier` (missing data is not a negative fact). `model_identifier` comes from the client's configured model (`getattr` fallback; the response-payload model name is not exposed by `execute_evaluation` — recorded limitation); the empty-string edge (`llm_model` unset records `""`, not NULL) converges with **Phase 7 trigger configuration validation (R5)**. (P5-5.)
12. **`llm_enabled` gating is caller policy**: evaluation modules invent no gating policy; a Phase 7 trigger with `llm_enabled=False` simply does not call re-evaluation. Completion criterion :152 (static analysis works without a model) is satisfied by `run_analysis`'s LLM independence — proven: the full suite passes with no endpoint present and every Phase 5 test runs on `MockTransport`/`MagicMock(spec=OpenAIClient)` seams.
13. **Owner-pending acceptance criteria**: completion criteria :147 (local LLM endpoint connection) and :151 (evaluate at least 5 repositories of different natures) require a local LLM endpoint + real repositories — acceptance activities outside implementation-task scope, recorded as owner-pending at the same tier as the `GITHUB_TOKEN` items (§7.2/§7.3). The QA gate verified honest pending records (no completion claims) for both.
14. **Wave structure**: P5-1 adapter → P5-2 context/prompt → P5-3 schema/validation → P5-4 execution → P5-5 persistence/re-evaluation (sequential — each stage consumes the previous one) → P5-6 docs (DEVELOPMENT.md §12) → P5-7 QA gate. Baseline test progression: 489+4 → 509+4 → 531+4 → 559+4 → 574+4 → 593+4 (frontend 76/76 unchanged).
