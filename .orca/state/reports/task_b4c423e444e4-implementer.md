# Phase 2-4: Phase 2 문서화 (DEVELOPMENT.md §9 + README) — Implementer Report

- Task ID: task_b4c423e444e4
- Dispatch ID: ctx_086d78fdbfd7
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

`docs/DEVELOPMENT.md`에 §9 "로컬 저장소 매니저 (Phase 2)" 절을 신규 삽입했다(§8 끝–§인용 출처
사이 — 기존 §1–§8 무변경, git diff는 순수 삽입: 삭제 0행/추가 151행). §9은 태스크 지정 12개
사실 그룹을 전부 다룬다: 개요(선택 저장소만 clone/update — DEVELOPMENT_PLAN Phase 2 목표 +
ARCHITECTURE §5 "단계별 책임" 인용), Workspace 레이아웃(`workspace/<owner>/<name>` +
gitignore + 서비스 디렉토리 생성 + D5 루트 해석), 클론 엔드포인트 계약(1–100/422/응답
shape/부분 실패 200/알 수 없는 id NOT_FOUND + curl 예시), 오류 코드 표(10종 enum + retryable +
whitelist 분류 방식과 AUTH_FAILED 우선 근거 — D2), clone vs update 분기(결정 5 + D6),
인증 태세(GIT_CONFIG_* 주입·스크러빙·사전 검사·익명 PUBLIC), 경로 안전(fullmatch 근거·
realpath 포함·clone_url 미신뢰), timeout 상수(300s/120s), UI 동작(P2-2 보고서), 엣지
케이스(P2-3 acceptance), 테스트 전략(테스트 파일명 인용), 알 수 있는 한계(보고서 Risks 3건).
§인용 출처 표에 P2-1/P2-2/P2-3 보고서 3행을 추가했다(P1-4 행 다음, 보고서 시간순 관례 —
기존 9행 보존). README §개발 퀵스타트 항목 7 끝에 항목 8을 1건 추가했다(기존 헤더 22건·
항목 1–7 번호/본문 불변). 문서 속 모든 사실은 아래 인용 대조표의 출처 원문이다 — 지어낸
사실 없음, 시크릿 값 없음. commit/push는 하지 않았다(태스크 금지 — Coordinator 수행 범위).

**문서 불일치 기록(수정 없음)**: 태스크 지시문은 "ARCHITECTURE §7 Local Repository Manager
책임"이라 했으나, 해당 책임 원문("사용자가 선택한 저장소만 관리 Workspace에 Clone 또는
업데이트합니다. 경로 검증, 중복 Clone 방지, 실패 복구를 담당합니다")은
`docs/ARCHITECTURE.md` §5 "분석 파이프라인 → 단계별 책임"(line 170-172)에 있고 §7은
"분석 버전 및 재현성"이다. §9은 실제 위치인 §5를 인용하도록 작성했고 ARCHITECTURE.md는
무접촉이다("문서 불일치 발견 시 임의 수정 금지 — 보고서에 기록" 규칙 준수).

## Files

- `docs/DEVELOPMENT.md`: 수정 — §9 신규(+149행, §8 끝–§인용 출처 사이 삽입; 도입부는
  §8 문체 미러 — 전제·출처 인용 단락, 볼드 리드, 표, sh 코드 예시) + §인용 출처 표에
  P2-1/P2-2/P2-3 행 3건 추가(P1-4 행 다음, P1-5가 적용한 보고서 시간순 관례). 기존
  행·절 무변경(diff 대조: 삭제 0행).
- `README.md`: 수정 — §개발 퀵스타트 항목 8 추가(+2행: 1건이 2물리행 — 항목 4/6/7의 wrap
  관례와 동일, 항목 7과 같은 "버튼 또는 `POST ...` — §N 참조" 구조 미러). 다른 영역
  무변경(헤더 22건 불변).
- `.orca/state/reports/task_b4c423e444e4-implementer.md`: 본 보고서.

## Verification

All checks executed this session; results are observed, not asserted.

| Command/check | Result | Evidence |
|---|---|---|
| 인용 대조 (문서 속 사실 ↔ 출처 원문) | PASS | 아래 대조표 45행 — 전 건을 이번 세션에 읽은 소스(코드 파일:줄, 보고서 경로, 결정 문서)로 대조 |
| 오염 스캔 (한글 본문 내 비한글 문자) | PASS | py 스크립트로 시릴(0400-04FF)·태국어(0E00-0E7F)·CJK radicals(2E80-2EFF)·CJK 구두점(3000-303F)·가나(3040-30FF)·자모 호환(3130-318F)·CJK 한자(3400-4DBF/4E00-9FFF/F900-FAFF)·한자 호환 forms(FE30-FE4F)·전각문자(FF00-FFEF) 범위 스캔 — `docs/DEVELOPMENT.md`·`README.md` BOTH CLEAN(0건) |
| diff 순수 삽입 검증 | PASS | `git diff`: 삭제 0행, 추가 151행(README +2, DEVELOPMENT.md +149) — hunks `@@ -72,6 +72,8 @@`(README), `@@ -252,6 +252,151 @@` + `@@ -267,6 +412,9 @@`(DEVELOPMENT.md); 기존 §8 이하 내용·기존 README 항목·표 행 수정/삭제 0건 |
| 헤더 보존 | PASS | `grep "^## "` — DEVELOPMENT.md §1–§9 연속 + §인용 출처(문서 끝), `###` 0건(기존 볼드 리드 관례 보존); README 헤더 카운트(`^#{1,3} `) = 22(변경 전과 동일) |
| 줄끝 일관성 | PASS | DEVELOPMENT.md 전체 LF(420행 — 기존 상태), README 전체 CRLF(303행 = 기존 301 + 신규 2) — 혼재 0건(py 바이트 실측) |
| §9 참조 유효성 | PASS | README 항목 8의 "`docs/DEVELOPMENT.md` §9 참조" → `## 9. 로컬 저장소 매니저 (Phase 2)` 존재(line 255) |
| git status 소유 범위 | PASS | `M README.md`, `M docs/DEVELOPMENT.md` + 본 보고서(untracked)뿐 — `backend/**`, `frontend/**`, docs 나머지, `.env*`, 설정 파일, STATE 무변경 |
| 시크릿 미포함 | PASS | 추가행 secret 패턴 스캔(ghp_/github_pat_/AKIA/BEGIN KEY/Bearer+장문자열): 0건 — §9의 `Authorization: Bearer <token>`은 runner.py:179의 env 포맷 서술(플레이스홀더)뿐 실제/가짜 토큰 값 0건 |
| 인용 출처 표 행 수 | PASS | 보고서 행 9→12(P2-1/P2-2/P2-3 3행 추가, P1-4 행 다음) — 기존 행·열 구조 불변 |
| 줄번호 인용 스폿체크 | PASS | runner.py:41-42(상수)/146-155(timeout)/165-180(_build_env), paths.py:23-28/88-94/97-109, repository_clone.py:161-166(분류 규칙)/284-311(clone·update)/381-390(토큰 사전 검사), schemas/repositories.py:21-34/122-134, .gitignore:41(`workspace/`), .env.example:8(`REPOSITORY_WORKSPACE=./workspace`), test_repositories_api.py:42(TestClient import) 전부 이번 세션 소스 읽기로 일치 확인 |
| commit/push | NOT RUN | 태스크 금지 — 변경은 작업 트리에 남겨 Coordinator 수행 |

### 인용 대조표 (문서 속 사실 ↔ 출처)

| # | 문서 속 사실 (위치) | 출처 원문 |
|---|---|---|
| 1 | 전제: §2–§3 부트스트랩 완료(백엔드 8000/프론트 5173) | 기존 DEVELOPMENT.md §2 항목 6·§3 항목 3(불변 인용) + §8 도입부 동일 관행 |
| 2 | §8 동기화로 목록 수집 필요; 요청 id가 없으면 항목별 `NOT_FOUND` | §7.3 오류 enum 문단("unknown repository ids become per-item `FAILED`/`NOT_FOUND` (no request-level 404)") + repository_clone.py:327-330(조회 실패 → NOT_FOUND) |
| 3 | ARCHITECTURE §5 "단계별 책임" Local Repository Manager 책임 인용구 | docs/ARCHITECTURE.md:170-172 원문(줄바꿈 붙여쓰기만) — §7 아님(위 불일치 기록 참조) |
| 4 | §7.3 = Phase 2 통합 결정(2026-12-27) | docs/PROJECT_CONTEXT.md:112-114 헤더 원문 |
| 5 | 개요: 선택한 저장소만 전용 Workspace에 clone/update | DEVELOPMENT_PLAN.md:60-63("## Phase 2 — Local Repository Manager / ### 목표 / 선택된 저장소만 전용 Workspace에 Clone 또는 업데이트합니다") 원문 인용 |
| 6 | 동기식 배치 요청 범위 실행, §7.2 결정 3과 동일 선례 | §7.3 결정 1("synchronous batch request-scoped ... same precedent as §7.2 decision 3") |
| 7 | ARCHITECTURE §8 작업 상태 machinery(PENDING/RUNNING/SUCCEEDED)는 Phase 3 이연 | §7.3 결정 1 + ARCHITECTURE.md:240-250(§8 작업 상태 목록 원문) |
| 8 | Phase 2 "진행 상태 및 오류 저장"(작업 5)은 local_path 영속화 + 항목별 오류 분류로 충족 | §7.3 결정 1("Phase 2 task 5 ('store progress state and errors') is fulfilled by persisting `local_path` ... plus per-item error classification") + DEVELOPMENT_PLAN.md:70("5. 진행 상태 및 오류 저장") |
| 9 | `workspace/<owner>/<name>` — GitHub 구조 미러, owner 간 충돌 회피 | §7.3 결정 2("mirrors GitHub structure and avoids cross-owner collisions") |
| 10 | `workspace/`는 gitignore 대상 | .gitignore:41 = `workspace/`(실측) + 기존 §2 항목 2 |
| 11 | 기본값 `REPOSITORY_WORKSPACE=./workspace` | .env.example:8(실측) + config.py:29(동일 기본값) |
| 12 | 디렉토리 생성은 클론 서비스 owns: clone 시 `workspace/<owner>`까지 서비스 생성, 저장소 디렉토리는 git clone이 생성 | repository_clone.py:285(`target.parent.mkdir(parents=True, exist_ok=True)`) + paths.py:16-17("Directory creation and clone orchestration are P2-3 scope")·81-82("no directory is created") |
| 13 | 상대 경로는 저장소 루트 기준 해석(프로세스 cwd 무관) | P2-3 보고서 D5("relative paths anchor to the repository root — same convention as the SQLite URL resolution") + repository_clone.py:105-107,194-199 |
| 14 | `local_path`는 성공 시 워크스페이스 상대 POSIX `owner/name`로 저장, 사용 시마다 재검증 | §7.3 결정 6 + schemas docstring:32-33 + repository_clone.py:393(`local_path = f"{owner}/{name}"`),49-53 |
| 15 | body `{"repository_ids": [...]}` — 요청당 1–100 id | §7.3 결정 1("1–100 ids per request") + schemas/repositories.py:23,75-76,132-134 |
| 16 | 빈 배열·100 초과·잘못된 uuid → 422(pydantic min_length/max_length) | schemas/repositories.py:122-134 docstring("fail with FastAPI's standard 422") + P2-3 acceptance(422 테스트) |
| 17 | 200 shape `{"results","succeeded","failed"}` + 항목별 repository_id/status/operation/local_path/error | schemas/repositories.py:21-34 계약 docstring + CloneItemResult:151-165 |
| 18 | 부분 실패 200 시맨틱; 알 수 없는 id는 항목별 NOT_FOUND(요청 수준 404 없음) | §7.3 오류 enum 문단 + schemas docstring:30-31 + repository_clone.py:328-330 |
| 19 | `local_path`는 성공 시에만 설정, 실패 항목은 항상 null | schemas docstring:32-33("set on success only; failed items always carry null") + repository_clone.py:233-242 |
| 20 | 동기식 — 요청이 배칭 완료까지 차단 | §7.3 결정 1 + repository_clone.py:462-472(run_clone_batch 순차 루프) + §8 동기화 유의 관행 미러 |
| 21 | curl 예시(URL·메서드·content-type·body) | §8 sync curl 예시 관행 + body shape: frontend/src/api/repositories.ts:235-241(`cloneRepositories` — POST + `{"repository_ids"}` JSON) |
| 22 | `local_path` non-null + 디렉토리 존재 → update, 그 외 clone | §7.3 결정 5 + repository_clone.py:358-360(`"update" if row.local_path is not None and target.is_dir() else "clone"`) |
| 23 | update = `git fetch --prune origin` → `git merge --ff-only origin/<default_branch>`(둘 다 FETCH_TIMEOUT_SECONDS) | repository_clone.py:295-310 + §7.3 결정 5 |
| 24 | clone = `git clone <구성 URL> <target>`(CLONE_TIMEOUT_SECONDS) | repository_clone.py:284-292 + §7.3 결정 7 |
| 25 | local_path는 "이전에 클론함" 플래그, 디렉토리는 현재 full_name 세그먼트에서 파생 — rename 시 새 owner/name로 라우팅 | P2-3 보고서 D6 + repository_clone.py:49-53 docstring |
| 26 | 중복 클론 방지 두 번째 방어선 = git 자체의 기존 디렉토리 거부(DIRECTORY_NOT_EMPTY) | §7.3 결정 5("Git's own existing-directory rejection") + repository_clone.py:133-136 주석("second defense after the service's own routing") |
| 27 | 오류 코드 10종 enum | §7.3 오류 enum 문단 + schemas CloneErrorCodeLiteral:58-69(10개 실측) |
| 28 | retryable: NETWORK/TIMEOUT/AUTH_FAILED true, 나머지 false | §7.3 결정 8 + repository_clone.py:126-127(`_RETRYABLE_CODES`) |
| 29 | 토큰 미설정 사전 검사 변형도 AUTH_FAILED retryable true | P2-3 보고서 D3 + repository_clone.py:35-39 docstring |
| 30 | 분류: whitelist 대소문자 무시, 순서 DIRECTORY_NOT_EMPTY→AUTH_FAILED→NETWORK→MERGE_DIVERGED, 미매칭 UNKNOWN | P2-3 보고서 D2 + repository_clone.py:27-34 docstring,161-166(`_CLASSIFICATION_RULES`),213-219(`lowered = stderr.lower()`) |
| 31 | AUTH_FAILED 우선 근거: git이 HTTP 403을 "unable to access ... returned error: 403"로 감쌈 → NETWORK-first면 패턴 삼킴 | P2-3 보고서 D2 원문 + repository_clone.py:29-34,137-144 |
| 32 | message = 스크러빙된 stderr 첫 줄 요약(200자 cap + "...") 또는 코드별 고정 메시지; 원문 전체 에코 없음 | P2-3 보고서 D4 + repository_clone.py:40-44,168-191,202-210 |
| 33 | 표 각 행 발생 경로(NOT_FOUND 알 수 없는 id / AUTH_FAILED 사전 검사+403 계열 / GIT_NOT_FOUND GitNotFoundError 매핑 / TIMEOUT kill / NETWORK DNS·연결·전송 / PATH_CONFLICT WorkspacePathError / DIRECTORY_NOT_EMPTY 기존 비어있지 않은 디렉토리 / MERGE_DIVERGED ff-only 불가 / INVALID_NAME 세그먼트 검증 / UNKNOWN whitelist 외+예상 외 예외 로그·rollback) | repository_clone.py:132-166(패턴 상수),327-347,353-356,371-377,405-413,425-440 + P2-1 보고서(GitNotFoundError→GIT_NOT_FOUND 매핑) + §7.3 결정 2/8 |
| 34 | PRIVATE만 토큰 사용; GIT_CONFIG_COUNT/KEY_0(http.extraheader)/VALUE_0 env로만 주입, 토큰 요청 시에만 설정 | §7.3 결정 4 + runner.py:165-180(`_build_env`) |
| 35 | argv(프로세스 목록 노출)·.git/config·로그 금지 | §7.3 결정 4("never in argv (visible in process listings), never persisted into `.git/config`, never logged") + runner.py:10-14 docstring |
| 36 | GIT_TERMINAL_PROMPT=0 항상 설정(credential prompt 없이 fail-fast) | §7.3 결정 4 + runner.py:174-175 |
| 37 | 출력 스크러빙(토큰→`***`) 후 64KiB truncation, 스크러빙 우선(경계 걸침 토큰 완전 치환) | runner.py:192-210 + P2-1 보고서 결정 #3(순서 계약) |
| 38 | 토큰 공백 → subprocess 없는 항목별 AUTH_FAILED 사전 검사("GITHUB_TOKEN is not configured", P1-2 커넥터 관행) | §7.3 결정 4 + repository_clone.py:177-178(주석 "P1-2 connector convention"),381-390 + P2-3 acceptance("zero subprocess calls") |
| 39 | PUBLIC 익명 — 토큰 설정되어 있어도 token=None | §7.3 결정 4("PUBLIC clones run anonymously") + P2-3 acceptance + repository_clone.py:381-383(PRIVATE 조건부) |
| 40 | 세그먼트 `^[A-Za-z0-9._-]+$`; 빈값·`.`/`..` 거부, 셸 메타문자·슬래시·NUL·제어문자·비ASCII 문자집합 하나로 거부 | §7.3 결정 2 + paths.py:23-28,51-69 + P2-1 acceptance(safe 8 + reject 37케이스) |
| 41 | fullmatch 구현 근거(Python `$`는 trailing newline 직전 매치 — `"repo\n"` 통과 구멍) | P2-1 보고서 결정 #2 + paths.py:23-27 주석 원문 |
| 42 | resolve_repo_path: Path.resolve(symlink 추적) realpath 포함 검사 — traversal·symlink escape 방어(ARCHITECTURE §10) | paths.py:72-94(`is_relative_to`) + §7.3 결정 2 + ARCHITECTURE.md:284+(§10) |
| 43 | clone URL은 검증 세그먼트에서만 구성(`https://github.com/<owner>/<name>.git`), API clone_url 미신뢰 | §7.3 결정 3 + paths.py:97-109 + P2-3 acceptance("hostile `clone_url` fixture") |
| 44 | timeout 상수: clone 300s / fetch·merge 120s, 모듈 상수(설정 키 미추가); timeout 시 kill → timed_out=True·exit_code=None·항목별 TIMEOUT | §7.3 결정 7 + runner.py:39-42,146-155 + repository_clone.py:405-410 |
| 45 | UI: 클론 버튼(선택 비어 있으면 비활성; "클론 중…" + disabled, 동기화 버튼 관례 미러) / "클론됨" 배지+local_path / 실패 message+"재시도 가능" 배지(retryable) / 이력 없으면 em dash | P2-2 보고서 Summary·Files(`LocalStatusCell` — "클론됨 badge + path; failure message + 재시도 가능 badge; em dash when absent")·acceptance |
| 46 | "실패 재시도"는 실패 id만 재호출(멱등 엔드포인트, 자동 재시도 큐 없음) | P2-2 보고서 Summary(`failedIdsOf`) + §7.3 결정 8("Retry = the user re-triggers the same idempotent endpoint ... No automatic retry queue") |
| 47 | 요약 `클론 성공 N · 실패 N`; 요청 수준 실패는 "다시 시도"(P1-4 패턴) | P2-2 보고서 Summary(`formatCloneSummary`, "request-level error state with '다시 시도' (P1-4 pattern)") |
| 48 | 클론 상태는 페이지 수명주기 클라이언트 상태 — 영속화 없음(localStorage 등 일절 없음) | §7.3 결정 9 + P2-2 보고서 Summary·Verification("grep: only comment mentions, no storage API") |
| 49 | GET /repositories 계약(필드 16종) 불변, 클론 후 목록 쿼리 invalidation 없음 | §7.3 결정 11 + P2-2 보고서 Summary("the list query is not invalidated after clone") |
| 50 | 엣지: default_branch null/empty → fetch-only update SUCCEEDED; 빈 저장소 clone → SUCCEEDED; 분기 merge --ff-only → MERGE_DIVERGED(실 git 통합 검증) | P2-3 acceptance("Pinned edge cases") + repository_clone.py:280-282,303-304 + P2-3 Files(실 git 통합 3건: roundtrip·빈 저장소·분류 merge) |
| 51 | 테스트: test_git_runner.py(executor 주입 단위) / test_workspace_paths.py(parametrized 73케이스) / test_repository_clone_service.py(runner 주입, 사전 검사 0-subprocess) | P2-1 Files·acceptance("테스트 함수 8개, parametrized 포함 73케이스") + P2-3 Files·acceptance("zero-subprocess assertions")·D10 |
| 52 | 실 git 로컬 픽스처 통합: tmp_path 합성 저장소, 네트워크 0·토큰 0, clone→fetch→ff-only merge roundtrip·중복 클론 방지 | P2-1 Verification("tmp_path 합성 픽스처, 네트워크 0/토큰 0/저장소 코드 실행 0") + P2-3 acceptance·Files + test 파일은 `tmp_path` 사용(test_repository_clone_service.py:98, test_repositories_api.py:625 실측) |
| 53 | 실 git 통합이 잡아낸 spawn 버그 수정 사례(WinError 2) | P2-1 보고서 Summary("실 git 통합 테스트가 잡아낸 설계 결함(수정 완료)") |
| 54 | API 레이어 TestClient: test_repositories_api.py(계약 shape·422·부분 실패 200·사전 검사) | test_repositories_api.py:42(`from fastapi.testclient import TestClient`),213-214(실측) + P2-3 Files(+7 clone tests 목록) |
| 55 | 프론트 단위 테스트(P2-2 보고서 Files 5파일) | P2-2 보고서 Files(tests 행 — api/repositories.test.ts, hooks/useRepositories.test.ts, pages/repositoriesHelpers.test.ts, pages/RepositoriesView.test.tsx, pages/RepositoriesPage.test.tsx) |
| 56 | symlink escape 테스트는 이 OS에서 skip(WinError 1314 — 스펙 허용 경로) | P2-1 보고서 Summary·Verification("WinError 1314 실측(이 OS symlink 생성 거부) — 스펙 허용 경로") |
| 57 | 한계 1: 실 GitHub clone/update 미실행(네트워크 금지) — 실계정 검증은 토큰 설정 후 사용자 측 | P2-3 Risks #3 원문("Real GitHub clone/update was not exercised (network prohibited by the task) ... A real-account run remains user-side, mirroring the P1 token posture") |
| 58 | 한계 2: 동시성 잠금 없음 — MVP 허용, git 디렉토리 거부 두 번째 방어선(§7.3 이월) | P2-3 Risks #2 + §7.3 결정 5("locking remains a carryover") |
| 59 | 한계 3: stderr whitelist 분류 오탐 가능(예: 저장소 이름에 "403"/"conflict" 포함) — MVP 허용, QA 플래그 | P2-3 Risks #1 원문 |
| 60 | README 항목 8(Phase 2 1줄 요약) | §9 사실의 요약 + 항목 7 구조 미러(P1-5 보고서: 항목 7 추가 관행 — "버튼 또는 `POST ...` — §N 참조") |
| 61 | 인용 출처 표 3행(P2-1/P2-2/P2-3) | 태스크 지시("기존 표에 P2-1/P2-2/P2-3 보고서 3행 추가") + P1-5 시간순 관례(기존 9행 불변) |

README 항목 8과 §인용 출처 표 행은 위 대조표 60–61행이 커버한다.

## Acceptance criteria

- [x] §9 신규 섹션 — 태스크 지정 사실 그룹 전부 수록(개요·Workspace 레이아웃·엔드포인트
  계약·오류 코드 표·clone/update 분기·인증 태세·경로 안전·timeout·UI 동작·엣지 케이스·
  테스트 전략·한계) — §8 문체·구조 미러(도입 출처 단락, 볼드 리드, 표, sh 예시, 인라인
  인용)
- [x] 인용 전용 — 문서 속 모든 사실이 Source(파일:줄 또는 보고서 경로)로 인용 가능; 대조표
  61행 전 건 대조 완료, 지어낸 사실 0건
- [x] README 퀵스타트 항목 8 추가 — 기존 항목 1–7 번호/본문 무변경(diff 삭제 0행), 헤더
  22건 불변
- [x] 인용 출처 표 3행 추가 — P1-5 행들과 동일 열 구조, 기존 9행 불변
- [x] diff 순수 삽입 검증 — `git diff` 삭제 0행/추가 151행(위 Verification)
- [x] 오염 스캔 — 비한글 문자(CJK/가나/시릴/태국어/전각 등) 0건 BOTH CLEAN(위 Verification)
- [x] 자기 대조표 작성 — 위 §"인용 대조표"(P1-5 관행 미러)
- [x] commit/push 미실행 — 태스크 금지 준수

## Risks and limitations

1. **문서 불일치 기록(임의 수정 없음)**: 태스크 지시문의 "ARCHITECTURE §7 Local Repository
   Manager 책임"은 실제 위치가 §5 "단계별 책임"(ARCHITECTURE.md:170-172)이다 — §7은 "분석
   버전 및 재현성". §9은 실제 위치 §5를 인용했고 ARCHITECTURE.md는 무접촉이다.
2. **§7.3 결정 1의 DATA_MODEL gap 미수록**: "clone-job/error 엔티티 부재 → 영속 오류 이력
  은 새 테이블 필요, 제품 오너 검토 플래그"는 내부 이월 사안이라 §9 본문에 싣지 않았다
  (태스크 한계 목록에도 없음) — Coordinator의 제품 오너 전달 대상 기록.
3. **P2-2 Risks의 "프론트가 100-id 상한 미가드" 미수록**: 태스크 사실 목록에 없어 §9에
  싣지 않았다(백엔드가 422로 강제·프론트는 정규화 에러로 surface — P2-2 보고서). 필요 시
  Coordinator 결정으로 추가 가능(사소).
4. **§9의 테스트·한계 서술은 보고서 시점 관측의 인용**: 이후 테스트 추가/변경 시 §9
  "테스트 전략" 행과 P2 보고서 갱신이 쌍으로 필요하다.
5. **줄끝 현재 상태**: DEVELOPMENT.md LF·README CRLF 기존 상태를 보존했다(신규 행 포함 —
  혼재 0건). 커밋 시 git 정규화 경고는 기존 현상(P1-5 Risks #3과 동일).

## Remaining work

- Coordinator: 변경분 커밋(Worker는 commit/push 금지) — `docs/DEVELOPMENT.md`, `README.md`
  + 본 보고서. 오염 재스캔(1차 방어는 완료 — BOTH CLEAN).
- QA: §9 문서 검토 — 인용 대조표(61행)가 자기 대조 근거다.
- 제품 오너: `GITHUB_TOKEN` 설정 후 실계정 clone/update 검증(사용자 측 — §9 "알 수 있는
  한계"에 대기 fact로 기록됨).