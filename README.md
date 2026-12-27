# RepoLens (Repository Intelligence)

**Evidence-based AI Repository Analyzer**  
여러 Git 저장소를 수집·분석하고, 객관적인 근거와 로컬 LLM의 해석을 결합해 유지·개선·Pin·Archive·삭제 검토 대상을 제안하는 로컬 우선(Local-first) 도구입니다.

> 이 프로젝트는 코드 수정 에이전트나 보안 인증 도구가 아닙니다. 저장소를 이해하고 정리하기 위한 분석·의사결정 지원 제품입니다.

## 핵심 기능

- GitHub 저장소 목록 및 메타데이터 수집
- 선택한 저장소의 로컬 분석
- 언어, 파일 구조, 의존성, 문서, 테스트, CI, Git 이력 분석
- 근거(Evidence)에 연결된 AI 평가
- Pin / Keep / Improve / Archive / Delete 후보 / Needs review 추천
- 여러 저장소의 기술 스택·목적·구조 비교
- 사용자의 최종 결정과 변경 이력 관리
- 로컬 LLM 엔드포인트 연동

## 설계 원칙

1. **Evidence first:** 모든 주요 평가 주장은 검증 가능한 근거를 참조합니다.
2. **Deterministic + LLM:** 객관적 사실은 분석 코드가 수집하고, LLM은 해석과 설명을 담당합니다.
3. **Human decision:** AI 추천은 실제 GitHub 변경으로 이어지지 않습니다. 최종 결정은 사용자에게 있습니다.
4. **Local first:** 저장소 내용은 기본적으로 로컬에서 처리합니다. 외부 LLM 사용은 명시적 설정이 있어야 합니다.
5. **Uncertainty is valid:** 정보가 부족하면 점수를 억지로 만들지 않고 `NEEDS_REVIEW` 또는 `INSUFFICIENT_DATA`로 표시합니다.

## 문서

- [제품 요구사항(PRD)](docs/PRD.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [데이터 모델](docs/DATA_MODEL.md)
- [개발 계획](docs/DEVELOPMENT_PLAN.md)
- [개발 실행 문서](docs/DEVELOPMENT.md)
- [온보딩 가이드](docs/ONBOARDING.md) — 설치·실행 / GitHub 연결 / 로컬 LLM 설정 / 테스트와 Fixture
- [Agent 개발 규칙](AGENTS.md)
- [구현 작업 프롬프트](prompts/IMPLEMENTATION_WORKFLOW.md)

## 초기 개발 범위

MVP는 저장소 수집, 정적 분석, 근거 관리, AI 평가, 추천 검토, 대시보드, 저장소 비교까지입니다.

다음은 MVP 범위에서 제외합니다.

- 코드 자동 수정 및 PR 생성
- Sandbox / 자율 Agent 실행
- 저장소 삭제·Archive 등 GitHub 쓰기 작업
- 보안 취약점 탐지나 보안 안전성 보증
- 다중 Agent 오케스트레이션
- 조직 단위 권한·관리 기능

## 권장 시작 순서

1. `docs/PRD.md`, `docs/ARCHITECTURE.md`를 읽고 설계의 모순이나 과도한 범위를 검토합니다.
2. `docs/DEVELOPMENT_PLAN.md`의 Phase 0부터 한 단계씩 구현합니다.
3. 각 Phase의 완료 조건과 테스트를 통과한 뒤 다음 Phase로 이동합니다.
4. 실제 GitHub 저장소를 연결하기 전에는 Fixture 저장소로 수집·분석 흐름을 검증합니다.

## 개발 퀵스타트

저장소 클론 이후의 전체 부트스트랩·실행·검증 절차는 [개발 실행 문서](docs/DEVELOPMENT.md)를
참조합니다. 신규 사용자 온보딩(이 도구가 무엇인가 / GitHub 연결 / 로컬 LLM 설정 / 테스트와
Fixture)은 [온보딩 가이드](docs/ONBOARDING.md)를 참조합니다. 요약(Windows 관측 기준, cwd 표기
포함 — 모든 명령은 명령 계약 및 보고서 인용. Linux/macOS 절차는 온보딩 가이드 §2.4에서 도출
절차(관측 아님)로 문서화):

선행 조건: Python 3.13.x(Windows는 `py -3.13` 런처), Node.js 26 LTS, Git CLI —
[개발 실행 문서](docs/DEVELOPMENT.md) §요구 환경 참조.

1. 환경 파일 복사: 루트 `.env.example` → `.env`, `frontend/.env.example` → `frontend/.env`
   (`.env`는 gitignore 대상)
2. 루트 `workspace/` 빈 디렉터리 생성 (클론에 미포함 — gitignore 대상)
3. 백엔드 셋업 (cwd `backend/`): `py -3.13 -m venv .venv` → `pip install -e ".[dev]"`
   (venv 활성화 또는 venv 실행파일 직접 호출) → `alembic upgrade head`
4. 백엔드 실행 (cwd `backend/`):
   `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000` →
   `http://127.0.0.1:8000/health` 확인 (HTTP 200 + `{"status":"ok"}`)
5. 프론트엔드 (cwd `frontend/`): `npm ci` → `npm run dev` → `http://localhost:5173/`
6. 검증: 명령 계약 8건(백엔드 install/lint/format/test, 프론트 install/lint/test/build —
   전부 exit 0 기대) — `docs/DEVELOPMENT.md` §검증 명령 계약 표
7. Phase 1(저장소 목록·동기화): `.env`에 `GITHUB_TOKEN` 설정 후 저장소 목록 페이지 동기화
   버튼 또는 `POST /repositories/sync`로 동기화 — `docs/DEVELOPMENT.md` §8 참조
8. Phase 2(로컬 클론·업데이트): 저장소 목록에서 선택 후 클론 버튼 또는
   `POST /repositories/clone`으로 클론·업데이트 — `docs/DEVELOPMENT.md` §9 참조

참고:
- 7-8단계의 `GITHUB_TOKEN` 설정 절차와 읽기 전용 경계(MVP는 GitHub 쓰기 작업 금지 — 토큰은
  동기화/클론 읽기에만 사용)는 [온보딩 가이드](docs/ONBOARDING.md) §3에 문서화되어 있다.
- 평가·비교 트리거(재평가 트리거/비교)는 로컬 LLM 설정이 별도로 필요하다 — 기본 비활성이며
  비활성 상태에서 트리거하면 409 fixed 메시지를 반환한다. 상세는 온보딩 가이드 §4.

## 기술 스택 초안

- Backend: Python, FastAPI, Pydantic, SQLAlchemy
- Frontend: React, TypeScript, Vite, Tailwind CSS
- Database: SQLite
- Git: Git CLI를 안전한 인자 배열 방식으로 호출
- LLM: OpenAI-compatible API adapter (로컬 추론 서버 우선)

세부 라이브러리와 버전은 Phase 0에서 공식 문서 및 현재 환경을 확인한 뒤 고정합니다.

## 데이터 및 개인정보

비공개 저장소는 로컬 분석을 기본값으로 합니다. LLM에 보낼 컨텍스트는 최소화하고, 외부 엔드포인트 사용 시 사용자에게 전송 범위와 목적을 명확히 표시해야 합니다. GitHub 토큰은 저장소나 로그에 평문으로 남기지 않습니다.

데이터 보관 위치·전체 삭제 절차와 토큰·비공개 코드 보호 원칙 상세는 [데이터 보관·삭제·개인정보](docs/DATA_PRIVACY.md)를 참조합니다.

---

## Orca Development Template — v1.0.1

A technology-agnostic GitHub template for running software projects through **Orca
Orchestration**.

> Orca is an external prerequisite. This repository contains project instructions,
> operating protocols, starter state, and bootstrap scripts. It does not vendor Orca or
> prescribe a language, framework, database, build system, or deployment platform.

**v1.0.1** corrects the orchestration protocol against the installed Orca CLI
(version-matched guide): Coordinator wait/ack loop, worker terminal settlement, safe
Linux bootstrap executable resolution, lifecycle-outcome vs report-verdict separation,
retry/circuit-breaker rules, Run resume, and machine-local Run bindings. See `.orca/
ORCHESTRATION.md` for the canonical rules.

## Principles

- One Coordinator owns the project plan, task graph, decisions, dispatch settlement, and
  recovery.
- Each dispatched Worker runs in a fresh agent session launched via `worker-start
  --agent`; previous Worker conversation history is never passed on.
- Pass only task-relevant context (spec, files, report paths) to each Worker.
- Persist durable knowledge in repository files and Orca Run/Task/Dispatch records.
- Machine-local runtime data (Run IDs, terminal handles) lives in gitignored
  `.orca/local/`, never in shared state files.
- Use independent QA review for meaningful implementation work; QA verdicts are report
  content, distinct from lifecycle outcomes.
- Keep this template technology-neutral. Project-specific tooling belongs in
  `docs/PROJECT_CONTEXT.md`.

## Prerequisites

1. Install and configure Orca separately.
2. Enable **Orchestration** in Orca Settings → Experimental if required by your installed
   version.
3. Ensure `orca status --json` succeeds from inside an Orca agent terminal (the
   Coordinator session must expose `caller.orcaSessionId`).
4. Ensure the version-matched orchestration guide is available:
   `orca skills get orchestration`. Treat this guide and the installed CLI `--help` as
   authoritative over anything written here.
5. Open this repository as a project/workspace in Orca and start a Coordinator agent in
   that workspace.

### Executable resolution

Before running any Orca command, pick one executable and reuse it:

1. `$ORCA_CLI_COMMAND` if set (Orca exports it for managed sessions).
2. On Linux outside an Orca terminal: `orca-ide`. **Never** bare `orca` — it is normally
   the GNOME screen reader.
3. Otherwise: `orca`.

## Quick start

### Windows PowerShell

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\bootstrap.ps1
```

### macOS / Linux

```bash
bash scripts/bootstrap.sh
```

The bootstrap scripts **verify** prerequisites: they resolve a safe Orca executable (see
above), run `orca status --json`, and confirm the starter-state files exist. They do not
create files, launch agents, or dispatch work; existing repositories pass unchanged, and
missing files fail loudly with the path. If Orca is not yet running on Linux, start Orca
(or install it) and re-run, or set `ORCA_CLI_COMMAND`.

Then open the project in Orca, start a Coordinator agent terminal, and give it:

```text
Read .orca/START_HERE.md and follow it. Initialize the project, bind or create an Orca
Run, and begin the first planning cycle. Do not implement features until the project
context and initial task plan are sufficiently clear.
```

## First project setup

Edit `docs/PROJECT_CONTEXT.md` before asking the Coordinator to implement product work.
At minimum, define:

- Product/project goal
- Intended users or operators
- Scope and non-goals
- Constraints and acceptance expectations
- Known technology choices (or explicitly state that they are undecided)

The template does not require a technology stack. If a project later chooses one, record
it in `PROJECT_CONTEXT.md` and project-specific docs.

## Operating model

```text
Human
  └─ Coordinator (one active owner, Orca-hosted terminal)
       ├─ Architect Worker (fresh session)
       ├─ Implementer Worker (fresh session)
       ├─ QA Reviewer Worker (fresh session, independent)
       └─ Integrator Worker (fresh session, when needed)
```

The Coordinator plans Tasks, dispatches waves explicitly, waits for results with
`check --wait`, processes and acknowledges each Delivery, settles worker terminals
(reuse / retain / release), and only then ends its turn. It must never end a turn with an
unacknowledged Delivery or a reclaimable terminal, and must not dispatch concurrent Tasks
whose `OWNERSHIP` paths overlap unless worktree isolation or explicit ownership boundaries
make that safe.

## Repository map

```text
.
├── AGENTS.md
├── README.md
├── .env.example
├── .github/
│   └── workflows/
│       └── ci.yml
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   ├── app/
│   └── tests/
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── DATA_MODEL.md
│   ├── DEVELOPMENT_PLAN.md
│   ├── PROJECT_CONTEXT.md
│   └── DEVELOPMENT.md
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   ├── .env.example
│   ├── index.html
│   ├── vite.config.ts
│   ├── public/
│   └── src/
├── prompts/
│   └── IMPLEMENTATION_WORKFLOW.md
├── scripts/
│   ├── bootstrap.ps1
│   └── bootstrap.sh
└── .orca/
    ├── START_HERE.md
    ├── ORCHESTRATION.md
    ├── COORDINATOR.md
    ├── local/            # runtime-created, gitignored (Run binding, machine-local data)
    ├── workers/
    │   ├── ARCHITECT.md
    │   ├── IMPLEMENTER.md
    │   ├── QA_REVIEWER.md
    │   └── INTEGRATOR.md
    ├── protocols/
    │   ├── TASK_PROTOCOL.md
    │   └── REPORT_PROTOCOL.md
    └── state/
        ├── STATE.md
        ├── CURRENT_TASK.md
        └── reports/
            └── .gitkeep
```

## GitHub Template setup

1. Create a GitHub repository and push this directory.
2. In GitHub repository Settings, enable **Template repository**.
3. For each new project, use **Use this template**.
4. Update `docs/PROJECT_CONTEXT.md`, then run the bootstrap script and start the
   Coordinator as described above.

## Important boundaries

- The Coordinator is the only role that owns the global plan and project-level state.
- Workers send exactly one `worker_done` per dispatch with `--outcome succeeded|failed`,
  always including `--task-id`/`--dispatch-id`, and `--report-path`/`--files-modified`
  with real values. Review verdicts (`APPROVED`/`REJECTED`/`NEEDS_DECISION`) are report
  content only — a completed rejected review still settles `succeeded`.
- A `worker_done` settles the Task/Dispatch automatically; it is a report, not approval,
  and the Coordinator must not re-complete the Task via `task-update`.
- After each settlement the Coordinator chooses exactly one terminal owner: reuse
  (documented exception to the fresh-session rule), `worker-retain`, or `worker-release`.
  Release is post-settlement cleanup, never cancellation. A failed `worker-start` is
  not a settlement: clean its residual terminal only through the receipt / `worker-list`
  reclaimable path (Path B).
- `worker-stop` is a fencing request, not proof the process exited — the exit must be
  re-verified from the stop receipt and `worker-list`/`worker-show`. A Worker whose state
  is `UNVERIFIABLE` is never stopped, retried, or re-dispatched: the Coordinator
  escalates. Tasks are never re-dispatched while an attempt may still be live.
- Retry a failed dispatch with `worker-start --task <id> --retry-of <dispatch_id>`
  (placement re-specified). Orca circuit-breaks after three failed starts; escalate then,
  never loop.
- QA approval does not replace required tests, security review, or human approval for
  destructive/external actions.
- Never commit secrets, credentials, private tokens, personal data, or machine-local
  runtime state (Run IDs live in `.orca/local/`).

## Version compatibility

This template intentionally avoids pinning Orca internals. Authoritative order:
`orca skills get orchestration` (version-matched guide, plus targeted
`--reference references/<name>.md`) → installed CLI `--help` → official docs → this
template's text. Before a release, re-verify commands against the installed CLI. See
`.orca/ORCHESTRATION.md`.
