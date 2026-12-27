# Phase 3-6: QA 게이트 — Phase 3 전체 독립 검증 (전 스택) — QA Report

- Task ID: task_5fbed737f25d
- Dispatch ID: ctx_cf36242017dd
- Report outcome: SUCCEEDED
- Date: 2026-12-27
- Verdict: **APPROVED**

## Summary

Phase 3 전체(b916bb1 / 300fcb1 / 070a58a / c69c677 / 3ad28b7 + 문서 ef8b74e)를 6개 영역에서
독립 검증했다. 워커 주장("통과했습니다")을 수용하지 않고 전부 직접 재실행·재관측했다:
커맨드 계약 8종(backend 4 + frontend 4) 전부 exit 0, pytest **409 passed + 4 skipped**
(기대값과 정확 일치, skip 4건 = symlink WinError 1314 관례 `-rs` 실측 확인), frontend
**76/76**. 안전 규칙 감사(Phase 3 diff 전수): shell=True 0, 토큰 로깅 0, 쓰기 git 명령 0,
네트워크 0, GitHub 쓰기 0, 시크릿 0(합성 테스트 값 제외). Evidence/availability 규율 감사:
실패→ABSENT 매핑 0, 고정 사유 문구, status 매핑 3경로, first-wins 중복 방지, commit_sha
40-hex 방어적 재검사, 비중 미계산 전부 코드 실측 확인. 크로스-phase 일관성: P3-4→P3-1 헬퍼
계약, P3-3→P3-2 ScanResult shape, git_history→P2-1 runner 읽기 전용 소비, alembic 체인
+ 로컬 실 DB round trip, runner UTF-8 픽스의 P2 무회귀(기존 테스트 append-only +80/−0)
전부 확인. 문서 대조: §10 상수 6건·카운트 4건·커밋 5건·행 번호·대조표 22행·pure
insertion(+154/−0)·오염 스캔(UTF-8 명시 디코드) 전부 일치. 완료 조건 :101-106 판정 전부
충족. **blocking finding 0건** — verdict APPROVED.

## 검증 방법

- 전 검증은 이 QA 워커가 직접 실행(워커 보고서의 재실행 지시 준수).cwd: `backend/`(파이썬
  계약) · `frontend/`(node 계약) · 저장소 루트(git/diff/문서).
- 상수 검증은 텍스트 grep이 아니라 **모듈 import 실측**(`python -c`로 상수 값·집합 크기
  직접 출력)으로 독립 확인했다.
- 오염 스캔은 cp949 파이프 오탐 교훈(P3-5 보고서 비고)대로 **UTF-8 명시 디코드** 스크립트
 로 실행했다.
- 코드 수정 없음 — 산출물은 본 보고서 1건뿐(`git status`상 저장소 트리 무변경).

---

## 영역 1 — 커맨드 계약 전체 재실행

### backend (cwd `backend/`, 프로젝트 환경 `.venv` Python 3.13.5)

| Command | 기대(QA 스펙) | 실측 관측 | Exit |
|---|---|---|---|
| `pip install -e ".[dev]"` (`.venv/Scripts/python.exe -m pip`) | exit 0 | exit 0 — 설치 완료(pip 업그레이드 notice만) | 0 |
| `ruff check .` | exit 0 | `All checks passed!` | 0 |
| `ruff format --check .` | exit 0 | `70 files already formatted` | 0 |
| `pytest` (전역) | **409 passed + 4 skipped** | `409 passed, 4 skipped, 1 warning in 16.96s` — **정확 일치** | 0 |

- skip 4건 실측 근거(`pytest -q -rs`): `test_file_scanner.py:179/:199/:216` +
  `test_workspace_paths.py:135` — 전부 "OS refuses symlink creation (Windows without
  developer mode)"(WinError 1314 관례). CI ubuntu에서는 0 skipped 기대와 정합.
- warning 1건은 기존 fastapi/starlette TestClient httpx2 deprecation(무관, §7.2 결정 10 계승).
- **QA 절차 노트(투명성)**: 최초 `pip install`이 전역 Python 3.11(ruff PATH 부재)에서
  실행되어 발견 후 프로젝트 환경 `.venv`(3.13.5)로 재실행했다 — 계약 판정은 venv 실행
  결과 기준. 워커 보고서 전부가 사용한 환경과 동일.

### frontend (cwd `frontend/` — Phase 3 무변경이나 계약 전체성 위해 실행)

| Command | 기대 | 실측 관측 | Exit |
|---|---|---|---|
| `npm ci` | exit 0 | exit 0 — `found 0 vulnerabilities` | 0 |
| `npm run lint` (oxlint) | exit 0 | exit 0 — finding 출력 없음 | 0 |
| `npm test` (vitest run) | **76/76** | `Test Files 6 passed (6) / Tests 76 passed (76)` — **정확 일치** | 0 |
| `npm run build` (vite) | exit 0 | `✓ 144 modules transformed / ✓ built in 128ms` | 0 |

**판정: PASS** — 기대값과 실제값 전 항목 일치.

---

## 영역 2 — 안전 규칙 감사 (AGENTS.md safety + §7.3/§7.4, Phase 3 diff 전수)

Phase 3 diff 범위 실측: `git diff --name-only b916bb1~1..HEAD -- backend/` = 32파일
(소스 17 + 테스트/픽스처 14 + env.py 1), `git diff --stat` = 8,255 insertions / 2 deletions.

| 점검 | 방법 | 실측 결과 |
|---|---|---|
| `shell=True` 0건 | 전 저장소 grep | **실사용 0건** — 매치는 금지 문구 독스트링/문서뿐(runner.py:4, ARCHITECTURE.md:294, AGENTS.md:101, 보고서). 호출부는 `shell=False` 명시(runner.py:148) |
| subprocess confinement | app/ 전체 grep | 실행 지점 2곳: **runner.py:127**(유일한 git 실행 confinement) + **git_history.py:158**(`_utf8_executor` — run_git의 `executor` 주입 세amik로 전달되는 래퍼, 독립 실행 경로 아님). 후자는 P3-3 결정 6/P3-3.1이 공개 기록한 방어 심층( disclosed deviation) — P2-5 QA 발견 6 관례와 동일 분류. **비차단 노트 1** 참조 |
| 토큰/authorization 로깅 0건 | grep + 코드 리뷰 | 로깅 0건 — runner는 `_sanitize_output(stdout, token)` 스크럽(runner.py:161-169), orchestration은 lifecycle id/run_id/status/duration만 로그(analysis_orchestration.py:511-534), 저장소 내용·토큰 미출력(테스트 고정) |
| 토큰 전달 경로 GIT_CONFIG_* 외 0 | runner.py:174-189 리뷰 | `GIT_CONFIG_COUNT/KEY_0/VALUE_0`(`http.extraheader`) env 전용 — argv 무접촉, `.git/config` 무영속, `GIT_TERMINAL_PROMPT=0` fail-fast. git_history는 **token 파라미터 미전달**(grep `token=` 0매칭 — 분석 경로는 로컬 읽기 전용) |
| 경로 안전: 세그먼트 fullmatch | git/paths.py:67 | `_SEGMENT_PATTERN.fullmatch(name)` — `^[A-Za-z0-9._-]+$`, `.`/`..` 거부 |
| 경로 안전: containment realpath | git/paths.py:90-92 | `root.resolve()` + `(root/owner/name).resolve()` + `is_relative_to(root)` |
| 분석 경로 경계 검증 | orchestration.py:206-238 | `resolve_repo_path` 소비, `InvalidSegmentError`/`WorkspacePathError` → fail-closed FAILED(미리 스캔 안 함), 경로 1회 고정(TOCTOU) |
| 상대 POSIX 출력(절대경로 미노출) | scanner/탐지기 grep | 스캐너 전 출력 `relative_posix_path`(scanner.py:313/:322), 탐지기 value 경로는 ScanResult 상대 경로 그대로 소비, symlink 대상 절대경로 미기록(`points_outside` 불리언만 — scanner.py:464) |
| symlink/junction 미추적 | scanner.py:464 + 테스트 실측 | link는 기록+미추적(가리키는 방향 무관). junction 테스트 **2건 실실행 통과**(이 머신에서 privilege 불필요), symlink 3건 skip(1314 관례) — `-k "junction or symlink"` 실측: `2 passed, 3 skipped` |
| 저장소 코드 실행 0 | trap 테스트 존재 grep + 코드 리뷰 | trap 테스트 4파일(test_file_scanner/trap 파일, test_detectors_manifests/setup.py 텍스트 파싱 전용 — 임의 마커 미생성, test_analysis_orchestration, test_git_runner). 스캐너는 바이트만 read, 탐지기는 순수 매칭, git은 읽기 전용 명령만 |
| git 읽기 전용 명령 집합 밖 0 | git_history.py:107-113 + 발급지 grep | `READ_ONLY_COMMANDS` frozenset 5종 = 발급 명령 전수: `rev-parse --verify HEAD` / `rev-parse --is-inside-work-tree`(빈 저장소 변별 보조 — P3-3 결정 4 공개 기록) / `symbolic-ref --short HEAD` / `rev-list --count HEAD` / `log --max-count=20`. fetch/clone/push/pull **0**(analyzers grep), 테스트가 "발급 명령 ⊆ READ_ONLY_COMMANDS" 고정 |
| 네트워크 호출 0(분석 경로) | analyzers grep | requests/urllib/httpx/socket import **0건** — 매칭은 독스트링 언급뿐. git 이력은 로컬 runner만, 스캐너/탐지기는 로컬 파일만 |
| GitHub 쓰기 작업 0(MVP 금지) | github client grep | POST/PUT/PATCH/DELETE·create/update/delete 메서드 **0건** — Phase 1 클라이언트는 읽기 전용 GET |
| 시크릿 스캔(Phase 3 diff) | `git diff b916bb1~1..HEAD -- backend/` 패턴 grep(ghp_/github_pat_/sk-/AKIA/Bearer/api_key/secret/password) | 실 토큰/키 **0건** — 유일한 매칭은 합성 테스트 값 `FAKE_TOKEN = "ghp_test-token-abcdef0123456789"`(태스크가 명시 제외) |

**판정: PASS** — blocking 0건, 비차단 노트 1건(subprocess 2지점 분류 — 아래 Findings).

---

## 영역 3 — Evidence/availability 규율 감사 (§7.4 결정 2/3/6/7)

| 점검 | 방법 | 실측 결과 |
|---|---|---|
| 실패→ABSENT 매핑 0건 | 전 탐지기 availability emit grep + 코드 리뷰 | **0건** — ABSENT는 "스캔 완료 + 미절단 + 매칭 없음"일 때만 emit(ci.py:92-110, documentation.py:73-88, testing.py:96-103, manifests.py:598-606 동일 패턴). 실패/예외/truncated는 전부 UNKNOWN(+errors 기록). 테스트 단정 확인: GitNotFoundError→전체 UNKNOWN ≠ ABSENT(test_git_history), truncated 부재→UNKNOWN+scan_truncated |
| 존재-only 생태계 UNKNOWN + 사유 고정 문구 | manifests.py:64-65/:621 + import 실측 | `ECOSYSTEM_NOT_SUPPORTED_REASON = "ecosystem not in initial support scope"`(모듈 상수, 테스트 고정), 의존성 사실은 매니페스트 PRESENT일 때만 방출, value `{"reason": ...}` — 빈 errors 목록(설계상 UNKNOWN, PARTIALLY_SUCCEEDED 미유발) |
| 빈 저장소 NOT_APPLICABLE | git_history.py:133/:258 + fixture 4 테스트 | 4건 git 사실 전체 NOT_APPLICABLE + `{"reason":"empty_repository"}` — 오류 아님(test_fixture_4 :797-806 단정) |
| detached HEAD 결정론적 기록 | git_history.py:134/:330 | `git.branch` = `{"state":"DETACHED"}` PRESENT — 사실별 격리로 다른 사실 무영향 |
| status 매핑: 설계상 UNKNOWN 미강등 | orchestration.py:386-411 `_collection_error_kinds` | 유입 트리거 = scan.errors / scan.truncated / fact의 recorded errors뿐 — errors 없는 UNKNOWN/NOT_APPLICABLE은 강등하지 않음(독스트링이 판정 기준 명시: "never UNKNOWN present"). fixture 3: run SUCCEEDED + error_summary None 단정 |
| status 매핑: PARTIALLY_SUCCEEDED / FAILED 3경로 | orchestration.py:428-480/:515-528 + 단위 테스트 | FAILED 3경로 = local_path 없음(:221-222)/경계 검증 실패(:226-233)/스캔 루트 오류(:438-444) + 예상 외 예외→rollback+FAILED run(zombie RUNNING 방지, 결정 5). PARTIALLY_SUCCEEDED 3유입(scan errors/truncated 한도/fact errors) — 단위 테스트 18건이 전부 고정 |
| fact 격리(한 탐지기 실패가 다른 사실 무영향) | 전 탐지기 try/except 리뷰 + test_detectors_isolation 14건 | 탐지기는 예외를 던지지 않음(noqa BLE001 6곳 — 각각 UNKNOWN 강등 + 정당한 근거 주석), 탐지기 내부 장애→해당 사실만 UNKNOWN, 전역 매칭 장애→전 사실 UNKNOWN, git은 fact별 격리 |
| 중복 방지(first-wins) | orchestration.py:357-384 `_assemble_facts` | (category, fact_key) seen-set — 먼저 온 fact 승리 + warning 드롭, 단위 테스트 고정 |
| commit_sha: 40-hex 통과분만 run 컬럼 통과 | orchestration.py:169/:241-261 | `_SHA_40_HEX = ^[0-9a-f]{40}$`(git_history.py:103과 동일 패턴 — import 실측 확인), PRESENT+형식 통과만 통과, UNKNOWN/NOT_APPLICABLE/missing→None, PRESENT지만 malformed→방어적 재검사 warning+None(결정 11 nullable flow) |
| 비중(ratio) 미계산 | orchestration.py:264-270 + languages 사실 value | "Ratios are never computed"(독스트링 고정) — languages 사실은 카운트+code_bytes(전체량)만, scanner도 원시 카운트만(languages.py:224 "ratio computation is P3-4's job" → P3-4가 미계산 결정) |

**판정: PASS** — 규율 위반 0건.

---

## 영역 4 — 크로스-phase 일관성 감사

| 점검 | 방법 | 실측 결과 |
|---|---|---|
| P3-4가 P3-1 헬퍼 계약대로 소비 | orchestration.py 리뷰 | create **RUNNING 소스**로 생성(:509 — P3-1 계승 계약 "finish는 RUNNING 소스만 허용" 준수), finish는 terminal status+error_summary(:529), upsert_fact per-call commit(analysis_persistence.py:88/:121/:168/:175 — 4개 commit() 지점 실측, 헬퍼당 per-call) |
| P3-3 탐지기가 P3-2 ScanResult shape를 계약대로 소비 | testing/manifests/ci/documentation 소비 지점 grep | testing.py: `scan.files` 상대 경로 매칭(재스캔 없음), manifests.py:585/:588: `scan.files` + `scan.truncated`, ci/documentation: `scan.truncated`→UNKNOWN 강등 — 상대 POSIX·truncated 플래그 계약 전부 소비 |
| git_history가 P2-1 runner 공개 API + UTF-8 수정본 소비 | git_history.py:169-172 리뷰 | `run_git(args, cwd=repo_path, timeout=GIT_HISTORY_TIMEOUT_SECONDS, executor=_utf8_executor)` — 공개 API(`run_git`)만 소비, cwd=repo_path·timeout 30 명시 전달·token 미전달, `_utf8_executor`는 runner 수정 후 동일 값 덮어쓰기 멱등 경로(P3-3.1 보고서와 일치), 읽기 전용 명령만 |
| alembic head 체인 연속성 | 마이그레이션 파일 + import/current 실측 | `2fa00e246106_create_analysis_tables.py`: revision=`2fa00e246106`, down_revision=`28f5a548b0c3` — 체인 연속 |
| `alembic current`/`upgrade head` 로컬 실 DB round trip | 실측 | `alembic current` = `2fa00e246106 (head)`(upgrade 전), `upgrade head` exit 0(no-op — 이미 head), `alembic current` 재확인 = `2fa00e246106 (head)`, `alembic heads` = 단일 head |
| runner UTF-8 픽스가 P2-3 클론 경로에 역행하지 않음 | diff + 스위트 실측 | `test_git_runner.py` 변경 = **+80/−0 append-only**(삭제 라인 grep 카운트 0 — 기존 19건 무수정), 전역 스위트 409 passed에 P2 테스트 전부 포함(test_git_runner 22건·test_repository_clone_service 39건·test_workspace_paths 67건 통과 실측 — pytest 출력 행 확인) |

**판정: PASS** — 계약 소비 일관성 위반 0건.

---

## 영역 5 — 문서 대조 (P3-5 산출물, ef8b74e)

### 상수 6건 + 권위 행 번호 (코드 vs 문서 독립 대조)

| 문서 §10 행 번호 인용 | 코드 실측(grep/import) | 일치 |
|---|---|---|
| `MAX_FILES` 10,000 @ scanner.py:43 | :43 `MAX_FILES: Final = 10_000`, import 실측 10000 | ✓ |
| `MAX_CONTENT_BYTES` 1 MiB @ scanner.py:48 | :48 `1 * 1024 * 1024`, import 실측 1048576 | ✓ |
| `NUL_SNIFF_BYTES` 8 KiB @ scanner.py:51 | :51 `8 * 1024`, import 실측 8192 | ✓ |
| `MAX_DEPENDENCIES_LISTED` 500 @ manifests.py:62 | :62 `= 500`, import 실측 | ✓ |
| `GIT_RECENT_COMMITS_LIMIT` 20 @ git_history.py:90 | :90 `= 20`, import 실측 | ✓ |
| `GIT_HISTORY_TIMEOUT_SECONDS` 30 @ git_history.py:87 | :87 `= 30`, import 실측 | ✓ |
| (`_SHA_40_HEX` @ git_history.py:103 인용) | :103 `re.compile(r"^[0-9a-f]{40}$")` | ✓ |
| (runner UTF-8 kwargs @ runner.py:146-147 인용) | :146 `encoding="utf-8"`, :147 `errors="replace"` (sed 실측) | ✓ |

### 카운트 4건 (import 실측 대조)

- 제외 디렉토리 **16종**: `EXCLUDED_DIR_NAMES` import 실측 = 16(.git~htmlcov 전체 열거 확인) — 문서 "제외 16종" ✓
- 언어 매핑 **19종**: `LANGUAGE_BY_EXTENSION` import 실측 = 19 — 문서 "매핑 19종" ✓
- Manifest **11종**: `MANIFEST_DEFINITIONS` import 실측 = 11(baseline 4 + 존재-only 7 — 문서 목록과 항목명 대조: go.mod/Cargo.toml/pom.xml/build.gradle(.kts)/Gemfile/composer.json/*.csproj) ✓
- category **9종 중 6종 사용**: `FACT_CATEGORIES` import 실측 = 9(ci/dependencies/documentation/git/languages/manifest/size/structure/testing), 탐지기 사용 6종(manifest/dependencies/documentation/testing/ci/git) + orchestration 3종(structure/languages/size) — 문서 서술과 일치 ✓
- 부가: `RUN_STATUSES` 5종 부분집합(CANCELLED 미포함), `ANALYZER_VERSION="1.0.0"`, `EVALUATION_SCHEMA_VERSION="1"` — §7.4 결정 6/8 정합 ✓

### 커밋 해시 5건 + 행 번호

- `git log --oneline`: b916bb1(P3-1)/300fcb1(P3-2)/070a58a(P3-3)/c69c677(P3-3.1)/3ad28b7(P3-4) — 대조표 5행의 task ID·해지와 1:1 일치 ✓
- `docs/DEVELOPMENT_PLAN.md`:102-105 원문 대조: :102 "최소 5개 실제 또는 Fixture 저장소 분석" / :103 "원본 파일 및 Git 정보와 결과 대조" / :104 "`UNKNOWN`과 `ABSENT` 구분" / :105 "대용량·특수 파일로 인한 실패 처리" / :106 "단위 테스트 및 통합 테스트 통과" — 문서 §10의 매핑 블록(:516-520)과 도입부 참조(:407 ":102-105는 fixture 요약, :106은 테스트 전략")가 원문과 정확 일치 ✓

### 인용 대조표 + pure insertion

- 대조표 행 수: `grep -c '^|'` = 24 = 헤더 1 + 구분행 1 + **콘텐츠 22행** — "17→22행(+5)" 주장 일치 ✓. 신규 5행(P3-1~P3-4 + P3-3.1)이 P2-3 행 뒤·인프라 행(ci.yml) 앞에 삽입(시간순 관례), 기존 17행 내용 무변동(행 전문 대조) ✓
- pure insertion: `git show ef8b74e --stat` = DEVELOPMENT.md **+154/−0**(+보고서 120), `git diff --unified=0` 삭제 라인 카운트 **0** ✓
- 헤더 구조: H2 현재 **11** vs ef8b74e~1 **10**(grep -c 실측) — "+1 신규 절 헤더" 주장 일치 ✓

### 오염 스캔 (UTF-8 명시 디코드 — cp949 오탐 교훈 적용)

스크립트: added 154행 + 보고서 6건 + 소스 16파일 + 테스트 14파일 전수, 문자 분류(ASCII/Hangul/CJK한자/가나/키릴/fullwidth/기호):

- **§10 added 154행: CLEAN** — Hangul + ASCII + 허용 기호만(한자/가나/키릴 **0건**)
- **보고서 6건**: 한자/가나/키릴 **0건**. 단 4건에서 문서 6기호 규칙 밖 수학 기호 관측: `−`(U+2212, 3건), `↔`(1), `≤`(4), `⊆`(1) — P3-5의 엄격 기호 규칙은 §10 문서 행 targeting이었고, 보고서는 Orca 상태 산출물(기술 기호는 본문 내용) → 오염 기준(한자/가나/키릴 혼입) 위반 아님. **비차단 노트 2** 참조
- **소스 16파일 + 테스트 14파일**: 한자/가나/키릴 **0건**. 소스 내 Hangul은 한국어 태스크 스펙 인용 5곳뿐(documentation.py:5 "대소문자 무시 변형", testing.py:59 "샘플 경로 최대 20", orchestration.py:12/:21/:391 "§실행 수명주기"/"§Status 매핑") — 정당한 Hangul 스크립트 사용, 혼입 아님. 테스트 내 Hangul은 UTF-8 왕복 픽스처(의도)

**판정: PASS** — 수치 조작 0건, 오염 0건(기준: 한자/가나/키릴 혼입).

---

## 영역 6 — 완료 조건 판정 (DEVELOPMENT_PLAN :101-106)

| 행 | 완료 조건 | 판정 | 독립 근거(실측) |
|---|---|---|---|
| :102 | 최소 5개 실제 또는 Fixture 저장소 분석 | **충족** | fixture 통합 테스트 5건 존재·통과(`test_fixture_1_python_baseline_full` ~ `test_fixture_5_large_and_special_files`, test_analysis_orchestration.py:640-843) — tmp_path 합성 트리 + 실 git 로컬 저장소, `pytest tests/test_analysis_orchestration.py -q` 독립 재실행 `23 passed in 5.32s` |
| :103 | 원본 파일 및 Git 정보와 결과 대조 | **충족** | ground truth 정확 대조 단정 확인: 의존성 리터럴 일치, requirements 주석 제거 카운트, 한국어 커밋 제목 왕복 `"초기 커밋 가나다"`(:694), 경로·카운트 정확 일치(:825-843) — fixture 1/5 테스트 원문 실측 |
| :104 | `UNKNOWN`과 `ABSENT` 구분 | **충족** | fixture 3 공존 단정(:780-784 — dependencies.go UNKNOWN + testing.files ABSENT 한 run 내 공존·명백히 구분) + 영역 3 코드 규율 감사(실패→ABSENT 0건) |
| :105 | 대용량·특수 파일로 인한 실패 처리 | **충족** | fixture 5(>1MiB big.txt 통계 전용, NUL payload.dat 이진, 한글.txt 유니코드, 중첩 깊이 — oversized_count==1/binary_count==1/경로 보존 단정 :823-843) + 한도 테스트 `test_analysis_limits.py`(상수 고정/절단 경계/1MiB 경계) 스위트 통과 |
| :106 | 단위 테스트 및 통합 테스트 통과 | **충족** | 전역 스위트 독립 재실행: `409 passed, 4 skipped` exit 0(skip 4건 = symlink 1314 관례 — CI ubuntu 0 skipped 정합), frontend 76/76 |

---

## Findings

### Blocking — 0건

없음. Phase 3 체크포인트 진행 저해 사항 관측 안 됨.

### Non-blocking (이월 기록)

1. **subprocess 실행 지점 2곳 분류** (`git_history.py:158`): `_utf8_executor`는 run_git의
   `executor` 주입 지점을 통해 전달되는 UTF-8 디코드 래퍼로 독립 실행 경로가 아니지만,
   문자 그대로는 runner.py:127 외 두 번째 `subprocess.run` 호출 지점이다. P3-3 결정 6/P3-3.1이
   공개 기록한 방어 심층(런치 수정 후 멱등 오버라이드)이고 P2-5 QA 발견 6(subprocess 키워드
   범위 수락 관례)와 동일 분류 — settlement 이력과 정합하므로 위반 아님. 장래 정리 여부(우회
   제거 가능 시점)는 Coordinator 판단 이월사항.
2. **보고서 4건의 수학 기호** (`−`/`↔`/`≤`/`⊆`): P3-5의 6기호 엄격 규칙은 §10 문서 행 기준이었고
   보고서는 상태 산출물이라 오염 기준(한자/가나/키릴 0건) 위반 아님 — 기록만 남기고 이월(규칙
   대상 범위 명확화가 필요하면 Coordinator 판단).
3. **QA 절차 노트**: 최초 pip install이 전역 Python에서 실행되어 venv 재실행으로 교정(영역 1
   참조) — 결과 판정 영향 없음, 투명성 기록.
4. **기존 계승 한도(신규 아님, 문서화 확인)**: local_path vs full_name divergence(P3-4 결정 2),
   read_failed 가시성 공백, other_extensions/content_excluded_counts 미영속화, 프로덕션 FK
   PRAGMA 공백(P3-1), SHA-256 저장소 head UNKNOWN(P3-3), setup.py 텍스트 파싱 휴리스틱, 빈
   테스트 디렉토리 가시성, *.spec.js 의도적 배제, TOCTOU 스냅샷(경로 고정으로 완화),
   httpx2 warning — 전부 보고서/STATE에 기록된 이월 항목으로 확인했으며 본 QA에서 신규
   발견 아님.

---

## Verdict

# **APPROVED**

Phase 3 전체(커밋 5건 + 문서 1건)가 독립 검증에서 전부 통과했다: 커맨드 계약 8종 exit 0
(409+4 / 76/76 기대값 정확 일치), 안전 규칙 위반 0, Evidence/availability 규율 위반 0,
크로스-phase 계약 일관성 위반 0, 문서 수치 조작 0·오염 0, 완료 조건 :102-106 전부 충족.
blocking finding 0건 — Phase 3 체크포인트(오너 보고서 + push + CI 관측) 진행 권장.
non-blocking 4건은 이월 기록으로 본 보고서에 남긴다.

## Risks and limitations

- 본 QA는 **정적 감사 + 테스트 재실행** 기반이다 — 프로덕션 동시 부하, 장시간 실행, 비-Windows
  플랫폼(CI ubuntu는 스펙이 별도 관측 범위)은 관측하지 않았다. symlink 테스트 4건은 이 머신에서
  skip(1314 관례)이라 CI ubuntu 실실행이 최종 확인 경로이다.
- 오염 스캔의 "혼입" 판정 기준은 P3-5 관례(한자/가나/키릴 0건)를 따랐다 — 문서 기호 규칙(6종)와
  보고서 기호 관측의 관계는 비차단 노트 2에 기록했다.
- alembic round trip은 로컬 실 DB에서 `current`/`upgrade head`/`heads`를 실측했다(no-op
  upgrade — 이미 head 상태). downgrade 재실행은 P3-1 보고서 증거(가역성 검증 완료)를 인용했다
  (로컬 DB 재상태 변경 폭을 최소화하기 위해 QA에서는 읽기 방향의 실측만 수행).

## Remaining work

- Coordinator: Phase 3 체크포인트 — 오너 보고서, push, CI 관측(symlink 테스트 ubuntu 실실행
  포함). 본 QA 보고서 commit은 Coordinator 범위(워커 commit/push 금지).
- 비차단 노트 1/2의 장래 정리 판단(Coordinator 이월 기록).