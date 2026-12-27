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

## 11. Evidence Engine (Phase 4)

Phase 4(Evidence Engine) 구현 사실·검증 결과 참조이다 — 목표는 "수집한 사실을 검증
가능한 Evidence로 저장"이다(`docs/DEVELOPMENT_PLAN.md` :111). **이 Phase부터 사용자
도달 가능 API 진입점이 있다**: lookup·validate 엔드포인트 2종(§7.5 결정 10 API
shape(:159) — DEVELOPMENT_PLAN Phase 4 작업 7-8), 분석 트리거 API/UI는 계속
Phase 7 이월이다(§7.4 결정 1 계승). 완료 조건 4건(:123-127) 요약 — :124 "모든
주요 Fact에 출처가 연결됨", :125 "파일 근거가 실제 파일에서 재확인 가능", :126
"잘못된 경로·줄 범위 거부", :127 "분석 실행 간 근거가 섞이지 않음"; 항목별 검증은
§11.4 대조표에 있다. 전제: §2–§3 부트스트랩, §8–§9 목록·클론, §10 분석 완료 —
Evidence는 `local_path`가 non-null인 로컬 클론의 `run_analysis` 수명주기 안에
발급된다(§7.5 결정 5 issuance integration(:154)). 이 절의 모든 사실은
P4-1/P4-2/P4-3/P4-4 보고서, `docs/PROJECT_CONTEXT.md` §7.5(Phase 4 통합 결정,
2026-12-27), `docs/DATA_MODEL.md` §2 Evidence(:68-85), AGENTS.md 안전 규칙의
인용이다 — 보고서 출처는 문서 끝 §인용 출처 표에 통합한다.

### 11.1 Evidence 도메인 모델

`Evidence`는 DATA_MODEL §2(:72-83)의 12필드를 그대로 따르며 스키마 추가가 금지되어
있다(§7.5 결정 2(:151) — 태스크 텍스트의 "13종"은 "필드:" 헤더 행 포함 오기로,
P4-1 worker 결정 1이 DATA_MODEL 열거 12종으로 ruling). 핵심 계약(필드 나열 대신):

- **source_type 5종**(`GITHUB_METADATA`/`GIT_HISTORY`/`FILE`/`MANIFEST`/
  `STATIC_ANALYSIS` — DATA_MODEL :76): 상수 `EVIDENCE_SOURCE_TYPES`
  (`backend/app/domain/evidence/models.py:47`) + app 레이어 fast-fail 검증
  (스키마 CHECK 없음 — P3-1 관행).
- **validity_status 3종**(`VALID`/`STALE`/`UNAVAILABLE` — DATA_MODEL :83):
  `EVIDENCE_VALIDITY_STATUSES`(models.py:58) — 발급 행은 전부 VALID로 시작하고
  STALE/UNAVAILABLE는 재검증 가능(§7.5 결정 7 lifecycle(:156) — §11.3).
- **category 어휘 공유**: analysis 도메인의 `validate_category`를 재수출(복사
  아님) — `FACT_CATEGORIES` 9종(`backend/app/domain/analysis/models.py:48`)이
  fact↔evidence 단일 집합이다(§7.5 결정 3(:152)). `fact_key` 컬럼은 없어 연결은
  category 수준 `(analysis_run_id, category)`이고 사실 단위 precision은 DATA_MODEL
  갭으로 flag되어 오너 검토 대기이다(§7.3 선례: 갭은 flag, silent patch 없음).
- **content_hash/excerpt/locator 규율**: `content_hash` nullable — 발급 시점
  원시 바이트의 sha256 hex 64자(FILE/MANIFEST grounding만, 결정 7(:156));
  `excerpt` nullable — 2048바이트 상한(`EVIDENCE_EXCERPT_MAX_BYTES`,
  models.py:64; UTF-8 바이트 기준, 초과 fast-fail·silent 절단 금지 — 결정
  8(:157)); `locator_json` nullable — line range는 1-based inclusive
  `{line_start, line_end}`로 발급 시 결정론적으로 파생 가능한 경우에만 설정된다
  (`validate_locator` shape guard — models.py:103; 줄 번호 발명 금지 — AGENTS.md).
- **일관성·ID·append-only**: run과 repository가 동일 저장소를 가리킨다는 규칙
  (DATA_MODEL :85)의 런타임 가드는 영속화 측 `issue_evidence`
  (`backend/app/application/services/evidence_persistence.py:68` — 불일치 시 DB
  touch 이전 ValueError) + FK 2종이다(결정 2). ID는 서버 발급 UUID4이고
  클라이언트 공급은 영구 금지다(결정 4(:153) — DATA_MODEL :181 위조·조작 방지).
  unique 제약은 없다(append-only) + lookup index `(analysis_run_id, category)`
  (models.py:160-166; 결정 10 lookup 필터 지원).

영속화 헬퍼 4종(`issue_evidence`/`set_validity_status`/`get_evidence`/
`list_evidence` — evidence_persistence.py:68/124/143/148, per-call commit, P3-1
관행 미러)와 마이그레이션 1건(`ad7dcf45b38f` — `evidence` 테이블 12 컬럼 + FK
2종 + index, head `2fa00e246106` 이후)이 있다 — `alembic upgrade head` 후
`current` = `ad7dcf45b38f`, round trip + `alembic check` 실측(P4-1 보고서).
Phase 4 나중 태스크에 신규 migration은 없어 head는 `ad7dcf45b38f`로 유지된다
(§5 관례).

### 11.2 근거 발급 (issuance)

진입점은 `issue_run_evidence(session, *, run, repository, repo_path, scan, facts)`
이다(`backend/app/application/services/evidence_issuance.py:674` — 고정 서명)고
`run_analysis` 수명주기에 통합된다(`analysis_orchestration.py:485` — fact
영속화 직후·finish 직전, "Facts + Evidence Persistence" 단일 단계 —
ARCHITECTURE.md:149; §7.5 결정 5(:154)). FAILED 3경로는 발급 자체를 건너뛰고
(zero row), PARTIALLY_SUCCEEDED는 부분 발급이다. 발급 순서는 결정론적이다:
① GITHUB_METADATA → ② fact 조립 순서 category별 정책 → ③ coverage grounding
(category 사전 정렬).

**5 source_type 발급 매핑**(P4-2 보고서 고정표 — observation 어휘 전체도 테스트로
pin된다):

| 소스 | source_type | 행 수·조건 | locator | excerpt / content_hash |
|---|---|---|---|---|
| repository 행 | `GITHUB_METADATA` | run당 1건 — 최우선 발급(FAILED 제외); 어휘는 행 요약(`full_name`/`visibility`/`default_branch`) | None | None |
| documentation/testing/ci 경로 | `FILE` | PRESENT 경로별, 사실당 ≤20(`FILE_SAMPLE_LIMIT` — issuance.py:157, P3-3 미러) | None | 읽기 성공 시 ≤2KiB + sha256 / 실패 시 None + 사유 suffix |
| structure.symlinks 샘플 | `FILE` | 링크별 ≤20 — **링크는 추적하지 않음** | None | **상시 None**(내용 미읽음 — §7.4 결정 4 계승) |
| 매니페스트 경로 | `MANIFEST` | 경로별; dependencies 요약은 observation에 병합(중복 행 없음) | 결정론적 파생 시에만(requirements 줄 스캔 / pyproject `[project]` dependencies 블록) | FILE 정책과 동일 |
| git 커밋 | `GIT_HISTORY` | 커밋당 1건 ≤20(`GIT_RECENT_COMMITS_LIMIT` — §10 한도 표) | `{"commit_sha": <40-hex>}`(issuance.py:597) | None(어휘는 observation 전용) |
| structure/languages/size | `STATIC_ANALYSIS` | PRESENT 사실당 집계 1건 | None | None |
| coverage grounding | `STATIC_ANALYSIS` | finer-grained 행이 0건인 의무 category당 1건 | None | None |

`source_path`는 저장소 루트 기준 상대 POSIX다(P3-2 ScanResult 계약 재사용 —
절대 경로 never; §7.5 결정 6(:155)). 미신뢰 경로가 fact value로 유입되면
`_is_safe_rel_path` 방어로 `; path rejected as unsafe` suffix가 기록되고 FS에
접하지 않는다(P4-2 worker 결정 9). GIT_HISTORY observation 어휘는
`commit {sha[:8]} {date} {subject}`이고 subject는 100자에서 무마크 절단된다
(`GIT_SUBJECT_MAX_CHARS` — issuance.py:160; mark 규율은 excerpt 대상 — worker
결정 4).

**coverage 규칙**(§7.5 결정 3(:152) — 완료 조건 :124 충족): PRESENT/ABSENT
사실을 보유하는 category는 같은 run/category의 Evidence ≥1건을 보장한다
(finer-grained 근거가 없는 category에는 grounding 행). UNKNOWN(설계상)·
NOT_APPLICABLE 사실은 발급 의무가 **없다** — 그 부재는 정직한 미수집이지 실패가
아니다(§7.4 결정 3 계승). GITHUB_METADATA 행은 coverage 계산에서 제외된다
(category `"structure"` 버킷 — `GITHUB_METADATA_CATEGORY`, issuance.py:169,
worker 결정 1; **ruling 대기** — §11.4 제약 참조).

**content/excerpt 규율**(§7.5 결정 7/8(:156-157)): 파일 콘텐츠는 발급 시점에
fresh read한다(스캔 시점 분류 미신뢰). 읽기 불가·UTF-8 디코딩 실패 시
`content_hash`/`excerpt`는 None이고 observation이 사유를 기록한다
(`; content unreadable at issuance` / `; content not UTF-8 decodable` suffix)
— 해시는 지어내지 않으며 Evidence는 그대로 발급된다. excerpt가 2048바이트를
초과하면 문자 경계에서 절단 + `…[truncated]` mark를 부착한다(`TRUNCATION_MARK`
— issuance.py:164; truncation은 mark된다, silent 금지).

**cap·격리**(§7.5 결정 9(:158)): `EVIDENCE_MAX_PER_RUN = 500`(issuance.py:152)
— 도달 시 warning 로그 + 발급 중단(silent truncation 금지; 자연 카운트는
far below), 이전 발급 행은 per-call commit으로 보존된다. issuer 내부 예외는
run을 깨뜨리지 않는다 — warning + 중단 + best-effort rollback, run status
무영향, 부분 발급 허용(§7.4 결정 6 per-fact 규율의 issuance 버전).

**GIT_HISTORY locator 조정**(P4-4, commit `37112c0`): `_issue_git_fact`
(issuance.py:560)가 발급 시 `locator={"commit_sha": <40-hex>}`를 기록한다
(:597) — P4-2 issuer와 P4-3 validator의 sha 관례를 정합시켰다(P4-3 보고서
§Risks의 조정 지점 해소). sha는 P3-3 collector가 수집 지점에서 40-hex 검증을
완료했으므로 발급 시 재검증 없이 그대로 기록하고, observation은 human-readable
8자 축약을 유지한다. validator는 이 locator에서 sha를 읽어 `cat-file -e`
재검사를 수행한다(§11.3).

### 11.3 조회·유효성 검사 API

엔드포인트 2종이다(§7.5 결정 10(:159); 라우터 등록은 P1/P2 관행 —
`backend/app/main.py:25-34`/`:95`). run_id/evidence_id는 opaque passthrough이고
미존재·malformed 입력은 404다(422 아님 — 결정 4: "형식 강제 없음, 404가
방어").

**조회** — `GET /analysis-runs/{run_id}/evidence`
(`backend/app/api/routes/evidence.py:108`):

```sh
curl "http://127.0.0.1:8000/analysis-runs/<run_id>/evidence?category=manifest&limit=50"
```

- **run 스코프 강제**(:127 API 레벨 방어 — 타 run의 Evidence는 노출되지 않는다).
- 필터 `category`/`source_type`(도메인 상수 부분집합 밖 → 422), 페이지네이션
  `offset>=0`/`limit` 1..200(기본 100 — routes/evidence.py:63-65; SQLite 음수
  LIMIT semantics는 request validation에서 차단 — P4-1 handover).
- 응답 `{items, count}`(P1 envelope 미러) — `count`는 페이지네이션 이전 매칭
  총수이다(P4-3 worker 결정 1). 아이템 = `EvidenceOut` 12필드
  (`backend/app/api/schemas/evidence.py:103` — id 3종은 opaque 문자열, enum은
  도메인 상수 Literal 미러 + drift-pin 테스트). 정렬은 `(collected_at, id)`
  결정론적 순서(tie-break 포함)를 통과한다.

**유효성 검사** — `POST /evidence/{evidence_id}/validate`
(routes/evidence.py:140):

```sh
curl -X POST http://127.0.0.1:8000/evidence/<evidence_id>/validate
```

재검사는 application 계층이 소유한다(`evidence_service.py:436` — lookup은
:391). §7.5 결정 7 lifecycle(:156)의 per-source-type 규칙이다:

- **FILE/MANIFEST**: 소스 재읽기 + sha256 비교 — 일치 VALID 유지 / 불일치
  STALE / 소실·읽기불가 UNAVAILABLE(`_recheck_file_like` —
  evidence_service.py:297). 해시·source_path 부재 시에는 상태를 **유지**하고
  사유를 기록한다(지어낸 판정 금지).
- **GIT_HISTORY**: 읽기 전용 `git cat-file -e <sha>` 객체 존재 재확인
  (옵션 (a) — P4-3 worker 결정 3). sha는 `locator_json["commit_sha"]`에서
  읽고(`GIT_EVIDENCE_SHA_LOCATOR_KEY` — evidence_service.py:144), timeout
  30초(:139), argument array + `shell=False` — 저장소 코드 실행 0·네트워크 0.
- **GITHUB_METADATA/STATIC_ANALYSIS**: 독립 소스 파일이 없으므로 행 존재
  재확인 후 상태 유지 + not-subject 사유.
- **write는 `validity_status` 전이만**(결정 10(:159) — GitHub 쓰금은 금지
  (MVP), Evidence 내용은 불변), 전이는 무제약이다(동일 상태 재설정 포함).
  응답 `{evidence_id, validity_status, reason}`
  (`backend/app/api/schemas/evidence.py:138`) — reason은 고정 어휘다
  (evidence_service.py:149-169; 저장소 내용·토큰·경로 미포함).
- **보안 규율**: `source_path`는 상대 POSIX 강제 + `resolve_repo_path` 경계 +
  realpath containment(symlink escape는 fail-closed로 상태 유지 + 사유 —
  P4-3 worker 결정 6), 로그는 id/status만. 예상 외 예외는 "상태 유지 +
  unexpected 사유"로 매핑된다(결정론적, 500 아님 — worker 결정 10).

### 11.4 완료 조건 검증

P4-4(commit `37112c0`)가 완료 조건 4건(:124-127)을 통합 레벨에서 검증한다 —
`test_evidence_coverage.py` 테스트 7건(843줄; coverage 계산은 issuer 내부
(`_issue_coverage_grounding`)를 호출하지 않고 영속화된 facts+evidence에서
독립 재계산한다 — P4-4 worker 결정 2). 대조표(`docs/DEVELOPMENT_PLAN.md`
:123-127):

| 완료 조건 | 검증(P4-4 테스트군) |
|---|---|
| :124 모든 주요 Fact에 출처가 연결됨 | coverage 보장 — availability 4종 혼재 fixture의 run_analysis: 의무 category는 ≥1행(grounding 포함), 면제 category(dependencies UNKNOWN-only, git NOT_APPLICABLE-only)는 0행이며 위반 아님; GITHUB_METADATA 제외는 counterfactual 대조로 직접 증명 |
| :125 파일 근거가 실제 파일에서 재확인 가능 | content_hash sha256 + validate 재읽기 — integration flow: run_analysis → 발급(5 source_type 전부) → lookup API(count=전체 행) → validate API(전 행 재검사 → happy path 전부 VALID) |
| :126 잘못된 경로·줄 범위 거부 | 절대/`..` 경로는 `_is_safe_rel_path` 방어로 FS 미접근 거부(`; path rejected as unsafe` + 외부 canary 내용 무유출), symlink/junction escape는 스캐너가 기록만 하고 미추적(샘플 excerpt/hash None), locator는 발급 출력 전 행 1-based inclusive 검증 + persistence 측 shape 가드(test_evidence_persistence 고정) |
| :127 분석 실행 간 근거가 섞이지 않음 | run 격리 — 2 저장소 2 run: 행 수준 run_id/repository_id 일관성, id 집합 disjoint, grounding category는 같은 run의 fact category에만 존재, lookup API가 무필터·카테고리 필터 양쪽에서 run 스코프 강제 |

GIT_HISTORY locator 검증 1건이 더해진다: 발급 행 전부 `commit_sha` 40-hex +
observation 8자 prefix 파생 + HEAD sha의 ground truth(`head_sha`) 대조 +
validator가 locator sha를 소비해 재검사(commit-exists 사유 — sha 읽음 증명).
무변경 fixture이므로 happy path의 전부 VALID가 결정론적 기대값이다
(STALE/UNAVAILABLE 전이는 P4-3 단위 테스트 소유).

**테스트 전략 요약**(P4-1–P4-4 보고서): Phase 4 신규 테스트 22건(P4-1: 모델
11 + 영속화 11) + 18건(P4-2: 단위 11 + 통합 7) + 33건(P4-3: lookup 11 +
validate 22) + 7건(P4-4) = **80건**; 최종 전역 스위트는 `489 passed,
4 skipped`(P4-4 실측 — Phase 3 기준선 409+4 전부 유지, skip 4건은 기준선과
동일 항목), 커맨드 계약 전부 exit 0이다. 관행: 네트워크 0·실 토큰 0·저장소
코드 실행 0(git은 읽기 전용 명령만), fixture 재사용(P3-3/P3-4 빌더 — 실 로컬
git), symlink escape 테스트는 P3-2 junction fallback 관행(이 머신은 real
symlink 거부).

**제약 및 이월**(P4 보고서 Risks 절에서 선별):

- **GITHUB_METADATA category ruling 대기**(P4-2 worker 결정 1 — 최우선):
  metadata 행이 `"structure"` 버킷에 배정된다(9종 FACT_CATEGORIES에 metadata
  대응이 없고 결정 2(:151)로 스키마 추가가 금지됨) — coverage 계산 제외로
  격리되나 lookup category 필터·Phase 5 LLM 컨텍스트에서 메타데이터 행이
  "structure"로 보이는 부작용이 있다. 전용 category ruling은 스키마 결정
  수반(후속 마이그레이션)이다.
- **coverage category 단위 한계**(P4-1/P4-2/P4-4 계승): `fact_key` 컬럼 부재로
  사실 단위 검증·추적이 불가하다 — DATA_MODEL 갭 flag, Phase 4 체크포인트
  오너 검토 사항이다.
- **해시 드리프트 창**(P4-2/P4-4 계승): content_hash는 발급 시점 바이트
  기준이다 — 발급과 재검사 사이 파일 변경 시 STALE 판정 대상이 된다
  (발급-재검증 간 원자성 미보장, 스펙 설계 그대로).
- **validate 재검사의 파일 전체 읽기**(P4-3 Risks): 해시 대조는 발급 시 전체
  바이트 기준이다(capped read는 거짓 STALE를 만든다) — 거대 파일은 validate
  요청을 지연시킬 수 있다(MVP 로컬 API, 단일 사용자).
- **프로덕션 FK 강제 공백**(P3-1/P4-1 계승): SQLite `PRAGMA foreign_keys`는
  기본 off이고 `build_engine`이 설정하지 않는다 — §10과 동일한 한계, 후속
  인프라 결정 사항이다.

## 12. LLM Adapter 및 Evaluation (Phase 5)

Phase 5(LLM Adapter 및 Evaluation) 구현 사실·검증 결과 참조이다 — 목표는 "로컬 LLM이
Evidence 기반 평가를 수행하도록 합니다"이다(`docs/DEVELOPMENT_PLAN.md` :132). **이 Phase에도
사용자 도달 가능 진입점은 없다** — 평가는 application 계층 서비스 호출이다
(`execute_evaluation`/`reevaluate_repository`), 신규 API 라우터 0건(작성 시점 관측 —
`backend/app/main.py:25` 단일행 import: health/repositories/evidence 라우터만 등록,
`app/api/**`에 `evaluation` 언급 0건. 현재 HEAD: 라우터 9개 등록 — `main.py:25-34`/`:93-104`).
재평가 트리거 API/UI는 Phase 7 이월이다(분석 트리거 이월 §7.4 결정 1 계승 — P5-5 보고서
Risks: `reevaluate_repository`의 호출자가 아직 없다). 완료 조건 6건(:147-152) 요약 —
:147 "로컬 LLM 엔드포인트 연결", :148 "JSON 형식 오류 처리", :149 "존재하지 않는 Evidence
참조 차단", :150 "근거 부족 시 점수 생략 또는 보류", :151 "최소 5개 서로 다른 성격의 레포
평가", :152 "모델 미연결 시 정적 분석 기능은 정상 동작"; 항목별 검증 경로는 §12.3에 있다.
전제: §2–§3 부트스트랩, §8–§9 목록·클론, §10 분석, §11 Evidence 완료 — 평가는
`run_analysis` 수명주기가 영속화한 facts+evidence를 소비한다(§12.1). 이 절의 모든 사실은
P5-1/P5-2/P5-3/P5-4/P5-5 보고서, `docs/ARCHITECTURE.md` §6(:197-226)·§7(:227-239)·
§10(:284-296), `docs/DATA_MODEL.md` §2 Evaluation(:87-102), AGENTS.md 안전 규칙의 인용이다
— 보고서 출처는 문서 끝 §인용 출처 표에 통합한다.

### 12.1 개요·파이프라인

평가 한 줄 흐름(P5-4 `execute_evaluation` 6단계 조립 — execution.py:65):
`build_evaluation_context` → `build_evaluation_messages` → `OpenAIClient.chat_completion` →
`EvaluationResult.model_validate_json` → `validate_evaluation_result` → 성공 시
`prompt_version` 기록(in-memory) → 호출자 측 `save_evaluation_result` 영속화 /
`reevaluate_repository` 재평가(새 AnalysisRun 조립). 빈 evidence는 builder에서
`ValueError("cannot evaluate without evidence")`로 거부된다(context.py:422-423 — 호출자
전제 조건이지 실행 실패가 아니므로 무포장 전파 — P5-4 보고서).

| 단계 | 모듈 경로 |
|---|---|
| Context Builder — `build_evaluation_context` | `backend/app/application/evaluation/context.py:399` |
| Prompt Version — `PROMPT_VERSION` / `build_evaluation_messages` | `backend/app/application/evaluation/prompts.py:35` / `:70` |
| 크기 한도 — `MAX_EVIDENCE_ITEMS` / `MAX_FACTS_PER_CATEGORY` | `backend/app/application/evaluation/limits.py:21` / `:31` |
| LLM Adapter — `OpenAIClient.chat_completion` | `backend/app/infrastructure/llm/client.py:77` |
| 출력 스키마 — `EvaluationCriterion` / `EvaluationResult` | `backend/app/application/evaluation/schemas.py:35` / `:83` |
| Evidence-ID 검증 — `validate_evaluation_result` | `backend/app/application/evaluation/validation.py:89` |
| 실행 오케스트레이션 — `execute_evaluation` + 보류/요약 헬퍼 3종 | `backend/app/application/evaluation/execution.py:65` / `:135` / `:145` / `:157` |
| 결과 영속화 — `save_evaluation_result` / `list_evaluations` | `backend/app/application/services/evaluation_persistence.py:60` / `:117` |
| 재평가 — `reevaluate_repository` | `backend/app/application/services/evaluation_orchestration.py:116` |
| Evaluation 도메인 모델 — `Evaluation` | `backend/app/domain/evaluation/models.py:68` |
| 마이그레이션 `023842aaa24a`(head) | `backend/alembic/versions/023842aaa24a_create_evaluations_table.py` |

**Context**(P5-2): `build_evaluation_context(repository, analysis_run, facts, evidence)`는
5개 블록 dict를 반환한다 — `repository`(메타데이터) / `analysis`(commit_sha·completed_at·
analyzer_version) / `facts_summary` / `evidence` / `limits`. **Option A ruling(Coordinator)**:
요약은 수집된 사실만 기반으로 엄격히 구성하고, Phase 3/4 분석기가 수집하지 않는 필드는
지어내지 않고 생략한다(제외 5건 — repository language/stars/forks/open_issues,
testing.test_frameworks, documentation.has_docs/doc_files, git first_commit/contributors —
P5-2 보고서 worker 결정 1-5). `facts_summary`는 fact category 9종을 6개 키로 접는다 —
`structure` 키가 structure+languages+size를, `dependencies` 키가 dependencies+manifest를
포함하고 testing/documentation/ci/git가 더해진다. `evidence` 절은 `excerpt`/`content_hash`를
제외한다 — **컨텍스트에 소스 코드가 없다**(ARCHITECTURE §10 — 분석기 생성 `observation`
요약만 전달), id 오름차순 정렬 후 `MAX_EVIDENCE_ITEMS=50` 캡, `structure.languages`는
`MAX_FACTS_PER_CATEGORY=10` 캡(초과는 `languages_extra_count`로 기록). availability 규율은
계승된다: UNKNOWN/NOT_APPLICABLE/missing → `None`(부정 사실 제작 금지), ABSENT → 확실한
부정 사실(§7.4 결정 3).

**Prompt**(P5-2): `PROMPT_VERSION = "eval-v2"` — `AnalysisRun.prompt_version` 컬럼에 기록된다
(ARCHITECTURE §7 :227-239 버전 재현성; 버전 컬럼 4종 — `backend/app/domain/analysis/models.py:126-129`,
`analyzer_version`/`evaluation_schema_version`은 P3-1 영속화가 채우고
(`analysis_persistence.py:84`), `prompt_version`/`model_identifier`는 P5-4/P5-5가 채운다).
이력 비고: v1→v2 bump는 P6-2 criterion 어휘 도입이다(system prompt criterion id 지시 +
context criteria 절 — prompts.py:15-22·:30-34; v1 기록은 free text 컬럼이라 보존, §7).
프롬프트가 변경되면 상수를 bump하고 재평가는 새 AnalysisRun으로 실행된다(절대 덮어쓰지
않음 — §7). system prompt는 고정 상수다(`EVALUATION_SYSTEM_PROMPT` — prompts.py:26),
컨텍스트는 `json.dumps` 직렬화 후 user 메시지 안에서 **데이터**로만 전달된다
(`build_evaluation_messages` — prompts.py:57): 저장소 내용(무신뢰 입력)의 지시문은 system
prompt에 도달하지 않는다.

**Adapter**(P5-1): `POST {llm_base_url}/chat/completions`(`CHAT_COMPLETIONS_PATH` —
client.py:37) + `Authorization: Bearer` 헤더; body는 `{"model", "messages", "temperature",
"max_tokens"?}`(temperature 기본 0.7 — client.py:39; `max_tokens`는 None이면 필드 생략).
예외 매핑(P5-1 보고서 계약 §2): `httpx.TimeoutException` → `LLMTimeoutError`,
`httpx.HTTPStatusError` → `LLMAdapterError(status_code=…)`, non-JSON·shape 실패 →
`LLMParseError`(응답 snippet 200자 절단 + secret 패턴 `***` 마스킹 — exceptions.py:35
`SNIPPET_LIMIT`), 기타 `httpx.HTTPError` → `LLMAdapterError`. **retry 없음**(정책은 후순위
이월 — P5-1 보고서 Risks). 응답은 무신뢰 입력이다: `choices[0].message.content` 등이
문자열로만 추출되고 그 이상은 사실로 취급되지 않는다.

**스키마**(P5-3): `EvaluationCriterion` — `criterion`/`reasoning`은 strip 후 비어 있으면
거부, `score`는 `int | None` + `ge=0, le=100`(**None = 판단 보류** — 근거 부족 시 점수는
생략되고 절대 제작되지 않는다; ARCHITECTURE §6 "score 또는 grade"), `evidence_ids`는 ≥1
필수(근거 없는 평가는 거부 — "every major evaluation claim must cite valid Evidence IDs",
AGENTS.md), `confidence_label`은 `high|medium|low` 3단계 어휘(품질과 신뢰도는 분리 —
점수는 신뢰도를 인코딩하지 않는다), `limitations`/`missing_information`은 기본 `[]`.
`EvaluationResult.evaluations`는 ≥1 필수. `extra="forbid"` 미설정 — 미지정 field는 거부
대신 무시된다(P5-3 worker 결정 4; R1 보류 — §12.4).

**검증**(P5-3): `validate_evidence_references`는 참조 ID마다 3중 검사를 수행한다 — 존재
(malformed 문자열도 동일하게 거부된다; 실제 행으로 resolve될 수 없다), Repository 격리
(`repository_id` 일치), AnalysisRun 격리(`analysis_run_id` 일치 — 한 run의 평가가 다른
run의 근거를 인용하는 일은 없다, ARCHITECTURE §6 서버 검증 규칙 3-4(:221-222)).
str↔UUID normalization(worker 결정 2): lookup map은 `str(evidence.id)`를 키로 쓴다 —
컨텍스트가 LLM에게 문자열 ID를 emit하므로(context.py:161) 반환된 ID가 검증 키와 정확히
일치한다. `validate_evaluation_result`(validation.py:89)는 전 criterion에 같은 검사를
실행한다.

**실행**(P5-4): 실패 3종이 `EvaluationExecutionError`로 래핑된다(원래 예외는 `__cause__`
체이닝) — `"LLM call failed: …"`(adapter 예외; LLM 계층에서 이미 sanitization 완료) /
`"Schema parsing failed: …"`(Pydantic `ValidationError` — invalid JSON과 스키마 위반을
모두 커버) / `"Evidence validation failed: …"`. `prompt_version`은 성공 시에만 기록된다
(실패 시 기록하면 이 프롬프트로 평가를 생성했다는 거짓 주장 — worker 결정 8). 보류
헬퍼 3종: `has_deferred_judgement`(any `score=None` — Phase 6이 review-needed로 매핑),
`get_limitations_summary`/`get_missing_information_summary`(`sorted(set(...))` 결정론적
순서 — UI 표시와 개선 제안용).

**영속화·재평가**(P5-5): `save_evaluation_result`는 검증된 `EvaluationResult`를 항목별
1행(`Evaluation` — DATA_MODEL :87-101 대응; R3/R4 편차는 docstring에 기록)으로 영속화하고
호출당 1 커밋한다(P3-1/P4-1 Thin helper 관행 — 후속 단계 실패가 이전 run/fact/evidence를
되돌리지 못한다). confidence는 소문자(P5-3) → 대문자(DATA_MODEL :97) 변환 +
`validate_confidence_label` fast-fail, `grade=None`(R4 — MVP는 grade를 생성하지 않는다),
`score` NULL은 그대로 보존된다(보류 ≠ 0점 — DATA_MODEL :102), `prompt_version`(P5-4가
in-memory 설정) + `model_identifier`가 같은 커밋에 기록된다. `list_evaluations`는 run
스코프 + `(created_at, id)` 결정론적 정렬이다. `reevaluate_repository`는 P3-4 `run_analysis`
(analysis_orchestration.py:496)를 **조립만 해 무수정 재사용**하여 새 AnalysisRun을 만든다
(append-only — 기존 run/평가 절대 미수정, ARCHITECTURE §7), FAILED run은 평가 생략(근거
부재 — `analysis_failed`), 빈 evidence run은 warning 후 생략(`no_evidence`),
`EvaluationExecutionError`는 무포장 전파된다(run은 분석 단계 terminal 상태를 유지; "평가
없음"은 행 0건 + `prompt_version` NULL + `model_identifier` NULL로 정직하게 기록된다 —
결측은 부정 사실이 아니다), 저장 실패만 `ReevaluationError`로 감싼다(`session.rollback()`
선행 — worker 결정 4). 로그는 run id/status/reason 코드와 건수만 담는다(저장소 내용·토큰·
인증 헤더 절대 미기록 — P3-4 관행).

### 12.2 설정

LLM 설정 키 5종은 `backend/app/core/config.py`의 `Settings`에 선언되어 있다 — **Phase 0-3
(commit `72c9c07`)부터 존재하며 P5-1이 무수정 보존했다**(P5-1 worker 결정 1:
커밋된/QA 검토된 기본값 변경은 제품 결정이다). `.env` 키는 대문자 환경변수 형태다
(`LLM_*` — `.env.example:14-22`; P5-1은 주석만 보강했고 값은 변경하지 않았다).

| 키 (config.py) | 타입 | 기본값 (실측) | 행 | .env 키 (.env.example) |
|---|---|---|---|---|
| `llm_base_url` | str | `http://127.0.0.1:11434/v1` | :35 | `LLM_BASE_URL`(:17) |
| `llm_api_key` | str | `"local"` | :36 | `LLM_API_KEY`(:18) |
| `llm_model` | str | `""` | :37 | `LLM_MODEL`(:20) |
| `llm_timeout_seconds` | int | `120` | :38 | `LLM_TIMEOUT_SECONDS`(:21) |
| `llm_enabled` | bool | `False` | :39 | `LLM_ENABLED`(:22) |

로컬 엔드포인트 예시: 기본 `llm_base_url`은 Ollama 관례다 — client.py:35-36 주석
(`http://127.0.0.1:11434/v1/chat/completions`). OpenAI-compatible 엔드포인트라면 임의의
base_url/model을 쓸 수 있다(ARCHITECTURE §3 LLM :88-95 — 특정 추론 엔진의 독점 기능에
의존하지 않는다). `llm_model`은 엔드포인트가 서빙하는 모델명으로 설정한다
(`.env.example:19` 주석 — 예 `llama3.1`); 미설정(`""`)이면 request body의 `model`이 빈
문자열이 된다. API key는 로컬 추론 서버(Ollama 등)가 빈/placeholder key를 허용하며
외부 API는 실 key가 필요하고 실 key를 커밋하지 않는다(`.env.example:15-16` 주석).

**안전 고지**: "Do not transmit private source code to external LLM endpoints unless the
user explicitly enables it."(AGENTS.md:105 원문) — "비공개 코드의 외부 전송은 기본 금지
입니다"·"외부 LLM 사용 시 전송 대상·범위·설정을 사용자에게 명확히 노출합니다"
(ARCHITECTURE.md:288-289). 기본 로컬 엔드포인트는 소스 코드를 외부로 내보내지 않는다.
P5-2의 컨텍스트 규율도 입력 단계에서 소스 코드 전송을 차단한다(excerpt 제외 — §12.1).
**로깅 규율**: "Never log GitHub tokens or authorization headers."(AGENTS.md:104) — LLM
계층에서 API key는 private 속성(`self._api_key` — client.py:68)으로 보관되고 로그·예외
메시지에 절대 노출되지 않으며, 파싱 실패 snippet은 200자 절단 + secret 패턴 마스킹이다
(P5-1 보고서 §보안 규율 준수 — `test_api_key_never_appears_in_errors_or_logs` /
`test_parse_error_masks_echoed_api_key`로 고정). `llm_enabled`(기본 False)는 Phase 5에서
기동 로그(main.py:61-68 — non-secret 설정 로그) 외에는 쓰이지 않는다 — 평가 호출 게이팅
은 호출자 정책이다(§12.4).

### 12.3 검증 명령

**§4 커맨드 계약 유지**: §검증 명령 계약(8건 — P0-6 exit 0 관측)은 Phase 5에서 변경되지
않았다 — Phase 4 체크포인트(`f27c83e`) 이후 `frontend/**`·`backend/pyproject.toml`·
`.github/**` 변경 0(`git log` 관측). 이 문서화 태스크에서 cwd `backend/`로 백엔드 4건
(#1-#4)을 재실행해 전부 exit 0을 관측했다: `pip install -e ".[dev]"` / `ruff check .`
(`All checks passed!`) / `ruff format --check .`(`106 files already formatted`) / `pytest`.

**pytest 전체(실측)**: `593 passed, 4 skipped, 1 warning in 21.19s`(P5-6 문서화 태스크
직접 실행 — 기준선 유지 확인; 1 warning은 기존 Starlette/httpx2 deprecation — P5-1~P5-5
보고서 전부 동일 비고). Phase 5 증가 추이(보고서 §Verification 실측 인용): 489+4(P4-4) →
509+4(P5-1 +20) → 531+4(P5-2 +22) → 559+4(P5-3 +28) → 574+4(P5-4 +15) → **593+4**
(P5-5 +19). Phase 5 신규 테스트 파일 7종 합계 **104건**도 동일 실행에서 직접 관측했다
(`test_llm_adapter` 20 + `test_context_builder` 22 + `test_output_schema` 20 +
`test_evidence_validation` 8 + `test_evaluation_execution` 15 + `test_evaluation_persistence`
10 + `test_evaluation_orchestration` 9 — 7파일 일괄 실행 `104 passed in 4.12s`; 파일별
collect count도 개별 관측해 합산 일치).

**마이그레이션 round trip**(P5-5 보고서 Verification 표 인용 — 임시 sqlite `DATABASE_URL`
관행, 실 DB `repository_intelligence.db` 무접촉, 임시 파일 `repolens_p55_migration_check.db`
는 사용 후 삭제): cwd `backend/`에서 `alembic upgrade head`(revision 5건 전부 실행 →
`023842aaa24a (head)`) → `alembic downgrade -1`(`ad7dcf45b38f` — evaluations 테이블 드롭)
→ `alembic upgrade head`(재실행 — round trip 완료) → `alembic check`(`No new upgrade
operations detected.` — env.py registration 동기화, P4-1 선례). head 체인(직접 관측 —
`alembic heads` + `down_revision` 대조): `fdd62b51799c`(baseline) → `28f5a548b0c3`
(repositories) → `2fa00e246106`(analysis) → `ad7dcf45b38f`(evidence) → **`023842aaa24a`**
(evaluations, head). §11.1의 "head `ad7dcf45b38f` 유지"는 Phase 4 시점 기록이고 Phase 5에서
`023842aaa24a`로 전진했다(§5 관례).

**모델 미연결 시 정적 분석 정상 동작**(완료 조건 :152): `run_analysis`는 LLM 비의존이다
(서명 — analysis_orchestration.py:496, llm_client 매개변수 없음; evaluation_orchestration.py:30-34
설계 근거 4 — "the completion criterion 'static analysis works without an LLM' is already
satisfied by `run_analysis` (LLM-independent, P3-4)"). 검증 경로: ① 위 pytest 전체 실행이
그대로 증명이다 — 이 환경에는 로컬 LLM 엔드포인트가 없고(P5-1 보고서 Risks — "no local
LLM in this environment"), Phase 5 테스트 104건 전부 `httpx.MockTransport` /
`MagicMock(spec=OpenAIClient)` seam으로 도므로 593+4 통과 = LLM 없어도 정적 분석 +
영속화가 정상이다. ② 실서버 기동(§2) 후 §10 분석 플로우를 돌려도(클론 전제 §8–§9) LLM
설정은 관여하지 않는다(`llm_enabled` 기본 False — 기동 로그 외 미사용).

**완료 조건 매핑**(`docs/DEVELOPMENT_PLAN.md` Phase 5 완료 조건 :147-152): :148 "JSON 형식
오류 처리" = `LLMParseError`(snippet 마스킹) + 스키마 파싱 실패 래핑(P5-1/P5-4 테스트);
:149 "존재하지 않는 Evidence 참조 차단" = `validate_evidence_references` 존재/격리 검증
(P5-3 테스트 8건 + execution 래핑); :150 "근거 부족 시 점수 생략 또는 보류" = score
None=보류(DATA_MODEL :102 — 0점 아님) + `has_deferred_judgement`(P5-3/P5-4/P5-5); :152 =
위 "모델 미연결" 경로; :147 "로컬 LLM 엔드포인트 연결" + :151 "최소 5개 서로 다른 성격의
레포 평가"는 로컬 엔드포인트 환경이 필요하다 — 오너 대기(§12.4).

**테스트 전략 요약**(P5-1–P5-5 보고서): Phase 5 신규 테스트 104건(adapter 20 + context 22
+ schema 20 + evidence validation 8 + execution 15 + persistence 10 + orchestration 9);
최종 전역 스위트는 `593 passed, 4 skipped`(P5-6 문서화 태스크 실측 — P5-5 기준선 574+4
전부 유지, skip 4건은 기준선과 동일 항목), 커맨드 계약(백엔드 4건) 전부 exit 0이다. 관행: 실
엔드포인트 0(MockTransport/MagicMock)·저장소 코드 실행 0·네트워크 0·시크릿 0(합성 값
만)·in-memory 도메인 행 fixture(P5-2/P5-3 관행)·`run_analysis` monkeypatch seam(P5-5 —
실제 파이프라인 재실행 검증은 P3-4 integration 소유)·로그 규율 caplog 검증(P5-5 테스트
15 — caplog에 저장소명/마커 미포함).

### 12.4 한계·보류

- **평가 트리거 API/UI 없음(Phase 7 이월)**: 이 Phase는 신규 API 라우터 0건(작성 시점 관측 —
  `main.py:25` 단일행 import: health/repositories/evidence만 등록; 현재 HEAD는 라우터 9개
  — `main.py:93-104`), `reevaluate_repository`의 호출자가 아직 없다
  (P5-5 보고서 Risks) — Phase 7 트리거 API/UI 연결이 그 몫이다. 분석 트리거 이월
  (§7.4 결정 1)이 그대로 계승된다.
- **`llm_enabled` 게이팅은 호출자 정책**: 이 키는 Phase 5에서 기동 로그(main.py:61-68)
  외에는 쓰이지 않는다 — 평가 모듈은 게이팅 정책을 발명하지 않는다(evaluation_orchestration.py:30-34
  설계 근거 4 — `llm_enabled=False`인 Phase 7 트리거는 재평가를 호출하지 않을 뿐이다).
  완료 조건 :152는 run_analysis의 LLM 비의존으로 이미 충족된다.
- **"최소 5개 서로 다른 성격의 레포 평가"(:151) — 오너 대기**: 실제 LLM 엔드포인트 +
  실 저장소가 필요한 acceptance 활동으로 구현 태스크 범위 밖이다(P5-5 보고서 Risks).
  이 Phase의 테스트는 전부 합성 fixture/MockTransport다.
- **재평가 검증은 단위 테스트 중심**: `reevaluate_repository` 테스트는 `run_analysis`
  monkeypatch seam을 쓴다(P5-5 보고서 Risks — 태스크 설계: 실제 파이프라인 재실행은
  P3-4 integration이 검증). 실제 파이프라인 + LLM 엔드포인트를 함께 도는 end-to-end
  재평가 검증은 엔드포인트 환경이 필요하다(잔여 작업).
- **`model_identifier`는 설정 모델명**(P5-5 보고서 Risks): `getattr(llm_client, "model",
  None)`에서 온다 — OpenAIClient의 설정 모델(client.py:66 — `settings.llm_model`)이지
  **실제 응답 payload의 모델명이 아니다**(`execute_evaluation`이 `ChatCompletionResponse.model`
  을 노출하지 않는다). `llm_model` 미설정(기본 `""`)이면 빈 문자열이 기록될 수 있다
  (NULL 아님) — 계약 문자 그대로의 결과이며 Phase 7 트리거가 설정을 보장하면 발생하지
  않는다.
- **스키마 엄격도 보류(R1) — 어휘 체크(rule-2)는 P6-2에서 fulfilled, rule-5는 보류 지속**:
  `extra="forbid"`는 현행 유지 — 미지정 field는 거부 대신 무시된다(P5-3 worker 결정 4;
  R1 체크포인트 재검토 예약). rule-2(허용된 평가 항목 어휘 — ARCHITECTURE §6 :220) 체크는
  P6-2가 fulfilled 했다(`CriterionValidationError` ⊂ `EvidenceValidationError` 프로필 어휘
  strict 검증 — §13.2), `criterion`은 더 이상 자유 문자열이 아니다(String(64)는 저장 레이어
  폭 선언일 뿐 — domain/evaluation/profile.py:26-28, 어휘 강제는 app-layer). rule-5(인용
  Evidence가 주장과 무관하지 않은지에 대한 최소 규칙 검증 — ARCHITECTURE §6 :223)는 여전히
  부재이다 — criterion↔fact category affinity 매핑이 미정이고(P6-2 Risks), 보류 기록은
  PROJECT_CONTEXT §7.6 결정 6(:171) owner review 대상이다(§13.9).
- **R3/R4 스키마 편차 — PROJECT_CONTEXT 기록 대기**: `missing_information_json`은
  DATA_MODEL 미등록 nullable JSON 컬럼이다(R3 — P5-3 검증 산출물을 보존해 Phase 6
  NEEDS_REVIEW 표시에 쓴다, 정보 손실 금지; 승인된 저장 경로는 항상 리스트를 기록한다),
  `grade` 컬럼은 MVP에서 항상 NULL이다(R4 — DATA_MODEL 필드 보존). 편차는
  모델/migration docstring에 기록되어 있고(domain/evaluation/models.py:11-22,
  `023842aaa24a` upgrade docstring), PROJECT_CONTEXT 기록은 Coordinator 잔여 작업이다
  (P5-5 보고서 Remaining work — §7.6은 아직 존재하지 않아 이 절은 인용하지 않는다).
  DATA_MODEL 문서는 무수정(무접촉)이다.
- **프로덕션 FK 강제 공백 계승**(P3-1/P4-1/P5-5 계승): SQLite `PRAGMA foreign_keys`는
  기본 off이고 `build_engine`이 설정하지 않는다 — 프로덕션 세션에서 FK 위반이 silently
  통과할 수 있다(테스트는 엔진별 PRAGMA ON으로 거부를 검증 — evaluation_persistence.py:41-46
  docstring). §10/§11과 동일한 한계, 후속 인프라 결정 사항이다.

## 13. Recommendation & Decision (Phase 6)

Phase 6(Recommendation & Decision) 구현 사실·검증 결과 참조이다 — 목표는 "평가를 사용자에게
유용한 추천과 결정 이력으로 연결합니다"이다(`docs/DEVELOPMENT_PLAN.md` :157). **이 Phase에도
사용자 도달 가능 진입점은 없다** — 추천·결정은 application 계층 서비스 호출이다
(`generate_recommendation`/`record_decision`), 신규 API 라우터 0건(작성 시점 관측 —
`backend/app/main.py:25` 단일행 import: health/repositories/evidence 라우터만 등록, Phase 6
변경 0 — `git diff` 관측; `app/api/**`의 "decision" 언급은 모두 PROJECT_CONTEXT 결정 번호
주석이다. 현재 HEAD: 라우터 9개 등록 — `main.py:25-34`/`:93-104`). Dashboard·Decision History·명세서
표시 UI는 Phase 7 이월이다(FR-09 :149·FR-10 :162·FR-11 :168 — ARCHITECTURE §9 UI 구조 :256).
완료 조건 4건(:169-172) 요약 — :169 "모든 추천에 rationale 및 근거가 존재", :170 "정보 부족
시 NEEDS_REVIEW", :171 "AI 추천이 사용자 결정을 덮어쓰지 않음", :172 "GitHub 쓰기 작업이
발생하지 않음"; 항목별 검증 경로는 §13.8에 있다. 전제: §2–§3 부트스트랩, §8–§9 목록·클론,
§10 분석, §11 Evidence, §12 Evaluation 완료 — 추천은 `save_evaluation_result`가 영속화한
Evaluation rows를 소비한다(§13.1). 이 절의 모든 사실은 P6-1/P6-2/P6-3/P6-4/P6-5/P6-6
보고서, `docs/ARCHITECTURE.md` §5(:131-196)·§6(:197-226)·§7(:227-239), `docs/PRD.md`
FR-05~FR-11(:101-175)·Flow D(:57-61), `docs/DATA_MODEL.md` §2 Recommendation/UserDecision
(:104-137)·관계 요약(:165-175), AGENTS.md 안전 규칙의 인용이다 — 보고서 출처는 문서 끝
§인용 출처 표에 통합한다.

### 13.1 개요·파이프라인

Phase 6 한 줄 흐름: Evaluation rows(§12 영속화 산출물) → `derive_recommendation`(순수 정책)
→ `save_recommendation`(UNIQUE 0..1 영속화) → IMPROVE일 때 `generate_improvement_spec_markdown`
(Markdown 초안) → 사용자 결정 `record_decision`(append-only, 별도 테이블). 추천은 **LLM
호출이 없다** — Recommendation Service(ARCHITECTURE §5 :188-191 — "평가 결과와 정책을
바탕으로 추천을 생성")는 Evaluation Orchestrator의 "불필요한 LLM 호출을 피합니다" 규율(:185)
을 계승하며(R-P1 — policy.py:21-26), Decision Service(:193-195 — "AI 추천을 덮어쓰지
않습니다")는 사용자 결정 기록만 한다. 추천은 Evaluation rows(score·confidence·evidence 수)
위의 결정적 함수이지 저장소 내용 해석이 아니다.

| 단계 | 모듈 경로 |
|---|---|
| 추천 정책 — `derive_recommendation` | `backend/app/application/recommendation/policy.py:150` |
| 추천 영속화 — `save_recommendation` / `get_recommendation` | `backend/app/application/services/recommendation_persistence.py:59` / `:122` |
| 추천 오케스트레이션 — `generate_recommendation` | `backend/app/application/services/recommendation_orchestration.py:65` |
| 사용자 결정 — `record_decision` / `get_current_decision` / `list_decision_history` | `backend/app/application/services/decision_persistence.py:83` / `:150` / `:169` |
| 개선 명세서 — `generate_improvement_spec_markdown` | `backend/app/application/recommendation/spec_markdown.py:149` |
| 도메인 모델 — `Recommendation` / `UserDecision` | `backend/app/domain/recommendation/models.py:105` / `:135` |

저장 분리는 구조적 약속이다 — Evaluation(§12)·Recommendation·UserDecision은 서로 다른
테이블(P6-1)이고 서로를 덮어쓰지 않는다(DATA_MODEL 관계 요약 :168-174, 완료 조건 DP :171).
Phase 6 호출 경로는 application 계층 오케스트레이션 서비스이며 UI 연결은 Phase 7이다.

### 13.2 평가 프로필·컨텍스트·프롬프트 버전

**프로필**(P6-2): `DEFAULT_PROFILE`(`backend/app/domain/evaluation/profile.py:71`)은 10개
criterion — PRD FR-05 평가 영역 :103-112 순서·철자 그대로다(`CriterionSpec` :40 — stable id
+ PRD 원문 label, `EvaluationProfile` :55, `PROFILE_CRITERION_IDS` :89 frozenset —
DEFAULT_PROFILE에서 파생되므로 어휘가 갈라질 수 없다). "프로필 기본값"(:15-20)의 의미는
config 파일·`Settings` 키·프로필 다중성 부재다 — single-user local app에 선택 가능한 프로필의
demonstrated need가 없다(AGENTS.md). 위치 근거(:22-28): 어휘 상수는 domain 레이어 관례
(`FACT_CATEGORIES` P3-1, `RECOMMENDED_CATEGORIES` P6-1)를 따라 `domain/evaluation/models.py`
옆에 있다 — SQLAlchemy 모델이 없고 `Evaluation.criterion` 컬럼은 generous `String(64)` 유지
(어휘 강제는 app-layer, DATA_MODEL 무수정 — :26-28). Scope note(:30-33): criterion↔fact
category affinity 매핑은 의도적으로 미정의다(P6-3 rule-5 설계 결정 이월 — PRD 근거 없는
매핑 발명 금지). 도메인 validator `validate_criterion_id`(:94)는 strip 없는 strict exact
match다(:99-102 — "the layers have different tolerances by design").

**컨텍스트 criteria 절**(P6-2): `build_evaluation_context` 반환에 `criteria` 키가 추가됐다 —
`_criteria_section()`(context.py:156 — `{"id","label"}` 행, 프로필 순서; 호출 지점 :455).
ARCHITECTURE §6 컨텍스트 계약의 "평가 기준 및 출력 스키마"(:207) 항목을 완성한다 — LLM은
context의 criteria 리스트에서만 criterion id를 고른다(system prompt 지시 — 아래).

**rule-2 strict 검증**(P6-2): `CriterionValidationError`(validation.py:50)는
`EvidenceValidationError`(:46)의 서브클래스다 — Phase 5 execution 래퍼(`except
EvidenceValidationError`)가 무수정으로 모든 검증 실패를 계속 잡는다(execution.py 무수정 —
P6-2 보고서 Risks; 서브클래스 설계 근거 docstring validation.py:51-59).
`_validate_criterion_vocabulary`(:108)는 strip 후 `PROFILE_CRITERION_IDS` strict exact
match다(:109-119 docstring — case folding·label matching·near-string tolerance 없음, raise
:121-124), `validate_evaluation_result`(:127)의 항목 루프에서 rule-2 → rules 3-4 순서로
호출된다(:154-158 — §6 :219-222 검증 순서; 어휘 위배 1건도 전체 거부 — :135-139).
래핑 메시지는 기존 "Evidence validation failed: ..." prefix를 쓴다(execution.py 무수정의
의도된 결과 — prefix는 의미상 부정확하나 `__cause__` 체이닝은 정확, P6-2 보고서 Risks).

**Prompt Version bump**(P6-2): `PROMPT_VERSION` eval-v1 → eval-v2(prompts.py:35) — system
prompt criterion id 지시(:38 `EVALUATION_SYSTEM_PROMPT`, :43-44) + context criteria 절
추가(prompts.py:15-22 docstring). §7 bump 규율(:238) 계승: v1 기록은 free text 컬럼이라
마이그레이션 없이 보존되고(prompts.py:30-34 주석), 재평가는 새 AnalysisRun으로 분리된다.
`schemas.py` description 예시('code_quality' — P6-2 worker 결정 9 이월)는 P6-7에서 유효한
프로필 id('technical_depth')로 갱신했다 — 어휘 강제 동작과 무관한 JSON schema 메타데이터
표시 수정이다.

### 13.3 추천 분류 정책

`derive_recommendation`(policy.py:150)은 순수 함수다 — 빈 evaluations는 `ValueError`
(:173-174), 반환은 `RecommendationDraft`(:126-127 frozen dataclass)다. 결정적 출력:
sorted-set union(R-P5 :184-188), 프로필 순서 score 리스트(`_CRITERION_ORDER` :110-112 +
`_criterion_sort_key` :145-147 — 비프로필 criterion은 알파벳 순으로 뒤), 고정 템플릿. LLM
`reasoning`은 입력으로 받으되 출력 템플릿에서 사실로 재인용하지 않는다(R-P2 :27-33).
`grade`는 무시된다(MVP에서 항상 NULL — R4, :33).

**NEEDS_REVIEW 게이트**(R-P3 :34-40 — 순서대로 평가, 최초로 걸린 것이 우선 :237-254):
① pending 비율 >= 1/3(`_PENDING_RATIO_MIN` :98 — 의미 있는 정보 손실), ② score conflict
(`_CONFLICT_HIGH_MIN=80` :99 / `_CONFLICT_LOW_MAX=40` :100 / `_CONFLICT_MIN_COUNT=2` :101
— >= 2개가 >= 80이고 >= 2개가 <= 40, judgement conflict), ③ overall confidence LOW(R-P4).
게이트 후 tier는 `mean_score` 기준: >= 80 `PIN_CANDIDATE`(`_TIER_PIN_MIN` :95) / >= 60
`KEEP`(:96) / >= 40 `IMPROVE`(:97) / 그 외 `ARCHIVE_CANDIDATE`(:256-267).

**confidence**(R-P4 :49-61 — FR-07: LLM self-reported label이 단독 근거가 되지 않는다):
가중 신호 4종(:190-235) — evidence 수(>= 10 → +1, < 3 → -1, 3-9 neutral — `_EVIDENCE_STRONG_AT`
:102 / `_EVIDENCE_WEAK_BELOW` :103), completeness, label, score; 합계 >= +2 HIGH
(`_CONFIDENCE_HIGH_MIN` :104) / 합계 <= -1 LOW(`_CONFIDENCE_LOW_MAX` :105) / 그 외 MEDIUM
(:230-235). 점수(quality)와 confidence는 분리된다(DP 작업 2 :161 — 점수와 신뢰도 분리).

**DELETE_CANDIDATE는 설계적으로 도달 불가**(R-P3 DELETE 조항 :41-48): FR-06의 "복수의
strong grounds"는 단일 저장소 평가로 성립할 수 없다 — duplication/needlessness는 FR-08
비교 범위(MVP 밖)다. 이 정책은 DELETE_CANDIDATE를 생성하지 않으며 DELETE_CANDIDATE의
경로는 사용자 결정(P6-5)이다. policy note는 NEEDS_REVIEW/ARCHIVE_CANDIDATE rationale에
포함된다(:306-309 + `_DELETE_POLICY_NOTE` :118-123 — "users may still record
DELETE_CANDIDATE as their own decision"). 방어 가드: summary/rationale이 strip 후 빈 값이면
`ValueError`(:333-336 — 고정 템플릿으로는 현재 도달 불가). Ruling 상수(:93-105 — "Ruling
constants ... Coordinator-fixed values" :93-94 주석)는 변경에 Coordinator 승인이 필요하고
§7.7 체크포인트·owner review 기록 대상이다(:17-19).

### 13.4 추천 저장·오케스트레이션

`save_recommendation`(recommendation_persistence.py:59)은 INSERT-only append 경로다 —
① duplicate pre-check(:81-87, R-S2.1 — DB 쓰기 전 `get_recommendation`으로 기존 행을 확인
하고 run id를 인용하는 `ValueError`("silent overwrite is forbidden")를 발생: P6-1의 UNIQUE
0..1 약속(DATA_MODEL :172)을 서비스 레이어에서 먼저 강제하며, overwrite는 절대 제공하지
않는다 — 재분석은 새 run을 만든다(ARCHITECTURE §7)), ② grounding enforcement(:89-95,
R-S2.2 — 빈 `draft.evidence_ids`는 `ValueError`: 완료 조건 DP :169 "모든 추천에 rationale
및 근거가 존재"의 영속화 수준 강제; P5-3 스키마(evidence_ids >= 1)로 정책 경로는 구조적
도달 불가이지만 legacy row 방어), ③ defensive re-validation(:97-102, R-S2.3 — 도메인
validator 2종 + summary/rationale non-empty-after-strip), ④ row assembly(:104-114, R-S2.4
— draft에서 1:1, single clock `utc_now_naive`), ⑤ commit 1회/call(P3-1 관례 — :116-119).
Ruling docstring R-S2.1~R-S2.4(:14-38). `get_recommendation`(:122)은 0..1 scalar select다
(UNIQUE가 최대 1행을 보장 — limit/ordering 불요, :123-125).

`generate_recommendation`(recommendation_orchestration.py:65)은 honest skip 오케스트레이션
이다 — ① `list_evaluations`로 deterministic order rows(:86-87), ② Evaluation 0행이면
`None` 반환 + `_REASON_NO_EVALUATIONS="no_evaluations"` warning log(:89-97, R-S4.2 :17-22 —
P5-5 `no_evidence` 선례; FAILED run은 자연스럽게 이 경로에 놓인다 — 분석 실패는 evaluation
row를 남기지 않으며 "이 모듈은 자체 status 정책을 발명하지 않는다"), ③ 멱등 재호출 — 기존
Recommendation을 as-is 반환(:99-103, R-S4.3; no-overwrite invariant는 영속화 레이어 소유),
④ 순수 정책 호출(:105-106, R-S4.4 — LLM·Settings 없음), ⑤ 저장 실패 시 rollback + 원본
예외 re-raise(:108-115, R-S4.6 — 새 예외 클래스 없음; caller는 ValueError/IntegrityError
처리 — pre-check와 commit 사이 race 대비; rollback으로 session 사용 가능 보존, P5-5 선례),
성공 info log(:117-121). **재평가 훅 없음**(R-S4.7 :34-37): `reevaluate_repository`(P5-5)는
무수정 — 추천 합성을 재평가 트리거에 조합하는 것은 Phase 7 책임이다(smallest change +
Phase 5 no-contact 규율). logging 규율(R-S5 :39-41): run id·category·skip reason만 —
저장소 내용·토큰·authorization header는 절대 로깅하지 않는다.

### 13.5 사용자 결정 서비스

`record_decision`(decision_persistence.py:83)은 append-only다 — 호출마다 새 행을 INSERT하고
이 모듈에 update/delete 경로는 없다(R-D2.2 :34-38 — DATA_MODEL :137/:183; `created_at`는
single clock `utc_now_naive`, 변경 시각 저장 — PRD FR-10 :165). 사용자 경로는 6개 category
전부를 허용한다(R-D2.1 :25-33 — `RECOMMENDED_CATEGORIES` 어휘 전체, DELETE_CANDIDATE 포함;
R-P3의 도달 불가 규칙은 AI 출력 경로에만 적용되고 DELETE_CANDIDATE의 경로는 사용자 결정
이다 — 분리 의미: AI는 보수적, 사용자는 최종 권한, DATA_MODEL :126-137·PRD FR-06/FR-10).
`recommendation_id`는 read-only reference다(R-D1/R-D5 :14-24 — recommendation 행은 절대
수정하지 않으며 이 모듈은 `user_decisions`만 쓴다; AI 측 모듈에는 `user_decisions` 쓰기
경로가 없다 — P6-5 grep 관측). rulings: R-D2.3(:39-47 — recommendation_id optional·
pre-lookup 없음: FK PRAGMA 공백 환경에서 사전 조회는 best-effort에 불과해 FK 선언만 신뢰하고
강한 pre-check는 후속 인프라 결정으로 기록), R-D2.4(:48-51 — decision_reason nullable:
스키마는 설계 문서 그대로, 사유 수집은 Phase 7 UI 책임), R-D3(:52-58 — 현재 결정 쿼리
규칙), R-D4(:59-61 — 이력 목록, FR-09 Decision History screen Phase 7 소비), R-D6(:63-65
— logging: repository id·final category만).

조회 2종 — `get_current_decision`(:150): "현재 결정 = 가장 최근의 유효한 결정"(DATA_MODEL
:137)을 `(created_at, id)` **내림차순** 첫 행으로 구현한다(:160-165 stmt — id tie-break로
결정적, P5-5 `list_evaluations` 선행례의 역순; 이력 없으면 `None`; repository scoping
mandatory — DATA_MODEL :172-173). `list_decision_history`(:169): 전체 append-only 이력을
`(created_at, id)` 오름차순으로 반환한다(:179-183 stmt — Decision History screen(FR-09
:149·FR-10 :162)의 Phase 7 소비 대상).

**분리 보장**(완료 조건 DP :171 "AI 추천이 사용자 결정을 덮어쓰지 않음")은 구조 + 테스트
양방향이다 — 구조: 이 모듈은 `user_decisions`만 기록하고 recommendation_id는 read-only
참조(R-D1); AI 측 2개 모듈(`recommendation_persistence`/`recommendation_orchestration`)과
P6-3 정책에는 `user_decisions` 쓰기 경로가 없다(P6-5 보고서 grep 관측). 테스트 양방향:
`test_record_decision_does_not_overwrite_recommendation`(test_decision_persistence.py:425
— 사용자 결정이 recommendation을 덮어쓰지 않음) + `test_ai_recommendation_write_does_not_touch_user_decisions`(:458
— AI 쓰기가 user_decisions에 영향 없음). FK pre-check 미구현은 R-D2.3이 후속 인프라 결정으로
기록한다(§13.9 FK 공백 계승).

### 13.6 개선 명세서 Markdown

`generate_improvement_spec_markdown`(spec_markdown.py:149 — keyword-only:
repository_full_name·recommendation·evaluations)은 순수 문자열 생성기다: 파일 쓰기 없음
(R-M1 :23-26 — 표시/복사/저장은 Phase 7 UI 책임, Flow D "사용자가 복사" — 파일 쓰기 인프라의
demonstrated need 없음), DB 없음, LLM 호출 없음(R-M3 :30-36). 결정적(R-M7 :58-61 — 동일
입력 → 동일 출력; criterion 리스트는 DEFAULT_PROFILE 순서, 비프로필은 알파벳 폴백),
row-derived 값만 사용(R-M6 :52-57 — LLM `reasoning`은 인용되지 않는다, P6-3 규율 미러;
boilerplate 금지 문구 외 사실 발명 없음). 모듈 배치는 R-M2(:27-29 — `derive_recommendation`
옆 user-artifact 생성 레이어).

**가드 3종**: ① IMPROVE-only(:180-185 — 그 외 category는 `ValueError`: Flow D는 "개선 추천
저장소"만 대상이고, NEEDS_REVIEW 거부는 근거가 충분한 개선 목표만 spec이 선다는 것과
일관), ② 빈 evaluations `ValueError`(:186-189), ③ 개선 목표 부재(:200-204 — weak·deferred
모두 없으면 `ValueError("no improvement targets")`; 보류 항목만 있으면 "보류 해소" 중심
spec). **개선 목표 선별**(R-M4 :37-47): weak = `score is not None and score < 60` — 로컬
상수 `_IMPROVE_TARGET_BELOW=60`(:104)이 정책 tier `_TIER_KEEP_MIN=60` 하한과 기준을 공유하되
policy private constant는 import하지 않는다(기준 기원 기록 — :100-103). deferred =
`score is None`은 개선 목표가 아니라 **정보 격리 항목**이다(별도 리스트; score가 부여되지
않아 개선 목표가 성립할 수 없고, `missing_information_json` 내용도 그 항목에서 인용). 작업
범위/금지 사항의 limitations·missing union은 target row(weak+deferred) 범위다(worker 결정 1
:65-70 — fine row는 작업을 정의하지 않아 제외).

**6개 섹션**은 FR-11 :169-174 heading 그대로다(`lines.append` 지점): 개선 목표(:228 — weak
goal + 보류 해소 goal), 관련 근거(:245 — weak-row evidence_ids 합집합 + score 리스트; worker
결정 2 :71-76 — 보류 중심 spec에서는 해당 절을 "없음"으로 명시하고 deferred row의 evidence는
합집합에 포함하지 않으며, Phase 7 UI가 Evidence Explorer로 보강할 수 있다), 작업 범위(:266),
금지 사항(:284 — `_PROHIBITION_ITEMS` 4종 고정 boilerplate :122-127: 저장소 스크립트/바이너리
실행 금지·명시 범위 외부 파일 수정 금지·파괴적 작업(Git 히스토리 재작성/Force push/삭제)
금지·사용자 승인 전 신규 의존성 추가 금지 — Flow D :61-62 경계 전파), 기대 결과(:295), 완료
조건(:311). metadata 블록(R-M5 :48-51): 생성 출처/analysis run id/recommendation category/
overall confidence/generation warning(`_GENERATION_WARNING` :130-133 — "AI 파생 초안 —
사용자 검토 필요; RepoLens는 코드를 수정하지 않으며, 이 문서는 외부 코딩 Agent에 사용자가
복사·전달하기 위한 것"). 빈 sub-block은 생략된다(worker 결정 4 :81-85 — 6개 heading은 항상
존재하고 "없음" placeholder를 발명하지 않는다). **명세서 파일 쓰기는 없다** — 저장·UI는
Phase 7이다(§13.9).

### 13.7 도메인 모델·마이그레이션

P6-1이 2개 테이블을 확립했다 — `Recommendation`(domain/recommendation/models.py:105)과
`UserDecision`(:135). `uq_recommendations_analysis_run_id`(:117-122 `__table_args__`
UniqueConstraint)는 DATA_MODEL :172의 0..1 관계를 schema로 인코딩한다(:13-18 docstring —
duplicate insert는 IntegrityError이고 save 레이어(P6-4)가 pre-check로 명확한 에러를 발생:
"silent overwrite is forbidden"; facts unique 관례 P3-1 미러). FK는 bare다(:19-21 —
`ondelete` 없음: DATA_MODEL :183 "삭제·재분석 시 과거 AnalysisRun과 사용자 결정 이력을
무조건 제거하지 않습니다" 계승, analysis_runs/repositories FK 선례). CHECK 제약은 없다
(:23-28 — docstring이 "PROJECT_CONTEXT 7.4 decision 6 (generous schema)"를 인용하는 관례
체인이다: analysis/models.py:33-34 선례; 허용 값은 app-layer 상수 + fast-fail validator에
산다 — `RECOMMENDED_CATEGORIES` :61(6종, DATA_MODEL :118-124 정확한 철자) /
`RECOMMENDATION_CONFIDENCE_LABELS` :75(HIGH/MEDIUM/LOW — Evaluation `confidence_label`과
동일 값이나 독립 상수, domain 간 import 없음), `validate_recommended_category` :78 /
`validate_recommendation_confidence` :92). `relationship()`은 없다(:22 — Evidence/
AnalysisRun 관례, app-layer join). `final_category`는 6값 추천 어휘를 공유한다(:29-31 —
AI 추천과 사용자 확정 분류는 별도 저장, FR-06). UserDecision은 append-only다(:32-37 —
unique 제약 없음: 복수 이력 행, "현재 결정"은 app-layer 쿼리 규칙(P6-5)이고 schema가
강제하지 않으며 `(repository_id)` lookup index가 이력 목록을 담당한다 —
`ix_user_decisions_repository_id` :147). `created_at`은 single clock `utc_now_naive`다
(:38-39 — P3-1 cross-domain import 선례).

마이그레이션 `f24cf6cbae63_create_recommendation_tables.py`(revision :16, down_revision
`023842aaa24a` :17 — 단일 체인 fdd62b51799c(baseline) → 28f5a548b0c3(repositories) →
2fa00e246106(analysis) → ad7dcf45b38f(evidence) → 023842aaa24a(evaluations) →
**f24cf6cbae63**(recommendation tables, head)). upgrade docstring(:23-50)이 bare FK
(:40-42)·no CHECK(:43-47)·round trip(:48-49)을 기록한다; recommendations(:51-68 — UNIQUE
:64-67), user_decisions(:69-80), index(:81-85), downgrade는 child-first(:88-99).
Round trip(`upgrade head` → `downgrade -1` → `upgrade head`)과 `alembic check`는 P6-1
보고서 Verification에 실측 기록되어 있다(§12.3의 P5-5 round trip 관행과 동일 절차).
DATA_MODEL :183 "무조건 제거 금지"는 서비스 레이어에서도 계승된다 — UserDecision에는
update/delete 경로가 없고(P6-5), Recommendation에는 overwrite가 없다(P6-4 pre-check).

### 13.8 검증 명령·기준선

**§4 커맨드 계약 유지**: §검증 명령 계약(8건 — P0-6 exit 0 관측)은 Phase 6에서 변경되지
않았다. 이 문서화 태스크에서 cwd `backend/`로 백엔드 4건(#1-#4)을 재실행해 전부 exit 0을
관측했다: `pip install -e ".[dev]"` / `ruff check .`(`All checks passed!`) / `ruff format
--check .`(`123 files already formatted`) / `pytest`.

**pytest 전체(실측)**: `673 passed, 4 skipped, 1 warning in 26.18s`(P6-7 문서화 태스크
직접 실행 — 기준선 유지 확인; 1 warning은 §12.3 이고 계승 비이다 — Starlette/httpx2
deprecation). Phase 6 증가 추이(보고서 §Verification 실측 인용): 593+4(P5-6) → 601+4(P6-1
+8) → 611+4(P6-2 +10) → 633+4(P6-3 +22) → 645+4(P6-4 +12) → 656+4(P6-5 +11) → **673+4**
(P6-6 +17). Phase 6 신규 테스트 파일 7종 합계 **75건**도 동일 실행에서 collect 관측했다
(`test_recommendation_models` 8 + `test_evaluation_profile` 5 + `test_recommendation_policy`
22 + `test_recommendation_persistence` 7 + `test_recommendation_orchestration` 5 +
`test_decision_persistence` 11 + `test_recommendation_spec_markdown` 17 — 합산 일치).
기존 테스트 파일 순증가는 +5다(P6-2 — `test_evidence_validation` 8→12 rule-2 테스트 +4,
`test_context_builder` 22→23 criteria 테스트 +1; collect 실측). 프론트엔드 코드는 Phase 6
전체에서 무변경이다(`frontend/**` git diff 0줄 관측), 스위트 76/76 기준은 P6 보고서들이
기록했다. P6-7은 문서 전용 태스크다 — 코드 변경은 `schemas.py` description 예시 1건 +
`recommendation/__init__.py` docstring뿐이고 테스트 기준선은 673+4 그대로다.

**완료 조건 매핑**(`docs/DEVELOPMENT_PLAN.md` Phase 6 완료 조건 :169-172): :169 "모든 추천에
rationale 및 근거가 존재" = `derive_recommendation`의 non-empty summary/rationale 방어 가드
(policy.py:333-336) + evidence_ids union(R-P5 :184-188) + `save_recommendation`의 grounding
enforcement(R-S2.2 — DP :169 강제); :170 "정보 부족 시 NEEDS_REVIEW" = R-P3 게이트 3종
(:237-254 — pending ratio·conflict·confidence LOW); :171 "AI 추천이 사용자 결정을
덮어쓰지 않음" = R-D1/R-D5 구조 분리 + 테스트 양방향 2건(test_decision_persistence.py
:425/:458); :172 "GitHub 쓰기 작업이 발생하지 않음" = Phase 6 모듈에 GitHub client/contact
0(grep 관측 — 추천·결정 경로에 쓰기 경로 자체가 없음) + MVP 전체 GitHub 쓰기 작업 0
(AGENTS.md 안전 규칙). 항목별 테스트 증명은 추이의 각 보고서 §Verification에 있다.

### 13.9 한계·보류

- **rule-5 두 번째 보류(owner review)**: 인용 Evidence가 주장과 무관하지 않은지에 대한 최소
  규칙 검증(ARCHITECTURE §6 :223)은 여전히 부재이다 — P6-2가 rule-2(:220)를 fulfilled 했지만
  rule-5는 1차 보류(P5-4 R2 scope flag)에 이어 2차 보류다(P6-2 보고서 Risks). criterion↔fact
  category affinity 매핑이 미정이라 rule-5 구현 시 결정해야 한다(P6-2 Risks — PRD 근거 없는
  매핑 발명 금지; profile.py:30-33 Scope note). 보류 기록은 PROJECT_CONTEXT §7.6 결정 6(:171)
  에 owner review용으로 있고, rule-2 fulfillment로 그 기록은 부분 stale이다 — 갱신은
  Coordinator 체크포인트 작업이며 §7.7은 아직 존재하지 않는다(PROJECT_CONTEXT.md 관측).
- **FK PRAGMA 공백 계승**(§12.4): 프로덕션 SQLite `PRAGMA foreign_keys`는 기본 off이고
  `build_engine`이 설정하지 않는다 — Recommendation/UserDecision 경로도 동일하게 FK 위반이
  silently 통과할 수 있다(R-D2.3이 pre-lookup 미구현을 후속 인프라 결정으로 기록). §10/§11/
  §12와 동일한 한계다.
- **개선 명세서 파일 쓰기·UI는 Phase 7**: 생성기는 순수 문자열 출력이다(R-M1 :23-26) —
  명세서 파일 저장·복사·표시는 FR-11/Flow D(:57-61)의 Phase 7 UI 연결이다(§13.6).
- **weak-row Evidence enrichment는 Phase 7**: 관련 근거 절은 weak-row 합집합만 인용한다
  (worker 결정 2 :71-76) — 보류 row의 evidence는 의도적으로 제외되며, Phase 7 UI가 Evidence
  Explorer로 보강할 수 있다.
- **Decision History UI는 Phase 7**: `list_decision_history`(decision_persistence.py:169)는
  기능 완비이나 Decision History screen(FR-09 :149·FR-10 :162)의 UI 표시는 Phase 7 연결이다
  (R-D4 :59-61 — "Phase 7 consumption").
- **공백 감싼 criterion의 persist 형상**(P6-2 보고서 Risks): rule-2는 strip 후 어휘 매칭으로
  통과시키지만 저장 경로는 원본(공백 포함)을 기록한다 — 정규화(strip)는 후속 작업 후보다
  (범위 밖). 도메인 validator는 strict하므로 저장 경로 fast-fail 적용 시에는 정규화가
  선행되어야 한다.
- **R-P3/R-P4 ruling 상수 owner review**: tier·confidence·evidence 상수(policy.py:93-105 —
  "Coordinator-fixed values" :93-94 주석)와 DELETE_CANDIDATE unreachable ruling(R-P3
  :41-48)은 §7.7 체크포인트·owner review 기록 대상이다(:17-19) — 코드는 무수정이고 기록은
  Coordinator 작업이다.

## 14. Frontend Product UI (Phase 7)

Phase 7(Frontend Product UI) 구현 사실·검증 결과 참조이다 — 목표는 "챗봇이 아닌 분석
대시보드 중심의 실제 제품 UI를 완성합니다"이다(`docs/DEVELOPMENT_PLAN.md` :177 — PRD :160
"챗봇 UI를 메인 화면으로 사용하지 않습니다. 자연어 질의가 추가되더라도 보조 기능으로
취급합니다" 계승). 화면 7종(:180-186 — Dashboard/Repository Explorer/Repository Detail/
Evaluation Review/Evidence Explorer/Decision History/Settings; PRD FR-09 :149-158의 8번째
화면 Comparison은 Phase 8 범위(:203)) 전부 실제 라우트이며 Flow A step 7의 사용자 여정
(PRD :43 "사용자가 추천 근거를 확인하고 최종 분류를 결정합니다")을 완성한다. 작업 7건
(:188-195 — API 연동/로딩·빈 상태·오류 상태/분석 진행 상태/필터 및 정렬/평가 항목과
Evidence 연결 표시/최종 분류 변경/데스크톱 사용성 검증)과 완료 조건 4건(:197-201)의
검증 경로는 §14.6/§14.8에 있다. 전제: §2–§3 부트스트랩, §8–§9 목록·클론, §10 분석,
§11 Evidence, §12 Evaluation, §13 Recommendation·Decision, P7-1~P7-3 API 표면(backend
openapi 실측 경로 18 — GET 12 + POST 6, §14.1). 이 절은 P7-9 문서 wave 기록이다 — 본 절의
모든 사실은 P7-4~P7-8 구현 보고서, 현재 코드 실측, `docs/PRD.md`·`docs/DEVELOPMENT_PLAN.md`
앵커 대조의 인용이며, 이 wave의 유일한 코드 변경은 evaluation 모듈 쌍의 contract/route
docstring 문구 정정 2파일이다(prose-only — 코드/Literal 변경 0, §14.5). 테스트 기준선:
frontend 76(P3) → **260**(32 files — 추이 §14.6), backend **731+4**는 Phase 7 화면 wave
전체 무접촉(P7-4~P7-8 전부 git status 무접촉 증명 — API 파동 P7-1~P7-3이 마지막 backend
변경).

### 14.1 API 클라이언트 계층 — http.ts 공통 배선과 contract-pinned 클라이언트

**http.ts**(P7-4 R-F1 — repositories.ts에서 추출, 이동 코드는 HEAD 대비 byte-identical
기계 확인, 기존 스위트 76/76 green이 회귀 증명): 공통 배선 5종 — `request<T>`
(`frontend/src/api/http.ts:93` — 유일 fetch 진입점), `ApiRequestError`(:42 —
status/message/code/retry_after), `ApiErrorDetail`(:28), `FALLBACK_CODES`/`fallbackCode`
(:56/:62 — `HTTP_<status>` fallback :63), `parseErrorDetail`(:72). **string-detail 확장**
(P7-4 유일 동작 변경 — ruling 지시): plain string detail(`{"detail": "repository not
found"}` 등 Phase 7 fixed message 계열)은 message verbatim + `fallbackCode(response.status)`
로 통과하고(:77-79), 객체 detail 경로(P1 sync/clone 어휘 — code/message/retry_after
파싱)는 불변(:80-87, P1 401/422 회귀 pin — http.test.ts).

**클라이언트 모듈 7종**(실파일 export 기준 실측): repositories.ts(P1-3/P1-4 — contract
:7-36 "pinned identically in the P1-3 backend spec", fetch 3종 :140/:145/:155 + 오류
가이던스 describeSyncError/describeCloneError :168/:195), analysis.ts(P7-1/P7-4 — contract
:8-50 ← `app/api/routes/analysis.py:15-57`, fetch 4종 :139/:147/:152/:160), evaluation.ts
(P7-2/P7-4 — contract :8-53 ← `app/api/routes/evaluation.py:19-64`, fetch 3종 :162/:170/
:180), decision.ts(P7-3/P7-4 — contract :8-54 ← `decision.py:25-71`, fetch 3종 :129/:149/
:158), reevaluation.ts(P7-3/P7-4 — contract :8-41 ← `reevaluation.py:36-69`, fetch 1종
:74), settings.ts(P7-3/P7-4 — contract :8-15 ← `settings.py:21-28`, fetch 1종 :39),
evidence.ts(P7-6 — contract :8-51 ← `app/api/schemas/evidence.py` docstring contract +
`routes/evidence.py` 규율 이식(:4-6 porting note), fetch 2종 :181/:194). **fetch 합계
17종**(GET 11 + POST 6) — openapi 경로 18 대조에서 frontend fetch가 없는 유일한 경로는
`/health`다(backend 스모크 — §2 관례).

**contract-pinned docstring 관행**: backend 라우터의 contract 블록(```text fence)을
frontend 모듈 JSDoc에 verbatim 이식하고 "do not drift"를 docstring 약속으로 고정한다 —
**mechanical identity**(JSDoc " * " prefix 제거 후 byte 비교 — P7-4 5모듈 전수 IDENTICAL
검증 선례; P7-9 문구 정정 후 evaluation 쌍 재검증: `evaluation.py:19-64` ↔ `evaluation.ts:
8-53` IDENTICAL — 원시 행역 46행(양쪽 fence 포함) 전수 byte 통과이고, 44행은 fence 제외
본문 행수(:20-63/:9-52)이다(P8-7 재실측). 나머지 4쌍 무변화 IDENTICAL). wire 어휘는 frontend union이 backend
Literal을 미러한다(예: `RecommendedCategory`/`EvaluationConfidence`/`RecommendationConfidence`
— evaluation.ts:67/:81/:88; confidence 2종은 동일 값이라도 독립 미러 — domain autonomy
계승, P7-2 W-11 선례).

**Opaque id passthrough**(P7-4 W-7): path id는 서버 발행 UUID 문자열(사용자 입력 아님) —
template interpolation verbatim, `encodeURIComponent` 발명 없음; backend
malformed==unknown→404 규율이 방어선이다(analysis.ts/evaluation.ts docstring 기록).

**Settings 훅**: `useSettings.ts` — `settingsQueryKey` `['settings', 'llm']`(:13) +
`settingsQueryOptions` factory(:16) + `useLlmSettings`(:24) — factory export 관행(P7-4
R-F5). 비시크릿 4필드 경계는 contract에 고정된다(settings.ts — `llm_api_key`/GitHub 토큰
presence는 응답에 절대 없음; settings 라우터는 `request.app.state.settings` 읽기 전용).

### 14.2 화면 계층 — 7 화면과 Page/View/Helpers 분리

**라우트 테이블**(`frontend/src/App.tsx`): react-router 8.5.5(package.json:17 — 기설치
의존성, 신규 의존성 불요) — 셸 `AppShell`(pathless layout route :56 — nav 전역 3링크
:25-27 대시보드/저장소/설정 + `<Outlet/>`), 화면 라우트 7종(:57-63) + catch-all 1종
(:64-72 — PlaceholderPage NotFound). providers는 `main.tsx`가 소유한다(:11-17 —
StrictMode + QueryClientProvider + BrowserRouter). PLACEHOLDER_ROUTES는 5→3→1→0으로
수렴했다(P7-5 Dashboard/Detail, P7-6 evaluation/evidence, P7-7 decisions — 7화면 전부
실제 라우트; P7-7 W-7 vacuous loop 테스트 제거, PlaceholderPage는 catch-all 전용).

**화면 대조표**(DEVELOPMENT_PLAN :180-186 ↔ 구현 파일 ↔ 라우트):

| # | 화면 (DP 행) | 라우트 (App.tsx) | Page (연결) | View (표현) | Helpers (순수) | 훅 |
|---|---|---|---|---|---|---|
| 1 | Dashboard (:180) | `/` (:57) | DashboardPage | DashboardView | dashboardHelpers | useDashboard |
| 2 | Repository Explorer (:181) | `/repositories` (:58) | RepositoriesPage | RepositoriesView | repositoriesHelpers | useRepositories |
| 3 | Repository Detail (:182) | `/repositories/:repositoryId` (:59) | RepositoryDetailPage | RepositoryDetailView | detailHelpers | useRepositoryDetail |
| 4 | Evaluation Review (:183) | `/analysis-runs/:runId/evaluation` (:61) | EvaluationReviewPage | EvaluationReviewView | evaluationReviewHelpers | useEvaluationReview |
| 5 | Evidence Explorer (:184) | `/analysis-runs/:runId/evidence` (:62) | EvidenceExplorerPage | EvidenceExplorerView | evidenceExplorerHelpers | useEvidenceExplorer |
| 6 | Decision History (:185) | `/repositories/:repositoryId/decisions` (:60) | DecisionHistoryPage | DecisionHistoryView | decisionHistoryHelpers | useDecisionHistory |
| 7 | Settings (:186) | `/settings` (:63) | SettingsPage | SettingsView | — (표현 전용) | useSettings |

**분리 관행**: Page = 연결 컨테이너(query/mutation 배선 + 폼·라우트 상태 소유 — controlled
props 하향), View = 표현(props 수신, 쿼리 훅 없음 — 단독 render 테스트 가능), Helpers =
순수 함수(badge/format/sort/label — DOM-free 단위 테스트). 공유 상태 컴포넌트
`components/StateViews.tsx` — LoadingState(:15 — count skeleton + `aria-busy="true"`/
`animate-pulse`)/EmptyState(:26)/ErrorState(:39 — `role="alert"` + retry)로 RepositoriesView
a11y 관행을 계승하고, P7-8 R-Y7 수렴으로 RepositoriesView 로컬 3컴포넌트가 삭제되었다
(마크업·시맨틱 동일 실측). 화면 상태는 loading/error/empty/loaded 4종 + stale(refetch
실패 + 기존 데이터 inline 경고 — P7-4 W-4/P7-5 W-2 관행)로 일관된다.

**화면별 사실**(wave 귀속): Dashboard — aggregate 부재 정직 버전(`['repositories']` 키
공유 — useDashboard.ts:18가 `repositoriesQueryOptions` 재사용, 신규 백엔드 aggregate
엔드포인트 발명 없음; 클라이언트 요약 순수 — dashboardHelpers.ts:26/:37 최근 sync 상위
5건(`last_synced_at ?? updated_at` — 표시일=정렬키 W-1) + 총/synced count). Explorer —
행별 Detail 링크(P7-5 R-D2 최소 diff) + 표시 정렬(§14.4). Detail 허브 — runs DESC/
facts ASC 서비스 순서 passthrough + availability 배지(§14.5) + 재평가 트리거(409 게이트
→ Settings 링크 RepositoryDetailView.tsx:458 / 502 멱등 재시도 안내 / FAILED run 200은
성공 경로 정직 요약행 — detailHelpers.ts:86 formatTriggerSummary + :113
describeTriggerError gate/pipeline/other 3-kind). Evaluation Review — flat 렌더 + score
보류 배지 + evidence_ids → `?evidence=` 하이라이트 링크(evaluationReviewHelpers.ts:84
evidenceExplorerHref — 빈 배열이면 "인용 Evidence 없음" 정직 표시 :184) + Flow D 명세서
패널(§14.5). Evidence Explorer — 행별 재검사(validateMutationOptions —
useEvidenceExplorer.ts:79, onSuccess invalidation :83 + `role="status"` 요약행
EvidenceExplorerView.tsx:369) + 하이라이트 3분(매칭 ring :258 + "인용됨" 배지 :273 +
상단 안내 :403 / 미발견 정직 노트 :384 / 무파라미터 일반 목록). Decision History —
현재 결정 패널(정직 null "아직 결정 없음") + 이력 테이블(`(created_at, id)` ASC
passthrough — 수정·삭제 컨트롤 상 부재) + 기록 폼(select 6종 :229 + 직접 결정 명시 라벨
:205 + 422 verbatim). Settings — 비시크릿 4필드 verbatim(lbl=wire 필드명) + llm_enabled
배지 + secret 경계 note + gating 가이던스(SettingsView.tsx:32 — 409 거부 진단 + .env
활성화 안내).

### 14.3 데이터 계층 — react-query factory·키·invalidation

**options factory 관행**: hooks 모듈이 `*QueryOptions`/`*MutationOptions` factory + thin
hook을 export하고, 테스트는 DOM 없이 QueryObserver/MutationObserver로 구동한다(8개 hook
테스트 파일 전부 — useRepositories.test.ts 등). fetch는 per-file 로컬 `stubFetch`
(useDecisionHistory.test.ts:37 등 — 파일 간 공유 없음) + 공유 빌더
`frontend/src/test/fixtures.ts` 12종(:14-192 — 기존 4종(makeRepository/makeCloneItem/
makeFailedCloneItem/makeCloneResult) + P7-4 6종(makeAnalysisRun/makeRunFact/
makeEvaluation/makeRecommendation/makeDecision/makeLlmSettings) + P7-6 2종(makeEvidence/
makeEvidenceValidateResult) — 전부 synthetic 값, 외부 호출 0).

**쿼리 키 설계**(전부 실파일 실측): `['repositories']`(useRepositories.ts:17 —
Explorer·Dashboard 공유: sync invalidation이 두 화면에 동시 도달, 캐시는 warmer) /
`['repositories', id, 'decisions']` + `['repositories', id, 'decisions', 'current']`
(useDecisionHistory.ts:36/:40 — current가 history의 prefix 확장) /
`['analysis-runs', runId]`(useRepositoryDetail.ts:36 — run 상세; EvaluationReviewPage의
결정 이력 조인도 동일 키 재사용 — 캐시 공유) + `['analysis-runs', runId, 'facts']`(:39)
+ detail/runs 키(:28/:32) / `['analysis-runs', runId, 'evaluations'|'recommendation']`
(useEvaluationReview.ts:22/:26) / `['analysis-runs', runId, 'evidence']`
(useEvidenceExplorer.ts:33 — query 정의 시 4번째 요소: 고정 키 순서
category→source_type→offset→limit에 정의된 파라미터만 직렬화(serializeEvidenceQuery
:43), 기본 호출은 3요소 키 유지) / `['settings', 'llm']`(useSettings.ts:13).

**enabled 게이트**: selected-run run/facts factory는 `string | null` 수신 +
`enabled: runId !== null`(useRepositoryDetail.ts:70/:83 — inert `''` placeholder 키 :68/
:81, 선택 전 fetch 0회 — 테스트 pin useRepositoryDetail.test.ts:122 "no fetch invented";
조건부 hooks 금지/react-query 규칙 준수 — P7-5 W-5).

**Invalidation**: exact 2키 — 결정 기록 onSuccess가 history+current를 각 `exact: true`로
invalidation(useDecisionHistory.ts:90-96 — current 키가 history 키의 prefix 확장이라
non-exact는 current 중복 refetch 유발(실측 3 calls→1) — P7-7 W-2). prefix — 재평가
트리거 → runs 키(useRepositoryDetail.ts:115-119), validate → evidence 키
(useEvidenceExplorer.ts:79-83 — prefix 매칭이 확장 4요소 키를 커버, 테스트 pin
useEvidenceExplorer.test.ts:188), sync → repositories 키(useRepositories.ts:28-32).
명세서 생성 mutation은 invalidation이 없다(생성은 순수 조합 — 서버 상태 변경 없음,
useImprovementSpec.ts:29).

### 14.4 P7-8 표면 — 필터·페이지네이션·정렬·진행 상태·통합·사용성

**서버 사이드 필터**(R-Y1): category 9종/source_type 5종 select(evidenceExplorerHelpers.
ts:34/:52 — wire 어휘 verbatim, 라벨=wire 이름(W-4 — FINAL_CATEGORY_OPTIONS 선례)) —
'전체' 기본 = undefined = 파라미터 생략(정의된 파라미터만 직렬화), **클라이언트 측 행
필터링 없음**(count = 서버 집계 정직성). 필터는 runId 변경 시 유지(W-1 — 동일 어휘
공간이 전 run에 적용).

**페이지네이션**(R-Y2): `EVIDENCE_PAGE_SIZE=100`(evidenceExplorerHelpers.ts:68 — backend
default 미러, **limit 파라미터는 절대 미전송**), prev disabled 조건 offset===0 / next
disabled 조건 offset+100>=count(경계 pin — 양쪽 disabled), **정직 범위 표시** "전체 {count}
건 중 {offset+1}–{offset+itemCount} 표시"(EvidenceExplorerView.tsx:222 — count 사용,
items.length 기반 arithmetics 아님), items 빈데 count>0이면 빈 상태 유지(컨트롤 숨김 —
W-3). runId 변경 → offset 리셋 + 필터 유지(EvidenceExplorerPage.tsx:10-19 docstring —
렌더타임 상태 조정(W-2 — react(set-state-in-effect) warning 회피 + transient stale-offset
fetch 제거), 통합 real-navigation pin).

**표시 정렬**(R-Y3): `sortRepositories`(repositoriesHelpers.ts:122 — REPOSITORY_SORT_
OPTIONS :107 2모드) — '서비스 순서' 기본 = 항등 passthrough(pin RepositoriesView.test.
tsx:354 — no re-sorting) / '이름' = full_name 코드포인트 비교(:127-128 — localeCompare
의존 회피, Z(U+005A)/a(U+0061) 역전 쌍으로 전순서 증명), 원본 배열 불변(신규 배열).
**거부 기록**: 페이지네이션된 evidence 리스트의 페이지 단위 클라이언트 정렬(현재 페이지만
정렬 = 전역 순서 왜곡); 타 전 리스트 서비스 순서 passthrough 불변.

**진행 상태**(R-Y4 — :191 분석 진행 상태): runStatusBadge 5종 wire 어휘(detailHelpers.
ts:26)가 전 표면 커버(Detail 허브 리스트 + run 상세); micro-refinement — Evaluation
Review 헤더 배지(runStatus optional prop EvaluationReviewView.tsx:77 + 기존 run-detail
조인 재사용 EvaluationReviewPage.tsx:83 `runDetail.data?.status ?? null` — **신규 쿼리
없음**, pending이면 honest null=배지 숨김). **폴링 거부 ruling**: 동기 실행 계약(P3-4 —
reevaluation.py:42 "동기 실행: 응답은 완료된 트리거 결과")상 서버 측 비동기 완료 없음 →
`refetchInterval`은 실재하지 않는 진행의 가장화(frontend 실측 0 hit), react-query v5
refetchOnWindowFocus 기본값이 탭 포커스 갱신을 커버한다. 진행률 퍼센트 발명 금지(backend
미노출). RUNNING 중간 상태는 run 목록 엔드포인트로 관측된다.

**통합 테스트 인프라**(R-Y5 — :201): `frontend/src/integration/` 4파일 **7 테스트** —
decisionHistory 2건(Flow A 결정 경로: stateful stubFetch — POST body 3키 `toEqual` pin
(recommendation_id null/final_category/decision_reason) + refetch에 새 결정 표시 =
append-only 서사 / blank reason → null), improvementSpec 2건(Flow D: clipboard
`writeText` exact-markdown pin + "복사했습니다" status 행 / clipboard 부재 fallback
안내 — **P7-7 residual "clipboard 동작 단위 테스트 없음" 해소**), evidencePagination
2건(서버 파라미터 배선 + 범위 스텝 + runId 변경 offset 리셋 real-navigation + 필터
유지 / 필터 변경 → stepped offset 리셋), navigation 1건(Dashboard → 글로벌 nav →
Explorer smoke). 파일 상단 `// @vitest-environment jsdom` docblock 1행 격리 —
`vite.config.ts` 무수정(plugins only — 기존 node 환경 테스트 불변). devDeps **+2라인
한정**: `jsdom@^31.3.0` + `@testing-library/react@^16.3.3`(package.json:26/:21 — React
19 peer 충족, npm resolve ERESOLVE 0; package-lock.json 트랜지티브 재해결은 내재).

**사용성 감사**(R-Y6 — :195): 7화면 × 7 체크(label 연결/button type/헤딩 계층/
role=status·alert/테이블 시맨틱/키보드/포커스 가시성) findings 표(P7-8 보고서) —
micro-fix 2종: `th scope="col"` 23건(RepositoriesView 8 + RepositoryDetailView 11 +
DecisionHistoryView 4 — 실행 attribute 실측, 커멘트 언급 4건 제외 대조 완료) +
Evaluation Review 명세서 헤딩 h4→h3(추천 h2 아래 레벨 skip 해소). a11y 라이브러리/
user-event 미도입(fireEvent 내장 — ruling), 포커스 가시성은 outline 억제 grep 0건
(UA 기본 유지), 전 컨트롤 네이티브(커스텀 위젯 없음).

### 14.5 UI에 고착된 제품 규율 (전부 코드 실측 인용)

- **score null "보류" 배지 — 0 미표시 pin**: `scoreBadge`(evaluationReviewHelpers.ts:34
  — null → "보류" 회색 :35-36, 실점 0은 파랑 verbatim :38 — 보류와 0점은 구분된다) +
  마크업 수준 pin(EvaluationReviewView.test.tsx:144-154 — `toContain('>보류</span>')` +
  **`not.toContain('>0</span>')`** + 실 0점은 `>0</span>` 렌더) + 순수 함수 수준 pin
  (evaluationReviewHelpers.test.ts:23-26). DATA_MODEL :102 "NULL은 0점 아님" 계승(P7-2
  contract — "0 치환 금지"; 보류 4층 규율 — P7-6 보고서).
- **availability 배지 규율 — 실패 ≠ 부재**: `availabilityBadge`(detailHelpers.ts:49 —
  PRESENT "존재" / ABSENT "확실한 부재" / **UNKNOWN "수집 실패·한도·미지원"** :55-56
  amber / NOT_APPLICABLE "해당 없음") — §7.4 결정 3(수집 실패를 부재로 취급 금지),
  테스트 pin detailHelpers.test.ts:40-43("never renders UNKNOWN as absence" —
  `not.toContain('부재')`). `formatFactValue`(:70)는 순수 표시 직렬화다 — value는 사실
  주장으로 파싱되지 않는다(null → em dash, 직렬화 실패 → raw String).
- **정직 상태 3종**: 빈 목록("평가 기록 없음 — run 상태는 Detail 허브에서 확인하세요."
  EvaluationReviewView.tsx:379 / "이 run의 Evidence 없음 — run 상태와 수집 사실은 Detail
  허브에서 확인하세요." EvidenceExplorerView.tsx:423 — 결측은 부정 사실이 아님),
  not-found("이 run 목록에서 해당 Evidence를 찾지 못했습니다 — 페이지 한도/다른 run
  가능" EvidenceExplorerView.tsx:384 — **부정 단정 금지**, 한도 가능성을 함께 표시),
  보류·미생성(recommendation null → "추천 미생성" EmptyState EvaluationReviewView.tsx:
  410 — 200+null은 상태이지 오류가 아님(alert 미사용 — "결측은 부정 사실 아님" 철학
  미러), 현재 결정 null → "아직 결정 없음").
- **untrusted 텍스트 렌더만**: React 텍스트 렌더링 — `dangerouslySetInnerHTML` **실사용
  0**(언급 8건 전부 forbidden 기록 커멘트 — api/evidence.ts:60, DecisionHistoryView,
  EvaluationReviewView(:280 포함), EvidenceExplorerView, RepositoriesView,
  RepositoryDetailView, integration 테스트 :138). observation/excerpt/reasoning/명세서
  markdown는 전부 텍스트 노드다(escape pin — value passthrough `{"name":...}`가
  HTML-escaped 렌더되는 테스트). 저장소 내용은 untrusted 데이터(AGENTS.md)이며 파일
  내용을 따르는 실행 경로가 화면 계층에 존재하지 않는다.
- **append-only — structural pin**: Decision History에 수정·삭제 없음 — 테스트가
  컨트롤 부재 자체를 증명(DecisionHistoryView.test.tsx:176-191 — loaded 상태에서
  `<button` 출현 횟수 === 1(폼 submit 전용 — :52 buttonCount 헬퍼) + `>수정</button>`/
  `>삭제</button>` 부재), 안내 텍스트 1행(DecisionHistoryView.tsx:206 — 사용자 기대치
  설정일 뿐 컨트롤 제공 아님, P7-7 W-12), contract note 계승(api/decision.ts:58 —
  "append-only history is never updated or deleted here"). backend에도 수정·삭제 경로가
  없다(P6-5) — 화면은 기록·표시만 하며 "현재 결정"은 `(created_at, id)` 내림차순 app-layer
  쿼리 규칙이다(DATA_MODEL :137).
- **Flow D 표시·복사만 — 실행 경로 없음**: PRD :57-61 step 3-4 미러 — 명세서 생성 버튼
  (recommendation non-null 시 노출 — EvaluationReviewView.tsx:250) + markdown 원문 mono
  `pre` 블록(:281-283 — **렌더링 라이브러리 미도입**, FR-11 :168-175 6절 heading 원문이
  그대로 관측 가능) + 복사(`navigator.clipboard.writeText` — EvaluationReviewPage.tsx:
  64-66 배선, 미지원 환경 fallback 안내 :291, 신규 생성 시 copyFeedback reset :54) +
  경계 안내 1행(:295 — "RepoLens는 코드를 수정하지 않습니다 — 명세서를 복사해 외부 코딩
  Agent에 전달하세요." — PRD :61 미러, 발명 아님 P7-7 W-11). 명세서 내용을 실행하거나
  코드를 수정하는 경로는 코드베이스에 없다(화면은 표시/복사 버튼만 배선). 409는 단일
  fixed verbatim — per-cause 사유 구분 발명 금지(useImprovementSpec.test.ts:49-64).
- **422/409 fixed verbatim 미반영**: decision 422 "invalid final_category" — 제출 값이
  응답에 절대 반사되지 않음(useDecisionHistory.test.ts:150-173 — UI 경로에서는 select
  6종 제한으로 사실상 도달 불가 = drift 방어선, ruling 원문), 재평가 409 게이트 2종 +
  502 "reevaluation did not complete" verbatim + Settings 링크 + 멱등 안내
  (useRepositoryDetail.test.ts:178-218 + RepositoryDetailView.tsx:458) — frontend 재구성
  문구 없음(describeTriggerError detailHelpers.ts:113 / describeSpecError
  evaluationReviewHelpers.ts:118 — kind 분유 + verbatim message).
- **AI 추천·사용자 결정 분리 — 출처 라벨**: PRD :196("AI 추천과 사용자 결정이 구분된다")
  + FR-10 :162-166 — `decisionSourceLabel`(decisionHistoryHelpers.ts:69-71 —
  recommendation_id null → "직접 결정" / non-null → "추천 참조"), 폼 직접 결정 명시 라벨
  (DecisionHistoryView.tsx:205 — "직접 결정으로 기록됩니다 (recommendation 참조 없음 —
  recommendation_id = null)"), final_category 6종 wire 어휘 select(decisionHistoryHelpers.
  ts:31 FINAL_CATEGORY_OPTIONS — DELETE_CANDIDATE 포함(R-D2.1 — 사용자 경로는 6종 전부
  유효; R-P3 도달 불가 규칙은 AI 출력 경로에만 적용)).
- **flat 렌더 ruling(W-12) + P7-9 문구 정정**: 평가 행은 서비스 `(created_at, id)`
  순서 **flat 렌더**다 — criterion 그룹핑은 고려했으나 MVP에서 불필요 ruling되었다(P7-6
  W-12: 평가 프로필 10 criterion당 run당 평가 ≤1 — 그룹핑 정보 이득 없음; R-E2
  행 기반 passthrough가 :193 연결 표시 충족). 데이터 계층은 run당 criterion당 유일성을
  강제하지 않는다 — models.py:71-72("Rows are append-only within a run (no unique
  constraint — DATA_MODEL does not specify one)" + :29 모듈 노트) → **유일성 관측은
  오너/NC 큐**(R-Y8.3 — W-12의 "평가 ≤1" 전제가 데이터 계층에선 부분 부정확; flat 렌더
  ruling은 유지, 장기적으로 다중 평가 축적 시 그룹핑 재논의). 현행 문구가 시사하던
  "그룹핑은 화면 책임" 어휘 4곳(contract 블록 `evaluation.py:27-30` ↔ `evaluation.ts:
  16-19` — mechanical identity, route/JSDoc docstring `evaluation.py:190-195` /
  `evaluation.ts:154-161`)을 P7-9가 위 사실로 정정했다(W-12 ruling의 "차기 접촉 wave
  문구 정정" 지시 이행 — R-Y8.2 이연 소속; 정정 후 contract identity 재검증 통과 —
  §14.7).

### 14.6 검증 명령·기준선

**§4 커맨드 계약(8건) 양스택 재실행**(P7-9 문서 wave 실측 — cwd `backend/`·`frontend/`,
전부 exit 0): backend 4건 — `pip install -e ".[dev]"` / `ruff check .`(`All checks
passed!`) / `ruff format --check .`(`138 files already formatted`) / `pytest`
(**`731 passed, 4 skipped, 1 warning`** — 기준선 정확 일치; 1 warning은 §12.3 이고
계승 비(Starlette/httpx2 deprecation)). frontend 4건 — `npm ci` / `npm run lint`
(oxlint — warning 0 무침묵) / `npm test`(vitest run — **260 passed (32 files)** 정확
일치) / `npm run build`(`tsc -b && vite build`). 이 wave의 backend 변경은 evaluation.py
docstring prose뿐이다 — 731+4 무변화는 prose-only diff의 결과다(frontend 260도 동일 —
evaluation.ts 변경은 JSDoc prose뿐).

**테스트 증가 추이**(보고서 실측 인용): 76(P3 기준선 — §10) → 102(P7-4 +26) → 147
(P7-5 +45) → 197(P7-6 +50) → 232(P7-7 +35) → **260**(P7-8 +28 = 유닛 21 + 통합 7 —
32 files). 전 wave "기준선 전수 green + 신규만 증가"(-hard contract)를 지켰다 — 기존
단정 삭제/약화 0건(viewProps 기본값 추가는 P7-7 선례의 의도된 갱신).

**완료 조건 매핑**(DP :197-201): :198 "실제 데이터로 모든 핵심 화면 동작" → **오너
대기**(GITHUB_TOKEN 부재 — provider GITHUB 전용에 실 저장소 부재; 픽스처 기반(stubFetch
+ fixtures.ts) 통합으로 대체하며 실데이터 충족을 주장하지 않는다 — §14.8 정직 기록,
Phase 5 완료 조건 :147/:151 동일 등급 선례). :199 "추천 근거를 UI에서 확인 가능" →
Evaluation Review reasoning 전문(ruling R-E3 — review surface) + recommendation
summary/rationale + evidence_ids → Evidence Explorer 연결(하이라이트 링크 — :193 작업
항목 충족). :200 "사용자가 최종 분류를 변경 가능" → Decision History 기록 폼(select 6종
+ append-only — 변경은 신규 row이고 이력은 원 결정을 보존한다). :201 "주요 흐름에 대한
E2E 또는 통합 UI 테스트" → integration 4파일 7 테스트(Flow A 결정 경로/Flow D 복사/
페이지네이션/네비게이션 smoke — jsdom 기반; :198과 동일 등급 경계 기록 §14.8).

### 14.7 인용 대조표

아래 행은 전부 P7-9 작성 시점 현재 작업 트리에 재실측했다(행번호 drift 한계는 기존
§9–§13 관행대로 — 작성 시점 실측 기록, 이후 파동에서 발견된 drift는 NC 큐로 보고서에
기록). PRD/DEVELOPMENT_PLAN 앵커는 원문 대조 재검증 완료(:43/:57-61/:149-175/:196 및
:177/:180-201).

| 인용 | 사실 |
|---|---|
| `docs/DEVELOPMENT_PLAN.md` :177/:180-186/:188-195/:197-201 | Phase 7 목표·화면 7·작업 7·완료 조건 4 |
| `docs/PRD.md` :43/:57-61/:149-160/:162-166/:168-175/:196 | Flow A step 7·Flow D 4단계·FR-09 8화면+챗봇 금지·FR-10·FR-11 6절·완료 조건 7 |
| `frontend/src/api/http.ts` :28/:42/:56/:62/:72/:77-79/:93 | ApiErrorDetail/ApiRequestError/FALLBACK_CODES/fallbackCode/parseErrorDetail/string-detail 확장/request |
| `frontend/src/api/evaluation.ts` :8-53/:16-19/:154-161/:162/:170/:180 | contract 블록(mechanical identity)/순서 문구 정정/JSDoc 정정/fetch 3종 |
| `backend/app/api/routes/evaluation.py` :19-64/:27-30/:190-195 | contract 블록/순서 문구 정정/route docstring 정정 |
| `frontend/src/api/analysis.ts` :8-50 · `decision.ts` :8-54 · `reevaluation.ts` :8-41 · `settings.ts` :8-15 | contract 블록 ← respective 라우터(P7-4 5쌍 mechanical identity 검증) |
| `backend/app/api/routes/analysis.py` :15-57 · `decision.py` :25-71 · `reevaluation.py` :36-69 · `settings.py` :21-28 | 라우터 contract 블록(이식 원본 — 재실측 IDENTICAL) |
| `frontend/src/api/evidence.ts` :4-6/:8-51/:181/:194 | porting note/contract 블록/fetch 2종(P7-6) |
| `frontend/src/api/repositories.ts` :7-36/:140/:145/:155/:168/:195 | P1 contract pin/fetch 3종/error guidance |
| `frontend/src/App.tsx` :25-27/:55-74/:56/:57-63/:64-72 | nav 3링크/라우트 테이블/셸 layout route/화면 라우트 7/catch-all |
| `frontend/src/main.tsx` :11-17 | StrictMode + QueryClientProvider + BrowserRouter providers |
| `frontend/src/components/StateViews.tsx` :15/:26/:39 | LoadingState/EmptyState/ErrorState |
| `frontend/src/hooks/useRepositories.ts` :17/:20/:28-32 | ['repositories'] 키/factory/sync invalidation |
| `frontend/src/hooks/useRepositoryDetail.ts` :28/:32/:36/:39/:66-83/:115-119 | 키 4종/factory/enabled 게이트(:70/:83)/mutation invalidation(:119) |
| `frontend/src/hooks/useEvaluationReview.ts` :22/:26 | evaluations/recommendation 키 |
| `frontend/src/hooks/useEvidenceExplorer.ts` :33/:43/:58-63/:79-83 | evidence 키/serializeEvidenceQuery/4번째 요소 키/validate invalidation |
| `frontend/src/hooks/useDecisionHistory.ts` :36/:40/:86-96 | decisions/current 키/exact 2키 invalidation |
| `frontend/src/hooks/useSettings.ts` :13/:16/:24 | ['settings','llm']/factory/hook |
| `frontend/src/hooks/useDashboard.ts` :18 | dashboardQueryOptions — ['repositories'] 재사용(키 공유) |
| `frontend/src/pages/evaluationReviewHelpers.ts` :34-38/:84/:118 | scoreBadge(보류 :36)/evidenceExplorerHref/describeSpecError |
| `frontend/src/pages/detailHelpers.ts` :26/:49-59/:70/:86/:113 | runStatusBadge/availabilityBadge(UNKNOWN :55-56)/formatFactValue/formatTriggerSummary/describeTriggerError |
| `frontend/src/pages/decisionHistoryHelpers.ts` :31/:69-71/:80 | FINAL_CATEGORY_OPTIONS/decisionSourceLabel/decisionHistoryHref |
| `frontend/src/pages/evidenceExplorerHelpers.ts` :34/:52/:68 | category 9종/source_type 5종/EVIDENCE_PAGE_SIZE=100 |
| `frontend/src/pages/repositoriesHelpers.ts` :107/:122/:127-128 | 정렬 옵션/sortRepositories/코드포인트 비교 |
| `frontend/src/pages/dashboardHelpers.ts` :26/:37 | recentSyncKey/summarizeRepositories |
| `frontend/src/pages/EvaluationReviewView.tsx` :77/:184/:250/:281-283/:295/:379/:410 | runStatus prop/인용 없음 표시/생성 버튼/pre 원문/경계 안내/빈 상태 2종 |
| `frontend/src/pages/EvaluationReviewPage.tsx` :50/:64-66/:83 | run-detail 조인/clipboard 배선/runStatus 배선 |
| `frontend/src/pages/EvidenceExplorerView.tsx` :222/:258/:273/:369/:384/:403/:423 | 범위 표시/ring/인용됨 배지/요약행/not-found 노트/하이라이트 안내/빈 상태 |
| `frontend/src/pages/DecisionHistoryView.tsx` :205-206/:229 | 직접 결정 라벨+append-only 안내/select |
| `frontend/src/pages/SettingsView.tsx` :32 | gating 가이던스 문구 |
| `frontend/src/pages/RepositoryDetailView.tsx` :458 | 409 게이트 → Settings 링크 |
| `frontend/src/pages/EvidenceExplorerPage.tsx` :10-19 | 필터 유지/offset 리셋 규칙 docstring(W-1/W-2) |
| 테스트 pin — `EvaluationReviewView.test.tsx` :144-154 · `DecisionHistoryView.test.tsx` :52/:176-191 · `detailHelpers.test.ts` :40-43 · `RepositoriesView.test.tsx` :354 · `useRepositoryDetail.test.ts` :122/:178-218 · `useDecisionHistory.test.ts` :150-173 · `useImprovementSpec.test.ts` :49-64 · `useEvidenceExplorer.test.ts` :188 · `evaluationReviewHelpers.test.ts` :23-26 | 보류 0미표시/append-only structural/UNKNOWN 비부재/서비스 passthrough/enabled 게이트/409·502 verbatim/422 verbatim/409 spec verbatim/invalidation prefix 커버리지/보류 순수 pin |
| `frontend/src/test/fixtures.ts` :14-192 | 빌더 12종(기존 4 + P7-4 6 + P7-6 2) |
| `frontend/src/integration/` 4파일(decisionHistory/improvementSpec/evidencePagination/navigation) | 테스트 7건 — 파일 상단 jsdom docblock 1행 격리, stubFetch per-file |
| `frontend/package.json` :7-10/:14-17/:21/:26 | scripts 4종/react-query 5.108.9·react 19.3.1·react-router 8.5.5/@testing-library/react ^16.3.3/jsdom ^31.3.0 |
| `frontend/vite.config.ts` | plugins only — env 설정 없음(docblock 격리의 근거) |
| `backend/app/domain/evaluation/models.py` :29/:71-72 | append-only per run — 유일성 미강제 노트(R-Y8.3 관측 근거) |
| `backend/app/api/routes/reevaluation.py` :42 | 동기 실행 계약(폴링 거부 ruling 근거) |
| `backend/app/main.py` :25-34/:42/:93-104 | 라우터 import 블록(8 모듈)/settings alias/include_router 9줄 — openapi 경로 19/operations 20 실측(GET 13 + POST 7 — /comparisons 이중 메서드)(P8-7 NC-A 재실측) |
| `backend/app/api/schemas/evaluation.py` :134-146 | EvaluationListResponse — count=len(items)·페이지네이션 없음(MVP) |

### 14.8 한계·보류

- **:198 실데이터 검증은 오너 대기**: GITHUB_TOKEN 부재에 실 저장소가 없다(provider
  GITHUB 전용) — Wave 8 테스트는 픽스처 기반 통합(stubFetch + fixtures.ts 빌더)으로
  대체했고 실데이터 충족을 주장하지 않는다(정직 기록 — Phase 5 완료 조건 :147/:151
  로컬 LLM 엔드포인트 대기와 동일 등급). 실데이터 관측은 오너 대기로 유지된다.
- **E2E 경계**: 통합 테스트는 jsdom 기반이다 — 실브라우저·실백엔드 E2E가 아니다.
  :201 충족은 픽스처 수준이고, 실브라우저/실데이터 검증은 P7-10 QA 게이트·오너
  체크포인트 영역이다.
- **폴링 거부 기록**(§14.4): 동기 실행 계약(P3-4)상 `refetchInterval` 미도입이 의도된
  결정이다 — 진행률 위젯·중간 상태 폴링은 실재하지 않는 비동기 진행을 가장화하며
  backend가 진행률을 노출하지 않는다(발명 금지).
- **criterion 유일성 관측(오너/NC 큐)**: domain 계층이 run당 criterion당 유일성을
  강제하지 않는다(models.py:71-72 — append-only, DATA_MODEL 미지정; :29 모듈 노트 —
  P7-8 R-Y8.3 독립 확인). flat 렌더 ruling(W-12)은 유지되나 그 전제("평가 ≤1")는 데이터
  계층에선 부분 부정확하다 — 장기적으로 다중 평가가 축적되면 그룹핑 재논의 대상이고,
  유일성 강제는 스키마 결정(오너/NC 큐)이다.
- **recommendation 연결 결정 UX(오너 큐)**: Decision History 폼은 recommendation_id=
  null(직접 결정)만 기록한다 — 추천 패널 진입 시 연결 결정 UX는 R-X1 원문 ruling 유지
  상태의 residual이다(wire·읽기 측은 이미 지원 — DecisionOut.recommendation_id nullable
  + "추천 참조" 출처 라벨 분기; 쓰기 경로만 제품 표면 결정 = 오너 검토).
- **NC-1 큐 무수정 유지**: §12 prose drift ×2 + Appendix C stale ×10(P6-8 QA
  adjudicated)는 별도 오너/체크포인트 판단 유지 사항이다 — 본 wave는 건드리지 않았다.
  §1-§13도 무수정이다(pure insertion — 이 절만 신규; 작성 중 발견한 기존 섹션 drift는
  보고서 NC 큐에 기록만 했다).

## 15. Repository Comparison (Phase 8)

Phase 8(Repository Comparison) 구현 사실·검증 결과 참조이다 — 목표는 "저장소 간 유사성과
차별점을 근거와 함께 보여줍니다"이다(`docs/DEVELOPMENT_PLAN.md` :206). 제품 계약은 PRD Flow
C(:51-55 — 두 개 이상 저장소 선택 → 기술 스택/의존성/구조/프로젝트 목적 비교 → 유사점·차이점
각각에 근거 제공 → 사용자 검토)과 FR-08(:141-147 — 기술 스택·의존성 비교 :142 / 디렉터리
구조 비교 :143 / 프로젝트 목적·기능의 의미적 유사성 :144 / 공통점·차이점 표시 :145 / 비교
주장마다 Evidence 연결 :146 / 같은 언어 또는 프레임워크만으로 중복 판단 금지 :147)이다.
**Phase 7 이후 처음 추가되는 글로벌 nav 진입점** — nav 4번째 링크 "비교"
(`frontend/src/App.tsx:29-34` — :33) + `/comparisons` 라우트(:70 — 8번째 화면). §14.2의 nav
3링크/라우트 7종 앵커는 P7-9 작성 시점 관측이다 — P8-6 diff drift는 보고서 NC 큐에 기록
전용이다(§15.9 관행). 6-wave 구성: P8-1 도메인·마이그레이션(`3835f41`) → P8-2 결정적 정책
(`9c23884`) → P8-3 LLM 의미 유사성(`4fa1d61`) → P8-4 오케스트레이션·영속화(`3a29daf`) →
P8-5 API(`8fc1be9`) → P8-6 UI(`b2465a8`) — 전부 git log 실측. 동기 실행 계약은 P3-4
(`reevaluation.py:42` 동일 등급) 계승, 폴링 거부 ruling(§14.4) 계승이다.

### 15.1 도메인 모델과 마이그레이션(P8-1)

`RepositoryRelation`(`backend/app/domain/comparison/models.py:127` — 168행)으로 비교 결과
저장 테이블은 이 하나다. 필드 8종(:158-168)은 DATA_MODEL 필드 목록(:142-150)과 1:1 대응이다:
source/target analysis run FK(:159-160 — DATA_MODEL :174 "AnalysisRun N --- N AnalysisRun
(RepositoryRelation)"), `relation_type` String(32)(:161 — 4값 `RELATION_TYPES`(:103-110 —
TECH_STACK_SIMILARITY/STRUCTURE_SIMILARITY/PURPOSE_SIMILARITY/POSSIBLE_DUPLICATE ↔
DATA_MODEL :146; `validate_relation_type`(:113-124) 어휘 검증 관문), `similarity_score`
nullable(:165 — DATA_MODEL :102 "`null`은 0점이 아니라 평가 불가를 의미합니다" 규율 계승),
`explanation` Text(:166), `evidence_ids_json`(:167), `created_at`(:168). `__table_args__`
(:145-156) = source run index(:146-149) + `uq_repository_relations_pair_type_key`(:150-155
— DATA_MODEL :152 "동일 저장소 쌍의 중복 결과를 방지하도록 정규화된 쌍 키를 둘 수 있습니다"
옵션 채택; pair+type 유일성). 모듈 docstring(:1-80)이 ruling 6건을 기록한다 — pair 정규화는
app 계층 책임 / 중복 판정 semantics / 저장소 수준 dedupe 미강제 / self-pair guard / 언어만으론
중복 판정 금지(FR-08 :147) / 최소 index.

마이그레이션 `4cb172bedbba_create_repository_relations_table.py`(88행): revision(:16) /
down_revision `f24cf6cbae63`(:17) / upgrade(:22-76 — `create_table` :52-71 + `create_index`
:72-76) / downgrade(:79-88 — `drop_table` :88). P8-7 `alembic heads` 실측: 단일 head
`4cb172bedbba` — 체인 온전. 왕복(upgrade→downgrade→upgrade) 재검증 기록은 파일 docstring
(:48-50)에 있다.

### 15.2 결정적 비교 정책(P8-2)

`backend/app/application/comparison/policy.py`(953행) — 결정적 2차원 모듈이다. ruling
기록은 docstring(:1-148)에 있다: 결정적 purity(:20-33) / 차원 ruling(:39-65) / evidence
인용 ruling(:66-79) / worker decision 1-8(:81-147 — decision 1 Fraction half-up(:85-93),
decision 2 skip 어휘(:94-102)). TECH_STACK 차원(:644 — 기술 스택·의존성 비교, FR-08 :142)과
STRUCTURE 차원(:788 — 디렉터리 구조 비교, :143)이 차원별 결과(`ComparisonDimensionResult`
:248 — 하위 신호 행 `SubSignalReport` :232) 또는 skip(`ComparisonSkip` :269)을 낸다. 점수는
`_score_from_ratios`(:447-466): ratio 평균 Fraction(:462) + `floor(100 * mean + Fraction(1,
2))` half-up(:463) + 0-100 범위 일탈 `ValueError` fast-fail(:464-465 — 502 매핑 근거,
§15.5). skip 어휘 4코드(:185-188 — `no_present_facts`/`no_citable_evidence`/
`unparseable_values`/`no_usable_signals`). evidence 인용 cap은 per-run:
`_CITATION_CAP_PER_RUN`=20(:199) + `_citable_evidence`(:501-532 — VALID only, attribution
필터, cap 적용 :532) + 우선순위(`_citation_priority` :486). `compare_runs`(:899-941)은 차원
순서를 TECH_STACK→STRUCTURE로 고정한다(:935).

### 15.3 LLM 의미 유사성 계층(P8-3)

PURPOSE_SIMILARITY(FR-08 :144)는 유일한 LLM 차원이다 — 5모듈 분리가 적용됐다:

- **prompts.py**(101행): `COMPARISON_PROMPT_VERSION`="compare-v1"(:36) / system prompt
  (:39-49) / user template(:54-69) / `build_comparison_messages`(:72-93). DATA_MODEL의
  `PromptVersion` 표(:154-163)는 비교 프롬프트에 대해 정의되지 않았다 — 상수 고정은 owner
  queue 기록이다(execution.py:43-51, orchestration :164-166 동일 등급 gap).
- **context.py**(207행): per-side 섹션 빌더 — `_repository_section`(:85) /
  `_documentation_summary`(:103) / `_evidence_side_section`(:138) /
  `build_comparison_context`(:165). evidence cap은 **per-side**다: `MAX_EVIDENCE_ITEMS`=50
  (:62 — `app/application/evaluation/limits.py:21` 실측 50; 적용 :161, limits 반출 :203).
  worker decision(:27-31 — global id-ascending cap은 한쪽을 완전히 기아시킬 수 있다).
  excerpt/content_hash 제외(:48-53 — 소스 코드 전송 차단 규율 계승).
- **schemas.py**(94행): `PurposeSimilarityResult`(:49) — `score` int|None ge0 le100(:52-57 —
  **None=보류, 0이 아니다** — DATA_MODEL :102 + FR-07 :137 "정보가 부족하면 점수를 임의로
  부여하지 않아야 합니다" 계승) / `explanation`(:58-61 — validator :79-84) / `evidence_ids`
  1개 이상(:62-65 — validator :86-91, per-claim grounding FR-08 :146) / `confidence_label`
  high|medium|low(:66-69 — 영속화되지 않는다). `extra="forbid"` 미설정(R1 유예 — :33-34
  기록).
- **validation.py**(170행): LLM 출력 검증 — 존재성 anti-forgery + side attribution
  anti-cross-side(`_check_side_attribution` :65 — SIDE_A :57 / SIDE_B :58), 전-result 거부,
  str↔UUID 정규화, full-form은 P8-4에 handoff된다(`validate_purpose_result` :98, docstring
  :1-46). DATA_MODEL :181 "Evidence ID는 클라이언트가 임의로 생성하거나 조작하지 못하게
  합니다"의 backend 측 미러다.
- **execution.py**(279행): `execute_purpose_comparison`(:149 — `PURPOSE_RELATION_TYPE` :93
  는 `validate_relation_type("PURPOSE_SIMILARITY")` 검증값이다). skip semantics(R-83.7 —
  :23-41: precondition 실패는 `SKIP_NO_CITABLE_EVIDENCE` 재사용, LLM 보류는 신규 코드
  `SKIP_DEFERRED_JUDGEMENT`="deferred_judgement" :100) + `ComparisonSemanticError`(:109) /
  `purpose_grounding`(:113) / `is_deferred_judgement`(:261).

### 15.4 오케스트레이션과 영속화(P8-4)

`comparison_orchestration.py`(618행) — 13-step flow(docstring :1-168, 단계 목록 :12-24).
핵심 ruling:

- **run resolution**(:36-52): 각 측 최신 comparable run — `_COMPARABLE_RUN_STATUSES`
  (:208-210 — {SUCCEEDED, PARTIALLY_SUCCEEDED}) + (started_at, id) DESC. 동일 어휘가 route
  계층 미러다(`routes/comparison.py:198-200`).
- **pair 정규화**(:68-75): `_canonical_pair`(:331) — UUID 정렬. 쓰기는 고정 순서, 읽기는
  order-agnostic이다(§15.5).
- **atomicity**(:53-61): zero rows → DB 무접촉; relation 행은 **단일 commit**으로 저장된다
  — 부분 영속화는 불가능하다.
- **pre-check 3 strata**(:77-99): `_precheck_pair_conflict`(:344) — self-pair guard, 기존
  행 409, gate 검증 순서가 route 계층에서 고정된다.
- **POSSIBLE_DUPLICATE derivation**(:118-152 rule + `_derive_possible_duplicate` :375-430
  구현 — owner-review grade proposal): 3조건 동시 충족(:383-391) — (1) PURPOSE decided row
  존재(skip/보류는 여기에 도달하지 못한다), (2) purpose score가
  `_DUPLICATE_MIN_PURPOSE_SCORE`=70 이상(:222 — 적용 :413), (3) TECH_STACK dependencies
  sub-signal의 공유 정규화 패키지 1개 이상(:411 — 언어/프레임워크 동일성 너머의
  corroboration). **언어는 derivation 입력에 절대 사용되지 않는다**(:387-388 — FR-08 :147).
  score는 passthrough(발명 없음 — :424-426), evidence는 purpose+TECH_STACK 인용의 sorted
  union(:428 — per-claim grounding), `sub_signals=()`(:429 — PURPOSE 행과 schema 동일성).
  explanation 템플릿(:415-421 — "language or framework identity alone never derives this
  judgement").
- `compare_repositories`(:436-618) — self-pair guard(:486-487), full-form 검증 handoff
  (:101-116), 로깅 규율(:160-167 — prompt_version gap :164-166 기록).

`comparison_persistence.py`(246행) — `save_comparison_results`(:106): triple pre-check
(ruling 2), zero-row DB 무접촉(:49-52), defensive 재검증(:53-62), 단일 시계(:63-64),
sub_signals 미영속화(:68-70 — §15.10 skip 한계 근거), FK PRAGMA 한계(:71-75), list
order-agnostic(:76-80). `ComparisonConflictError`(:95-103 — route 409 매핑).
`list_comparison_relations`(:217-246): pair-scoped or_ 양방향 매칭(:233-242 — (a,b)/(b,a)
동일 결과) + (created_at, id) ASC(:244), 다른 pair 행은 절대 섞이지 않는다(:227-228).

### 15.5 API — 트리거와 relations 라우트(P8-5)

`schemas/comparison.py`(152행): contract fence(:9-15), `RelationTypeLiteral`(:64-69 —
backend Literal ↔ `RELATION_TYPES` drift-pin), `ComparisonTriggerRequest`(:72-83) /
`ComparisonRelationOut`(:86-106 — 필드 8종) / `ComparisonSkipOut`(:109-119) /
`ComparisonTriggerResponse`(:122-135 — relations+skips) / `ComparisonListResponse`(:138-152
— count=len(items) — §14.7 :1700 evaluation 규율 계승).

`routes/comparison.py`(403행): docstring(:1-143)이 동기 실행(:11-23 — production
`OpenAIClient` 제2 생성 지점, reevaluation 동일 등급) / R5 gate(:25-34) / contract fence
(:39-101 — frontend `comparison.ts:7-69` mechanical identity, §15.6) / 규율(:103-142)을
기록한다. 고정 메시지 5건(:188-192 — self-pair / LLM 비활성 / model 미설정 / conflict /
incomplete — 영어 verbatim 문자열. frontend MSG 상수 3건(`comparisonHelpers.ts:138-140`)이
`:189-191`과 byte-identical 미러다).

- `trigger_comparison`(:268-359): self-pair 422(:292-293 — gate **이전**) → R5 409×2
  (:296-299 — LLM 비활성/model 미설정) → `OpenAIClient(settings)`(:304) → 404(:309-315 —
  comparable run 부재) → 409 conflict(:316-328 — never-echo) → 502 semantic(:329-338 —
  `ComparisonSemanticError`) → 502 `ValueError`/`IntegrityError`(:339-350 — policy
  fast-fail/persistence conflict 폴백). 모든 예외 체인은 `from None`이다 — 내부 노이즈와
  secret 노출을 막는다.
- `list_comparisons`(:363-403): 존재성 404(:386-389 — run resolution **이전**, trigger
  미러) → 각 측 최신 comparable run(:391-392) → 한 측이라도 run이 부재하면 honest empty
  list(:395-396 — items=[], count=0 — 404/409 아니다) → pair-scoped 행(:399). superseded
  run pair의 과거 행은 DB에 남지만(append-only, 삭제 없음) 이 표면에서는 자연스럽게
  내려온다 — latest-run resolution이 "현재 비교"를 정의한다(:378-382 docstring, §15.10).

**openapi 실측**(P8-7 in-process 재실측): 경로 19 / operations 20(GET 13 + POST 7) —
`/comparisons`가 유일한 이중 메서드 경로다(GET+POST). §14.7 :1699 행의 P7-9 작성 시점
"경로 18(GET 12 + POST 6)"는 drift다 — NC-A 정정 대상(구→신은 보고서에 기록).
`ValueError`→502 매핑은 오너 등급 유산이다: 결정적 정책의 범위 fast-fail + persistence
conflict는 서버 측 고장이다 — 고정 메시지로 5xx로 표출하고 client 4xx로 위장하지 않는다.

### 15.6 UI — Flow C 화면(P8-6)

P8-6 커밋 실측(`git show b2465a8 --stat`): 14파일 +2073/-23 — 신규 9(모듈 5 + 테스트 4) +
변경 5(App.tsx/App.test.tsx/clients.test.ts/fixtures.ts/navigation.integration).

- **comparison.ts**(197행 — wc -l): contract note(:4-5 — `routes/comparison.py` docstring
  :39-101 인용) + contract fence(:7-69). **P8-7 byte 재비교 실측**: JSDoc " * " prefix
  제거 후 63행 양측 IDENTICAL(mismatch 0, fence 행 포함) — §14.1 :1389-1391 mechanical
  identity 관행의 6번째 쌍이다. `RelationType`(:86-90 — backend Literal 미러) /
  `ComparisonRelationOut`(:101-117) / `ComparisonSkipOut`(:127-131) / `triggerComparison`
  (:173-182 — POST) / `listComparisons`(:193-198 — GET, query param 2종).
- **useComparisons.ts**(122행): `comparisonsQueryKey`(:47-48 — **pair-normalized**:
  `[...ids].sort()` — A/B 같은 키) / idle 키(:55) / `comparisonsQueryOptions`(:72-85 —
  미완전 또는 self pair → `enabled: false`(:77) fetch 없음, 완전 pair → `enabled: true`
  (:83; docstring :12) / `triggerComparisonMutationOptions`(:98-111 — invalidation
  `exact: true`(:107 — 3요소 키 정확 일치, docstring :19) / `useComparisons`(:88) /
  `useTriggerComparison`(:120).
- **ComparisonPage.tsx**(80행): order-sensitive envelope 규율(docstring :1-21) —
  `TriggeredPair`(:28-31) state(:40/:47 — 트리거 시점 기록), `pairMatches` 파생(:54-57),
  `triggerResult`/`triggerFailure`는 pairMatches 게이트(:74-75 — A/B swap → envelope
  소멸, 목록 표면이 이어받는다).
- **ComparisonView.tsx**(414행): `RelationCard`(:114-166 — article/dl 시맨틱, explanation
  plain text(:147), evidence mono chips(:148-162), deep-link 부재 honest note(:158-160)) /
  `PairSelect`(:175-208). header h1 "Comparison"(:236 — A/B 순서 노트 :237-240). 선택
  4-분기(:245-281 — 목록 에러 :245-249 / loading :250-251 / 저장소 0 :252-253 / 저장소 1
  가이던스 :254-255 "비교에는 서로 다른 저장소 2개가 필요합니다" / select 2종 :256-273 /
  stale alert :274-279 — `role="alert"` + "표시된 데이터는 이전 조회 결과입니다"). 트리거
  버튼(:287-294 — `disabled={!pairReady || isTriggering}` :290, 라벨 "비교 실행 중…"/"비교
  실행" :293). self-pair 가이던스(:298-299) / 미선택 가이던스(:301) / evidence deep-link
  부재 노트(:305-308) / summary `role="status"`(:310-314) / 실패 alert(:315-348 — verbatim
  :317, gate→Settings 링크 :318-326, conflict :327-332, incomplete/atomicity 재시도
  :333-338, 저장소 :339-343, edge :344-346). zero-row `EmptyState` 2-variant(:355-363 —
  skips>0 → "저장된 비교 행이 없습니다 — 분석 정보가 부족한 차원은 보류되었습니다."
  :358-359, 그 외 → "저장된 비교 행이 없습니다." :360). 목록 표면(:364-385 — empty :384).
  **보류 섹션**(:387-409 — h3 "보류된 비교 차원" :389, 배지 :395-399, reason verbatim mono
  :400-402, 한국어 라벨 :403).
- **comparisonHelpers.ts**(190행): 어휘 ruling(:8-11 — POSSIBLE_DUPLICATE의 표시 라벨은
  가능성 어휘 "중복 가능성"이고 단정형 "중복"이 아니다 — :45 동일). `relationTypeBadge`
  (:48-59 — 라벨 4종, POSSIBLE_DUPLICATE amber :56-57) / `skipReasonLabel`(:68-83 — pin
  5코드 + 기본값 verbatim :80-81) / `similarityScoreBadge`(:96-101 — null → "보류"
  :97-98, 0이 아니다) / `formatComparisonSummary`(:109-111) / `ComparisonFailureKind` 7종
  (:114-121) / MSG 상수 3건(:138-140 — backend `routes/comparison.py:189-191`과
  byte-identical) / `describeComparisonError`(:164-191 — 7분기).
- **테스트 자산**: `fixtures.ts` 빌더 +2(`makeComparisonRelation` :214 /
  `makeComparisonSkip` :235 — need-driven ruling R-F6 item 5 계승, docstring :4-5) /
  `integration/comparison.integration.test.tsx`(187행 — 테스트 2건: :118 pair 선택 →
  동기 트리거 → 결과+보류 검토 / :168 A/B swap envelope 소멸 — 목록 표면 인계) /
  `navigation.integration.test.tsx` +1건(:64 Dashboard → Comparison smoke). frontend
  비교 wave 테스트 실측 합(P8-7): **54건** = clients.test.ts comparison describe 3건(:214)
  + helpers 16 + view 24 + hook 6 + App 2(:97/:125) + integration 3(comparison 2 +
  navigation 1).

### 15.7 완료 조건 매핑과 오너 등급 결정 계승

**완료 조건 4건 매핑**(DEVELOPMENT_PLAN :218-221 ↔ 구현 표면 — ruling 3 의무):

| 기준(DP 행) | 충족 표면 |
|---|---|
| :218 "두 개 이상 저장소 비교" | pair select 2종(:256-273) + 1-저장소 가이던스(:254-255) + self-pair guard(orchestration :486-487, routes :292-293 422) + `_canonical_pair`(:331) — PRD Flow C :52 |
| :219 "유사성의 근거 및 차이점 표시" | 행별 explanation+evidence_ids_json(models :166-167) + RelationCard chips(:148-162) + 차원별 결과 3종(policy :248 — TECH_STACK/STRUCTURE/PURPOSE + sub-signals :232) + similarity 배지(helpers :96-101) — PRD :145-146, Flow C :54 |
| :220 "동일 언어 사용만으로 중복 판정하지 않음" | derivation 3조건 — 언어는 입력에 쓰이지 않는다(:383-391, :387-388) + threshold 70(:222) + models docstring ruling 5 + "중복 가능성" 어휘(helpers :8-11/:57 amber — 단정형 아님) — PRD :147 |
| :221 "분석 정보가 부족한 비교는 보류" | skip 어휘 5코드(policy :185-188 + execution :100) + score None=보류(schemas :52-57, helpers :97-98 "보류") + zero-row 2-variant(:355-363) + 보류 섹션(:387-409) — FR-07 :137, DATA_MODEL :102 계승 |

**오너 등급 결정 계승**(본 wave는 문서 wave다 — 결정은 기존 wave 기록의 정직한 계승이다):
derivation threshold 70 + shared-dep corroborator(3조건) / Fraction half-up(policy decision
1) / per-side cap 50(context decision) / `deferred_judgement` 신규 skip 코드 / prompt_version
gap(`PromptVersion` 표 미사용 — owner queue) / run resolution {SUCCEEDED,
PARTIALLY_SUCCEEDED} + 단일 commit atomicity / `ValueError`→502 / nav 라벨 한국어 ruling +
pair 선택 UI + evidence deep-link 부재(honest note) + POSSIBLE_DUPLICATE "중복 가능성"
어휘.

### 15.8 검증 명령과 베이스라인(P8-7 실측)

**§4 커맨드 계약 8건 유지** — P8-7 재실행 결과(작성 시점 실측):

- backend: `ruff check .`("All checks passed!") / `ruff format --check .`("158 files
  already formatted") / `pytest`(**897 passed + 4 skipped** — 42.68s). 비교 서브셋 6파일
  (`test_comparison_*.py`) 재실행: **166 passed**(6.26s).
- frontend: `npm ci` / `npm run lint` exit 0 / `npm test`(**314 passed — 36 files**) /
  `npm run build` exit 0(182 modules, 359.93 kB, 160ms).
- `pip install -e ".[dev]"` skip — P7-9 선례 계승: `backend/pyproject.toml` 무수정(P8-7
  `git diff` 0 실측).
- `alembic heads` 실측: 단일 head `4cb172bedbba`. openapi in-process 실측: 경로 19 /
  operations 20(GET 13 + POST 7).
- wave 커밋 실측(git log): `3835f41`(P8-1) / `9c23884`(P8-2) / `4fa1d61`(P8-3) /
  `3a29daf`(P8-4) / `8fc1be9`(P8-5) / `b2465a8`(P8-6 — stat 14파일 +2073/-23).

### 15.9 인용 대조표

아래 행은 전부 P8-7 작성 시점 현재 작업 트리에 재실측했다(행번호 drift 한계는 기존
§9–§13 관행대로 — 작성 시점 실측 기록, 이후 파동에서 발견된 drift는 NC 큐로 보고서에
기록). PRD/DEVELOPMENT_PLAN/DATA_MODEL/ARCHITECTURE 앵커는 원문 대조 재검증 완료, 코드
심볼은 grep/wc 실측이다.

| 인용 | 사실 |
|---|---|
| `docs/DEVELOPMENT_PLAN.md` :203-206/:209-215/:218-221 | Phase 8 목표·작업 7건·완료 조건 4건 |
| `docs/PRD.md` :51-55/:141-147 | Flow C 4단계 · FR-08 6절(:145-147 근거·차이점·언어만 금지) |
| `docs/DATA_MODEL.md` :102/:139-152/:174/:181/:183 | NULL≠0 / RepositoryRelation 8필드+쌍 키 / N---N / Evidence anti-forgery / 무조건 제거 금지 |
| `docs/ARCHITECTURE.md` :25/:37/:266/:279/:284-295 | Comparison API / Comparison Service / Comparisons nav / Comparison 화면 / 보안 경계 10절 |
| `backend/app/domain/comparison/models.py` :1-80/:103-110/:113-124/:127/:145-156/:158-168 | ruling docstring / RELATION_TYPES 4값 / validator / RepositoryRelation / constraint / columns |
| `backend/alembic/versions/4cb172bedbba_create_repository_relations_table.py` :16-17/:22-76/:79-88 | revision chain / upgrade(table+index) / downgrade |
| `backend/app/application/comparison/policy.py` :185-188/:199/:447-466/:486/:501-532/:644/:788/:899-941 | skip 4코드 / cap 20 / half-up+fast-fail / 우선순위 / citable / 차원 2 / compare_runs |
| `backend/app/application/comparison/prompts.py` :36/:39-49/:54-69/:72-93 | compare-v1 / system prompt / template / builder |
| `backend/app/application/comparison/context.py` :27-31/:48-53/:62/:161/:165 | per-side cap ruling / excerpt 제외 / import / 적용 / builder |
| `backend/app/application/evaluation/limits.py` :21 | MAX_EVIDENCE_ITEMS=50 |
| `backend/app/application/comparison/schemas.py` :33-34/:49/:52-57/:58-65/:66-69 | R1 유예 / result model / score None / explanation+evidence / confidence |
| `backend/app/application/comparison/validation.py` :57-65/:98 | side 상수 + attribution / validator |
| `backend/app/application/comparison/execution.py` :93/:100/:109/:149/:261 | relation type / deferred 코드 / semantic error / executor / deferred check |
| `backend/app/application/services/comparison_orchestration.py` :208-210/:222/:331/:344/:375-430/:436-618 | comparable statuses / threshold 70 / pair 정규화 / pre-check / derivation / orchestrator |
| `backend/app/application/services/comparison_persistence.py` :95-103/:106/:217-246 | conflict error / save / list(pair-scoped) |
| `backend/app/api/schemas/comparison.py` :9-15/:64-69/:72-152 | contract fence / drift-pin / wire model 4 |
| `backend/app/api/routes/comparison.py` :39-101/:188-192/:268-359/:363-403 | contract fence / 고정 메시지 5 / trigger / list |
| `frontend/src/api/comparison.ts` :4-5/:7-69/:86-90/:173-182/:193-198 | contract note / identity fence(63행 byte 재비교 IDENTICAL) / RelationType / fetch 2종 |
| `frontend/src/hooks/useComparisons.ts` :47-48/:55/:72-85/:98-111 | pair 키 / idle 키 / options 게이트 / mutation |
| `frontend/src/pages/ComparisonPage.tsx` :28-31/:54-57/:74-75 | TriggeredPair / pairMatches / envelope 게이트 |
| `frontend/src/pages/ComparisonView.tsx` :114-166/:175-208/:245-281/:287-294/:355-363/:387-409 | RelationCard / PairSelect / 선택 4-분기 / 트리거 / zero-row 2-variant / 보류 섹션 |
| `frontend/src/pages/comparisonHelpers.ts` :8-11/:48-59/:68-83/:96-101/:138-140/:164-191 | 어휘 ruling / 배지 3종 / MSG 상수 / error describe |
| `frontend/src/App.tsx` :29-34/:70 | nav 4번째 링크 "비교" / `/comparisons` 라우트 |
| `frontend/src/test/fixtures.ts` :214/:235 | P8-6 빌더 2종 |
| `frontend/src/integration/comparison.integration.test.tsx` :118/:168 | 통합 테스트 2건 |
| `frontend/src/integration/navigation.integration.test.tsx` :64 | Comparison nav smoke(P8-6 +1) |
| `backend/tests/test_comparison_*.py` 6파일 | 테스트 166건(P8-7 서브셋 재실행) |

### 15.10 한계·보류

- **동기 실행(무폴링)**: `refetchInterval` 0 — §14.4 폴링 거부 ruling + P3-4 동기 실행
  계약 계승. 긴 비교 중 UI는 `isTriggering`으로 차단된다(:290) — 진행률은 발명하지 않는다
  (backend 미노출).
- **order-sensitive envelope**: `triggerResult`/`triggerFailure`는 pairMatches 게이트다
  (Page :74-75) — A/B swap 시 즉시 소멸하고 목록 표면이 이어받는다(integration pin :168).
  의도된 ruling이다(envelope는 trigger 응답 스코프) — 다만 "swap하면 envelope이 사라진다"는
  사용자 관측 동작이다.
- **skip은 미영속화**: sub_signals/skip은 DB에 저장되지 않는다(persistence :68-70) —
  "보류된 비교 차원" 섹션(:387-409)은 trigger envelope에만 존재하고 swap/재조회 시
  사라진다. 목록 표면에는 없다(`ComparisonListResponse` items = relation 행만 :138-152).
  zero-row EmptyState 2번째 변형 문구는 envelope skips>0에 의존한다(:358-359).
- **evidence deep-link 부재**: evidence id별 run 귀속은 비교 행에 포함되지 않는다(View
  :305-308 + RelationCard :158-160 honest note) — Evidence Explorer 전환은 보류다.
- **과거 행의 표면 하강**: superseded run pair의 행은 DB에 남지만(append-only, 삭제 없음)
  latest-run resolution이 "현재 비교"를 정의한다(routes :378-382) — 재분석 → 재트리거
  주기다.
- **LLM 비결정성**: 시맨틱 계층 출력은 실행마다 달라질 수 있다 — schema 검증(schemas
  :49-91) + evidence attribution 검증(validation :65-98) + threshold-gated derivation
  (:375-430)이 방어선이다. 결정적 차원은 동일 입력에 불변이다(purity ruling :20-33).
- **prompt_version gap**: 비교 프롬프트의 `PromptVersion` 표/DATA_MODEL :154-163은 정의되지
  않았다 — `compare-v1` 상수 고정(prompts :36) + owner queue 기록(execution :43-51,
  orchestration :164-166).
- **제2 `OpenAIClient` 생성 지점**: trigger route(:304) — reevaluation 동일 등급 기록이다.
  client pooling은 본 wave에서 다루지 않았다.
- **stale 표면**: 저장소 목록 갱신 실패 시 이전 조회 결과를 표시한다(stale alert :274-279
  — `role="alert"` honest labeling).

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
| `.orca/state/reports/task_6199f2abfc6c-implementer.md` (P4-1, commit `2061626`) | §11.1 Evidence 모델 12필드 ruling(12 vs 13), 상수 3종·검증 헬퍼, 영속화 헬퍼 4종, migration `ad7dcf45b38f`(round trip·check 실측) |
| `.orca/state/reports/task_d20d76f349c9-implementer.md` (P4-2, commit `cb21592`) | §11.2 발급 매핑 고정표(5 source_type), coverage 규칙, content/excerpt/cap 규율, 격리 계약, unsafe path 방어, P4-4 인계 검증 규칙 12종 |
| `.orca/state/reports/task_e106929f34f6-implementer.md` (P4-3, commit `cb21592`) | §11.3 lookup/validate API 계약(run 스코프·404/422·envelope·count semantics), GIT_HISTORY 재검사 옵션 (a), reason 어휘, source_path fail-closed, 보안 규율 |
| `.orca/state/reports/task_17eb999dd15a-implementer.md` (P4-4, commit `37112c0`) | §11.4 완료 조건 4건 대조표(coverage/run 격리/거부/integration flow/locator), GIT_HISTORY locator 조정(`commit_sha` 관례), 테스트 전략 요약(신규 80건·전역 489+4) |
| `.orca/state/reports/task_f1ee454f2f15-implementer.md` (P5-1, commit `2f2b6c7`) | §12.1 Adapter 구조(요청 body·예외 매핑·snippet 마스킹·retry 없음), §12.2 설정 키 5종 무수정 보존 ruling(worker 결정 1)·로깅 규율, §12.3 테스트 20건 |
| `.orca/state/reports/task_f281c9fce879-implementer.md` (P5-2, commit `b90f74e`) | §12.1 Context 5블록·Option A 제외 5건(worker 결정 1-5)·caps 50·10·excerpt 제외(소스 코드 없음), Prompt Version "eval-v1"·데이터 격리, availability 규율(None vs 확실한 부정) |
| `.orca/state/reports/task_5625352afbe7-implementer.md` (P5-3, commit `930b244`) | §12.1 출력 스키마(score None=보류·confidence 3종·evidence_ids ≥1)·Evidence-ID 3중 검증·str↔UUID normalization(worker 결정 2), §12.4 R1 extra="forbid" 보류(decision 4) |
| `.orca/state/reports/task_b7580383b538-implementer.md` (P5-4, commit `e875439`) | §12.1 execute_evaluation 6단계·EvaluationExecutionError 래핑 3종·prompt_version 성공 시만 기록(worker 결정 8)·보류 헬퍼 3종, §12.4 R2(rule-2/5) scope flag(Risks 5) |
| `.orca/state/reports/task_ccaf31f7cf70-implementer.md` (P5-5, commit `0f39285`) | §12.1 Evaluation 모델(R3/R4 편차)·영속화 관행·reevaluate_repository append-only 조립·실패 규약, §12.3 마이그레이션 round trip 관행(Verification 표), §12.4 한계(model_identifier·monkeypatch seam·5-repo 조건·FK 공백) |
| `.orca/state/reports/task_61969722c5be-implementer.md` (P6-1, commit `f759805`) | §13.7 Recommendation/UserDecision 도메인 모델 2테이블(어휘 상수 2종·validator 2종, bare FK·no CHECK — 7.4 결정 6 관대 스키마 관례, single clock), migration `f24cf6cbae63`(round trip·check 실측, 단일 체인 head) |
| `.orca/state/reports/task_7798a401c284-implementer.md` (P6-2, commit `54c713f`) | §13.2 DEFAULT_PROFILE 10 criterion 고정(PRD FR-05 원문 철자 — 도메인 프로필 모듈 신설), context criteria 절(§6 :207 계약 완성), rule-2 체크(:220 — R2 fulfilled), eval-v2 bump |
| `.orca/state/reports/task_5c5ad95e5e81-implementer.md` (P6-3, commit `1994f7e`) | §13.3 derive_recommendation 순수 정책 엔진(작업 1-3 :160-162 — R-P1 추가 LLM 없음, 완료 조건 :169/:170 정책 수준 충족), tier·gate·confidence ruling 상수 |
| `.orca/state/reports/task_3ee7a223d010-implementer.md` (P6-4, commit `baae728`) | §13.4 save_recommendation(:169 영속 수준 강제·중복 pre-check) + generate_recommendation(honest skip·멱등·rollback re-raise — R-S1~R-S6, 재평가 훅 없음 R-S4.7) |
| `.orca/state/reports/task_191a66484fe1-implementer.md` (P6-5, commit `c8ad6fb`) | §13.5 record_decision append-only + 조회 2종(작업 4-5 :163-164, 완료 조건 :171 분리 저장 계층 구현 — R-D1~R-D6, R-D2.3 FK 위임 기록) |
| `.orca/state/reports/task_ddb564011e1c-implementer.md` (P6-6, commit `b082027`) | §13.6 generate_improvement_spec_markdown 순수 생성기(작업 7 :166 + PRD :198 item 9 — R-M1~R-M7, worker 결정 5건) |
| `backend/app/core/config.py` :34-39 | §12.2 LLM 설정 키 5종 기본값 실측(llm_base_url/llm_api_key/llm_model/llm_timeout_seconds/llm_enabled) — Phase 0-3(`72c9c07`)부터 존재, P5-1 무수정 보존 |
| `docs/DEVELOPMENT_PLAN.md` Phase 5(:129-152) | §12 목표(:132)·작업 10건(:134-144)·완료 조건 6건(:147-152) — §12.3 완료 조건 매핑 |
| `.github/workflows/ci.yml` | workflow 원문(job/step 이름, 버전, cache) |
| `.env.example`, `frontend/.env.example`, `frontend/package.json` | 키 구조, scripts(`dev`/`build`/`lint`/`test`) |
| `AGENTS.md` | 안전 규칙(토큰 비노출) |