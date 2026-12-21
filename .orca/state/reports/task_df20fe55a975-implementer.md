# Phase 0-7: GitHub Actions CI 구성 (backend/frontend job) — Implementer Report

- Task ID: task_df20fe55a975
- Dispatch ID: ctx_fcdc6209a475
- Report outcome: SUCCEEDED
- Date: 2026-12-21 (액션 버전 조회·검증 모두 이 날짜에 수행)

## Summary

DEVELOPMENT_PLAN Phase 0 작업 9(기본 CI 구성)에 따라 `.github/workflows/ci.yml`를 신규 작성하고 P0-6이 확립한 명령 계약(8 commands, cwd 기준)을 2개 job에 매핑했다. backend job = commands 1–4(`pip install -e ".[dev]"` → `ruff check .` → `ruff format --check .` → `pytest`, cwd `backend/`), frontend job = commands 5–8(`npm ci` → `npm run lint` → `npm test` → `npm run build`, cwd `frontend/`). Action 버전은 Phase E 보고서의 하드코딩 추측값을 쓰지 않고 **실행 시점(2026-12-21)에 GitHub REST API로 조회·확인**했다: actions/checkout, actions/setup-python, actions/setup-node 모두 현재 major **v7**이며 `v7` floating tag 실재까지 검증했다(§액션 버전 조회 근거). runner `ubuntu-latest`, trigger `push(main)` + `pull_request`, secrets/env 미사용. 로컬 검증은 ① pyyaml 파싱(시스템 python — venv에 pyyaml 부재, §Verification 방법 기록) ② 구조 단정 스크립트 32건 전부 PASS ③ 캐시 의존 파일 실존 확인으로 완료. Actions 실측 run은 push 후에만 관측 가능하므로 push 후 첫 run 관측 체크리스트를 §아래에 포함했다. git commit/push는 하지 않았다(Coordinator 수행 범위).

### 구성 결정 기록 (관례 부재 지점 → smallest choice)

- **cwd 매핑 방식:** 명령 계약이 "cwd 기준"이므로 job별 `defaults.run.working-directory: backend|frontend`로 매핑했다(GitHub Actions 표준 monorepo 기법). step별 `cd && ...` 반복보다 계약의 cwd 표현에 직접 대응하고 중복이 없다.
- **버전 표기:** `python-version: "3.13"` / `node-version: "26"` (major 라인 지정 — 태스크 고지 그대로; setup-* 액션이 해당 라인의 최신 패치를 runner에서 해석). 로컬 라인은 Python 3.13.5(§7.1 결정 1), Node 26.15.1(§7.1 결정 2, 로컬 실측 `node --version` → v26.15.1, npm 11.21.3). Node 26은 react-router 8.5.5 `engines node >=22.22.0` 충족(§7.1 결정 3).
- **uvicorn 확인 (태스크 CONTEXT 유의사항):** `backend/pyproject.toml` 의존성은 `uvicorn==0.58.0` **평범 설치**(`uvicorn[standard]` 아님) → `pip install -e ".[dev]"`가 uvloop를 설치하지 않으며, ubuntu runner에서 win32 제외 마커와 무관하게 표준 extra 미설치가 유지된다. 유의사항 소멸 확인.
- **frontend lockfile 호환:** `package-lock.json` lockfileVersion 3 → Node 26 동봉 npm 11.x가 `npm ci`로 정상 소비(호환 라인).
- **step/job 이름:** 계약 명령과 1:1 대응하는 명시적 labeling — job `backend (ruff + pytest)` / `frontend (lint + test + build)`, step `'<역할> (command #N: <명령>)'` 형식. Actions UI에서 각 step이 계약의 몇 번 명령인지 즉시 읽힌다.
- **PyYAML `on` quirk:** 로컬 파싱 검증에서 PyYAML(YAML 1.1)이 top-level `on`을 불리얼 `True` 키로 변환한다(`top-level keys: ['name', True, 'jobs']` 관측). GitHub Actions 파서는 `on:`을 워크플로 키워드로 정상 처리하므로 workflow 파일에는 영향 없으며, 구조 검증 스크립트는 이 quirk을 반영해 `on` 검증을 수행했다.
- **범위 준수:** concurrency/matrix/timeout-minutes/permissions/SHA-pin 등 고도화는 추가하지 않았다(태스크 제약 — 제안만, §Remaining work·§Risks 참조). 시크릿·env 블록 없음.

## 액션 버전 조회 근거 (2026-12-21, GitHub REST API)

조회 방법: `GET https://api.github.com/repos/actions/<repo>/releases/latest` (latest stable 릴리스 tag/published_at 확인) + `GET https://api.github.com/repos/actions/<repo>/git/refs/tags/v7` (floating major tag 실재 확인) + `https://raw.githubusercontent.com/actions/<repo>/v7/action.yml` (inputs 실재 확인). 보고서에 하드코딩된 추측값(Phase E §4.3은 의도적으로 버전을 명시하지 않음)이 아닌 실행 시점 조회값이다.

| 액션 | 조회된 latest release | published | `v7` tag 실재 (ref sha) | 사용 pin |
|---|---|---|---|---|
| actions/checkout | v7.0.1 | 2026-07-20 | ✓ `refs/tags/v7` → `3d3c42e5aac5ba805825da76410c181273ba90b1` | `@v7` |
| actions/setup-python | v7.1.0 | 2026-10-22 | ✓ `refs/tags/v7` → `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | `@v7` |
| actions/setup-node | v7.2.0 | 2026-12-02 | ✓ `refs/tags/v7` → `8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce` | `@v7` |

inputs 실재 확인 (v7 tag의 `action.yml` 원문 조회):
- setup-python v7: `python-version`, `cache`(지원 값에 `pip` 명시), `cache-dependency-path` 모두 존재.
- setup-node v7: `node-version`, `cache`(지원 값에 `npm` 명시), `cache-dependency-path` 모두 존재. (`package-manager-cache` 기본값 true는 package.json의 `packageManager` 필드 기반 자동 캐시 관련 — 본 저장소 package.json에 해당 필드 없음, 명시 `cache: npm`만 동작.)

workflow 필드 문법 대조: `name`/`on`(push.branches, pull_request)/`jobs.<id>.name`/`runs-on`/`defaults.run.working-directory`/`steps[].name`/`steps[].uses`/`steps[].with`/`steps[].run`은 GitHub Actions workflow syntax의 표준 필드이며, 위 액션별 `action.yml` 입력 조회로 `uses`/`with` 값의 유효성까지 1차 출처(액션 저장소 원문)에서 확인했다.

## Files

- `.github/workflows/ci.yml`: 신규 — workflow 전체(헤더 주석 8줄: 계약 출처·버전 조회 근거·보고서 참조 + `name: CI` + trigger + 2 job). 소유 범위(`.github/**`) 내.
- `.orca/state/reports/task_df20fe55a975-implementer.md`: 본 보고서.

## Verification

파싱 도구 방법 기록: 태스크 VERIFICATION 지시대로 venv 우선 시도 → `backend/.venv/Scripts/python.exe -c "import yaml"`가 `ModuleNotFoundError: No module named 'yaml'`(관측) → **시스템 python(3.11.9, pyyaml 6.0.3)으로 대체**해 실제 파싱 실행. 구조 검증은 pyyaml 기반 단정 스크립트(임시 heredoc 실행, 저장소 파일 미생성)로 수행했다.

| Command/check | Result | Evidence |
|---|---|---|
| 액션 latest release 조회 (checkout/setup-python/setup-node) | PASS | §액션 버전 조회 근거 표 — v7.0.1 / v7.1.0 / v7.2.0, published 날짜 포함 (GitHub API 원문 출력 관측) |
| `v7` floating tag 실재 확인 (3개 저장소) | PASS | `refs/tags/v7` + commit sha 3건 관측 — `uses: ...@v7` 해석 가능 |
| v7 action.yml inputs 조회 (cache/cache-dependency-path/python-version/node-version) | PASS | 위 §조회 근거 — 입력 키와 지원 cache 값(pip/npm) 원문 확인 |
| `python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))"` (시스템 python, pyyaml 6.0.3) | PASS | `PARSE OK`, `top-level keys: ['name', True, 'jobs']` (`True` = PyYAML 1.1의 `on` 불리얼 변환 quirk — §구성 결정 기록 참조) |
| 구조 단정 스크립트 (32건) | PASS 32/32 | trigger(push.branches=[main], pull_request, 추가 트리거 없음) / job 2개 / runs-on ubuntu-latest×2 / working-directory 매핑×2 / uses pin 형식(`actions/*@vN`) / checkout@v7×2 / run 명령열이 계약 commands 1–4·5–8과 순서까지 일치 / step 이름 명시+command #N 참조×2 job / setup-python with(python-version "3.13", cache pip, cache-dependency-path backend/pyproject.toml) / setup-node with(node-version "26", cache npm, cache-dependency-path frontend/package-lock.json) — 전부 PASS |
| 캐시 의존 파일 실존 | PASS | `backend/pyproject.toml`, `frontend/package-lock.json` both `os.path.isfile` → True |
| secrets/env/고도화 금지 검사 | PASS | workflow 원문에 `secrets`(대소문자 무관) 0건, `env:` 블록 0건, concurrency/matrix/timeout-minutes 0건, `shell: true` 0건 |
| uvicorn 설치 형태 확인 (read-only) | PASS | pyproject `dependencies`에 `uvicorn==0.58.0` 평범 고정 — `[standard]` extra 아님 → uvloop 미설치, ubuntu 마커 유의 무의미 |
| 로컬 Node 라인 확인 | PASS | `node --version` → v26.15.1, `npm --version` → 11.21.3 (§7.1 결정 2 라인), lockfileVersion 3 호환 |
| git status 소유 범위 | PASS | `git status --short` → `?? .github/` + 본 보고서 ONLY — 코드/설정(backend/**, frontend/**, docs/**) 변경분 없음 (읽기 전용 준수) |
| Actions 실측 run | NOT RUN (관측 불가) | GitHub Actions 실행은 push 후에만 관측 가능 — 로컬 검증 한계(태스크 CONTEXT 명시). push 후 첫 run 관측 체크리스트 §아래 |

## Acceptance criteria

- [x] `.github/workflows/ci.yml` 존재 — backend job(commands 1–4 매핑) + frontend job(commands 5–8 매핑) — 구조 검증: run 명령열이 계약 표와 순서 일치(32건 PASS 중 해당 항목)
- [x] Action 버전 전부 현재 major로 고정(조회 근거 보고서 기록), python-version 3.13 / node-version 26 고지 — §액션 버전 조회 근거(GitHub API, 2026-12-21): checkout@v7, setup-python@v7, setup-node@v7 + tag 실재 확인; with 값 "3.13"/"26" 관측
- [x] trigger push(main) + pull_request, runner ubuntu-latest, secrets 미사용 — 구조 검증 PASS 항목
- [x] npm 캐시 `frontend/package-lock.json` 기준, pip 캐시 `backend/pyproject.toml 기준` — 구조 검증 PASS + 두 파일 실존 확인
- [x] YAML 로컬 파싱 검증 통과 (출력 기록) — `PARSE OK` + top-level keys 관측 출력 §Verification에 캡처
- [x] git status 변경분이 `.github/` + 보고서 내 — `?? .github/` + 본 보고서 ONLY

## Push 후 첫 run 관측 체크리스트 (Coordinator push 체크포인트 이후)

관측 경로: repository `mason-ko/repo-lens` → Actions 탭 → 해당 commit/PR의 "CI" workflow run. push(main) 시 1회, 동일 브랜치 PR 열면 pull_request 트리거로 재실행된다. 두 job은 `needs` 없이 독립 병렬 실행된다.

| Job / Step | 어떤 증거가 있어야 하는가 |
|---|---|
| (run 수준) | 2개 job(backend, frontend)이 나란히 표시되고 둘 다 green — CI 워크플로 이름 "CI" |
| backend / Checkout | `actions/checkout@v7` resolve 성공(sha 표기), 저장소 클론 로그 |
| backend / Setup Python 3.13 (pip cache) | 해석된 Python 3.13.x 패치 버전 표시(로컬 3.13.5 라인과 동일 계열), cache 단계의 hit/miss 기록(첫 run은 miss 가능 — 정상) |
| backend / Install (command #1) | `pip install -e ".[dev]"` exit 0 — `Successfully installed ... repolens-backend-0.1.0 ...` 및 dev extras(pytest, ruff, httpx) 설치 로그 |
| backend / Lint (command #2) | `ruff check .` → `All checks passed!` exit 0 (로컬 P0-6 관결과 동일) |
| backend / Format check (command #3) | `ruff format --check .` → `16 files already formatted` exit 0 |
| backend / Test (command #4) | `pytest` → `1 passed` exit 0 (health 스모크; StarletteDeprecationWarning은 P0-6에서 관측된 비치명 warning — 실패 아님) |
| frontend / Checkout | checkout@v7 성공 |
| frontend / Setup Node 26 (npm cache) | 해석된 Node 26.x 표시(로컬 26.15.1 계열), npm cache hit/miss 기록 |
| frontend / Install (command #5) | `npm ci` → `added N packages` exit 0, vulnerabilities 요약 |
| frontend / Lint (command #6) | `npm run lint`(oxlint) → 오류/경고 없음 exit 0 |
| frontend / Test (command #7) | `npm test`(vitest run) → `Test Files 1 passed (1)`, `Tests 1 passed (1)` exit 0 — watch 모드 아님(종료 확인) |
| frontend / Build (command #8) | `npm run build` → `tsc -b` 통과 + `vite ... ✓ built in ...` exit 0 |
| (실패 시 판독) | 어느 step에서 exit non-zero인지 위 표의 기대 출력과 대조 — 계약상 전 step exit 0 기대이므로 첫 red step이 곧 실패 지점 |

## Risks and limitations

- **첫 실측 run 미관측:** Actions 실행은 push 후에만 가능(태스크 CONTEXT 명시 한계). 로컬 검증은 파싱+구조+1차 출처(inputs/tag)까지이며, runner 실제 동작(python/node 버전 해석, 캐시 키, 설치 로그)은 위 체크리스트로 push 후 확인해야 한다.
- **floating major tag pin:** `@v7`는 GitHub 관례상 이동 가능 태그다(태스크 정책 "현재 major로 고정" 준수). 더 강한 pin(SHA)은 Phase 0 범위 외 — 제안만 (§Remaining work 2).
- **pull_request 무필터:** 태스크 지정대로 브랜치 필터 없이 `pull_request:` — 모든 대상 브랜치 PR에서 실행된다(필요 시 `branches: [main]` 추가는 Coordinator 결정).
- **동시 push 시 중복 run:** concurrency 그룹 미설정(범위 외 제약) — 연속 push 시 이전 run이 취소되지 않고 병행 실행될 수 있다. 제안만 (§Remaining work 1).
- **PyYAML 1.1 quirk:** 로컬 파싱 도구의 `on`→`True` 변환은 검증 스크립트 이슈이며 GitHub 파서는 무관(§구성 결정 기록).
- **runner 플랫폼 차이:** CI ubuntu / 로컬 Windows — 명령 계약은 cwd 기준이라 플랫폼 무관(P0-6 결론), 단 uvicorn 평범 설치 확인으로 마커 유의사항도 소멸(§구성 결정 기록).

## Remaining work

- Coordinator push 체크포인트 이후 위 §관측 체크리스트로 첫 run 실측 (본 태스크 범위 외 — push 금지 제약).
- 제안만 (Phase 0 범위 외, 구현하지 않음 — Coordinator 결정 사안): ① `concurrency` 그룹으로 중복 run 취소 ② `timeout-minutes` 설정 ③ `permissions: contents: read` 명시 ④ 액션 SHA pin 검토 ⑤ CI에 actionlint 단계 추가 검토.
- P0-8 문서 작성 시 본 workflow의 명령 매핑(계약 #1–8 ↔ step 이름)을 개발 실행 문서에 인용할 것.
