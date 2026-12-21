# Phase 0-5: SQLite + Alembic 연결 — Implementer Report

- Task ID: task_765b59034b5e
- Dispatch ID: ctx_79c45b5286e6
- Report outcome: SUCCEEDED
- Date: 2026-12-21

## Summary

DEVELOPMENT_PLAN Phase 0 작업 6(§4.2 "alembic init + 최초 migration 생성 + `alembic upgrade head` 실행 확인", 완료 조건 "DB migration 실행 가능")에 따라 SQLite를 backend 스켈레톤에 연결하고 migration 기반이 동작함을 검증했다: `backend/app/infrastructure/database` 패키지 materialize(SQLAlchemy 2.1 스타일 engine/session 팩토리, `Settings.database_url` 구동), 상대 SQLite 경로의 저장소 루트 기준 해석 관례 확립(루트 `.env` 미수정), `backend/alembic.ini` + `backend/alembic/` alembic 환경(env.py가 `Settings`와 연동), 빈 baseline migration 생성 후 `upgrade head` / `downgrade base` → `upgrade head` 왕복 실제 실행 관측, uvicorn 기동 + `GET /health` 200 무회귀 smoke 실관측 → 정상 종료. git commit/push는 하지 않았다(Coordinator 수행 범위).

### 구조 근거 (문서 절 명시)

- **ARCHITECTURE §4 (Backend 모듈 경계):** `infrastructure/database`를 이번 태스크에서 materialize했다(P0-3 보고서가 유예로 기록한 대입). §4 원칙 "폴더는 출발점이며, 과도한 계층 분리를 피합니다"에 따라 모듈은 단일 `session.py`(해결 함수 + engine/session 팩토리)로 최소 구성했다.
- **ARCHITECTURE §3:** SQLAlchemy 2.x + Alembic + SQLite 스택 확인. 코드는 2.0/2.1 스타일 API(`create_engine`, `sessionmaker[Session]`, `make_url`) — 모듈 레벨 side effect 없는 팩토리 형태.
- **DEVELOPMENT_PLAN Phase 0 완료 조건:** "DB migration 실행 가능" — 스키마 요구 없음. 태스크 SCOPE 제외 조항(DATA_MODEL 전체 엔티티 스키마는 Phase 1 onward; DEVELOPMENT_PLAN Phase 0 완료 조건이 명시적으로 스키마를 요구하는 경우만 예외)에 따라 **baseline은 의도적으로 빈 migration**이다. 근거: Phase 0 완료 조건에 스키마 명시가 없고, 첫 도메인 테이블("메타데이터 DB 저장 및 upsert")은 DEVELOPMENT_PLAN Phase 1 작업 4에 등장한다. 예외 조항은 적용하지 않음.
- **PROJECT_CONTEXT §7.1:** sqlalchemy 2.1.10 / alembic 1.20.1 고정(P0-3 설치분) 그대로 사용 — 신규 의존성 없음, lockfile 전략 불변.
- **SQLite 경로 해석 관례(문서에 위치 명시 없음 → 규칙 7 smallest choice + 기록):** 상대 경로는 **저장소 루트 기준**으로 해석한다(`resolve_database_url`). 이유: ① cwd 무관 안정성(태스크 요구) — 실행 디렉터리가 `backend/`든 어디든 DB는 `<repo_root>/repository_intelligence.db`에 위치(실측: cwd `C:\`에서 engine 기동 → 루트 파일 생성), ② P0-3의 `repository_workspace: ./workspace`가 루트 `workspace/`로 해석된 기존 관례와 일치. 루트 `.env`의 `DATABASE_URL=sqlite:///./repository_intelligence.db`는 **원본 그대로 유지**(읽기 전용 준수) — 해석은 코드에서 수행.
- **alembic 위치 관례(문서 명시 없음 → 기록):** `backend/alembic.ini` + `backend/alembic/`(alembic init 기본 레이아웃, `backend/`에서 명령 실행). `app/` 패키지와 분리해 migration 스크립트가 애플리케이션 패키지 밖 위치임을 명시 — alembic 공식 관행과 일치.
- **env.py SQLite 관례:** `render_as_batch=True`(offline/online 모두) — SQLite의 in-place ALTER 불가 대응 표준 관례. Phase 0-5 baseline에서는 무해하고 Phase 1+ migration에 필요. `target_metadata`는 도메인 declarative Base가 존재하는 Phase 1 onward까지 `None` 유지(주석으로 기록).
- **URL 재구성 방식(Windows 실측 근거):** `URL.render_as_string`은 Windows 경로를 percent-escape(`sqlite:///C%3A%5Cdev%5C...`)한다 — `make_url` 왕복은 가능하나 alembic `Config.set_main_option`에 bare `%`를 전달하면 configparser interpolation이 `ValueError: invalid interpolation syntax`로 거부함(alembic 1.20.1에서 실측). 따라서 해석 결과는 `<drivername>:///<posix 절대경로>` 형태(`sqlite:///C:/dev/repo-lens/repository_intelligence.db`)로 수동 재구성한다 — 이 형태는 `make_url`이 동일하게 파싱함을도 실측 확인했다. Query 파라미터가 있으면 보존한다.

### 설정 (.env) 처리

- 루트 `.env`는 읽기 전용으로 준수 — 수정 없음(`DATABASE_URL` 행만 grep 관측). 관례 확립이 `.env` 관례 변경을 요구하지 않음: 상대 경로 유지 + 코드 측 루트 기준 해석이 태스크가 제시한 방향.

## Files

- `backend/app/infrastructure/__init__.py`: 신규 — 인프라 패키지 docstring(§4 출발점 원칙, 하위 패키지 phase별 materialize 명시)
- `backend/app/infrastructure/database/__init__.py`: 신규 — `build_engine` / `build_session_factory` / `resolve_database_url` re-export
- `backend/app/infrastructure/database/session.py`: 신규 — SQLite 경로 해석(`resolve_database_url`, 저장소 루트 기준), `build_engine`(기본값 `Settings().database_url`, 하드코딩 경로 없음, sqlite면 `check_same_thread=False`), `build_session_factory`
- `backend/alembic.ini`: 신규(alembic init 생성) + 수정 — `sqlalchemy.url` 플레이스홀더에 "env.py가 런타임에 Settings로 override한다" 주석 추가(값 자체는 템플릿 유지 — override 실패 시 명확히 실패하도록)
- `backend/alembic/env.py`: 신규(alembic init 생성) + 수정 — `Settings().database_url` → `resolve_database_url` → `config.set_main_option("sqlalchemy.url", ...)` 연동, offline/online `configure`에 `render_as_batch=True`, `target_metadata=None` 유지 사유 주석
- `backend/alembic/script.py.mako`: 신규(alembic init 생성, 미수정)
- `backend/alembic/README`: 신규(alembic init 생성, 미수정)
- `backend/alembic/versions/fdd62b51799c_baseline.py`: 신규(`alembic revision -m baseline` 생성) + 수정 — 빈 baseline(docstring에 사유 기록: Phase 0는 migration 기반만, 도메인 스키마는 Phase 1 onward)
- `repository_intelligence.db`(저장소 루트): 런타임 산물 — gitignore `*.db` 커버(커밋 대상 아님)
- `.orca/state/reports/task_765b59034b5e-implementer.md`: 본 보고서

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| 모듈 동작 probe (cwd `C:\` — 중립 디렉터리에서 실행) | PASS | `settings.database_url: sqlite:///./repository_intelligence.db`; resolver: rel→`sqlite:///C:/dev/repo-lens/repository_intelligence.db`, abs/mem(`sqlite://`, `:memory:`)/postgresql 통과, query 보존(`?timeout=30`); `build_engine()` 인자 없음 → `engine.url.database: C:/dev/repo-lens/repository_intelligence.db`, `SELECT 1` → 1, session `SELECT 2` → 2, DB 파일 루트 생성 — 아래 캡처 ① |
| `alembic init alembic` (backend/) | PASS | `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/README`, `alembic/versions/` 생성 |
| `alembic history` | PASS | `<base> -> fdd62b51799c (head), baseline` |
| `alembic upgrade head` (실제 실행) | PASS | `INFO ... Running upgrade  -> fdd62b51799c, baseline`; `alembic current` → `fdd62b51799c (head)`; DB 테이블 `[('alembic_version',)]`, version row `('fdd62b51799c',)` — 도메인 테이블 없음(의도된 빈 baseline) |
| `alembic downgrade base` → `upgrade head` 왕복 (실제 실행) | PASS | downgrade: `Running downgrade fdd62b51799c -> , baseline`, `current` 출력 없음(버전 없음), 파일/`alembic_version` 테이블 보존(빈 상태); 재upgrade: `Running upgrade  -> fdd62b51799c`, `current` → `fdd62b51799c (head)` — 아래 캡처 ② |
| uvicorn smoke 무회귀 (실제 실행, backend/ cwd) | PASS | `startup_poll: http_code=200 after ~1s`; raw `HTTP/1.1 200 OK` + 본문 `{"status":"ok"}`; 시작 로그 `INFO app.main: starting app_env=development host=127.0.0.1 port=8000 llm_enabled=False`; `Stop-Process`(Windows PID) 후 `port 8000 released` — 아래 캡처 ③ |
| smoke 종료 무결 검증 | PASS | 종료 후 `Get-NetTCPConnection -LocalPort 8000` → 연결 없음, 잔여 python 프로세스 없음(세션 시작 이전 시각의 기존 프로세스 4건은 무관 — 미개입) |
| `git check-ignore -v repository_intelligence.db` | PASS | `.gitignore:39:*.db	repository_intelligence.db` |
| 설계 문서 무수정 | PASS | `git status --short docs/` 및 `git diff --stat docs/` 모두 빈 출력 |
| git status 소유 범위 | PASS | `?? backend/alembic.ini`, `?? backend/alembic/`, `?? backend/app/infrastructure/` (+본 보고서)뿐 — 세션 시작 시 존재했던 `.orca/state` 변경분과 `frontend/`는 실행 중 Coordinator가 커밋(`6e960dd`, `2a05047`)으로 정리됨을 `git log`로 확인(Worker 변경 아님) |
| 루트 `.env` 무수정 | PASS | 쓰기 명령 없음 — `DATABASE_URL` 행 grep 관측만 수행 |

### 캡처 ① — 모듈 probe (cwd `C:\`, venv python)

```text
settings.database_url: sqlite:///./repository_intelligence.db
rel  : sqlite:///C:/dev/repo-lens/repository_intelligence.db
abs  : sqlite:///C:/elsewhere/x.db
mem  : sqlite://
mem2 : sqlite:///:memory:
pg   : postgresql://u@h/db
query: sqlite:///C:/dev/repo-lens/x.db?timeout=30
engine url: sqlite:///C%3A/dev/repo-lens/repository_intelligence.db
engine database: C:/dev/repo-lens/repository_intelligence.db
select 1: 1
session select 2: 2
db file exists: True | C:\dev\repo-lens\repository_intelligence.db
```

(`engine url`의 `C%3A`는 SQLAlchemy 자체의 display 렌더링일 뿐 — `engine.url.database`(실제 연결 경로)는 클린한 `C:/dev/...`이며, 이 렌더링 결과를 configparser 경로로 넘기지 않도록 resolver가 수동 재구성함을 위 §구조 근거에서 명시.)

### 캡처 ② — alembic 왕복 (backend/ 에서 실행)

```text
=== history ===
<base> -> fdd62b51799c (head), baseline
=== upgrade head ===
INFO  [alembic.runtime.migration] Context impl SQLiteImpl.
INFO  [alembic.runtime.migration] Will assume non-transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> fdd62b51799c, baseline
=== current ===
fdd62b51799c (head)
=== db file + tables ===
tables: [('alembic_version',)]
version: [('fdd62b51799c',)]
=== downgrade base ===
INFO  [alembic.runtime.migration] Running downgrade fdd62b51799c -> , baseline
=== current after downgrade ===
(버전 없음 — current 출력 비어 있음)
file exists: True | tables: [('alembic_version',)]
=== upgrade head (round trip) ===
INFO  [alembic.runtime.migration] Running upgrade  -> fdd62b51799c, baseline
=== current after re-upgrade ===
fdd62b51799c (head)
tables: [('alembic_version',)] | version: [('fdd62b51799c',)]
```

### 캡처 ③ — health smoke (명령: backend/ 에서 `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000` 기동 → curl → Windows PID 종료)

```text
startup_poll: http_code=200 after ~1s (windows_pid=14088)
--- health response (raw) ---
HTTP/1.1 200 OK
date: Mon, 21 Dec 2026 12:51:19 GMT
server: uvicorn
content-length: 15
content-type: application/json

{"status":"ok"}
server process stopped (Stop-Process by Windows PID)
port 8000 released
--- uvicorn stdout ---
INFO:     127.0.0.1:60864 - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:60865 - "GET /health HTTP/1.1" 200 OK
--- uvicorn stderr ---
INFO:     Started server process [5652]
INFO:     Waiting for application startup.
INFO app.main: starting app_env=development host=127.0.0.1 port=8000 llm_enabled=False
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

## Acceptance criteria

- [x] `alembic upgrade head` 실제 실행 성공 관측 — 캡처 ②(`Running upgrade -> fdd62b51799c, baseline`, `current` head)
- [x] `downgrade base` → `upgrade head` 왕복 관측 — 캡처 ②(downgrade 실행 → 버전 없음 → 재upgrade → head); baseline은 downgrade 지원(pass, drop할 도메인 객체 없음)
- [x] DB 파일이 확립된 관례 위치(저장소 루트) 생성 + gitignore 커버리지 — `repository_intelligence.db` 존재, `git check-ignore -v` → `.gitignore:39:*.db`
- [x] engine/session 모듈이 SQLAlchemy 2.1 스타이고 `Settings.database_url` 구동, 하드코딩 경로 없음 — 캡처 ①(인자 없는 `build_engine()`이 Settings → 루트 기준 경로 생성, cwd 무관 실측)
- [x] health smoke 무회귀 — 캡처 ③(HTTP 200 + `{"status":"ok"}` 실관측 → 정상 종료 + 포트 해제)
- [x] git status 변경분이 `backend/` + 보고서 내 — `?? backend/alembic.ini`, `?? backend/alembic/`, `?? backend/app/infrastructure/` + 본 보고서; `.env`/`workspace/`/`*.db`는 gitignore로 미표시

## Risks and limitations

1. **Windows 종료 절차 — venv python.exe는 리런처 stub임이 실측 확인됨(P0-3 Risks #1 보강):** `backend/.venv/Scripts/python.exe`(254,800 B)는 베이스 인터프리터(105,816 B, 해시 상이)의 복사본이 아니라 **실제 프로세스를 자식으로 spawn하는 런처**다 — 프로세스 트리 실측: stub PID 7548 → 자식 `Python313\python.exe` PID 7604(ppid 7548). smoke의 `Start-Process .Id`(14088, stub)와 uvicorn 로그 `Started server process [5652]`(실제 자식)가 다른 이유가 이것이다. 이번 실행에서는 stub PID에 `Stop-Process -Force`를 해도 트리 전체가 종료됨을 2회 검증했다(포트 해제 + 잔여 프로세스 없음). 관례 제안: ① uvicorn 로그의 `Started server process [N]` PID로 종료(P0-3 권고 유지 — 가장 권위적), ② 종료 후 반드시 `Get-NetTCPConnection -LocalPort <port>`로 해제 확인. Git Bash `$!`(MSYS pid)에 대한 경고는 유효.
2. **빈 baseline의 동작 한계:** `downgrade base`는 DB 파일과 (빈) `alembic_version` 테이블을 삭제하지 않는다(alembic 동작 — 버전 row만 제거). 파일 삭제는 의도하지 않음(사용 데이터 삭제 금지 원칙).
3. **resolver의 URL 재구성 제약:** `<drivername>:///<posix 경로>` 수동 재구성은 이 프로젝트의 DATABASE_URL 형태(쿼리 없는 sqlite 파일 URL)에 대해 `make_url` 왕복 동등함을 실측했다. 쿼리 파라미터는 `items()` join으로 보존하지만 특수한 쿼리 값의 percent-인코딩은 하지 않는다(현 구성에 해당 없음). 비-sqlite 백엔드·절대 경로·`:memory:`는 통과 처리(캡처 ①).
4. **engine/session 선택지 기록:** `check_same_thread=False`는 FastAPI 스레드풀 + SQLite 풀 연결 관례(주석 기록). sessionmaker 옵션은 도메인 소비자가 생길 때까지 기본값 유지 — `build_session_factory`가 조정 지점 단일화.
5. **`target_metadata = None` 유지:** autogenerate 연동은 Phase 1의 declarative Base 생성 시점까지 유예(env.py 주석 기록). Phase 1에서 `Base.metadata` 연결 필요.
6. **병행 변경분:** 세션 시작 시 git status에 있던 `.orca/state` 수정분과 `frontend/`는 실행 중 Coordinator가 커밋(`6e960dd` state sync, `2a05047` P0-4)하여 현재 status에서 사라졌다 — Worker 변경이 아니며, 태스크 지시대로 이상으로 보고하지 않음(`frontend/`는 P0-4 소유).
7. **pytest/ruff 미실행:** P0-6 범위(태스크 SCOPE 제외). 이번 검증은 실제 명령 실행 + 일회성 probe 스니펫으로 수행했으며, probe 스니펫은 저장소에 커밋하지 않았다(스크래치 디렉터리에서만 실행).

## Remaining work

- Coordinator: 변경분 커밋(Worker는 commit/push 금지) — `backend/alembic.ini`, `backend/alembic/`, `backend/app/infrastructure/` + 본 보고서; `repository_intelligence.db`는 gitignore로 커밋 제외 확인됨.
- P0-6: pytest/ruff 설정·명령(패키지는 설치 완료).
- Phase 1 onward: 도메인 모델 + 첫 실제 migration(env.py `target_metadata`를 `Base.metadata`로 연결), engine/session을 소비하는 리포지토리/서비스 계층.
- 제품 오너 승인 필요 결정: 없음 — 관례 선택 3건(경로 해석=저장소 루트, alembic 위치=`backend/alembic`, baseline=빈 migration)은 모두 Risks/구조 근거에 기록했으므로 이견 시 재조정 가능.