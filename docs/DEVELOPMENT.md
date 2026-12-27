# 개발 실행 문서

이 문서는 이 저장소를 클론한 개발자가 로컬에서 실행하고 검증까지 재현하기 위한 안내이다.
`docs/DEVELOPMENT_PLAN.md` Phase 0 작업 10(README 및 개발 실행 문서 작성)에 따라 작성했으며,
완료 조건 중 "개발 명령이 문서화됨"을 충족한다.

**사실 기준:** 이 문서의 모든 명령·버전·경로는 기존 보고서와 결정 기록의 인용이다 —
독자적 재검증으로 새로 확인하거나 지어낸 사실이 아니다. 절별 출처는 문서 끝의 §인용 출처에
통합 목록으로 두었다. 명령의 기준은 §검증 명령 계약(P0-6 명령 계약)이며, 모든 명령은 지정 cwd에서
실행하고 exit 0을 기대한다 — P0-6이 8건 전부에 대해 실제 exit 0을 관측했다.

## 1. 요구 환경

스택 결정은 `docs/PROJECT_CONTEXT.md` §7.1(Phase 0 stack decisions, 2026-12-21)의 인용이다.
9건 결정 전문과 버전 호환성 근거는 `.orca/state/reports/task_109e9dc86b0f-architect.md`에 있다.

| 항목 | 값 | 출처 |
|---|---|---|
| Python | 3.13.x 라인 (로컬 관측 3.13.5) | §7.1 결정 1 — venv는 `py -3.13 -m venv .venv`로 명시 생성, PATH의 `python`(3.11.9)은 미사용 |
| Node.js | 26 LTS 라인 (로컬 관측 26.15.1) | §7.1 결정 2 |
| npm | Node 동봉 (로컬 관측 11.21.3) | §7.1 결정 4 + P0-7 보고서 로컬 실측 |
| 백엔드 의존성 관리 | pip + venv, `pyproject.toml` 정확 `==` 버전 고정 | §7.1 결정 4 + lockfile 전략 |
| 프론트 의존성 관리 | npm, `package-lock.json` 커밋 | §7.1 결정 4 + lockfile 전략 |
| 백엔드 lint/format | ruff 0.17.8 | §7.1 결정 5 |
| 백엔드 테스트 | pytest 9.2.0 | §7.1 결정 8(P0-6 이연) → P0-6 보고서에서 실제 통과로 호환 확인 |
| 프론트 테스트 러너 | vitest 5.1.2 | §7.1 결정 6 + P0-6 보고서 |
| 저장소 구조 | 단일 저장소, `backend/` + `frontend/` 2패키지 레이아웃 | §7.1 결정 7 |

**Lockfile 전략**(§7.1, Coordinator 관례): backend는 `pyproject.toml`에 정확 버전을 고정하고,
frontend는 `package-lock.json`을 커밋한다.

관측 명령은 Windows 기준이다(저장소의 개발 환경). 명령 계약은 cwd 기준이므로 플랫폼 무관하다
(P0-6 결론, P0-7 보고서 Risks에 기록) — 그 외 플랫폼에서는 venv의 해당 실행파일을 대신 사용한다.

## 2. 백엔드 부트스트랩 + 실행

전제: 저장소 클론 완료. cwd 표기는 모두 저장소 루트 기준 상대 경로이다.

1. **루트 환경 파일 복사**: `.env.example` → `.env` (키 구조 그대로 보존 — P0-3 보고서 §설정 처리).
   키 구조: `APP_ENV` / `APP_HOST` / `APP_PORT` / `DATABASE_URL` / `REPOSITORY_WORKSPACE` /
   `GITHUB_TOKEN` / `LLM_*` / `VITE_API_BASE_URL`. `.env`는 gitignore 대상(`.gitignore:6`)이라
   커밋하지 않으며, 실제 `GITHUB_TOKEN`을 저장소나 로그에 남기지 않는다(AGENTS.md 안전 규칙).
   백엔드 `Settings`는 루트 `.env`를 `env_file`로 읽는다(`backend/app/core/config.py` 기준
   저장소 루트 — P0-3 보고서).
2. **`workspace/` 디렉터리 생성**: 루트 `workspace/` 빈 디렉터리(`REPOSITORY_WORKSPACE=./workspace`
   대응 — P0-3 보고서가 로컬 생성, gitignore 대상). git 클론에는 빈 디렉터리가 포함되지 않으므로
   필요한 경우 직접 생성한다.
3. **venv 생성** (cwd `backend/`): `py -3.13 -m venv .venv` → `backend/.venv` (§7.1 결정 1 +
   P0-3 보고서; `.gitignore`의 `.venv/` 패턴으로 커버).
4. **의존성 설치** (cwd `backend/`): `pip install -e ".[dev]"` (명령 계약 #1). 로컬 Windows에서는
   venv를 활성화하거나 venv 실행파일을 직접 호출한다(계약 preamble 관례) — P0-3 관측 형태:
   `.venv/Scripts/python.exe -m pip install -e ".[dev]"`.
5. **DB migration** (cwd `backend/`): `alembic upgrade head` → `alembic current` (P0-5 실측 —
   상세는 §5).
6. **서버 실행** (cwd `backend/`):
   `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
   (P0-3/P0-5 smoke 관측 명령).
7. **health 확인**: `GET http://127.0.0.1:8000/health` → HTTP 200 + `{"status":"ok"}` (P0-3 관측).

서버 종료 절차는 §7(Windows 프로세스 종료 관례)을 참조한다.

## 3. 프론트엔드 부트스트랩 + 실행

1. **환경 파일 복사**: `frontend/.env.example` → `frontend/.env` (P0-4 보고서 — `VITE_API_BASE_URL`
   연동; Vite가 dev/build 시 이 파일을 읽는다 — `frontend/.env.example` 주석). gitignore 커버
   (루트 `.gitignore:6`).
2. **의존성 설치** (cwd `frontend/`): `npm ci` (명령 계약 #5 — `package-lock.json`
   lockfileVersion 3 기준, P0-7 보고서).
3. **dev 서버 실행** (cwd `frontend/`): `npm run dev` → `http://localhost:5173/` (P0-4 관측:
   `VITE v8.4.5 ready`, `➜ Local: http://localhost:5173/`, curl HTTP 200). API base는
   `VITE_API_BASE_URL=http://127.0.0.1:8000`(백엔드)이며 `frontend/.env.example` 값과
   `src/config.ts` fallback이 동일하다(P0-4). Windows 유의: vite dev 서버는 `[::1]:5173`
   (IPv6 localhost)에 리스닝한다(P0-4 §Verification 비고).
4. **빌드 + 타입체크** (cwd `frontend/`): `npm run build` = `tsc -b && vite build`
   (명령 계약 #8 + `frontend/package.json` scripts).

## 4. 검증 명령 계약

P0-6 보고서(`.orca/state/reports/task_1acf9e1a4e25-implementer.md`) §"P0-7용 최종 명령 계약"의
인용 원문이다. P0-6이 아래 8건 전부에 대해 실제 exit 0을 관측했다(P0-6 보고서 §Verification).

> 모든 명령은 아래 cwd에서 실행하며 exit 0을 기대한다. 로컬 Windows는 venv 실행파일을 직접
> 호출(또는 venv 활성화)하면 동일한 명령이 동작한다.

| # | 패키지 | cwd | 명령 | 역할 | 기대 |
|---|---|---|---|---|---|
| 1 | backend | `backend/` | `pip install -e ".[dev]"` (Python 3.13) | 의존성 설치(정확 `==` 고정) | exit 0 |
| 2 | backend | `backend/` | `ruff check .` | lint | exit 0 |
| 3 | backend | `backend/` | `ruff format --check .` | format 검사 | exit 0 |
| 4 | backend | `backend/` | `pytest` | 테스트(health 스모크 1건) | exit 0 |
| 5 | frontend | `frontend/` | `npm ci` | 의존성 설치(lockfile 고정) | exit 0 |
| 6 | frontend | `frontend/` | `npm run lint` | lint(oxlint, 템플릿 기본) | exit 0 |
| 7 | frontend | `frontend/` | `npm test` | 테스트(vitest run, 스모크 1건) | exit 0 |
| 8 | frontend | `frontend/` | `npm run build` | 빌드 + 타입체크(`tsc -b && vite build`) | exit 0 |

계약 참고(인용):

- 로컬 Windows 등가: `backend\.venv\Scripts\ruff.exe check .`,
  `backend\.venv\Scripts\ruff.exe format --check .`,
  `backend\.venv\Scripts\python.exe -m pytest` (cwd `backend/`).
- pytest는 `backend/pyproject.toml`의 `[tool.pytest.ini_options]`를 자동 인식
  (`configfile: pyproject.toml` 관측) — cwd를 `backend/`로 유지해야 `testpaths` 해석이 정확하다.
- `npm test`는 watch 모드가 아닌 `vitest run` — CI에서 종료하지 않는다.

## 5. DB / Alembic 관례

- **SQLite 경로**: DB 파일은 `<저장소 루트>/repository_intelligence.db`이다. `DATABASE_URL`의
  상대 경로(`sqlite:///./repository_intelligence.db`)는 **저장소 루트 기준**으로 해석된다 —
  `resolve_database_url`(P0-5 관례: cwd 무관 안정, 루트 `.env`는 원본 유지, 해석은 코드 측 수행).
- **gitignore**: `*.db` 패턴(`.gitignore:39`) — 런타임 산출물이며 커밋 대상이 아니다(P0-5).
- **alembic 위치 관례**: `backend/alembic.ini` + `backend/alembic/`(alembic init 기본 레이아웃),
  명령은 `backend/`에서 실행한다(P0-5 관례).
- **명령** (cwd `backend/`, P0-5 실제 실행 관측): `alembic upgrade head`(baseline 적용) →
  `alembic current` → `fdd62b51799c (head)`. `downgrade base` ↔ `upgrade head` 왕복도 관측됨.
- **baseline은 의도적으로 빈 migration이다**: Phase 0은 migration 기반만 요구하며, 첫 도메인
  테이블은 DEVELOPMENT_PLAN Phase 1 작업 4에 등장한다(P0-5 구조 근거). `target_metadata = None`은
  Phase 1의 declarative Base 생성 시점까지 유지(P0-5).
- `downgrade base`는 DB 파일을 삭제하지 않는다(버전 row만 제거 — P0-5 Risks #2).

## 6. CI 매핑 요약

출처: `.github/workflows/ci.yml` 원문 + P0-7 보고서
(`.orca/state/reports/task_df20fe55a975-implementer.md`).

- **workflow**: 이름 `CI`, 트리거 `push`(branches: `[main]`) + `pull_request`(무필터),
  runner `ubuntu-latest`. 2개 job은 `needs` 없이 독립 병렬 실행되고 secrets/env를 쓰지 않는다.
- **Action 버전**: 현재 major로 고정 — `actions/checkout@v7`, `actions/setup-python@v7`,
  `actions/setup-node@v7`(P0-7이 작성 시점 2026-12-21 GitHub API로 조회·검증).
- **cwd 매핑**: 각 job의 `defaults.run.working-directory`가 계약의 cwd(`backend` / `frontend`)에
  직접 대응한다(P0-7 매핑 방식).

| job | setup | step ↔ 명령 계약 |
|---|---|---|
| `backend (ruff + pytest)` | setup-python `python-version: "3.13"`, pip cache(`backend/pyproject.toml` 기준) | `Install (command #1: pip install -e ".[dev]")` → `Lint (command #2: ruff check .)` → `Format check (command #3: ruff format --check .)` → `Test (command #4: pytest)` |
| `frontend (lint + test + build)` | setup-node `node-version: "26"`, npm cache(`frontend/package-lock.json` 기준) | `Install (command #5: npm ci)` → `Lint (command #6: npm run lint)` → `Test (command #7: npm test)` → `Build (command #8: npm run build)` |

step 이름 관례는 `'<역할> (command #N: <명령>)'`이다 — Actions UI에서 각 step이 계약 몇 번
명령인지 1:1로 읽힌다(P0-7).

## 7. Windows 개발 유의

프로세스 종료 관례(P0-3 보고서 Risks #1 + P0-5 보고서 Risks #1):

- **Git Bash `kill $!`는 실패한다**: `$!`(MSYS pid)는 uvicorn의 실제 Windows 프로세스를 종료하지
  못한다(P0-3 관측) — `Stop-Process -Id <실제 Windows PID> -Force`로 종료했다.
- **venv `python.exe`는 런처 stub이다**: `backend/.venv/Scripts/python.exe`는 베이스 인터프리터의
  복사본이 아니라 실제 프로세스를 자식으로 spawn하는 런처다(P0-5 실측: stub PID → 자식
  `Python313\python.exe`). 따라서 stub PID와 uvicorn 로그의 `Started server process [N]` PID가
  서로 다를 수 있다.
- **관례**: ① uvicorn 로그의 `Started server process [N]` PID로 종료한다(가장 권위적 — P0-5
  관례 제안 ①), ② 종료 후 반드시 `Get-NetTCPConnection -LocalPort <port>`로 포트 해제를 확인한다
  (P0-3/P0-5). P0-5 실측에서 stub PID에 대한 `Stop-Process -Force`도 트리 전체 종료를 보장했다
  (2회 검증) — 두 방식 모두 사용 가능하나 포트 해제 확인은 필수이다.
- Git Bash `$!`에 대한 경고는 유효하다(P0-5 Risks #1).

## 8. 저장소 동기화 (Phase 1)

Phase 1(GitHub Repository Discovery) 기능의 로컬 사용·검증 안내이다. 전제: §2–§3 부트스트랩
완료 — 백엔드 `http://127.0.0.1:8000`(§2 항목 6), 프론트 dev 서버 `http://localhost:5173/`
(§3 항목 3). 이 절의 모든 사실은 P1-2/P1-3/P1-4 보고서, `docs/PROJECT_CONTEXT.md` §7.2
(Phase 1 통합 결정, 2026-12-27), `docs/ARCHITECTURE.md` §10, AGENTS.md 안전 규칙의 인용이다 —
보고서 출처는 문서 끝 §인용 출처 표에 통합한다.

**토큰 설정 (`GITHUB_TOKEN`)**:

- 루트 `.env`의 `GITHUB_TOKEN`에 개인 액세스 토큰(PAT)을 입력한다 — 키 구조는 `.env.example`
  준수(주석: "Store the token securely; do not commit a real token"), 백엔드 `Settings`는 루트
  `.env`를 읽는다(`backend/app/core/config.py`의 `github_token` 필드 — "GitHub - secret; never
  log the value").
- 읽기 권한 scope를 권장한다: MVP는 GitHub 쓰기 권한을 요청하지 않는다(ARCHITECTURE §10
  "GitHub 쓰기 권한은 MVP에서 요청하지 않습니다" + AGENTS.md 안전 규칙).
- `.env`는 gitignore 대상(`.gitignore:6`)이며 커밋하지 않는다 — 실제 토큰은 저장소나 로그에
  남기지 않는다(§2 항목 1, AGENTS.md 안전 규칙).
- 토큰 비노출은 커넥터가 보장한다: 토큰 값은 어떤 예외 메시지·로그에도 포함되지 않으며(P1-2 —
  str/repr/caplog 테스트로 검증), API 응답에도 나타나지 않는다(§7.2 결정 6 — P1-3 응답
  비노출 테스트로 검증).
- 빈/공백 토큰 사전 검사: HTTP 호출 전에 "GITHUB_TOKEN is not configured" 메시지로
  `GitHubAuthError`(P1-2) — API는 이를 401로 매핑한다(§7.2 결정 6).

**동기화 실행** — UI 버튼과 API 호출은 동일한 동기 오케스트레이션(`run_sync`: 저장소 목록
전체 수집 → 레코드별 upsert → 카운트 집계, P1-3)을 호출한다. 수집 대상은
`GET https://api.github.com/user/repos`(`per_page=100`, `sort=full_name`, 빈 페이지까지 루프;
안전 상한 50페이지 = 저장소 최대 5000개, 상한 도달 시 warning 로그 — §7.2 결정 8, P1-2):

- **UI**: 저장소 목록 페이지의 동기화 버튼(아래 "UI 동작" 참조) — 진행 중 disabled
  ("동기화 중…"), 완료 후 결과 요약 표시.
- **API** (백엔드 기동 후):

  ```sh
  curl -X POST http://127.0.0.1:8000/repositories/sync
  ```

  200 응답은 4카운트 요약(P1-3 계약)이다: `{"fetched": <int>, "created": <int>, "updated":
  <int>, "unchanged": <int>}` — UI는 이를 `가져옴 N · 신규 N · 업데이트 N · 변경 없음 N`으로
  표시한다(P1-4). 동일 데이터 재동기화 시 중복 레코드는 생성되지 않는다(created→0,
  unchanged→N, 행 수 불변 — P1-3). 실행은 동기식이라 요청이 수집 완료까지 차단된다
  (§7.2 결정 3) — 대량 계정(수천 레포)에서는 long-running일 수 있으나 MVP 단일 계정 규모에선
  허용 범위이다(P1-3 Risks #3).

**조회 API**:

- `GET /repositories` → 200 `{"items": [...], "count": <int>}` (P1-3 계약; 빈 목록은
  `{"items": [], "count": 0}` — uvicorn smoke에서 관측, P1-3):

  ```sh
  curl http://127.0.0.1:8000/repositories
  ```

- 아이템 필드는 16종이다(`local_path` 제외 — 내부 필드, Phase 2, §7.2 결정 2): `id`,
  `provider`, `external_id`, `full_name`, `name`, `description`, `visibility`, `html_url`,
  `clone_url`, `default_branch`, `created_at_remote`, `updated_at_remote`,
  `last_commit_at_remote`, `last_synced_at`, `created_at`, `updated_at` — 타임스탬프는
  ISO 8601 문자열이다(§7.2 결정 2).
- 정렬 관례: `updated_at_remote` DESC, NULLS LAST, 타이브레이크 `full_name` ASC (P1-3).
- CORS: dev origin(`http://localhost:5173`, `http://127.0.0.1:5173`) 허용, credentials 없음
  (§7.2 결정 4 + P1-3 구현) — 프론트 호출에 별도 설정이 필요 없다.

**오류 코드** (P1-3 계약 매핑, §7.2 결정 6):

| HTTP | `code` | 설명 |
|---|---|---|
| 401 | `AUTH_FAILED` | 토큰 무효·미설정 — 사전 검사 메시지 "GITHUB_TOKEN is not configured" 포함 |
| 429 | `RATE_LIMITED` | GitHub rate limit — `retry_after`(초 정수 또는 null) |
| 502 | `GITHUB_UNREACHABLE` | 네트워크·5xx·응답 불가 — 아이템 단위 스키마 위반(pydantic `ValidationError`)도 이 버킷으로 매핑(Coordinator 결정, P1-2 Risks #3 이월) |
| 500 | (계약 코드 없음) | 매핑 외 upstream 오류(예: 404)는 전파되어 FastAPI 일반 500 — 프론트는 `HTTP_<status>` 폴백으로 degrade(P1-3 Risks #2, P1-4 폴백 관례) |

UI는 code별 안내를 표시한다: 401 → GITHUB_TOKEN 설정 안내(토큰 자체는 다루지 않음), 429 →
retry_after 초 표시, 502 → 연결 실패 안내(P1-4).

**UI 동작 (저장소 목록 페이지)** (P1-4 — fetch mock 기반 검증; 실백엔드 연동 스모크는
P1-4 Risks #1의 권장 후속 항목):

- 행 = 체크박스 + `full_name`(새 탭 `html_url` 링크) + visibility 배지(PUBLIC=green /
  PRIVATE=amber) + `description`(null→"—") + `default_branch` + `updated_at_remote` +
  `last_synced_at`.
- 동기화 버튼: 진행 중 disabled("동기화 중…") → 결과 요약
  `가져옴 N · 신규 N · 업데이트 N · 변경 없음 N`; 실패 시 code별 안내(위 표).
- 선택: 행 체크박스 → 클라이언트 측 상태만 유지 + "N개 선택됨" 카운트 — **영속화 없음**
  (localStorage 등 일절 없음; 영속화는 Phase 2부터 — §7.2 결정 5).
- 4상태: 로딩(skeleton) / 오류(메시지 + "다시 시도" 버튼) / 빈 목록("저장소가 없습니다 —
  동기화 버튼을 눌러…") / 목록.

**신규 클론 주의 (migration)**: `repositories` 테이블은 migration `28f5a548b0c3`가 생성한다 —
§2 항목 5의 `alembic upgrade head`(cwd `backend/`, §5 관례)가 `fdd62b51799c -> 28f5a548b0c3`
("create repositories table", 실 DB 관측 — P1-3)을 적용하며, `alembic current`는
`28f5a548b0c3 (head)`가 된다. §5의 "baseline은 의도적으로 빈 migration, 첫 도메인 테이블은
Phase 1에 등장"은 이 migration으로 실현된다.

**실계정 검증 상태 (대기)**: `GITHUB_TOKEN` 미설정 상태로 "실제 계정의 저장소 목록 수집"
(Phase 1 완료 조건, `docs/DEVELOPMENT_PLAN.md`)은 **미실행**이다 — 사용자 설정 대기 항목으로
남아 있다(§7.2 결정 7, P1-2 Risks #2, P1-3 Risks #1). 계약면(엔드포인트·페이지네이션
파라미터·필드 매핑·오류 매핑·재동기화 중복 없음)은 MockTransport/fake 커넥터 기반 테스트로
전부 검증 완료(P1-2/P1-3) — 토큰 설정 후 실계정 동기화 검증이 별도로 필요하다.

## 인용 출처

| 출처 | 용도 |
|---|---|
| `docs/DEVELOPMENT_PLAN.md` Phase 0 작업 10 + 완료 조건 | 태스크 근거("개발 명령이 문서화됨") |
| `docs/PROJECT_CONTEXT.md` §7.1 | 환경/스택 결정(9건), lockfile 전략 |
| `.orca/state/reports/task_109e9dc86b0f-architect.md` (Phase 0 개발 준비 조사) | 버전 매트릭스·호환성 근거 원문 |
| `.orca/state/reports/task_7f5e4a7b0972-implementer.md` (P0-3) | venv 부트스트랩, .env 복사, uvicorn/health smoke, Windows 종료 Risks #1 |
| `.orca/state/reports/task_df0d45aa34c1-implementer.md` (P0-4) | frontend .env.example→.env, dev 서버(5173) 관측, vite IPv6 비고 |
| `.orca/state/reports/task_765b59034b5e-implementer.md` (P0-5) | SQLite 경로 관례, alembic 관례/baseline, 종료 관례 Risks #1 |
| `.orca/state/reports/task_1acf9e1a4e25-implementer.md` (P0-6) | §검증 명령 계약(8건 + 참고) |
| `.orca/state/reports/task_df20fe55a975-implementer.md` (P0-7) | §CI 매핑, 액션 버전 조회, npm/node 로컬 관측값 |
| `.orca/state/reports/task_05710cd5c1fa-implementer.md` (P1-2) | §8 토큰 사전 검사 메시지, 엔드포인트·페이지네이션 파라미터, 커넥터 토큰 비노출 보장, ValidationError 502 버킷 근거 |
| `.orca/state/reports/task_f7331252f4f8-implementer.md` (P1-3) | §8 API 계약 shape, 오류 코드 매핑, 정렬 관례, CORS, migration 실행 관측, 동기 실행 Risks |
| `.orca/state/reports/task_7f6210e9110e-implementer.md` (P1-4) | §8 UI 동작(목록·배지·동기화 버튼·선택·4상태), 동기화 요약 포맷, 선택 영속화 없음 |
| `.github/workflows/ci.yml` | workflow 원문(job/step 이름, 버전, cache) |
| `.env.example`, `frontend/.env.example`, `frontend/package.json` | 키 구조, scripts(`dev`/`build`/`lint`/`test`) |
| `AGENTS.md` | 안전 규칙(토큰 비노출) |