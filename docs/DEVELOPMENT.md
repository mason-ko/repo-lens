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

## 9. 로컬 저장소 매니저 (Phase 2)

Phase 2(Local Repository Manager) 기능의 로컬 사용·검증 안내이다. 전제: §2–§3 부트스트랩
완료 — 백엔드 `http://127.0.0.1:8000`(§2 항목 6), 프론트 dev 서버 `http://localhost:5173/`
(§3 항목 3), 그리고 §8 동기화로 저장소 목록이 수집되어 있어야 한다(요청 id가 목록에 없으면
항목별 `NOT_FOUND` — §7.3 오류 enum). 이 절의 모든 사실은 P2-1/P2-2/P2-3 보고서,
`docs/PROJECT_CONTEXT.md` §7.3 (Phase 2 통합 결정, 2026-12-27), `docs/ARCHITECTURE.md` §5
"단계별 책임"(Local Repository Manager — "사용자가 선택한 저장소만 관리 Workspace에 Clone
또는 업데이트합니다. 경로 검증, 중복 Clone 방지, 실패 복구를 담당합니다"), AGENTS.md 안전
규칙의 인용이다 — 보고서 출처는 문서 끝 §인용 출처 표에 통합한다.

**개요**: 선택한 저장소만 전용 Workspace에 clone하거나 업데이트한다(DEVELOPMENT_PLAN
Phase 2 목표 "선택된 저장소만 전용 Workspace에 Clone 또는 업데이트합니다" — ARCHITECTURE
§5 "단계별 책임"과 동일 책임). 실행 모델은 동기식 배치 요청 범위다
(§7.3 결정 1 — §7.2 결정 3과 동일한 선례; ARCHITECTURE §8의 작업 상태 machinery
(PENDING/RUNNING/SUCCEEDED)는 Phase 3 분석 파이프라인으로 이연되며, Phase 2의 "진행 상태 및
오류 저장"(작업 5)은 `local_path` 영속화(성공 상태) + 응답의 항목별 오류 분류로 충족한다 —
§7.3 결정 1).

**Workspace 레이아웃**: 클론 산출물은 `workspace/<owner>/<name>`에 생긴다 — GitHub 구조를
미러하고 owner 간 충돌을 피한다(§7.3 결정 2). `workspace/`는 gitignore 대상(`.gitignore:41`)이고
루트 설정 기본값은 `REPOSITORY_WORKSPACE=./workspace`이다(`.env.example:8`). 디렉토리
생성은 클론 서비스 owns한다 — clone 시 `workspace/<owner>`까지 서비스가 만들고
(`repository_clone.py:285`), 저장소 디렉토리 자체는 `git clone`이 생성한다(paths.py —
"Directory creation and clone orchestration are P2-3 scope"). 상대 경로(`./workspace`)는
저장소 루트 기준으로 해석된다(P2-3 보고서 D5 — SQLite URL 해석과 동일 관례, 프로세스 cwd
무관). 성공 시 `local_path`는 워크스페이스 상대 POSIX `owner/name`로 저장된다(§7.3 결정 6 —
기계 간 이식 가능, 사용 시마다 재검증).

**클론 엔드포인트** (`POST /repositories/clone`):

- body: `{"repository_ids": ["<uuid>", ...]}` — 요청당 1–100개 id. 빈 배열·100 초과·잘못된
  uuid는 pydantic `CloneRequest`(`min_length=1`/`max_length=100`)로 422다
  (`schemas/repositories.py:122-134`).
- 200 응답: `{"results": [...], "succeeded": <int>, "failed": <int>}` — 항목별
  `repository_id`/`status`(`SUCCEEDED`|`FAILED`)/`operation`(`clone`|`update`)/
  `local_path`(string|null)/`error`(null|`{code, message, retryable}`)
  (`schemas/repositories.py:21-34` 계약 docstring).
- **부분 실패는 200 시맨틱**이다: 항목 실패가 요청 전체를 실패시키지 않고 실패 항목은
  per-item `FAILED`로 응답에 실린다. 알 수 없는 id는 항목별 `NOT_FOUND`(요청 수준 404
  없음 — §7.3 오류 enum). `local_path`는 성공 시에만 설정되고 실패 항목은 항상 null이다.
- 실행은 동기식이라 요청이 배칭 완료까지 차단된다(§8 동기화 실행과 동일 유의 — §7.3
  결정 1). curl 예시:

  ```sh
  curl -X POST http://127.0.0.1:8000/repositories/clone -H "content-type: application/json" -d '{"repository_ids": ["<uuid>"]}'
  ```

**clone vs update 분기** (§7.3 결정 5): `local_path`가 non-null이고 대상 디렉토리가 존재하면
update(`git fetch --prune origin` → `git merge --ff-only origin/<default_branch>`, 둘 다
`FETCH_TIMEOUT_SECONDS`), 그 외에는 clone(`git clone <구성 URL> <target>` —
`CLONE_TIMEOUT_SECONDS`)이다(`repository_clone.py:284-311`). `local_path`는 "이전에 클론함"
플래그이고 디렉토리는 현재 `full_name` 세그먼트에서 파생된다(P2-3 보고서 D6 — GitHub
rename 시 다음 update가 새 `owner/name` 디렉토리로 라우팅된다). 중복 클론 방지의 두 번째
방어선은 git 자체의 기존 디렉토리 거부(`DIRECTORY_NOT_EMPTY`)이다(§7.3 결정 5).

**오류 코드** (항목별 `error.code` — 10종 enum + retryable, §7.3 오류 enum + 결정 8 미러):

| `code` | retryable | 발생 |
|---|---|---|
| `NOT_FOUND` | false | 알 수 없는 id — 항목별 실패(요청 수준 404 없음) |
| `AUTH_FAILED` | true | PRIVATE + 토큰 공백 사전 검사("GITHUB_TOKEN is not configured") 또는 git 인증 실패(403/access denied 계열) |
| `GIT_NOT_FOUND` | false | git 실행파일 없음 — `GitNotFoundError` 매핑 |
| `TIMEOUT` | true | timeout kill — clone 300s / fetch·merge 120s |
| `NETWORK` | true | DNS·연결·전송 실패(stderr whitelist) |
| `PATH_CONFLICT` | false | 해석 realpath가 workspace 루트 이탈(`WorkspacePathError` 매핑) |
| `DIRECTORY_NOT_EMPTY` | false | 클론 대상이 기존 비어 있지 않은 디렉토리(§7.3 결정 5 두 번째 방어선) |
| `MERGE_DIVERGED` | false | update merge가 fast-forward 불가(분기 이력) |
| `INVALID_NAME` | false | 세그먼트/`default_branch` 검증 실패 |
| `UNKNOWN` | false | whitelist 외 stderr 또는 예상 외 예외(로그 + rollback 후 항목별 보고) |

retryable: `NETWORK`/`TIMEOUT`/`AUTH_FAILED`가 true이고 나머지 코드는 false다(§7.3 결정 8 —
토큰 미설정 사전 검사 변형도 `AUTH_FAILED`로 retryable true, P2-3 보고서 D3). 분류 방식:
git stderr whitelist 패턴을 **대소문자 무시**로 매칭하고, 검사 순서는
DIRECTORY_NOT_EMPTY → AUTH_FAILED → NETWORK → MERGE_DIVERGED, 미매칭은 `UNKNOWN`이다
(`repository_clone.py:161-166`). AUTH_FAILED를 NETWORK보다 먼저 검사하는 근거: git이 HTTP
403을 "unable to access ... returned error: 403"로 감싸므로 NETWORK-first 순서는 고정된
403/access denied 패턴을 삼킨다(P2-3 보고서 D2). 실패 message는 스크러빙된 stderr의 첫 줄
요약(200자 cap + "...") 또는 코드별 고정 메시지다 — 원문 전체 에코 없음, 토큰 없음
(P2-3 보고서 D4).

**인증 태세** (§7.3 결정 4 + runner.py): PRIVATE 저장소만 토큰을 쓰고, 토큰은
서브프로세스 환경변수로만 주입된다 — `GIT_CONFIG_COUNT=1`/`GIT_CONFIG_KEY_0=http.extraheader`/
`GIT_CONFIG_VALUE_0=Authorization: Bearer <token>`(runner.py `_build_env` — 토큰이 요청된
경우에만 설정). argv(프로세스 목록에 노출)·`.git/config`·로그에 절대 남기지 않으며
(`GIT_TERMINAL_PROMPT=0`은 항상 설정 — credential prompt 없이 fail-fast), git 출력은
반환·로깅 전에 스크러빙(토큰 값 → `***`) 후 64KiB truncation된다(runner.py — 스크러빙이
truncation보다 먼저 수행돼야 경계 걸침 토큰이 완전 치환된다). 토큰이 비어/공백이면
subprocess 없는 항목별 `AUTH_FAILED` 사전 검사다("GITHUB_TOKEN is not configured" —
`repository_clone.py:381-390`, P1-2 커넥터 관행 미러). PUBLIC은 익명이다 — 토큰이 설정되어
있어도 `token=None`(P2-3 보고서 acceptance). PRIVATE 클론에는 §8의 `GITHUB_TOKEN` 설정이
필요하다.

**경로 안전** (§7.3 결정 2/3 + paths.py): 세그먼트(`owner`/`name`, git 인자로 쓰이는
`default_branch`)는 `^[A-Za-z0-9._-]+$`를 통과해야 한다 — 빈값·`.`/`..` 거부, 셸 메타문자·
슬래시·NUL·제어문자·비ASCII는 문자집합 하나로 거부된다. 매치는 `fullmatch`다(Python `$`는
trailing newline 직전에도 매치되어 `"repo\n"`이 통과하기 때문 — P2-1 보고서 결정 #2,
paths.py:23-28 주석). `resolve_repo_path`는 symlink까지 추적한 realpath(`Path.resolve`)가
workspace 루트 포함 관계에 있는지 검사한다(traversal·symlink escape 방어 —
ARCHITECTURE §10, paths.py:88-94). clone URL은 검증된 세그먼트에서만 구성한다
(`https://github.com/<owner>/<name>.git`, paths.py:97-109) — API가 제공한 `clone_url`은
git에 넘기지 않는다(미신뢰 입력 방어, §7.3 결정 3).

**timeout** (§7.3 결정 7): clone 300초 / fetch·merge 120초 — 모듈 상수다
(`CLONE_TIMEOUT_SECONDS`/`FETCH_TIMEOUT_SECONDS`, runner.py:41-42 — 설정 키 미추가).
timeout 도달 시 프로세스가 kill되고 항목별 retryable `TIMEOUT`가 반환된다(`timed_out=True`,
`exit_code=None` — runner.py:146-155).

**UI 동작 (저장소 목록 페이지)** (P2-2 보고서):

- 클론 버튼: 선택이 비어 있으면 비활성; 진행 중 "클론 중…" 라벨 + disabled(§8 동기화 버튼
  관례 미러).
- 행 상태: 클론 성공 행은 "클론됨" 배지 + `local_path` 표시; 실패 행은 message +
  `retryable`일 때 "재시도 가능" 배지; 클론 이력 없는 행은 "—" 표시.
- 실패 재시도: "실패 재시도" 버튼은 실패한 id만 다시 clone 호출한다(§7.3 결정 8 —
  멱등 엔드포인트 재호출, 자동 재시도 큐 없음).
- 라운드 요약: `클론 성공 N · 실패 N`; 요청 수준 실패는 "다시 시도"(P1-4 패턴).
- 클론 상태는 페이지 수명주기 클라이언트 상태다 — 영속화 없음(localStorage 등 일절
  없음; §7.3 결정 9, §7.2 결정 5의 refinement). `GET /repositories` 계약(필드 16종)은
  불변이며 클론 후 목록 쿼리를 invalidation하지 않는다(§7.3 결정 11).

**엣지 케이스** (P2-3 보고서 acceptance — 고정 계약, 실 git 통합 테스트로 검증):
`default_branch`가 null/empty면 update는 merge를 생략하고 fetch-only로 `SUCCEEDED`다;
빈 저장소 clone도 `SUCCEEDED`다; 분기 이력으로 `merge --ff-only`가 실패하면
`MERGE_DIVERGED`다.

**테스트 전략** (P2-1/P2-2/P2-3 보고서): fake-runner 주입 단위 테스트 —
`backend/tests/test_git_runner.py`(executor callable 주입), `test_workspace_paths.py`
(parametrized 73케이스), `test_repository_clone_service.py`(runner 파라미터 주입;
사전 검사의 0-subprocess assertion 포함) + 실 git 로컬 픽스처 통합 — `tmp_path` 합성
저장소로 clone→fetch→ff-only merge roundtrip·중복 클론 방지·빈 저장소·분기 merge
(네트워크 0·토큰 0; 실 git 통합이 잡아낸 spawn 버그 수정 사례 — P2-1 보고서) + API 레이어
`TestClient` — `backend/tests/test_repositories_api.py`(계약 shape·422·부분 실패 200·
사전 검사) + 프론트 단위 테스트(P2-2 보고서 Files 5파일). symlink escape 테스트는 이 OS에서
skip이다(WinError 1314 실측 — 스펙 허용 경로, P2-1 보고서).

**알 수 있는 한계** (P2-1/P2-3 보고서 Risks 인용):

- **실 GitHub clone/update 미실행**: 태스크가 네트워크를 금지해 통합 테스트는 로컬 합성
  픽스처만 사용한다 — 실계정 검증은 `GITHUB_TOKEN` 설정 후 사용자 측 항목이다(§8
  "실계정 검증 상태"와 동일한 대기 구조, P2-3 Risks).
- **동시성 잠금 없음**: 동시 중복 요청은 MVP 규모에서 허용되며 git의 기존 디렉토리 거부가
  두 번째 방어선이다(§7.3 이월 — P2-3 Risks).
- **stderr whitelist 분류의 오탐 가능**: exotic 조합(예: 저장소 이름에 "403"/"conflict"
  포함)에서 분류가 흔들릴 수 있다 — MVP 허용, QA 플래그(P2-3 Risks).

## 10. 정적 분석 엔진 (Phase 3)

Phase 3(Static Analysis Engine) 구현 사실·검증 결과 참조이다. **이 Phase에는 사용자 도달 가능
진입점이 없다** — 신규 API 엔드포인트·UI 없음(§7.4 결정 1 — 분석 트리거 API/UI는 Phase 7
이월), `run_analysis`는 application 계층 서비스 호출이다. 따라서 이 절은 §8–§9와 달리 실행
절차가 아니라 아키텍처·계약·한도·검증 사실의 문서화다(`docs/DEVELOPMENT_PLAN.md` Phase 3
완료 조건 매핑 — :102-105는 아래 "5 fixture 검증 요약", :106은 "테스트 전략 요약"에 있다).
전제: §2–§3 부트스트랩
완료, §8–§9 목록·클론 완료 — 분석 대상은 목록의 저장소 중 `local_path`가 non-null인 로컬
클론이다(§7.4 결정 9 — 로컬 클론 없는 저장소는 `error_summary`와 함께 run 실패). 이 절의 모든
사실은 P3-1/P3-2/P3-3/P3-3.1/P3-4 보고서, `docs/PROJECT_CONTEXT.md` §7.4(Phase 3 통합 결정,
2026-12-27), AGENTS.md 안전 규칙의 인용이다 — 보고서 출처는 문서 끝 §인용 출처 표에 통합한다.

**아키텍처 개요**: 데이터 흐름은 스캐너(`scan_repository` — P3-2 순수 수집기, 바이트만 읽고
아무것도 실행하지 않음) → 탐지기 5종(P3-3: manifests/documentation/testing/ci 파일 트리 탐지기
+ git_history 라이브 수집기) → 오케스트레이션(`run_analysis(session, settings, repository_id)`
— P3-4 동기 수명주기: RUNNING run 생성 → 워크스페이스 경계 검증 → 단일 경로 고정 스캔(TOCTOU)
→ 탐지기 소비 → fact 조립 → commit_sha 추출 → 영속화 → finish) → 영속화(P3-1
`create_analysis_run`/`finish_analysis_run`/`upsert_fact`, per-call commit)이다. 계층 위치는
ARCHITECTURE.md 3층 레이아웃을 따른다: 도메인(`backend/app/domain/analysis/` — 모델 + 상수 +
검증 헬퍼), 인프라(`backend/app/infrastructure/analyzers/` — 스캐너/탐지기 + P2-1
`git/runner.py` 소비), 애플리케이션(`backend/app/application/services/` — 오케스트레이션 +
영속화 헬퍼).

**ScanResult 출력 shape 요약** (P3-2 보고서 "ScanResult 출력 shape" 절 — P3-3/P3-4 소비
계약): `files`(ScannedFile: path·size_bytes·language·extension·is_binary·
content_excluded_reason), `total_files`/`total_bytes`/`directories_count`/
`empty_directories_count`/`binary_count`/`oversized_count`/`truncated`,
`language_counts`(lang → LanguageStat(files, code_bytes)), `other_extensions`(확장자별
카운트, 무확장자 `(none)` 센티널), `largest_files`(top 10), `symlinks`(path·
points_outside — 기록만, 미추적), `errors`(ScanError: path·kind),
`excluded_dirs_applied`/`skipped_dirs_count`/`content_excluded_counts`. 모든 경로는 저장소
루트 기준 상대 POSIX다(절대경로 미노출). `truncated=True`이면 전 통계는 부분치 — 상류는
UNKNOWN 처리 의무이다(§7.4 결정 4).

**FactCandidate 계약** (P3-3 보고서 worker 결정 1 — P3-4가 소비, 고정): frozen dataclass,
P3-1 검증 헬퍼 fast-fail. category 9종(§7.4 결정 7) 중 탐지기가 사용하는 것은 6종이다 —
`manifest`/`dependencies`/`documentation`/`testing`/`ci`/`git`; 나머지 3종
(`structure`/`languages`/`size`)은 P3-4 오케스트레이션이 생성한다. fact_key 어휘의 권위는
결정론적 모듈 상수다(예: `manifest.pyproject`, `testing.files`, `git.head_sha`,
`size.total_files`). source_type 매핑: manifest/dependencies → `MANIFEST`,
documentation/testing/ci → `FILE`, git → `GIT_HISTORY`, 오케스트레이션 사실 →
`STATIC_ANALYSIS`. value shape 규약: UNKNOWN → `{"errors":[...], "partial"?}`, 트리 매칭
presence → `{"paths":[정렬 상대 POSIX]}`, 매니페스트 의존성 → 파서별 구조화 payload + 캡 시
`truncated:true` + 정확한 `total_count`, git → head `{"sha"}` / branch `{"name"}` 또는
`{"state":"DETACHED"}` / count `{"count"}` / commits `{"commits":[...]}` / 빈 저장소
`{"reason":"empty_repository"}` — 권위는 각 모듈 + 테스트다.

**availability 규율과 status 매핑**: fact 수준 availability는 §7.4 결정 3, run 수준 status는
P3-4 매핑이다 — 수집 실패를 `ABSENT`로 매핑하는 것은 어떤 경우에도 금지다(§7.4 결정 3;
P3-3 테스트로 고정: GitNotFoundError ≠ ABSENT).

| 수준 | 값 | 의미 |
|---|---|---|
| fact | `ABSENT` | 스캔 완료 후 확정 부재 |
| fact | `UNKNOWN` | 수집 시도했으나 실패·차단·범위 밖·truncated |
| fact | `NOT_APPLICABLE` | 이 저장소에 해당 없음(예: 빈 저장소의 git 사실) |
| run | `FAILED` | 3경로 — `local_path` 부재 / 워크스페이스 경계 검증 실패 / 스캔 루트 오류; 예상 외 예외는 전파 대신 FAILED run으로 기록(zombie RUNNING 방지 — P3-4 worker 결정 5) |
| run | `PARTIALLY_SUCCEEDED` | 수집 오류·한도 유입 — scan errors / `truncated` 한도 / fact errors |
| run | `SUCCEEDED` | 수집 오류 0건 |

**설계상 UNKNOWN은 강등하지 않는다**(§7.4 결정 2-3): 존재-only 생태계 의존성 UNKNOWN, 빈
저장소 NOT_APPLICABLE은 완전한 정보이지 실패가 아니다("honest non-collection, never
`ABSENT`" — §7.4 결정 2).

**한도 표** (전부 모듈 상수 — 설정 키 미추가, §7.4 결정 4):

| 상수 | 값 | 권위 모듈 |
|---|---|---|
| `MAX_FILES` | 10,000 | `backend/app/infrastructure/analyzers/scanner.py:43` |
| `MAX_CONTENT_BYTES` | 1 MiB | `backend/app/infrastructure/analyzers/scanner.py:48` |
| `NUL_SNIFF_BYTES` | 8 KiB | `backend/app/infrastructure/analyzers/scanner.py:51` |
| `MAX_DEPENDENCIES_LISTED` | 500 | `backend/app/infrastructure/analyzers/manifests.py:62` |
| `GIT_RECENT_COMMITS_LIMIT` (git log `--max-count`) | 20 | `backend/app/infrastructure/analyzers/git_history.py:90` |
| `GIT_HISTORY_TIMEOUT_SECONDS` | 30초 | `backend/app/infrastructure/analyzers/git_history.py:87` |

의미(보고서 실측): `MAX_FILES` 도달 시 순회 중단 + `truncated=True`(정확히 한도 건이면
미절단 — P3-2 경계 테스트로 고정), 초과 콘텐츠는 통계 전용(콘텐츠 파싱 없음), 의존성 캡
초과는 `truncated:true` + 정확한 count. 제외 디렉토리는 이름 기준 임의 깊이 16종 상수
(`.git` 포함 — P3-2), symlink/junction은 미추적(기록만, 가리키는 방향 무관 — §7.4 결정 4).

**언어 지원 범위** (§7.4 결정 2): 의존성 파싱 baseline 4종 — pyproject.toml(`tomllib`
`[project]` + optional-dependencies), requirements.txt(비주석·비빈 줄), setup.py(**텍스트
파싱만 — 실행 금지**), package.json(dependencies/devDependencies/peerDependencies); 존재-only
생태계 7종(go.mod, Cargo.toml, pom.xml, build.gradle(.kts), Gemfile, composer.json,
*.csproj) → 매니페스트 PRESENT(경로) + 의존성 UNKNOWN(고정 사유 문구 "ecosystem not in
initial support scope"). 언어 감지는 확장자 기반 baseline 매핑 19종 + other 버킷(P3-2).
"실제 보유 레포에서 사용되는 생태계를 먼저 확인해 결정"(DEVELOPMENT_PLAN Phase 3 note)은
아직 실행 불가다 — `GITHUB_TOKEN` 대기(§8), baseline은 실 레포 확인 시 재검토 가능
(§7.4 결정 2).

**git 이력 수집 계약** (P3-3/P3-3.1): 읽기 전용 명령만 발급(HEAD·브랜치 쿼리·
`log --max-count=20` + 빈 저장소 변별 보조 `rev-parse --verify HEAD`/`rev-parse
--is-inside-work-tree` — P3-3 worker 결정 4), P2-1 runner 소비(`run_git`, cwd=repo_path,
토큰 미전달). runner는 git 출력을 UTF-8로 디코드한다(`encoding="utf-8"` +
`errors="replace"` — `backend/app/infrastructure/git/runner.py:146-147`; P3-3.1 수정: 수정
전 비아스키 커밋 제목에서 호스트 코드페이지(cp949) reader thread 크래시 → 빈 stdout → 거짓
"최근 커밋 없음" fact가 발생했고, replace는 레거시 인코딩 세이프티넷이다). commit_sha는
40-hex 검증한다(`_SHA_40_HEX` — git_history.py:103; 형식 불일치 → UNKNOWN, 이상 sha는
AnalysisRun에 통과 금지). 빈 저장소 → git 사실 4건 `NOT_APPLICABLE`
(`{"reason":"empty_repository"}`, 오류 아님); detached HEAD → `git.branch`
`{"state":"DETACHED"}` PRESENT(결정론적 상태 기록, 사실별 격리로 다른 사실 무영향);
GitNotFoundError → 전체 UNKNOWN.

**5 fixture 검증 요약** (P3-4 보고서 대조표 — tmp_path 합성 트리 + 실 git 로컬 저장소,
ground truth = 원본 파일/Git 정보의 정확 대조(카운트·경로·문자열 단위)):

| Fixture | ground truth 대조 범위 | run |
|---|---|---|
| 1 Python baseline 풀 | 의존성 리터럴 일치(pyproject 3건 / requirements 2건 주석 제거), 테스트·CI·문서 경로 정확, git 커밋 3건의 한국어 제목 왕복 | SUCCEEDED, commit_sha == 실 HEAD |
| 2 JS/TS 앱 | package.json 세 집합 카운트 정확(dependencies 2 / devDependencies 1 / peerDependencies {}), license ABSENT(확정 부재) vs readme PRESENT | SUCCEEDED |
| 3 존재-only 생태계 | go.mod/Cargo.toml 2건 PRESENT, dependencies.go/rust UNKNOWN + 고정 사유 문구, UNKNOWN과 ABSENT의 공존 구분 단정 | SUCCEEDED(설계상 UNKNOWN 미강등) |
| 4 빈 저장소 | git 사실 4건 NOT_APPLICABLE + reason, 스캔 기반 사실 정상(파일 카운트 2·readme PRESENT) | SUCCEEDED, commit_sha=None(§7.4 결정 11) |
| 5 대용량·특수 파일 | >1MiB·바이너리 NUL·유니코드 이름·중첩 깊이 — oversized_count·binary_count 정확 일치, 유니코드 경로 보존 | SUCCEEDED |

완료 조건 매핑(`docs/DEVELOPMENT_PLAN.md` Phase 3 완료 조건 :102-105): :102 "최소 5개 실제
또는 Fixture 저장소 분석" = 5 fixture; :103 "원본 파일 및 Git 정보와 결과 대조" = ground
truth 정확 대조(위 표); :104 "`UNKNOWN`과 `ABSENT` 구분" = fixture 3 공존 단정; :105
"대용량·특수 파일로 인한 실패 처리" = fixture 5 + P3-2 한도 테스트
(`test_analysis_limits.py`).

**제약 및 이월** (보고서 Risks 절에서 선별):

- **local_path vs full_name 경로 소 divergence** (P3-4 worker 결정 2): 분석은 `local_path`
  세그먼트를, P2-3 클론 라우팅은 `full_name` 세그먼트를 쓴다 — 클론 후 GitHub 저장소 이름이
  변경되면 클론은 새 디렉토리로 갱신하지만 분석은 기존 `local_path`를 본다. MVP 단일 로컬
  규모에서 수용; 양쪽 모두 세그먼트 검증 + containment 방어가 동일해 보안 차이는 없다.
- **read_failed 가시성 공백** (P3-4 Risks): 스캐너의 파일별 `read_failed` 제외는 오케스트레이션
  사실에 별도 surfacing되지 않는다(비매니페스트 읽기 실패는 드문 엣지케이스; 매니페스트 읽기
  실패는 UNKNOWN fact로 이미 유입된다).
- **other_extensions/content_excluded_counts 미영속화** (P3-4 Risks): 재평가 기준
  (확장자별 카운트)·제외 사유 카운트는 본 버전 fact 어휘에 없다(최소 MVP) — Phase 5 평가에서
  보강 후보이다.
- **프로덕션 FK PRAGMA 공백** (P3-1 Risks): SQLite `PRAGMA foreign_keys`는 기본 off이고
  `build_engine`이 설정하지 않는다 — 프로덕션 세션에서 FK 위반이 silently 통과할 수 있다
  (테스트는 엔진별 PRAGMA ON으로 거부를 검증). 후속 인프라 결정 사항이다.
- **분석 트리거 API는 Phase 7 이월** (§7.4 결정 1): 본 Phase는 신규 API 엔드포인트가 없다 —
  `AnalysisRepositoryNotFoundError` → 404 매핑과 "먼저 클론하라" 호출자 책임은 Phase 7 API의
  몫이다.
- **SHA-256 저장소 head UNKNOWN** (P3-3 Risks): 40-hex만 검증한다 — 64-hex(SHA-256, 드묾)는
  head 사실 `invalid_head_sha` UNKNOWN이며 다른 git 사실은 무영향이다(사실별 격리).

**테스트 전략 요약** (P3-1–P3-4 보고서): 단위 테스트(tmp_path 합성 트리) + 통합 테스트(실 git
로컬 픽스처) 관행 — 네트워크 0·실 토큰 0·저장소 코드 실행 0(setup.py 텍스트 파싱 trap
테스트, 스캐너 trap 파일 테스트, AST import 가드: 표준 라이브러리 + tomllib만 — 신규 의존성
0). Phase 3 신규: P3-1 21건 + P3-2 52건(49 passed + 3 skipped — symlink OS 거부, junction
테스트 2건이 대체) + P3-3 120건 + P3-3.1 3건 + P3-4 23건(단위 18 + 통합 5); 최종 전역
스위트는 `409 passed, 4 skipped`(P3-4 실측), 커맨드 계약 전부 exit 0이다.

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
| `.orca/state/reports/task_ae57372dc1b3-implementer.md` (P2-1) | §9 git runner 계약(env 토큰 주입·스크러빙·timeout 상수), workspace 경로 검증, fullmatch 근거, symlink skip |
| `.orca/state/reports/task_208b5900b434-implementer.md` (P2-2) | §9 UI 동작(클론 버튼·클론됨 배지·실패 재시도·요약), 클론 상태 영속화 없음 |
| `.orca/state/reports/task_e1f54a084a72-implementer.md` (P2-3) | §9 클론 서비스/API 계약, 오류 분류 순서 근거(D2), 엣지 계약, workspace 루트 해석(D5), 한계 Risks |
| `.orca/state/reports/task_7e86d493e09e-implementer.md` (P3-1, commit `b916bb1`) | §10 영속화 헬퍼 3종(per-call commit), 프로덕션 FK PRAGMA 공백 Risks, commit_sha nullable ruling(§7.4 결정 11) |
| `.orca/state/reports/task_f357fa26174f-implementer.md` (P3-2, commit `300fcb1`) | §10 ScanResult 출력 shape, 한도 상수·제외 16종·언어 매핑 19종, 절단 경계 테스트, 테스트 전략 |
| `.orca/state/reports/task_c0fa82fbce0f-implementer.md` (P3-3, commit `070a58a`) | §10 FactCandidate 계약(worker 결정 1), git 이력 수집 계약, 언어 지원 범위(존재-only 7종), SHA-256 head UNKNOWN Risks |
| `.orca/state/reports/task_129504cbb97d-implementer.md` (P3-3.1, commit `c69c677`) | §10 runner UTF-8 디코딩 수정(`encoding`/`errors`), 거짓 "최근 커밋 없음" fact 기제, replace 세이프티넷 근거 |
| `.orca/state/reports/task_675ed3267767-implementer.md` (P3-4, commit `3ad28b7`) | §10 status 매핑(FAILED 3경로/PARTIALLY_SUCCEEDED), 5 fixture 대조표, 제약·이월 Risks(local_path divergence 등) |
| `.github/workflows/ci.yml` | workflow 원문(job/step 이름, 버전, cache) |
| `.env.example`, `frontend/.env.example`, `frontend/package.json` | 키 구조, scripts(`dev`/`build`/`lint`/`test`) |
| `AGENTS.md` | 안전 규칙(토큰 비노출) |