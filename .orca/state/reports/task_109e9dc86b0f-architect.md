# Phase 0 개발 준비 조사 (로컬 환경, 버전 호환성, 착수 준비) — Architect Report

- Task ID: task_109e9dc86b0f
- Dispatch ID: ctx_27787bc4d42b
- Report outcome: SUCCEEDED
- Date: 2026-12-21 (모든 웹/버전 조사는 이 날짜에 수행)

## Summary

DEVELOPMENT_PLAN.md Phase 0와 ARCHITECTURE.md §3 권장 스택을 기준으로 읽기 전용 조사를 수행했다: 로컬 환경 인벤토리 기록, PyPI/npm 레지스트리와 공식 문서로부터 최신 안정 버전 수집, 주요 조합 호환성 검증, Phase 0 착수 준비 체크리스트·Orca 태스크 분할 제안·CI 고려 사항 정리, 미결 사항 도출. 구현, 패키지 설치, 환경 변경, 저장소 파일 수정(본 보고서 제외)은 일절 수행하지 않았다.

핵심 결론:
- 로컬 환경은 Phase 0 스택 실행 가능: Python 3.11.9 및 3.13.5 (스택 공통 하한 >=3.11 충족), Node v22.21.0 (Vite 8 하한 >=22.12 충족), npm 10.9.4, git 2.52.0, venv 사용 가능.
- 결정 필요 2건: (1) Node 22.21.0은 React Router 8 engines 하한(>=22.22.0) 미충족이고 Node 22는 EOL 2027-04-30 → Node 업그레이드 또는 RR 7.x 선택 필요. (2) `python`(3.11.9)과 `py` 기본값(3.13.5)이 다른 버전 가리킴 → venv 생성 시 명시적 인터프리터 지정 필요.
- 현재 안정 라인은 문서 가정보다 최신: SQLAlchemy 2.1(문서 "2.x" 요구 충족), pytest 9.x, TypeScript 7.x(네이티브 포트), Vite 8, Tailwind 4, React 19 → Phase 0 설치 시 lockfile 고정 필수 (ARCHITECTURE §3).

## 1. 로컬 환경 인벤토리 (읽기 전용 명령, 조사일 2026-12-21)

| 항목 | 명령 | 결과 | Phase 0 요구 | 상태 |
|---|---|---|---|---|
| OS | (환경) | Windows 11 Home (10.0.26300) | — | 기록 |
| Git | `git --version` | 2.52.0.windows.1 | Git CLI subprocess 실행 | 존재 |
| Python (PATH) | `python --version` | 3.11.9 | >=3.11 | 존재 (security 전용, EOL 2027-10) |
| Python (py 기본) | `py --version`, `py -0p` | 3.13.5 (기본*), 3.11 | >=3.11 | 존재 (security 전용, EOL 2029-10) |
| pip | `pip --version` | 24.0 (3.11), 25.1.1 (3.13) | 패키지 설치 | 존재 |
| venv | `python -c "import venv"` | OK | 가상환경 | 사용 가능 |
| Node.js | `node --version` | v22.21.0 | 프론트엔드 툴체인 | 존재 (maintenance, EOL 2027-04-30) |
| npm | `npm --version` | 10.9.4 | 패키지 매니저 | 존재 |
| corepack | `corepack --version` | 0.34.0 | pnpm/yarn 활성화 후보 | 존재 |
| pnpm | `pnpm --version` | not found | 선택 사항 | 부재 |
| yarn | `yarn --version` | not found | 선택 사항 | 부재 |
| uv | `uv --version` | not found | 선택 사항 (FastAPI 문서가 uv 예시 사용) | 부재 |
| git remote | `git remote -v` | `git@github.com:mason-ko/repo-lens.git` | CI Provider 확인 | GitHub 호스팅 확인 |

명령 출력 원문 (일부 생략):

```text
$ git --version            → git version 2.52.0.windows.1
$ python --version         → Python 3.11.9
$ py --version             → Python 3.13.5
$ py -0p                   →  -V:3.13 *  ...\Python313\python.exe
                            →  -V:3.11     ...\Python311\python.exe
$ pip --version            → pip 24.0 from ...\Python311\... (python 3.11)
$ py -3.13 -m pip --version → pip 25.1.1 from ...\Python313\... (python 3.13)
$ python -c "import venv" → venv OK
$ where python             → ...\Python311\python.exe, ...\WindowsApps\python.exe
$ node --version           → v22.21.0
$ npm --version            → 10.9.4
$ corepack --version       → 0.34.0
$ pnpm --version           → command not found
$ yarn --version           → command not found
$ uv --version             → command not found
```

주의: `python`은 3.11.9, `py` 기본은 3.13.5를 가리킴. Phase 0에서 venv 생성·의존성 설치 시 명시적 인터프리터(예: `py -3.13 -m venv .venv`) 사용 필요. 설치·변경 명령은 실행하지 않음.

## 2. 최신 안정 버전 매트릭스

조사일: 2026-12-21. 출처: PyPI JSON API (`https://pypi.org/pypi/<pkg>/json`), npm registry (`https://registry.npmjs.org/<pkg>/latest`, 필요시 dist-tags/time), 아래 공식 문서.

### Backend

| 패키지 | 최신 안정 | Python 하한 | 주요 의존 제약 | 출처 | 비고 |
|---|---|---|---|---|---|
| FastAPI | 0.168.3 | >=3.11 | starlette>=1.6.0, pydantic>=2.9.0, anyio>=4.1.0 | PyPI | 0.x 라인 지속; Starlette 1.x 도달 |
| Pydantic | 2.14.4 | >=3.10 | pydantic-core==2.50.5 | PyPI | v2 라인 |
| SQLAlchemy | 2.1.10 | >=3.11 | — | PyPI, docs.sqlalchemy.org/21/ | 2.1 series current (릴리스 2026-12-04); ARCHITECTURE "2.x" 충족 |
| Alembic | 1.20.1 | >=3.10 | SQLAlchemy>=2.0, Mako | PyPI, alembic.sqlalchemy.org | SQLAlchemy 2.x 호환 |
| uvicorn | 0.58.0 | >=3.11 | click, h11 (+standard extra) | PyPI | uvloop는 win32 제외 마커 — 로컬 Windows 개발 무영향 |
| pytest | 9.2.0 | >=3.10 | pluggy>=1.6,<2 | PyPI | 9.x는 최근 major |
| ruff | 0.17.8 | (바이너리) | — | PyPI | 린트 후보 — 문서가 도구 미지정(미결 #5) |

### Frontend

| 패키지 | 최신 안정 | engines/peer | 출처 | 비고 |
|---|---|---|---|---|
| React | 19.3.1 | node >=0.10.0 | npm registry | 19 라인 |
| TypeScript | 7.1.2 | node >=16.20.0 | npm registry (latest 태그, published 2026-12-17), devblogs.microsoft.com/typescript/ | 7.0 GA 2026-07-08 (Go 네이티브 포트, ~10x), 7.1 stable 2026-12-17; 6.0은 JS 코드베이스 마지막 bridge 릴리스(2026-03-23) |
| Vite | 8.4.5 | node ^20.19.0 \|\| >=22.12.0 | npm registry, vite.dev/guide | 8 current; 로컬 Node 22.21.0 충족 |
| Tailwind CSS | 4.3.5 | (browser: Chrome 111+/Safari 16.4+/Firefox 128+) | npm registry, tailwindcss.com/docs | Vite 플러그인 @tailwindcss/vite 4.3.5 (peer vite ^5.2.0\|\|^6\|\|^7\|\|^8) |
| React Router | 8.5.5 (최신) / 7.18.8 (version-7 태그) | 8: node >=22.22.0, react >=19.2.7 / 7: node >=20, react >=18 | npm registry | ⚠ 로컬 Node 22.21.0은 RR8 하한 미충족 — 미결 #2, #3 |
| TanStack Query | 5.108.9 | react ^18 \|\| ^19 | npm registry | React 19 충족 |
| 보조: @types/react 19.3.4, @types/react-dom 19.3.0, @vitejs/plugin-react 6.3.1 (peer vite ^8) | | npm registry | | RR8 peer: @types/react >=19.2.0 충족 |

### 런타임 지원 상태

Python (출처: https://devguide.python.org/versions/, 접근 2026-12-21):

| 브랜치 | 상태 | 첫 릴리스 | EOL |
|---|---|---|---|
| 3.10 | EOL | — | 2026-10-01 (종료) |
| 3.11 | security | 2022-10-24 | 2027-10 |
| 3.12 | security | 2023-10-02 | 2028-10 |
| 3.13 | security | 2024-10-07 | 2029-10 |
| 3.14 | bugfix | 2025-10-07 | 2030-10 |
| 3.15 | bugfix (최신) | 2026-10-09 | 2031-10 |

Node.js (출처: https://github.com/nodejs/Release — schedule.json, 접근 2026-12-21):

| Major | Codename | LTS 시작 | EOL | 현재 단계 (LTS 시작일 기준 추론) |
|---|---|---|---|---|
| 20 | Iron | 2023-10-24 | 2026-04-30 | EOL |
| 22 | Jod | 2024-10-29 | 2027-04-30 | maintenance (로컬 22.21.0) |
| 24 | Krypton | 2025-10-28 | 2028-04-30 | maintenance |
| 26 | Lithium | 2026-10-28 | 2029-04-30 | 현재 LTS |

(v25는 non-LTS, EOL 2026-06-01; v27은 2027-04-22 예정. schedule.json은 phase 필드 없이 start/lts/end만 제공 — "현재 단계"는 추론.)

프리릴리즈 상태: TypeScript 7.2는 dev(next 태그), React Router는 nightly/experimental 태그 존재(안정판 아님). 위 표의 "최신 안정"은 이를 제외한 현재 stable 라인 기준.

## 3. 호환성 검증

### 3.1 FastAPI ↔ Pydantic v2 ↔ SQLAlchemy ↔ Alembic

- fastapi 0.168.3의 requires_dist에 `pydantic>=2.9.0` → pydantic 2.14.4 충족. FastAPI 문서는 Pydantic v2 기반을 확인하며 v1→v2 마이그레이션 recipe 제공 (https://fastapi.tiangolo.com/).
- alembic 1.20.1의 requires_dist에 `SQLAlchemy>=2.0` → sqlalchemy 2.1.10 충족. SQLAlchemy 공식 문서 current = 2.1.10 (2026-12-04, https://docs.sqlalchemy.org/21/). ARCHITECTURE §3 "SQLAlchemy 2.x" 요구 충족.
- Python 하한 교집합: fastapi/sqlalchemy/uvicorn >=3.11, pydantic/alembic/pytest >=3.10 → 공통 하한 3.11. 로컬 3.11.9·3.13.5 모두 충족 (PyPI requires_python).
- SQLite: SQLAlchemy SQLite dialect 제공 (docs.sqlalchemy.org dialects), Alembic은 SQLite batch migration 챕터 제공 (https://alembic.sqlalchemy.org/en/latest/).
- Windows: uvicorn `standard` extra의 uvloop는 `(sys_platform != "win32")` 마커로 제외 — 로컬 Windows 개발에 영향 없음 (PyPI metadata).

### 3.2 React ↔ Vite ↔ TypeScript

- @vitejs/plugin-react 6.3.1 peer `vite ^8.0.0` → vite 8.4.5 충족 (npm registry).
- @tailwindcss/vite 4.3.5 peer `vite ^5.2.0 || ^6 || ^7 || ^8` → Vite 8 충족 (npm registry).
- vite 8.4.5 engines `^20.19.0 || >=22.12.0` → 로컬 Node 22.21.0 충족. vite.dev/guide도 Node 20.19+/22.12+ 명시 (접근 2026-12-21).
- react 19.3.1 + @types/react 19.3.4 + typescript 7.1.2 (engines node >=16.20.0) 조합은 상호 제약 위반 없음. create-vite `react-ts` 템플릿은 vite.dev/guide에서 확인; 템플릿이 고정하는 TS 버전은 스캐폴딩 시점(P0-4)에 확인 — 템플릿 저장소 경로 조사는 404 (Risks 참조).

### 3.3 React Router / TanStack Query

- react-router 8.5.5: peer `react >=19.2.7` → react 19.3.1 충족. 그러나 engines `node >=22.22.0` → 로컬 22.21.0 **미충족** ⚠. 대안: react-router 7.18.8 (engines `node >=20`, peer `react >=18`)는 로컬 환경에서 양쪽 모두 충족.
- @tanstack/react-query 5.108.9: peer `react ^18 || ^19` → react 19.3.1 충족.

### 3.4 Node LTS / Python 지원 매트릭스

§2 테이블 참조. 요약: 로컬 Node 22.21.0은 지원 유지(EOL 2027-04-30)되나 RR8 하한 미충족; 로컬 Python 3.11/3.13은 security 전용 단계이고 3.14/3.15가 bugfix 단계 — 전 스택 패키지가 >=3.10/3.11 하한이므로 실행 가능 여부와 별개로 버전 선택은 미결 사항(§5 #1, #2).

## 4. Phase 0 착수 준비

### 4.1 Orca 태스크 분할 제안 (제안만 — 실제 태스크 생성 금지됨)

DEVELOPMENT_PLAN Phase 0 작업 1~10 매핑:

| 제안 ID | 작업 (계획 항목) | Role | 의존 | 비고 |
|---|---|---|---|---|
| P0-1 | 설계 문서 검토 완료 (항목 1) — DATA_MODEL.md 포함 전문 검토, 문서 모순 점검 | architect | — | 본 작업은 PRD/ARCHITECTURE/DEVELOPMENT_PLAN 읽음; DATA_MODEL.md 미읽음 → 잔여 |
| P0-2 | 스택 버전 확정·구조 결정 (항목 2, 3) — §5 미결 사항 승인, lockfile 전략, backend/frontend 디렉터리 구조 | architect + 오너 승인 | P0-1 | 본 보고서 입력 자료; 결정 기록 남김 |
| P0-3 | 환경 부트스트랩 + Backend FastAPI 초기화 (항목 4, 7) — venv, 의존성 설치, app 스켈레톤(ARCHITECTURE §4), .env 설정 로드, health API, uvicorn 실행 + smoke test | implementer | P0-2 | |
| P0-4 | Frontend React+TS 초기화 (항목 5) — create-vite react-ts, Tailwind v4(@tailwindcss/vite), React Router, TanStack Query, VITE_API_BASE_URL 연동 | implementer | P0-2 | P0-3과 병렬 가능 |
| P0-5 | SQLite + Alembic 연결 (항목 6) — SQLAlchemy 2.1 engine/session, alembic init, 최초 migration, `alembic upgrade head` 실행 확인 | implementer | P0-3 (구조 확정 후) | |
| P0-6 | lint/format/test 명령 (항목 8) — ruff, pytest, 프론트엔드 lint 구성 | implementer | P0-3, P0-4 | |
| P0-7 | 기본 CI 구성 (항목 9) — GitHub Actions workflow (§4.3) | implementer | P0-6 | |
| P0-8 | README 및 개발 실행 문서 (항목 10) | implementer | P0-3~P0-7 | |
| P0-9 | 완료 조건 검수 — health API, migration 실행, smoke test, 개발 명령 문서화 검증 | QA | 전체 | Phase Gate(prompts/IMPLEMENTATION_WORKFLOW.md) + 사용자 승인 |

### 4.2 사전 준비 체크리스트 (Phase 0에서 수행할 행동 — 이번 조사에서 실행하지 않음)

- [ ] §5 미결 사항 오너 결정 (P0-2)
- [ ] Python 인터프리터 선택 후 venv 생성: `py -3.13 -m venv .venv` (3.14 선택 시 설치 선행) — `python`/`py` 불일치 주의: 명시적 인터프리터 지정
- [ ] backend 의존성 설치 (결정에 따라 pip 또는 uv): fastapi, uvicorn, pydantic, sqlalchemy, alembic, pytest, ruff (+ 설정 관리를 위한 pydantic-settings 후보 — 제안, P0-3에서 확정)
- [ ] Node 버전 결정 (22.21 유지 / 24 LTS / 26 LTS 업그레이드) → RR major 함께 확정
- [ ] frontend 스캐폴딩: `npm create vite@latest frontend -- --template react-ts` → tailwindcss, @tailwindcss/vite, react-router, @tanstack/react-query 설치
- [ ] `.env.example` → `.env` 복사 (.gitignore의 `.env`, `.env.*` 제외 + `!.env.example` 허용 확인 완료)
- [ ] `workspace/` 디렉터리 생성 (.gitignore `workspace/` 확인 완료) — REPOSITORY_WORKSPACE 대응
- [ ] `alembic init` + 최초 migration 생성 + `alembic upgrade head` 실행 확인
- [ ] smoke: uvicorn 기동 + health 엔드포인트 응답 + frontend dev/build 확인
- [ ] lockfile 커밋 (package-lock.json, uv.lock 또는 pip 고정 파일) — ARCHITECTURE §3 "lockfile로 고정" 요구

### 4.3 GitHub Actions CI 고려 사항

- 호스팅 확인: remote = `github.com/mason-ko/repo-lens` → GitHub Actions 기본 합리적. 단 AGENTS.md 기술 중립 원칙(CI provider 비강제)에 따라 P0-2에서 provider 확정.
- Job 구성 제안: backend (setup-python 버전 고정 + 의존성 캐시, ruff check / format --check, pytest) / frontend (setup-node 버전 고정 + npm 캐시, lint, build, test).
- Runner: ubuntu-latest 표준. 로컬 개발은 Windows — 플랫폼 차이 유의 (uvloop win32 제외, 경로 구분자). Phase 0 smoke는 플랫폼 무관.
- Action 버전은 P0-7 실행 시점의 현재 major로 고정 (이 보고서에 하드코딩하지 않아 stale 방지).
- Secrets 불필요: Phase 0는 GitHub API 호출 없음 — 기본 GITHUB_TOKEN read-only로 충분. Phase 1(PAT)에서 Secret 전략 재검토.
- 안전 규칙 정합: CI는 1급 코드만 실행 — "분석 대상 저장소 코드 미실행" 원칙은 Phase 0에 미발동.
- Trigger: `push(main)` + `pull_request` 권장.

## 5. 미결 사항 (사용자 / Phase 0 결정)

1. **Python 버전**: 3.13.x 로컬 사용(security 전용, EOL 2029-10, 설치 불필요) vs 3.14 설치(bugfix 2027-10까지, EOL 2030-10) vs 3.15(2026-10-09 릴리스된 최신, 약 2개월 됨). 전 스택 하한 <=3.11이라 호환상 모두 가능. 권장: 즉시 착수는 3.13, 긴 bugfix 기간 원하면 3.14.
2. **Node 버전**: 22.21.0 유지(EOL 2027-04-30, RR8 차단) vs 24 LTS(EOL 2028-04) vs 26 LTS(현재 LTS, EOL 2029-04) 업그레이드. 권장: 프로젝트 수명 고려 시 Phase 0 착수 시 24 또는 26 LTS로 업그레이드.
3. **React Router major**: 8.5.5(Node >=22.22.0 필요) vs 7.18.8(Node >=20). #2와 연동. 권장: Node 업그레이드 시 RR 8, 유지 시 7.18.8.
4. **패키지 매니저**: Python — pip+venv(설치 불필요) vs uv(설치 필요, FastAPI 문서가 uv 예시 Lead). JS — npm 10.9.4(존재) vs pnpm(corepack 0.34.0으로 활성화 가능). 권장: pip/venv + npm으로 시작, uv/pnpm은 선택.
5. **린트/포맷 도구**: 문서가 도구 미지정(Phase 0 항목 8이 "lint, format, test 명령 설정"만 명시). ruff 0.17.8 권장(lint+format 단일 도구). P0-2에서 확정.
6. **프론트엔드 테스트 러너**: 문서 미지정. vitest(Vite 생태계) 후보 — Phase 0 smoke test 범위와 함께 결정.
7. **저장소 구조**: 단일 저장소 + backend/frontend 2패키지가 문서 신호(ARCHITECTURE §4, .env.example)와 부합 — 모노레포 툴링(npm workspaces 등) 도입 여부는 open. 권장: 평범한 2패키지 단일 저장소(최소 선택).
8. **pytest 9.x**: 최근 major — 플러그인/생태계 호환성 확인을 P0-6 실행 시 수행.
9. **TypeScript 버전 정책**: 7.1.2(최신 stable, 2026-12-17) vs create-vite 템플릿 기본값 — P0-4 스캐폴딩 시 확인.

## Files

- `.orca/state/reports/task_109e9dc86b0f-architect.md`: 신규 작성 — 본 보고서 (이번 작업에서 생성한 유일한 파일)

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| 로컬 환경 인벤토리 명령 (§1) | PASS | 명령 출력 원문 §1에 기록 (읽기 전용) |
| PyPI/npm 레지스트리 버전 조회 (§2) | PASS | 버전 + requires_python/engines/peer + 출처 URL §2에 기록, 조사일 2026-12-21 |
| Node LTS 스케줄 (nodejs/Release schedule.json) | PASS | §2 테이블 (공식 저장소 raw JSON) |
| Python 지원 상태 (devguide.python.org/versions/) | PASS | §2 테이블 (공식 devguide) |
| 호환성 검증 근거 (§3) | PASS | 항목별 공식 문서/레지스트리 메타데이터 링크 기록 |
| git status --short 조사 전후 비교 | PASS | 조사 전 스냅샷과 동일 — 예외는 untracked 보고서 2건: ① 본 보고서(산출물) ② `task_e5a26d8a5a58-qa.md`(조사 중 병행 실행된 다른 디스패치의 보고서, 본 작업 생성 아님, 미개입) |
| 저장소 파일 수정 / 설치 / 환경 변경 | PASS (없음) | 읽기 전용 명령·레지스트리 조회만 수행; 생성한 파일은 보고서 1건뿐 |

## Acceptance criteria

- [x] 로컬 환경 인벤토리가 명령 출력과 함께 기록되었는가 (설치/변경 없이) — §1
- [x] 스택 항목별 버전 권장 매트릭스가 있는가 (버전 + 출처 URL + 조사 날짜 + 지원 상태) — §2 (조사 날짜 2026-12-21 명시, 전 항목 출처 URL 포함)
- [x] 주요 조합의 호환성 검증 결과가 근거 링크와 함께 기록되었는가 — §3 (FastAPI↔Pydantic↔SQLAlchemy↔Alembic, React↔Vite↔TS, RR/TQ, Node LTS, Python 매트릭스)
- [x] Phase 0 착수 준비 체크리스트와 Orca 태스크 분할 제안이 포함되었는가 — §4.1 (제안만, 태스크 미생성), §4.2
- [x] 미결 사항(사용자/Phase 0 결정 항목)이 명확히 나열되었는가 — §5 (9건)

## Risks and limitations

- 버전 변동성: TypeScript 7.1 stable이 조사 4일 전(2026-12-17) 릴리스, SQLAlchemy 2.1.10은 2026-12-04 릴리스 → Phase 0 설치 시점 재검증 + lockfile 고정 필수 (ARCHITECTURE §3).
- create-vite 템플릿 저장소 경로 조사가 404 (vitejs/create-vite guessed path) → 템플릿 고정 버전은 P0-4 스캐폴딩 시 확인 필요.
- TypeScript devblog 최상단 페이지에 7.1 stable 공고 미표시(12-04 RC까지) → npm dist-tags(`latest`=7.1.2)와 publish time(2026-12-17)로 stable 확인.
- Node "현재 단계(active/maintenance)"는 schedule.json의 LTS 시작일 기준 추론 — JSON 자체는 phase 필드 없음.
- 저장소 루트에 untracked `repository-intelligence-project.zip` 존재 — 정리/커밋 결정은 본 작업 범위 외 (Coordinator 참조).
- DATA_MODEL.md는 본 작업 CONTEXT 목록에 없어 미읽음 → 문서 검토 완결성은 P0-1 잔여 항목.
- 조사 중 공유 워크스페이스에 다른 디스패치의 보고서 파일(`.orca/state/reports/task_e5a26d8a5a58-qa.md`)이 병행 생성됨 — 본 작업 산출물 아님, 개입하지 않음 (Coordinator가 병행 dispatch 상태 참조).

## Remaining work

- 이번 조사 태스크: 없음 (보고서 전달 완료).
- Phase 0 실행 행동(§4.2 체크리스트, §4.1 태스크 분할)은 별도 태스크로 Coordinator 승인 후 진행.