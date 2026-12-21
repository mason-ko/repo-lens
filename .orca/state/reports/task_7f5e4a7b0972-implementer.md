# Phase 0-3: backend venv 부트스트랩, 의존성 설치, FastAPI 스켈레톤, health API smoke — Implementer Report

- Task ID: task_7f5e4a7b0972
- Dispatch ID: ctx_26a198b86236
- Report outcome: SUCCEEDED
- Date: 2026-12-21

## Summary

DEVELOPMENT_PLAN Phase 0 작업 4(Backend FastAPI 초기화)·7(환경 변수 설정)에 따라 `backend/` 패키지의 실행 가능한 기반을 확립했다: `py -3.13 -m venv`로 Python 3.13.5 venv 생성, pyproject.toml 정확한 버전 고정(버전 매트릭스 7종 + pydantic-settings 2.16.4), editable 설치(`pip install -e ".[dev]"`), ARCHITECTURE §4 구조 준수 app 스켈레톤, 루트 `.env` 복사 + pydantic-settings 기반 설정 로드, 루트 `workspace/` 생성, `GET /health` 구현 후 uvicorn 기동 smoke test(HTTP 200 + 본문 실관측 → 정상 종료). git commit/push는 하지 않았다(Coordinator 수행 범위).

### 구조 근거 (문서 절 명시)

- **ARCHITECTURE §4 (Backend 모듈 경계):** `backend/app/{api/{routes,schemas}, core/, main.py}` + `backend/tests/` 레이아웃을 출발점으로 구현했다. 이번 태스크에서 실제 내용이 생긴 모듈만 생성했다: `app/main.py`(app factory + lifespan 시작 로그), `app/core/config.py`(Settings), `app/api/routes/health.py`, `app/api/schemas/health.py`, `tests/`. §4의 명시 원칙 "폴더는 출발점이며, 실제 구현 시 과도한 계층 분리를 피합니다"에 따라 `domain/`, `application/`, `infrastructure/` 하위 디렉터리는 빈 placeholder로 미리 만들지 않고 각 Phase에서 materialize 한다(예: `infrastructure/database`는 P0-5, services/jobs는 후속 Phase). 도메인 규칙을 라우터에 넣지 않는 경계도 준수했다(health 라우터는 스키마 반환만).
- **ARCHITECTURE §2/§3:** FastAPI 백엔드, Python·Pydantic·pytest 스택 확인. SQLAlchemy/Alembic는 의존성으로만 설치(P0-5에서 engine/migration 생성 — 이번 태스크에서는 engine/migration 미생성).
- **DEVELOPMENT_PLAN Phase 0 완료 조건:** "Health API 응답 확인", "최소 smoke test 통과" — uvicorn 실동작으로 검증(§Verification).
- **PROJECT_CONTEXT §7.1:** #1 Python 3.13.5(명시적 `py -3.13`, PATH `python` 3.11.9 미사용), #4 pip+venv, #5 ruff 0.17.8, lockfile 전략 "backend pins exact versions in pyproject.toml" — pyproject.toml `==` 고정이 lockfile 역할.
- **venv 위치:** ARCHITECTURE §4에 venv 위치 명시 없음 → 태스크 지시대로 `backend/.venv`; `.gitignore`의 `.venv/` 패턴은 임의 깊이 디렉터리에 매칭됨을 `git check-ignore -v`로 확인.
- **의존성 그룹:** 런타임 의존성(fastapi, uvicorn, pydantic, pydantic-settings, sqlalchemy, alembic)은 `[project.dependencies]`, pytest/ruff는 `[project.optional-dependencies] dev`(설치만 — 설정·명령은 P0-6 범위).
- **pydantic-settings 버전:** 태스크 지시대로 PyPI에서 최신 안정 확인 후 포함 — 2.16.4 (requires_python >=3.11, 3.13.5 충족; 조회일 2026-12-21).

### 설정 (.env) 처리

- 루트 `.env.example` → 루트 `.env` 복사(키 구조 그대로 보존: APP_ENV/APP_HOST/APP_PORT/DATABASE_URL/REPOSITORY_WORKSPACE/GITHUB_TOKEN/LLM_*/VITE_API_BASE_URL).
- `Settings`(pydantic-settings BaseSettings)는 `env_file`로 루트 `.env`를 읽는다(`backend/app/core/config.py` 기준 `parents[3]` = 저장소 루트). `.env`의 `VITE_API_BASE_URL`은 프론트엔드 키라 `extra="ignore"`로 무시.
- `GITHUB_TOKEN`·`LLM_API_KEY`는 시크릿 필드 — 어떤 출력·로그에도 값을 표기하지 않음(관측 시 존재 여부 불리언만 출력).

## Files

- `backend/pyproject.toml`: 신규 — 프로젝트 메타데이터 + 정확한 버전 고정(fastapi==0.168.3, uvicorn==0.58.0, pydantic==2.14.4, pydantic-settings==2.16.4, sqlalchemy==2.1.10, alembic==1.20.1 / dev: pytest==9.2.0, ruff==0.17.8), setuptools 빌드 백엔드, `requires-python = ">=3.13"`
- `backend/app/__init__.py`, `backend/app/main.py`: 신규 — app factory(`create_app`) + 모듈 레벨 `app`(uvicorn CLI 진입점), lifespan 시작 로그(비시크릿 설정만)
- `backend/app/core/__init__.py`, `backend/app/core/config.py`: 신규 — `Settings`(pydantic-settings, 루트 `.env` env_file)
- `backend/app/api/__init__.py`, `backend/app/api/routes/__init__.py`, `backend/app/api/routes/health.py`: 신규 — `GET /health` 라우터
- `backend/app/api/schemas/__init__.py`, `backend/app/api/schemas/health.py`: 신규 — `HealthResponse` 스키마
- `backend/tests/__init__.py`: 신규 — tests 패키지(§4 구조 대응; pytest 설정은 P0-6)
- `backend/.venv/`: 로컬 생성(gitignore 커버 — 커밋 대상 아님)
- 루트 `.env`: 신규(로컬 전용, gitignore 커버 — 커밋 대상 아님)
- 루트 `workspace/`: 신규(빈 디렉터리, gitignore 커버 — REPOSITORY_WORKSPACE 대응)
- `.orca/state/reports/task_7f5e4a7b0972-implementer.md`: 본 보고서

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `py -3.13 -m venv .venv` (backend/) | PASS | venv 생성 성공 |
| `.venv/Scripts/python.exe --version` | PASS | `Python 3.13.5` (pip 25.1.1, python 3.13) |
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | `Successfully installed ... fastapi-0.168.3 ... uvicorn-0.58.0 pydantic-2.14.4 pydantic-settings-2.16.4 sqlalchemy-2.1.10 alembic-1.20.1 pytest-9.2.0 ruff-0.17.8 ... repolens-backend-0.1.0` |
| `pip freeze` | PASS | `alembic==1.20.1`, `fastapi==0.168.3`, `pydantic==2.14.4`, `pydantic-settings==2.16.4`, `pytest==9.2.0`, `ruff==0.17.8`, `SQLAlchemy==2.1.10`, `uvicorn==0.58.0` (+ transitive) — 8종 고정 버전 전수 일치 |
| 설정 로드 관측 (비시크릿만) | PASS | `env_file: C:\dev\repo-lens\.env \| exists: True`; `app_env: development`, `app_host: 127.0.0.1`, `app_port: 8000`, `repository_workspace: ./workspace`, `llm_base_url: http://127.0.0.1:11434/v1`, `llm_timeout_seconds: 120`, `llm_enabled: False bool`("false" 문자열 → bool 파싱 확인); 시크릿은 `github_token set: False`, `llm_api_key set: True` 불리언만 출력 |
| uvicorn smoke (실제 실행) | PASS | 아래 캡처 참조 — `HTTP/1.1 200 OK`, 본문 `{"status":"ok"}`, 시작 로그에 설정 관측 |
| 서버 정상 종료 | PASS | `server process stopped`, `port 8000 released` (Get-NetTCPConnection Listen 없음) — 단, 종료 절차는 Risks §1 참조 |
| `git check-ignore -v backend/.venv/ .env workspace/ backend/.venv/pyvenv.cfg workspace/test.txt` | PASS | `.gitignore:20:.venv/ → backend/.venv/`, `.gitignore:6:.env → .env`, `.gitignore:40:workspace/ → workspace/`(내부 파일 포함); `.env.example`은 매칭되지 않음(`!.env.example` 허용 유지) |
| 루트 `.env` 복사 | PASS | `.env` 453 bytes — `.env.example`과 동일 키 구조 |
| 루트 `workspace/` 존재 | PASS | 디렉터리 존재 확인(ls) |
| 설계 문서 무수정 | PASS | `git status --short docs/` 및 `git diff --stat docs/` 모두 빈 출력 |
| git status 소유 범위 | PASS | `?? backend/`(소유 범위) + `?? frontend/`(병행 P0-4 변경분 — 태스크 지시대로 미개입, 이상 아님). `.env`/`workspace/`는 gitignore로 미표시 |

### Smoke test 출력 캡처 (명령: backend/ 에서 `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000` 기동 → curl → 종료)

```text
startup_poll: http_code=200 ok=1 after 1s (pid=1519)
--- health response (raw) ---
HTTP/1.1 200 OK
date: Mon, 21 Dec 2026 12:44:44 GMT
server: uvicorn
content-length: 15
content-type: application/json

{"status":"ok"}
--- uvicorn log ---
INFO:     Started server process [1312]
INFO:     Waiting for application startup.
INFO app.main: starting app_env=development host=127.0.0.1 port=8000 llm_enabled=False
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     127.0.0.1:64083 - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:64086 - "GET /health HTTP/1.1" 200 OK
```

시작 로그 `starting app_env=development host=127.0.0.1 port=8000 llm_enabled=False`는 `.env`에서 로드된 설정 값이 앱 기동 경로에서 관측됨을 의미한다(시크릿 미포함).

## Acceptance criteria

- [x] venv가 Python 3.13.5 기반 — `py -3.13 -m venv .venv` 실행 + venv 안 `python --version` → `Python 3.13.5` 실관측
- [x] pyproject.toml 정확한 버전 고정 + 의존성 설치 성공 — pip freeze 출력 증거(위 표), 매트릭스 7종 + pydantic-settings 2.16.4 전수 일치
- [x] app 스켈레톤이 ARCHITECTURE §4와 일치 — 구조 근거는 Summary §"구조 근거" 명시(§4 폴더 원칙에 따라 content 없는 계층은 유예)
- [x] .env 복사 + 설정 로드 동작 — env_file 경로/존재 여부 + 비시크릿 값 관측 + 기동 로그(시크릿 값 출력 없음)
- [x] health API smoke — uvicorn 기동 → `GET /health` → HTTP 200 + `{"status":"ok"}` 실관측 → 서버 종료·포트 해제 확인
- [x] `workspace/` 디렉터리 존재 확인 (루트)
- [x] git status 변경분이 소유 범위 내 — `backend/` + 보고서(+ gitignore된 `.env`/`workspace/`); `frontend/`는 병행 P0-4 변경분으로 태스크 지시대로 미개입

## Risks and limitations

1. **Windows smoke 종료 절차:** Git Bash에서 `kill $!`(MSYS pid)는 uvicorn의 실제 Windows 프로세스(PID 1312)를 종료하지 못했다 — 별도 `Stop-Process -Id 1312 -Force`로 종료 후 포트 해제를 재확인했다. 후속 Phase의 Windows smoke 스크립트는 uvicorn 시작 로그의 `Started server process [N]` pid(또는 `Get-NetTCPConnection -LocalPort`)로 종료하는 편이 안전하다.
2. **빌드 백엔드 관례 선택(AGENTS.md 규칙 7):** 기존 관례가 없어 setuptools를 채택했다 — `requires = ["setuptools"]`(버전 미지정; pip 빌드 격리가 호환 최신 fetched). 특정 버전 고정을 원하면 Coordinator가 결정한다.
3. **`requires-python = ">=3.13"`:** PROJECT_CONTEXT §7.1 #1(venv Python 3.13.5)에 근거한 선택. 패키지 하한(fastapi/sqlalchemy/uvicorn >=3.11)보다 좁다 — 의도된 프로젝트 정책이다.
4. **pip freeze의 editable 표기:** `-e git+ssh://git@github.com/mason-ko/repo-lens.git@39260c1...#egg=repolens_backend&subdirectory=backend` — setuptools가 VCS 출처를 기록한 형태이며 기능상 문제 없음(로컬 editable 설치).
5. **health 엔드포인트 경로/본문:** 문서에 경로 명시가 없어 최소 선택 `GET /health` → `{"status":"ok"}`를 채택했다(관례 부재 — 규칙 7 기록). 프론트엔드 연동 시 CORS 구성은 후속 Phase 범위(이번 태스크 미도입).
6. **병행 워커:** git status의 `frontend/` 변경분은 P0-4 소유 — 건드리지 않았으며 이상으로 보고하지 않는다(태스크 지시).

## Remaining work

- Coordinator: 변경분 커밋(Worker는 commit/push 금지) — `backend/` + 보고서; `.env`/`workspace/`/`.venv`는 gitignore로 커밋 제외 확인됨.
- P0-5: SQLite + Alembic 연결(`infrastructure/database`, engine/migration — 이번 태스크에서 의도적으로 미생성).
- P0-6: pytest/ruff 설정·명령(패키지는 설치 완료).
- 후속 Phase: `domain/`, `application/`, `infrastructure/` 패키지 materialize, 프론트엔드 연동 CORS.
- 제품 오너 승인 필요 결정: 없음(관례 선택 3건은 Risks §2·3·5에 기록 — 이견 시 재조정 가능).