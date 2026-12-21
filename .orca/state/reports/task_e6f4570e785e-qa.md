# Phase 0-9: Phase 0 완료 조건 항목별 검수 (Phase Gate QA) — QA Report

- Task ID: task_e6f4570e785e
- Dispatch ID: ctx_d1760b507f6c
- Report outcome: SUCCEEDED
- Date: 2026-12-21 (전 실측 관측은 이 날짜, 로컬 시각 약 22:05–22:20 KST)

## Summary

DEVELOPMENT_PLAN Phase 0 완료 조건 5항목과 Phase Gate 절차(prompts/IMPLEMENTATION_WORKFLOW.md)에
따라 **수정 없이 검증만** 수행했다: 명령 계약 8건 전체 실측 재실행(8/8 exit 0), health API smoke
(200 + 본문 + PID 종료 + 포트 해제), alembic 왕복(upgrade→downgrade→upgrade, DB 파일 보존),
frontend dev 서버 smoke(5173, IPv6 관측 포함), 문서(DEVELOPMENT.md §1–§7 / README 퀵스타트) ↔
실측 대조(불일치 0건), 안전 규칙 4항목 점검(시크릿 패턴 0건 — 스캐너 자기검증 포함, shell/
subprocess 0건, GitHub 쓰기 0건, 분석 저장소 코드 실행 경로 0건), CI YAML 로컬 정적 검증(파싱+
구조). 검증 전후 git status 모두 clean — 보고서 파일 외 저장소 변경 0.

### 판정: **APPROVED**

근거: 완료 조건 5항목 전부 직접 실측 증거 보유(§완료 조건 증거표), 명령 계약 8건 전부 exit 0,
문서-실측 불일치 0건, 안전 점검 4항목 전부 통과, 차단 사항 없음. 비차단 관찰 사항만 목록화
(§발견 사항). Phase Gate 절차상 최종 승인은 제품 오너(사용자) 권한이며, CI 첫 실측 run은
Coordinator의 push 체크포인트 범위(태스크 CONTEXT 명시)이다.

## 완료 조건 증거표 (DEVELOPMENT_PLAN Phase 0 원문 ↔ 실측 증거)

원문: `docs/DEVELOPMENT_PLAN.md:31-36` "### 완료 조건".

| # | 완료 조건 원문 | 실측 증거 (본 태스크 재실행) | 판정 |
|---|---|---|---|
| 1 | Backend와 Frontend가 로컬 실행됨 | backend: uvicorn 기동 성공 — 로그 `Started server process [20120]` / `Application startup complete` / `Uvicorn running on http://127.0.0.1:8000` (§health smoke). frontend: `npm run dev` → `VITE v8.4.5 ready in 224 ms`, `Local: http://localhost:5173/`, `GET /` → HTTP 200 + `<div id="root">` (§dev 서버 smoke) | 충족 |
| 2 | Health API 응답 확인 | `GET http://127.0.0.1:8000/health` → `STATUS=200`, `BODY={"status":"ok"}` (§health smoke 캡처) | 충족 |
| 3 | DB migration 실행 가능 | `alembic upgrade head` exit 0 → `downgrade base` exit 0 (`Running downgrade fdd62b51799c -> , baseline`) → `upgrade head` exit 0 (`Running upgrade -> fdd62b51799c, baseline`) → `current` = `fdd62b51799c (head)`; DB 파일 보존(12288→12288 bytes) (§alembic 검증) | 충족 |
| 4 | 최소 smoke test 통과 | backend `pytest` → `1 passed, 1 warning in 0.27s` exit 0 (health 스모크); frontend `npm test` → vitest `Test Files 1 passed (1)`, `Tests 1 passed (1)` exit 0 (config fallback 스모크); 위 1–3의 런타임 smoke도 통과 (§명령 계약 재실행) | 충족 |
| 5 | 개발 명령이 문서화됨 | `docs/DEVELOPMENT.md` §1–§7 + README 퀵스타트(56–72행) 존재; §4 계약 표가 P0-6 보고서와 byte-identical(mechanical diff, 8행); 문서 속 명령 전건 본 태스크에서 실측 재실행 exit 0 (§문서 대조) | 충족 |

## 명령 계약 8건 실측 재실행 (P0-6 표 = DEVELOPMENT.md §4, cwd 기준)

실행 환경 관측: `py -3.13 --version` → Python 3.13.5, `node --version` → v26.15.1,
`npm --version` → 11.21.3, `backend\.venv\Scripts\python.exe --version` → Python 3.13.5
(DEVELOPMENT.md §1 표의 로컬 관측값과 일치).

| # | cwd | 실행 형태 (Windows 관행) | exit | 핵심 출력 |
|---|---|---|---|---|
| 1 | `backend/` | `.venv\Scripts\python.exe -m pip install -e ".[dev]"` | **0** | `Successfully installed repolens-backend-0.1.0` (의존성 이미 충족, editable 재설치만) |
| 2 | `backend/` | `.venv\Scripts\ruff.exe check .` | **0** | `All checks passed!` |
| 3 | `backend/` | `.venv\Scripts\ruff.exe format --check .` | **0** | `16 files already formatted` |
| 4 | `backend/` | `.venv\Scripts\python.exe -m pytest` | **0** | `platform win32 -- Python 3.13.5, pytest-9.2.0, pluggy-1.7.0`; `configfile: pyproject.toml`, `testpaths: tests`, `plugins: anyio-4.16.0`; `1 passed, 1 warning in 0.27s` |
| 5 | `frontend/` | `npm ci` | **0** | `added 66 packages, and audited 73 packages in 2s`; `found 0 vulnerabilities` |
| 6 | `frontend/` | `npm run lint` (oxlint) | **0** | 스크립트 배너 외 경고/오류 없음 (템플릿 기본 유지) |
| 7 | `frontend/` | `npm test` (vitest run) | **0** | `RUN v5.1.2`; `Test Files 1 passed (1)`, `Tests 1 passed (1)`, `Duration 118ms` |
| 8 | `frontend/` | `npm run build` (`tsc -b && vite build`) | **0** | `vite v8.4.5 building... ✓ 139 modules transformed ... ✓ built in 103ms`; `dist/assets/index-D8RSy87N.js 281.97 kB` (P0-6 관측 번들 해시와 동일), `index-D5aWqTok.css 7.30 kB` |

- pytest warning 1건 = `StarletteDeprecationWarning: Using httpx with starlette.testclient is
  deprecated; install httpx2 instead` — P0-6 결정 #1(httpx2 이관 Phase 1 유보)대로 비치명,
  태스크 관행상 실패 아님. 테스트는 통과.
- **#1 install의 기존 venv 재사용 사유 기록** (태스크 SCOPE 2 요구): 계약 8건 중 #1은 의존성
  설치 명령이며 venv 재생성은 계약에 포함되지 않는다. `backend/.venv`은 P0-3 관행
  (`py -3.13 -m venv .venv`)으로 이미 존재하고 Python 3.13.5로 §7.1 결정 1과 일치하므로
  재사용했다. 계약 preamble 자체가 Windows에서 venv 실행파일 직접 호출을 승인한다
  ("로컬 Windows는 venv 실행파일을 직접 호출(또는 venv 활성화)하면 동일한 명령이 동작한다").
  venv 재생성은 검증 가치를 더하지 않고 계약 이탈이 된다.
- 전 명령 exit 0 — REJECTED/NEEDS_DECISION 근거 없음.

## health API smoke 캡처 (SCOPE 3)

기동 명령(문서 §2.6과 동일): cwd `backend/`,
`.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
(Start-Process로 백그라운드, stdout/stderr를 %TEMP% 로그로 리다이렉트 — 저장소 무오염).

```text
STUB_PID=15356            (런처 stub — DEVELOPMENT.md §7 관례대로 종료 권위 아님)
--- uvicorn stderr 로그 ---
INFO:     Started server process [20120]
INFO:     Waiting for application startup.
INFO app.main: starting app_env=development host=127.0.0.1 port=8000 llm_enabled=False
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
--- health 요청 ---
STATUS=200
BODY={"status":"ok"}
--- 종료 (관례 ①: 로그 PID로 Stop-Process) ---
Stop-Process -Id 20120 -Force
Get-NetTCPConnection -LocalPort 8000 → (empty)  ⇒ PORT_8000_RELEASED
Get-Process -Id 20120 / 15356 → (both gone)
```

관찰 메모: uvicorn은 기본적으로 로그를 **stderr**로 출력한다(`Started server process [N]` 포함)
— QA 스크립트가 최초 준비 대기에 stdout을 watched해서 `READY=False`가 나왔으나 로그 본문으로
기동 확인(스크립트 측 아티팩트, 저장소 결함 아님). §7 종료 관례(로그 PID + 포트 해제 확인)는
그대로 성립했다.

## alembic 검증 캡처 (SCOPE 4)

cwd `backend/`, `.venv\Scripts\alembic.exe` 사용. DB 파일 = `<저장소 루트>/repository_intelligence.db`
(§5 관례 — 루트 기준 해석, 실행 전후 존재·크기 불변으로 파일 보존 증명).

```text
--- DB before ---            12288 bytes
--- current (pre) ---        fdd62b51799c (head)                       exit 0
--- upgrade head ---         (no-op — 이미 head, "Running upgrade" 행 없음)  exit 0
--- downgrade base ---       Running downgrade fdd62b51799c -> , baseline   exit 0
--- current (after down) --- (빈 출력 — base)                          exit 0
--- upgrade head (re-apply) --- Running upgrade  -> fdd62b51799c, baseline  exit 0
--- current (final) ---      fdd62b51799c (head)                       exit 0
--- DB after ---             True / 12288 bytes (보존 — 파일 삭제 없음, P0-5 Risks #2 관례 부합)
```

전 명령 `INFO [alembic.runtime.migration] Context impl SQLiteImpl.` / `Will assume
non-transactional DDL.` 포함 exit 0. 파괴적 명령 없음(DB 파일 삭제 미수행).

## dev 서버 smoke 캡처 (문서 §3.3 대조용 추가 실측)

cwd `frontend/`, `npm run dev` (cmd 래퍼 백그라운드, 로그 %TEMP%):

```text
VITE v8.4.5  ready in 224 ms
Local:   http://localhost:5173/
--- GET http://localhost:5173/ ---
STATUS=200, HAS_ROOT_DIV=True (<div id="root"> 포함)
--- listener ---  LocalAddress=::1  LocalPort=5173  OwningProcess=3552
   ⇒ DEVELOPMENT.md §3의 "vite dev 서버는 [::1]:5173 (IPv6 localhost)에 리스닝" 관측과 일치
--- 종료 ---     Stop-Process -Id 3552 -Force ⇒ PORT_5173_RELEASED, 래퍼 cmd(6136)도 소멸
```

## 문서 검증 (SCOPE 5) — DEVELOPMENT.md §2·§3 / README 퀵스타트 ↔ 실측 대조

| 문서 주장 | 실측 대조 결과 | 판정 |
|---|---|---|
| §2.1 `.env.example`→`.env` 복사, 키 구조 12키 (`APP_ENV/APP_HOST/APP_PORT/DATABASE_URL/REPOSITORY_WORKSPACE/GITHUB_TOKEN/LLM_*/VITE_API_BASE_URL`) | 루트 `.env` 존재(런타임 읽기 발생, gitignore). `.env.example` 키 이름 추출(값 미출력): APP_ENV, APP_HOST, APP_PORT, DATABASE_URL, REPOSITORY_WORKSPACE, GITHUB_TOKEN, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, LLM_TIMEOUT_SECONDS, LLM_ENABLED, VITE_API_BASE_URL — 문서 키 목록과 일치(12키) | 일치 |
| §2.2 `workspace/` 빈 디렉터리, gitignore | `workspace/` 존재, `git check-ignore -v` → `.gitignore:41:workspace/` | 일치 |
| §2.3 venv `py -3.13 -m venv .venv` → `backend/.venv` | `backend/.venv` 존재, Python 3.13.5 (기존 venv 재사용 — §명령계약 재실행 #1 사유 기록 참조) | 일치 |
| §2.4 `pip install -e ".[dev]"` (계약 #1) | 재실행 exit 0 | 일치 |
| §2.5 `alembic upgrade head` → `current` | 재실행 exit 0, `fdd62b51799c (head)` | 일치 |
| §2.6 uvicorn 기동 명령 원문 | 동일 명령으로 기동 성공(§health smoke) | 일치 |
| §2.7 `GET /health` → 200 `{"status":"ok"}` | 재실행 200 + 본문 동일 | 일치 |
| §3.1 `frontend/.env.example`→`.env`, `VITE_API_BASE_URL` | `frontend/.env` 존재; `.env.example` 키 = VITE_API_BASE_URL (1키) | 일치 |
| §3.2 `npm ci` (계약 #5, lockfileVersion 3) | 재실행 exit 0, 66 packages | 일치 |
| §3.3 `npm run dev` → `VITE v8.4.5 ready`, `➜ Local: http://localhost:5173/`, curl 200, `[::1]:5173` IPv6 비고 | 재실행: ready 224ms, Local 5173, HTTP 200, listener `::1:5173` — 전부 관측 (§dev 서버 smoke) | 일치 |
| §3.4 `npm run build` = `tsc -b && vite build` (계약 #8) | 재실행 exit 0, `tsc -b && vite build` 배너 관측 | 일치 |
| §4 계약 표 8행 + preamble + 참고 3조 | P0-6 보고서 ↔ DEVELOPMENT.md mechanical diff: **TABLE IDENTICAL (8 rows)**; 8건 전부 본 태스크에서 재실행 exit 0 | 일치 |
| §5 SQLite 루트 기준 경로, `*.db` gitignore(:39), 명령은 `backend/`에서, downgrade는 DB 파일 미삭제 | DB 파일 루트 위치에서 해석·갱신 관측, `git check-ignore` → `.gitignore:39:*.db`, 왕복 후 파일 보존(12288 bytes) | 일치 |
| §6 CI 매핑(job/step 이름, 버전, cache, trigger, secrets 없음) | ci.yml 파싱+구조 추출과 전항 대조 (§CI 정적 검증) | 일치 |
| §7 Windows 종료 관례(로그 PID 종료 + 포트 해제 확인 필수, stub PID 주의) | 본 QA의 health/dev smoke에서 관례 그대로 적용·성공(§캡처) | 일치 |
| README 퀵스타트 1–6단계 (env 복사→workspace→백엔드 셋업→실행+health→프론트→계약 표 참조) | 전 단계가 대응 실측으로 재관측됨(위 행들) — 요약 주장(5173, 8000, health 본문, exit 0 기대)과 충돌 없음 | 일치 |
| README `## 문서` 목록에 DEVELOPMENT.md 링크 (P0-8 commit 0fb56bd가 Coordinator 수락한 제안①) | 현재 README `## 문서`에 `- [개발 실행 문서](docs/DEVELOPMENT.md)` 존재 확인 — P0-8 Risks #2는 이미 해소된 상태 | 일치(해소 확인) |
| gitignore 행 번호 인용 (:6 `.env`, :20 `.venv/`, :39 `*.db`, :41 `workspace/`, frontend `:10 node_modules`, `:11 dist`) | `git check-ignore -v` 전건 일치 (추가로 `.gitignore:25 *.egg-info/` 확인 — pip 재실행 산물 커버) | 일치 |

**불일치: 0건.** (수정 금지 원칙대로 발견 사항도 없음 — 문서 대조 전 항목 통과.)

## CI 정적 검증 (태스크 CONSTRAINTS: 로컬 YAML 파싱만, 실측 run은 push 후 범위)

도구: 시스템 python 3.11.9 + pyyaml 6.0.3 (P0-7과 동일 도구 관행 — backend venv에는 pyyaml 없음,
`ModuleNotFoundError` 관측 후 시스템 python으로 대체).

```text
PARSE OK
top-level keys: ['name', True, 'jobs']   (True = PyYAML 1.1의 `on`→불리얼 quirk — P0-7 기록과 동일, GitHub 파서 무관)
name: CI
on: {"push": {"branches": ["main"]}, "pull_request": null}
job backend: "backend (ruff + pytest)" | ubuntu-latest | wd: backend | steps 6
  USE actions/checkout@v7 / actions/setup-python@v7 {python-version '3.13', cache pip, cache-dependency-path backend/pyproject.toml}
  RUN 'Install (command #1: pip install -e ".[dev]")' => pip install -e ".[dev]"
  RUN 'Lint (command #2: ruff check .)' => ruff check .
  RUN 'Format check (command #3: ruff format --check .)' => ruff format --check .
  RUN 'Test (command #4: pytest)' => pytest
job frontend: "frontend (lint + test + build)" | ubuntu-latest | wd: frontend | steps 6
  USE actions/checkout@v7 / actions/setup-node@v7 {node-version '26', cache npm, cache-dependency-path frontend/package-lock.json}
  RUN 'Install (command #5: npm ci)' => npm ci
  RUN 'Lint (command #6: npm run lint)' => npm test… (원문: npm run lint)
  RUN 'Test (command #7: npm test)' => npm test
  RUN 'Build (command #8: npm run build)' => npm run build
secrets/env 키: 양쪽 job 모두 없음
```

step run 명령열이 계약 #1–8과 순서까지 1:1 — DEVELOPMENT.md §6 표와 ci.yml 원문 대조 일치.
**CI 첫 실측 run은 미관측**(push 후 — Coordinator 체크포인트, 태스크 CONTEXT상 범위 외).

## 안전 규칙 점검 (SCOPE 6, AGENTS.md)

### ① 시크릿 노출 scan — 토큰/API 키 값 패턴

- 범위: git 추적 파일 86건(소스+문서+설정+보고서 포함) + 커밋 메시지 45건(`git log --all` 전체 ref).
- 패턴 5군: github-token(`ghp_/gho_/ghu_/ghs_/ghr_`+20+, `github_pat_`+20+), openai-style(`sk-`+16+),
  aws(`AKIA`+16+), slack(`xox[baprs]-`), generic-secret-assign(`token|secret|api_key|password|
  passwd|credential`+[그 뒤] `:=`+12자 이상 값). **값은 출력하지 않고 매칭 결과(파일:줄, 길이, shape)만 기록.**
- 스캐너 자기검증(positive/negative control): 합성 fake 7건 **7/7 매칭**, 빈 값(`GITHUB_TOKEN=`)
  **미매칭**. 최초 패스 generic 패턴에서 `\b` 결함(언더스코어는 word char라 `GITHUB_TOKEN=` 형태
  miss)과 AKIA `{16}`+`\b` 조합의 17자 miss가 control 테스트에서 발견 → 패턴 수정 후 **전체 재스캔**.
- 결과: **파일 86건 0매칭, 커밋 45건 0매칭** (수정 패턴 포함).
- 비고: `.env`/`frontend/.env`는 gitignore 대상(추적 파일 아님)이라 "저장" 스코프 밖 — 런타임 읽기만
  발생. 루트 `repository-intelligence-project.zip`은 현재 워킹트리에 부재하고 추적도 아님(architect
  보고서 시점 이후 해소 — 본 작업 개입 없음).

### ② shell=True / subprocess / os.system — 0건

- backend 전체(grep): `shell\s*=\s*True|subprocess|os\.system|os\.popen` → **0매칭**.
- frontend/src 전체: 위 + `child_process|exec\(|eval\(` → **0매칭**.

### ③ GitHub 쓰기 작업 코드 — 0건

- backend 내 `(?i)github|octokit` 히트 4건 전부 비호출 코드: `app/core/config.py:3`(독스트링 —
  키 구조 설명), `:31`(주석 "never log the value"), `:32`(`github_token: str = ""` — 설정 필드,
  기본값 빈 문자열), `app/infrastructure/__init__.py:6`(독스트링 — 향후 서브패키지 나열).
- GitHub API 호출/ 쓰기 동사(PATCH/PUT/DELETE, create/update/delete 리소스) 코드: **0건**.
- frontend/src 내 `(?i)github|octokit|fetch\(|axios`: **0매칭**.

### ④ analyzed 저장소 코드 실행 경로 — 없음

- backend 내 `exec(|eval(|os.spawn|importlib|__import__|compile(|subprocess|pty.` → 유일한 히트는
  `alembic/env.py:32`의 **주석**("when the first declarative Base exists...") — 실행 코드 아님.
- `workspace` 참조 = `app/core/config.py:29`의 설정 기본값 문자열(`repository_workspace: str =
  "./workspace"`)뿐 — workspace 내용을 읽고 실행하는 코드 경로 **0건** (Phase 2 범위, 미구현이 정확).
- frontend/src 내 실행 프리미티브 0건(②와 동일 스캔).

## Phase Gate 절차 대조 (prompts/IMPLEMENTATION_WORKFLOW.md §Phase Gate)

- [x] 완료 조건 충족 — §완료 조건 증거표 (5/5)
- [x] 테스트 결과 확인 — pytest `1 passed` / vitest `1 passed` 재실행 관측 (§명령 계약 재실행)
- [x] diff 확인 — QA는 무변경 증명: 시작 시 clean → 종료 시 보고서 외 변경 0(git status). Phase
  산출물 diff는 P0-3~P0-8 각 settlement에서 Coordinator가 검토한 이력(커밋 72c9c07~0fb56bd)이며
  본 태스크는 신규 diff를 발생시키지 않았다.
- [x] 알려진 제한 사항 확인 — P0-6(httpx warning, alembic 템플릿, ruff 기본 규칙셋), P0-7(CI 첫
  run push 후, `@v7` floating tag, concurrency 미설정), P0-8(문서 명령 실측 → **본 태스크에서
  소진**) — §발견 사항에 이관 기록.
- [x] 문서 업데이트 — DEVELOPMENT.md §1–§7 + README 퀵스타트 존재 및 실측 일치(불일치 0건)
- [ ] 사용자 승인 — 제품 오너 권한(Worker 범위 외). 본 판정 APPROVED는 gate 승인을 위한 권고 입력이다.

## Files

- `.orca/state/reports/task_e6f4570e785e-qa.md`: 신규 작성 — 본 보고서 (이번 작업에서 생성한
  유일한 파일). 소스/문서/설정/커밋 이력 수정 없음. 런타임 산출물(.env 읽기, DB alembic 왕복
  갱신, egg-info/dist/node_modules 재생성)은 전부 gitignore 대상 — git status 무변화.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| 명령 계약 #1 `pip install -e ".[dev]"` (backend/, venv 실행파일) | PASS exit 0 | `Successfully installed repolens-backend-0.1.0` (§재실행 표) |
| 명령 계약 #2 `ruff check .` | PASS exit 0 | `All checks passed!` |
| 명령 계약 #3 `ruff format --check .` | PASS exit 0 | `16 files already formatted` |
| 명령 계약 #4 `pytest` | PASS exit 0 | `1 passed, 1 warning in 0.27s` — warning은 httpx2 이관 예고(비치명, P0-6 결정 #1) |
| 명령 계약 #5 `npm ci` | PASS exit 0 | `added 66 packages ... found 0 vulnerabilities` |
| 명령 계약 #6 `npm run lint` | PASS exit 0 | oxlint 경고/오류 없음 |
| 명령 계약 #7 `npm test` | PASS exit 0 | vitest 5.1.2 `1 passed (1)` |
| 명령 계약 #8 `npm run build` | PASS exit 0 | `✓ built in 103ms`, 번들 해시 P0-6과 동일(`index-D8RSy87N.js`) |
| health smoke: 기동→GET /health→종료→포트 해제 | PASS | 200 + `{"status":"ok"}`; `Stop-Process -Id 20120`; `Get-NetTCPConnection -LocalPort 8000` empty; stub/자식 모두 소멸 (§캡처) |
| alembic `upgrade head`/`current`/왕복(`downgrade base`→`upgrade head`) | PASS | 전 명령 exit 0, 최종 `fdd62b51799c (head)`, DB 파일 12288 bytes 보존 (§캡처) |
| dev 서버 smoke `npm run dev`→5173→종료 | PASS | 200 + root div; `::1:5173` IPv6 listener; kill 후 포트 해제 (§캡처) |
| ci.yml YAML 파싱 (시스템 python 3.11.9 + pyyaml 6.0.3) | PASS | `PARSE OK`, top-level keys `['name', True, 'jobs']` (`on` quirk — P0-7과 동일) |
| ci.yml 구조 ↔ DEVELOPMENT.md §6 대조 | PASS | job/step 이름, run 명령열 #1–8 순서 1:1, 버전/cache/trigger/secrets 전항 일치 (§정적 검증) |
| 계약 표 mechanical diff (P0-6 ↔ DEVELOPMENT.md §4) | PASS | `TABLE IDENTICAL (8 rows)` |
| gitignore 행 인용 검증 (`git check-ignore -v`) | PASS | :6/:20/:25/:39/:41 + frontend :10/:11 전건 일치 |
| 시크릿 scan — 추적 파일 86건 | PASS 0매칭 | 패턴 5군, 값 미출력(파일:줄/len/shape만). 스캐너 control 7/7 매칭 + 빈값 미매칭; `\b` 결함 수정 후 재스캔 포함 (§안전 ①) |
| 시크릿 scan — 커밋 메시지 45건 (`git log --all`) | PASS 0매칭 | 동일 패턴, UTF-8 디코딩(cp949 결함은 QA 스크립트 측에서 수정) |
| shell/subprocess/os.system 0건 (backend/frontend 소스) | PASS | grep 0매칭 (§안전 ②) |
| GitHub 쓰기 작업 코드 0건 | PASS | 히트 4건 전부 설정 필드/독스트링 — API 호출 코드 없음 (§안전 ③) |
| analyzed 저장소 코드 실행 경로 0건 | PASS | 실행 프리미티브 0건(주석 1건 제외), workspace는 설정 문자열뿐 (§안전 ④) |
| 검증 전후 git status (소스 무변경 증명) | PASS | 시작: clean(무출력). 보고서 작성 후: `?? .orca/state/reports/task_e6f4570e785e-qa.md` 1건 외 변경 0 — 보고서 파일 외 수정 0 |

## Acceptance criteria

- [x] 완료 조건 전 항목에 증거(실측 출력) 첨부 — 원문↔증거 매핑 표 (§완료 조건 증거표, 5/5)
- [x] 명령 계약 8건 전부 실측 exit 0 (§재실행 표 — REJECTED/NEEDS_DECISION 근거 없음)
- [x] health smoke 200 + 포트 해제 관측, alembic 왕복 관측 (§각 캡처)
- [x] 문서(DEVELOPMENT.md/README 퀵스타트)↔실측 대조 기록 — **불일치 0건** (§문서 검증 표)
- [x] 안전 점검 4항목 기록 — 시크릿 패턴 0건, shell/subprocess 0건, GitHub 쓰기 0건, 실행 경로 0건 (§안전)
- [x] 판정은 보고서 내(APPROVED), worker_done outcome은 succeeded만 (REPORT_PROTOCOL §Report outcome vs lifecycle outcome 준수)

## Risks and limitations

- **CI 첫 실측 run 미관측**: 로컬 정적 검증(파싱+구조)만 수행 — 태스크 CONSTRAINTS상 push 후
  Coordinator 체크포인트 범위. runner 실제 동작(python/node 버전 해석, cache 키, 설치 로그)은
  첫 run에서 확인해야 한다(P0-7 Risks와 동일).
- **플랫폼 편향**: 전 실측은 Windows(관측 환경). 명령 계약은 cwd 기준 플랫폼 무관(P0-6/P0-7 결론)
  이나 비-Windows 실측 기록은 저장소에 없다.
- **venv 재사용**: #1 install은 기존 venv 재사용(사유 §재실행 표) — "클론 직후 처음부터 설치" 경로는
  검증하지 않았다. 단 이는 DEVELOPMENT.md가 안내하는 관행 경로이고 lockfile/정확 고정으로 재현성이
  보장되는 범위다(P0-6).
- **시크릿 스캔 한계**: 패턴 매칭 기반(5군) — 알 수 없는 형식의 시크릿은 miss 가능. 스캐너는
  positive control 7/7로 검증하였으나 오탐/오매칭 일반화는 보장하지 않는다. 스캔 범위는 git 추적
  파일+커밋 메시지("저장" 스코프)이며 gitignore된 런타임 파일(.env 등)의 값 자체는 검사 대상 아님.
- **smoke 수준**: 테스트는 각 1건 스모크(태스크 제약 — 비즈니스 로직 테스트는 후속 Phase).

## 발견 사항 (차단/비차단)

**차단 사항: 없음.**

비차단 관찰 (수정 금지 원칙대로 보고서만 기록):

1. pytest warning 1건(httpx→httpx2 deprecation) — P0-6 결정 #1대로 Phase 1 이관 유지. 실패 아님.
2. CI 첫 실측 run push 후 관측 필요 — 범위 내 로컬 검증은 통과, 잔여는 Coordinator 체크포인트.
3. P0-8 Risks #2(README `## 문서` 목록에 DEVELOPMENT.md 링크 부재)는 **현재 해소 상태** 확인
   (Coordinator가 제안① 수락, commit 0fb56bd) — 잔여 업무에서 제외 가능.
4. uvicorn 로그가 stderr로 나간다 — §7 종료 관례에는 영향 없으나(로그 PID+포트 해제로 종료 성공),
   향후 smoke 스크립트가 stdout만 기다리면 준비 대기가 실패한다(QA 스크립트 측 관찰).
5. `repository-intelligence-project.zip`이 워킹트리에 부재(추적 파일도 아님) — architect 보고서
   시점 이후 해소된 것으로 보이나 본 작업 개입/확인 이력 없음 (기록만).

## Remaining work

- Coordinator: 본 보고서 커밋(Worker는 commit/push 금지), Phase Gate 사용자 승인 절차, push
  체크포인트 후 CI 첫 run 실측 관측.
- Phase 1 이월(Phase 0 차단 아님, P0-6 보고서에서 계승): httpx2 전환 결정, alembic 템플릿 lint
  대응 정책, ruff 규칙셋 정책 유지 여부.

## Decisions requiring Coordinator/product-owner approval

- Phase Gate 절차상 다음 Phase 진입 승인 = 제품 오너(사용자). 본 QA 판정 **APPROVED**는 그
  승인을 위한 검토 입력이며, Worker가 승인 자체를 결정하지 않는다.