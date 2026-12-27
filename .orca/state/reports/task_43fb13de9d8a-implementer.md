# Phase 1-5: Phase 1 사용 문서 (DEVELOPMENT.md §8 + README 최소 갱신) — Implementer Report

- Task ID: task_43fb13de9d8a
- Dispatch ID: ctx_5d39be81aca3
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

`docs/DEVELOPMENT.md`에 §8 "저장소 동기화 (Phase 1)" 절을 신규 삽입했다(§7과 §인용 출처 사이 —
기존 §1–§7 무변경, git diff는 순수 삽입만). §8은 토큰 설정(`GITHUB_TOKEN` — 읽기 scope 권장,
커밋 금지·로그/응답 비노출, 사전 검사 메시지), 동기화 실행(UI 버튼 + `POST /repositories/sync`
curl 예시 + 4카운트 요약 + 재동기화 중복 없음 + 동기 실행 유의), 조회 API(`GET /repositories`
shape + 필드 16종 + 정렬 관례 + CORS), 오류 코드(401/429/502 표 + 매핑 외 500/`HTTP_<status>`
폴백), UI 동작(행 구성·배지·선택 영속화 없음·4상태), 신규 클론 주의(migration `28f5a548b0c3`
— §2 항목 5 `alembic upgrade head` 크로스레퍼런스), 실계정 검증 상태("실제 계정의 저장소 목록
수집" 미실행·사용자 토큰 대기 — §7.2 결정 7 사실 그대로)를 다룬다. §인용 출처 표에 P1-2/P1-3/P1-4
보고서 3행을 추가했다(기존 11행 보존). README §개발 퀵스타트 6단계 끝에 항목 7을 1건 추가했다
(기존 헤더 22건·구조 불변). 문서 속 모든 사실은 아래 인용 대조표의 출처 원문이다 — 지어낸
사실 없음, 시크릿 값·예시 없음. git commit/push는 하지 않았다(Coordinator 수행 범위).

## Files

- `docs/DEVELOPMENT.md`: 수정 — §8 신규(+99행, §7 끝–§인용 출처 사이 삽입) + §인용 출처 표에
  P1-2/P1-3/P1-4 행 3건 추가(P0-7 행 다음, 보고서 시간순). 기존 행·절 무변경(diff 대조).
- `README.md`: 수정 — §개발 퀵스타트 항목 7 추가(+2행: 1건이 2물리행 — 항목 4/6의 wrap 관례와
  동일). 다른 영역 무변경.
- `.orca/state/reports/task_43fb13de9d8a-implementer.md`: 본 보고서.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| 인용 대조 (문서 속 사실 ↔ 출처 원문) | PASS | 아래 대조표 33행 — 전 건 출처 원문(보고서/코드/문서)과 일치 확인 |
| 오염 스캔 (한글 본문 내 CJK/기문자) | PASS | py 스크립트로 CJK 한자(4E00-9FFF/3400-4DBF/F900-FAFF)·CJK 구두점(3000-303F)·가나·전각문자(FF00-FFEF) 범위 스캔 — `docs/DEVELOPMENT.md`·`README.md` BOTH CLEAN(0건) |
| 헤더 번호 연속성 | PASS | `grep "^## "` — §1–§8 연속 + §인용 출처(문서 끝), `###` 미사용(기존 관례 보존 — 볼드 리드 사용) |
| README 헤더 보존 | PASS | `grep -c "^#\{1,3\} "` = 22 (변경 전과 동일 — 헤더 추가 없음) |
| §8 참조 유효성 | PASS | README 항목 7의 "`docs/DEVELOPMENT.md` §8 참조" → DEVELOPMENT.md `## 8. 저장소 동기화 (Phase 1)` 존재(line 156) |
| git diff 삽입 전용 (§1–§7 불변) | PASS | `git diff docs/DEVELOPMENT.md` hunks `@@ -153,6 +153,105 @@` + `@@ -165,6 +264,9 @@` — 순수 삽입 104행(README +2 포함), 기존 행 삭제/수정 0건 |
| git status 소유 범위 | PASS | `M README.md`, `M docs/DEVELOPMENT.md` + 본 보고서(untracked)뿐 — 코드/설계 문서/`.github/**`/STATE 무변경 |
| 줄끝 일관성 | PASS | DEVELOPMENT.md 전체 LF(저장소 기존 상태 — `core.autocrlf=true` 경고는 기존), README 전체 CRLF(신규 행 포함) — 혼재 0건 |
| 시크릿 미포함 | PASS | §8에 토큰 값·예시 없음 — `.env.example` 주석 원문("Store the token securely; do not commit a real token")과 키 이름만 인용; 실제 시크릿 0건 |
| 수정 금지 파일 무변경 | PASS | `backend/**`, `frontend/**`, PRD/ARCHITECTURE/DATA_MODEL/DEVELOPMENT_PLAN, `.github/**`, STATE/CURRENT_TASK — git status 대조 |

### 인용 대조표 (문서 속 사실 ↔ 출처)

| # | 문서 속 사실 (DEVELOPMENT.md §8 위치) | 출처 원문 |
|---|---|---|
| 1 | 루트 `.env` `GITHUB_TOKEN`에 PAT 입력, 키 구조 `.env.example` | `.env.example:10-12`(`# GitHub` + 주석 + `GITHUB_TOKEN=`), 기존 §2 항목 1 |
| 2 | 주석 "Store the token securely; do not commit a real token" | `.env.example:11` 원문 |
| 3 | `Settings`는 루트 `.env`를 읽음, `github_token` 필드, "GitHub - secret; never log the value" | `backend/app/core/config.py:11-13`(env_file), `:31-32`(필드+주석) 원문 |
| 4 | MVP는 GitHub 쓰기 권한 미요청 — 읽기 scope 권장 | `docs/ARCHITECTURE.md:295`(§10) "GitHub 쓰기 권한은 MVP에서 요청하지 않습니다" 원문 + AGENTS.md 안전 규칙("Never perform GitHub write operations in the MVP") |
| 5 | `.env`는 gitignore 대상(`.gitignore:6`)·커밋 금지 | `.gitignore` line 6 = `.env`(실측), 기존 §2 항목 1 |
| 6 | 토큰 값은 예외 메시지·로그에 미포함(str/repr/caplog 테스트) | P1-2 보고서 Summary("토큰 값을 어떤 예외 메시지·로그에도 포함하지 않는다") + Verification 2행(테스트명) |
| 7 | 토큰이 API 응답에 미노출 | §7.2 결정 6("Tokens never appear in responses or logs") + P1-3 Verification(`test_token_never_appears_in_responses`) |
| 8 | 빈/공백 토큰 사전 검사 — HTTP 전 `GitHubAuthError` "GITHUB_TOKEN is not configured", API는 401 매핑 | P1-2 결정표("HTTP 호출 전", 메시지 원문) + 오류 매핑표 1행; §7.2 결정 6("empty GITHUB_TOKEN → 401 with a not-configured message"); P1-3 Verification(401 not-configured 테스트) |
| 9 | `run_sync` = 목록 전체 수집 → 레코드별 upsert → 카운트 집계 | P1-3 Summary 원문("동기 실행 오케스트레이션 `run_sync` = `GitHubClient.fetch_all_repos()` → 레코드별 `upsert_repository` → 카운트 집계") |
| 10 | `GET https://api.github.com/user/repos`, `per_page=100`, `sort=full_name` | §7.2 결정 8 원문 + P1-2 Summary |
| 11 | 빈 페이지까지 루프, 안전 상한 50페이지=최대 5000개, 상한 시 warning 로그 | P1-2 결정표(`MAX_PAGES = 50` (50×100 = 5000), "상한 도달 시 warning 로그 후 종료") |
| 12 | `POST /repositories/sync` 엔드포인트, 백엔드 `http://127.0.0.1:8000` | §7.2 결정 1 + P1-3; 포트는 기존 §2 항목 6(uvicorn `--port 8000`) |
| 13 | 200 응답 4카운트 `{"fetched","created","updated","unchanged"}` | P1-3 계약(`app/api/schemas/repositories.py:18-19` docstring 원문) |
| 14 | UI 요약 `가져옴 N · 신규 N · 업데이트 N · 변경 없음 N` | P1-4 구현동작 3 + UI결정 6 원문 포맷 |
| 15 | 재동기화 중복 없음(created→0, unchanged→N, 행 수 불변) | P1-3 Verification(`test_resync_same_data_creates_no_duplicate` — "created 2→0, unchanged 0→2, 행 수 2 불변") |
| 16 | 동기 실행 — 요청 차단, 대량 계정 long-running, MVP 규모 허용 | §7.2 결정 3 + P1-3 Risks #3 원문 |
| 17 | `GET /repositories` → `{"items":[...],"count":N}`; 빈 목록 `{"items":[],"count":0}` smoke 관측 | P1-3 계약(shape docstring) + Verification(uvicorn smoke 행) |
| 18 | 필드 16종, `local_path` 제외(내부 필드, Phase 2), 타임스탬프 ISO 8601 | P1-3 Files("계약 필드 16종, `local_path` 제외") + §7.2 결정 2 + schema docstring 필드 목록(16개 실측 카운트 일치) |
| 19 | 정렬 `updated_at_remote` DESC NULLS LAST + `full_name` ASC 타이브레이크 | P1-3 결정표 1행 원문 |
| 20 | CORS dev origins 2종(`localhost:5173`/`127.0.0.1:5173`), credentials 없음 | §7.2 결정 4 원문 + P1-3 Verification(CORS 3건) |
| 21 | 401 `AUTH_FAILED` / 429 `RATE_LIMITED`+`retry_after`(초 정수 또는 null) / 502 `GITHUB_UNREACHABLE` | §7.2 결정 6 + P1-3 Verification("429 RATE_LIMITED(retry_after=30 / None→null)") |
| 22 | 아이템 ValidationError도 502 버킷(Coordinator 결정, P1-2 Risk #3 이월) | P1-3 Summary 원문("Coordinator 결정대로 ... 502 버킷에 매핑한다(P1-2 보고서 Risk #3)") |
| 23 | 매핑 외 upstream 오류(예: 404) → FastAPI 일반 500, 프론트 `HTTP_<status>` 폴백 | P1-3 Risks #2 원문 + P1-4 구현동작 1("기타→`HTTP_<status>`") |
| 24 | UI code별 안내: 401 설정 안내(토큰 자체 미다루)/429 retry_after 초/502 연결 실패 | P1-4 구현동작 1(`describeSyncError()` 원문) |
| 25 | 행 구성: 체크박스 + full_name(새 탭 링크) + 배지(PUBLIC=green/PRIVATE=amber) + description(null→"—") + default_branch + updated_at_remote + last_synced_at | P1-4 구현동작 3 원문 |
| 26 | 동기화 버튼 진행 중 disabled("동기화 중…") | P1-4 구현동작 3 원문 |
| 27 | 선택: 클라이언트 측만 + "N개 선택됨", 영속화 없음(localStorage 등 일절 없음), Phase 2부터 | P1-4 구현동작 3 + 검증("localStorage/sessionStorage/DB 쓰기 0건(§7.2 결정 5)") + §7.2 결정 5 |
| 28 | 4상태: 로딩(skeleton)/오류("다시 시도" 버튼)/빈 목록("저장소가 없습니다 — 동기화 버튼을 눌러…")/목록 | P1-4 구현동작 3 원문(문구 포함) |
| 29 | migration `28f5a548b0c3`가 repositories 테이블 생성, `fdd62b51799c -> 28f5a548b0c3` 실 DB 관측, `current`=`28f5a548b0c3 (head)` | P1-3 Verification("Running upgrade fdd62b51799c -> 28f5a548b0c3, create repositories table" + current 행) |
| 30 | §5 "baseline은 의도적으로 빈 migration, 첫 도메인 테이블은 Phase 1" 크로스레퍼런스 | 기존 DEVELOPMENT.md §5 원문(P0-5 구조 근거) — 불변 인용 |
| 31 | "실제 계정의 저장소 목록 수집" 미실행 — 사용자 토큰 대기 | §7.2 결정 7 원문 + DEVELOPMENT_PLAN Phase 1 완료 조건(line 54) + P1-2 Risks #2 + P1-3 Risks #1 |
| 32 | 계약면은 MockTransport/fake 커넥터 테스트로 검증 완료 | P1-2 Summary("httpx MockTransport만 사용") + P1-3 Verification("FakeGitHubClient 전용") |
| 33 | P1-4는 fetch mock 기반 검증, 실백엔드 연동 스모크는 권장 후속 | P1-4 Summary + Risks #1 원문 |

README 항목 7(Phase 1 동기화 1줄)은 위 §8 내용과 동일 사실의 요약이며 `docs/DEVELOPMENT.md`
§8로 참조를 보낸다.

## Acceptance criteria

- [x] 문서 속 모든 명령·엔드포인트·오류 코드·버전이 인용 출처와 대조 일치 — 위 대조표 33행
  (전 건 출처 원문과 mechanical 대조)
- [x] 토큰 안전 문구: 값 예시 없음, "커밋 금지·로그 비노출" 명시, 실제 시크릿 미포함 — §8
  "토큰 설정" 블록(주석 원문 인용만, 값 예시 0건; gitignore·비노출 명시)
- [x] 기존 DEVELOPMENT.md §1–§7 구조·내용 불변(신규 절 삽입만) — git diff 순수 삽입(hunk
  2건, 기존 행 수정 0)
- [x] README 기존 헤더 22건 보존 + 1줄 추가 — 헤더 카운트 22 불변, 퀵스타트 항목 7만 추가
- [x] 오염 스캔 통과(한글 본문 내 CJK/기문자 0건) — 범위 스캔 BOTH CLEAN

## Risks and limitations

1. **인용 출처 표는 지정대로 3행만 추가**: §8 본문이 인용하는 `docs/PROJECT_CONTEXT.md` §7.2와
   `docs/ARCHITECTURE.md` §10은 표 행 대신 §8 도입 단락 + 인라인 인용으로 출처를 명시했다
   (기존 행 보존 원칙 — §1의 "§7.1" 인라인 인용 관례와 동일). 행 추가가 원하면 Coordinator 후속
   결정 사안(사소).
2. **P1-4 실백엔드 연동 스모크 상태 미확정**: §8의 UI 동작 행은 P1-4 보고서 사실(mock 기반
   검증 + 스모크 권장)을 그대로 기록 — 이후 별도 연동 검증이 수행되면 이 행과 P1-4 Risks #1
   갱신 대상이다.
3. **DEVELOPMENT.md 줄끝이 LF 유지**: 저장소 기존 상태(워크트리 LF, `core.autocrlf=true`)를
   보존했다 — 커밋 시 git 정규화 경고는 기존 현상이며 이번 변경의 원인이 아니다.
4. **실계정 검증은 별건**: 문서가 "대기" 사실을 기록한 것일 뿐, Phase 1 완료 조건 중
   "실제 계정의 저장소 목록 수집"은 제품 오너의 토큰 설정 후 별도 검증이 필요하다(제거 대상
   아님 — §7.2 결정 7).

## Remaining work

- Coordinator: 변경분 커밋(Worker는 commit/push 금지) — `docs/DEVELOPMENT.md`, `README.md` +
  본 보고서.
- 제품 오너: `.env`에 `GITHUB_TOKEN` 설정 후 실계정 동기화 검증(별도 항목 — §8 "실계정 검증
  상태"에 대기 fact로 기록됨).