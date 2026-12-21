# Phase 0-6: lint/format/test 명령 구성 (ruff + pytest + vitest) — Implementer Report

- Task ID: task_1acf9e1a4e25
- Dispatch ID: ctx_f6eb0fc48df3
- Report outcome: SUCCEEDED
- Date: 2026-12-21

## Summary

DEVELOPMENT_PLAN Phase 0 작업 8(lint, format, test 명령 설정)에 따라 backend/frontend 양쪽의 명령을 구성하고 전부 실제 실행으로 통과시켜 P0-7(CI)·P0-8(문서)가 참조할 명령 계약을 확립했다. backend: `pyproject.toml`에 `[tool.ruff]`(최소) + `[tool.pytest.ini_options]`(최소) 추가, dev extras에 `httpx==0.29.0` 고정 추가(TestClient 요구), `ruff check --fix` + `ruff format`으로 기존 위반 8건(전부 alembic 생성물) 적용 후 `ruff check .` / `ruff format --check .` / `pytest` 전부 exit 0 관측 — pytest 9.2.0 실제 통과로 결정 #8 호환 확인 증거 확보. frontend: `vitest ^5.1.2` 설치(캐럿 + lockfile), `"test": "vitest run"` 스크립트 추가, `src/config.test.ts` 스모크 1건(fallback 동작) 작성 후 `npm test` exit 0, oxlint 템플릿 기본 유지(`npm run lint` exit 0), `npm run build` 무회귀 exit 0 관측. git commit/push는 하지 않았다(Coordinator 수행 범위).

### 구성 근거 및 결정 기록 (관례 부재 지점 → smallest choice)

- **ruff 설정 최소성:** `[tool.ruff]`에 `line-length = 88`만 명시(도구 기본값 기록 — 저장소 관례 부재, AGENTS.md 규칙 7 smallest choice). `select` 미지정 — ruff 0.17.8 기본 규칙셋 유지(과도한 규칙 추가 금지 제약). `target-version`은 `requires-python >=3.13`으로 추론됨(명시 불필요).
- **ruff 0.17.8 기본 규칙셋 실측:** 레거시 관행상 알려진 기본값(E4/E7/E9/F)보다 넓다. 프로브 실측으로 확인된 발동 코드: `I001`, `F401`, `UP007`, `UP032`, `UP035`, `B006`, `E722`, `S110`, `C405`, `SIM103` — 즉 F/I/UP/B/E7xx/S/C4/SIM 피계열이 기본 포함. 반면 `S101`(assert), `D100/D103`(docstring), `T201`(print), `DTZ001`, `RET504`, `E501`(장행)은 프로브에서 미발동. 참고: `ruff check --show-settings`의 `linter.rules.enabled` 목록(~400항목)은 프로브 행동과 불일치하므로(예: S101 미발동), 본 기록의 피계열 결론은 프로브 관측 기준이다. 이 광범위 기본값 자체는 Coordinator 판단 사안(아래 §결정 필요 2번).
- **위반 8건 수정 위치:** 전부 alembic 생성물(`alembic/env.py`의 import 정리 I001, `alembic/versions/fdd62b51799c_baseline.py`의 미사용 import F401×2 + `collections.abc` UP035 + `X | Y` UP007×3). baseline migration은 빈 migration이라 템플릿 기본 import(`op`, `sa`)가 실제로 미사용 — 제거가 정확하며 revision ID/의미 불변. 수정 후 `alembic current` → `fdd62b51799c (head)` 회귀 관측(P0-5 산출물 무손상).
- **format 변경 범위:** `ruff format`이 15 파일 재포맷 — app/tests 13파일은 EOF 개행 정규화만(semantic 변경 0), alembic 2파일은 위 lint 수정 + 따옴표/후행공백 정규화. 전체 diff 육안 검토 완료.
- **pytest 설정 최소성:** `[tool.pytest.ini_options]`에 `testpaths = ["tests"]`만. `app.*` import는 editable 설치(P0-3 관례 `pip install -e ".[dev]"`)로 해결 — `pythonpath` 등 추가 불필요. 플러그인 추가 없음(로딩된 플러그인은 anyio-4.16.0 하나 — anyio 의존성에 동봉, 무충돌).
- **httpx 추가:** TestClient(`fastapi.testclient`)가 요구하나 venv에 부재 → dev extras에 `httpx==0.29.0`(PyPI 최신 안정, 조사일 기준) 정확한 `==` 고정으로 추가(백엔드 lockfile 전략 — PROJECT_CONTEXT §7.1). 부수 설치: certifi 2026.11.20, httpcore 1.0.9. **관측:** pytest 실행 시 `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead` — starlette 1.11.2가 httpx→httpx2 이관을 예고(비치명, 테스트는 통과). PyPI에 `httpx2 2.18.1`(requires-python >=3.11) 존재 확인. 태스크가 지정한 것은 httpx이므로 그대로 유지하고, httpx2 전환은 Coordinator 결정으로 이관(§결정 필요 1번 — Phase 1 GitHub 클라이언트 등 향후 HTTP 클라이언트 선택에도 파급).
- **vitest 구성:** `npm install -D vitest` → 5.1.2, package.json 캐럿 `^5.1.2` + package-lock.json 고착(프론트 버전 정책 — ARCHITECTURE §3 lockfile). 호환 실측: engines `^22.12.0 || ^24.0.0 || >=26.0.0` ⊆ Node 26.15.1 충족, peer `vite ^6.4||^7||^8` ⊆ vite 8.4.5 충족, peer `@types/node ^22||>=24` ⊆ ^26.6.12 충족. **vitest 설정 파일 없음** — 기본값으로 충분(node 환경 기본, 기본 include가 `src/config.test.ts` 수집, `vite.config.ts`의 react/tailwind 플러그인 로드 무해). 스크립트는 `"test": "vitest run"`(non-watch — CI 안전). eslint 도입/교체 없음(oxlint 템플릿 기본 유지 — 태스크 제약).
- **테스트 파일 위치:** `src/config.test.ts`(co-located, vitest 관행). `src/` 하위라 `npm run build`의 `tsc -b`가 타입체크에 포함함 — 명시적 `import { describe, expect, it, vi } from 'vitest'`(globals 불필요)로 작성해 빌드 그린 유지 실측. vite build 번들에는 미포함(번들 해시 P0-4 관측값과 동일 — `index-D8RSy87N.js`).
- **fallback 테스트 설계 (프로브 3회 실측 근거):** ① vitest는 `frontend/.env`의 `VITE_API_BASE_URL`을 `import.meta.env`로 로드한다(로컬 관측). ② `vi.stubEnv`가 `import.meta.env`에 실제 반영됨 — sentinel(`http://sentinel:1234`) stub 후 `vi.resetModules()` + dynamic import로 재평가 시 config가 sentinel을 반환(관측). ③ `unstubAllEnvs` 후 원복, `undefined` stub 후 fallback 분기 관측. 따라서 테스트는 stub→재import→fallback 단정 방식으로 "VITE_API_BASE_URL 미설정 시 fallback" 동작을 실제로 검증한다. CI에서는 `.env`가 gitignore되어 변수가 처음부터 미설정 → 양 환경 모두 결정론적 통과(테스트 파일 주석에 기록).
- **uvicorn smoke:** 태스크상 선택 항목 — 생략. pytest의 TestClient가 동일 경로(`create_app` + lifespan 컨텍스트 + `GET /health`)를 커버한다.

## P0-7용 최종 명령 계약 (CI가 그대로 참조)

모든 명령은 아래 cwd에서 실행하며 exit 0을 기대한다. 로컬 Windows는 venv 실행파일을 직접 호출(또는 venv 활성화)하면 동일한 명령이 동작한다.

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

참고:
- 로컬 Windows 등가: `backend\.venv\Scripts\ruff.exe check .`, `backend\.venv\Scripts\ruff.exe format --check .`, `backend\.venv\Scripts\python.exe -m pytest` (cwd `backend/`).
- pytest는 `backend/pyproject.toml`의 `[tool.pytest.ini_options]`를 자동 인식(`configfile: pyproject.toml` 관측) — cwd를 `backend/`로 유지해야 `testpaths` 해석이 정확하다.
- CI job 구성 제안(architect 보고서 §4.3)과의 매핑: backend job = setup-python(3.13 고정) + 명령 1–4, frontend job = setup-node(26 LTS 고정) + npm 캐시 + 명령 5–8. Phase 0은 secrets 불필요.
- `npm test`는 watch 모드가 아닌 `vitest run` — CI에서 종료하지 않는다.

## Files

- `backend/pyproject.toml`: 수정 — dev extras에 `httpx==0.29.0`(+근거 주석), `[tool.ruff]`(line-length=88 + 결정 주석), `[tool.pytest.ini_options]`(testpaths + 주석) 추가, 말미 개행 정규화. TOML 파싱 검증.
- `backend/tests/test_health.py`: 신규 — TestClient 컨텍스트 매니저로 `GET /health` 200 + 본문 `{"status": "ok"}` 검증(스모크 수준).
- `backend/alembic/env.py`: 수정 — `ruff check --fix`(I001: sqlalchemy import 병합, 블록 정렬).
- `backend/alembic/versions/fdd62b51799c_baseline.py`: 수정 — `ruff check --fix`(F401: 미사용 `op`/`sa` 제거, UP035: `collections.abc.Sequence`, UP007: `str | Sequence[str] | None`) + format(따옴표/공백). revision ID·의미 불변(`alembic current` 회귀 관측).
- `backend/app/**/*.py`(10파일), `backend/tests/__init__.py`: 수정 — `ruff format` EOF 개행 정규화만(semantic 변경 0, diff 검토).
- `frontend/package.json`: 수정 — `"test": "vitest run"` 스크립트, devDependencies에 `vitest: ^5.1.2`.
- `frontend/package-lock.json`: 수정 — vitest 의존 트리 추가(+249/−1, −1은 vite 행 뒤 쉼표). 기존 의존성 불변.
- `frontend/src/config.test.ts`: 신규 — vitest 스모크 1건(fallback 동작, 프로브 근거 주석 포함).
- `.orca/state/reports/task_1acf9e1a4e25-implementer.md`: 본 보고서.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `ruff check --fix .` (최초, backend/) | PASS | `Found 8 errors (8 fixed... )` → exit 0. 위반: I001×2, UP035, UP007×3, F401×2 — 전부 alembic 생성물 |
| `ruff format .` (최초) | PASS | `15 files reformatted, 1 file left unchanged` — diff 검토: app/tests는 EOF 개행만, alembic은 위 fix+정규화 |
| `ruff check .` (최종, backend/ cwd) | PASS exit 0 | `All checks passed!` |
| `ruff format --check .` (최종) | PASS exit 0 | `16 files already formatted` |
| `pytest` (최종, backend/ cwd) | PASS exit 0 | `platform win32 -- Python 3.13.5, pytest-9.2.0, pluggy-1.7.0`; `configfile: pyproject.toml`, `testpaths: tests`; `1 passed, 1 warning in 0.27s` — **결정 #8 호환 확인 증거**(실제 실행 통과, 플러그인 무충돌: anyio-4.16.0만 로딩) |
| pytest warning | 관측(비치명) | `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead` (fastapi/testclient.py:1) — §결정 필요 1번으로 이관 |
| `alembic current` (회귀) | PASS exit 0 | `fdd62b51799c (head)` — baseline migration 수정 후에도 P0-5 상태 유지 |
| `npm run lint` (frontend/ cwd) | PASS exit 0 | oxlint(템플릿 기본) — 신규 `src/config.test.ts` 포함 경고/오류 없음 |
| `npm test` (vitest) | PASS exit 0 | `Test Files 1 passed (1)`, `Tests 1 passed (1)`, Duration ~100ms, vitest 5.1.2 |
| `npm run build` (무회귀) | PASS exit 0 | `tsc -b`(config.test.ts 타입체크 포함) + `vite v8.4.5 building... ✓ 139 modules transformed ... ✓ built in 101ms`; 번들 `index-D8RSy87N.js 281.97 kB` — P0-4 관측 해시와 동일(테스트 파일 번들 미포함) |
| env 프로브 (3회, 임시 파일 후 삭제) | 관측 | ① raw `VITE_API_BASE_URL: "http://127.0.0.1:8000"`(.env 로드) ② sentinel stub → config 재평가값 `http://sentinel:1234`(stubEnv가 import.meta.env 반영) ③ unstub → 원복, undefined stub → fallback URL |
| 의존성 설치 | PASS | `pip install -e ".[dev]"` → `Successfully installed certifi-2026.11.20 httpcore-1.0.9 httpx-0.29.0 repolens-backend-0.1.0`; `npm install -D vitest` → exit 0, `found 0 vulnerabilities`, `npm ls vitest` → `vitest@5.1.2` |
| 버전 정책 준수 | PASS | backend: `httpx==0.29.0` 정확 고정(pyproject dev extras); frontend: `vitest ^5.1.2` 캐럿 + package-lock.json(249줄 추가, 기존 의존성 불변) |
| 설계 문서 무수정 | PASS | `git status --short docs/ README.md AGENTS.md .gitignore .env.example` → 빈 출력 |
| 런타임 산출물 무수정 | PASS | `.env`, `workspace/`, `repository_intelligence.db` 변경분 없음(git status 미출력 + 쓰기 명령 없음) |
| git status 소유 범위 | PASS | 변경분 = `backend/**`(16 M + 1 ??), `frontend/package.json`, `frontend/package-lock.json`, `frontend/src/config.test.ts`(??) + 본 보고서 ONLY — owned paths 내 |
| pyproject.toml TOML 유효성 | PASS | `tomllib.load` 성공; `dev = [pytest==9.2.0, ruff==0.17.8, httpx==0.29.0]`, `tool.ruff = {line-length: 88}`, `tool.pytest.ini_options = {testpaths: [tests]}` |

## Known limitations / Remaining work

- **httpx deprecation:** starlette 1.11.2가 httpx 대비 httpx2를 예고(현재 warning 수준, 통과). httpx2 전환 시 TestClient 의존성 + 향후 HTTP 클라이언트(Phase 1 GitHub API 등) 선택에 파급 — Coordinator 결정 필요.
- **alembic 템플릿:** `backend/alembic/script.py.mako`는 여전히 레거시 스타일(`typing.Union`, 빈 migration의 미사용 `op`/`sa`)을 생성 — Phase 1+ 신규 migration은 ruff 기본 규칙에 걸릴 수 있음. 대응안(개별 fix / `versions/` per-file-ignores / 템플릿 갱신)은 Phase 1 시점 결정. P0-6 범위 밖으로 template는 미수정.
- **ruff 기본 규칙셋 폭:** 0.17.8 기본이 레거시보다 넓음(§구성 근거 실측). 팀이 좁은 명시 `select`를 원하면 Coordinator 결정 — 본 태스크는 기본 유지(규칙 추가 없음).
- **테스트 수준:** backend는 health 1건, frontend는 config 1건 스모크(태스크 제약 — 비즈니스 로직 테스트는 후속 Phase).
- **uvicorn smoke 미재실행:** 선택 항목이었으므로 생략(TestClient가 동일 경로 커버). P0-7 CI에서 명령 계약 1–8이 이를 대체.
- P0-8 문서 작성 시 위 §명령 계약 표를 개발 실행 문서에 인용할 것.

## Decisions requiring Coordinator/product-owner approval

1. **httpx → httpx2 전환 여부**(TestClient 의존성 + Phase 1 HTTP 클라이언트 방향) — 현재는 태스크 지정(httpx==0.29.0) 유지, warning만 기록.
2. **ruff 규칙셋 정책 유지 여부** — 기본(~400 목록/실측 F·I·UP·B·E7xx·S·C4·SIM) 유지 vs 명시적 좁은 `select`.
3. (Phase 1 onward) **alembic migration 파일의 lint 대응 정책** — 위 Remaining work 참조.