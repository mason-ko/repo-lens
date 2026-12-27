# Phase 7-10: QA 게이트 — Phase 7 완료 검증 (전 스택 감사) — QA Report

- Task ID: task_9e947ad7e8bf
- Dispatch ID: ctx_77305d833d93
- Role: qa (읽기 전용 감사 — P6-8/P5-7 패턴 미러, 코드·문서·테스트 수정 0)
- Report outcome: SUCCEEDED
- **Verdict: APPROVED — blocking finding 0건** (non-blocking 기록 8건 — Findings 참조)
- Date: 2026-12-28 (KST) / 감사 실행 2026-12-27 14:45-15:05 UTC

## 감사 기준선

- 감사 시작 HEAD: `f0626dadc142016e6d7070626a1f89be5ac509bf` (P7-9 문서 커밋 — 스펙 선행 기준과 일치)
- 감사 중 HEAD 이동: `4d1a25c` (chore(state): P7-9 settlement + report, P7-10 QA gate dispatched —
  `.orca/state/` 3파일만; 제품 트리 f0626da와 동일 — `git diff f0626da..HEAD` 비-.orca 0파일 실측).
  커맨드 계약 8종은 제품 트리가 동일한 상태에서 전부 실행되었다 (P6-8 기준선 이동 선례 동일 패턴).
- cwd: `backend/` (파이썬 계약) · `frontend/` (node 계약) · 저장소 루트 (git/diff/문서)
- Phase 7 제품 레인지: `d9faaf5^..f0626da` (= `5c7d1ce..f0626da`) — 17커밋(제품 9 + chore(state) 8),
  누적 **98파일 +15,549/−171** 실측.

## Summary

커맨드 계약 8종(backend 4 + frontend 4) 전부 exit 0 독립 실측 — pytest **731 passed + 4 skipped
정확 일치** (exit 코드 foreground 재실행으로 직접 관측, `-rs` skip 4건 = P3-6/P4-6/P5-7/P6-8와 동일
4파일·동일 사유), frontend **260 passed (32 files)** 정확 일치 + build 성공 + vulnerabilities 0.
안전 감사 위반 **0건**: shell=True 실사용 0 (subprocess 지점 2곳 P2/P3 분류 불변 — Phase 7 변경
16파일 양 파일 무접촉), 시크릿 로깅 0 (Phase 7 logger 지점 3파일 전수 read + 전 저장소 엄격 패턴
grep 0 + 합성 canary 라이브 probe 3/3 통과 + 완곡 패턴 9매치 오탐 분류), 읽기 전용 git 5종 무변화
+ 저장소 코드 실행 경로 0, 네트워크 = 기존 어댑터 2뿐 (OpenAIClient 생성 지점 게이트 순서 재검증:
404 short-circuit → llm_enabled/llm_model 409 → client 생성 — reevaluation.py:225-239 실측),
GitHub 쓰기 0 (client GET-only :191), 시크릿 커밋 0. 규율 감사 위반 **0건** (10항 전수 코드 실측 —
보류 0미표시 pin 3층, availability 배지, 정직 상태 3종, dangerouslySetInnerHTML 실사용 0/언급 8건
전부 forbidden 커멘트, append-only structural pin buttonCount===1, Flow D 표시·복사만 배선 전수,
422/409 verbatim 미반영 3측면, 출처 라벨 양방향, flat ruling + 문구 4곳, Evidence 3중 검증 무파손).
완료 조건 판정: 작업 7건(:189-195) 전부 충족 + 완료 조건 :199/:200/:201 충족 — **:198 실데이터는
오너 대기 정직 기록** (GITHUB_TOKEN 부재; 통합 테스트 docblock 자체가 충족 부작계를 기록 — 충족
주장 없음, Phase 5 :147/:151 동일 등급). §14 문서 감사: 인용 대조표 **41행 전수 재실측 41/41
일치** (약칭 행로 17건 매핑 해소 포함), 수치 전량 실측 (fetch 17 vs openapi 18 = /health만
미fetch — app.openapi() in-process 실측), identity **5쌍 전수 byte 비교 IDENTICAL** (46/43/47/34/8행),
행 수 1382→1769 (+387 단일 hunk pure insertion), 문구 정정 4곳 prose-only 증명, **schemas 제5
occurrences 실재 확인 → NC routing 권고**, P7-9 drift 3건 전부 실재 검증. 크로스-phase 위반 0:
alembic 단선 (head f24cf6cbae63), RUNNING 계약 무변화 (:108-116 P6-8 행번도 정확), 기준선 추이
4+6지점 STATE·보고서 3-way 일치, frontend wave 5종 backend 무접촉 증명, 누적 diff 분해 (차이
225/225 = 재편집 중복 계산 — main.py 메커니즘 실증). NC/오너 큐 15항 전건 추적 가능 검증 +
§7.8 기록 대상 목록 초안 15건 작성. 오염 스캔: 변경 98파일 + P7 보고서 9건 (스펙 "7건" 대비
superset) = **107파일 0 hit** + 양성 대조 4문자 감지/음성 대조 0 + 보고서 자체 스캔 (하단 절).

## 검증 방법

- 전 검증은 이 QA 워커가 직접 실행/실측했다 — 보고서 인용이나 이전 QA 기록을 신뢰하지 않음
  (스펙 Verifier 규칙). 이전 보고서(P6-8 등)는 방법론 참조 용으로만 사용.
- 커맨드 계약은 지정 명령 그대로 실행 (#4 pytest는 skip 사유 실측을 위해 `-rs` reporting 플래그
  추가 — 카운트/exit 불변, P6-8 선례). 백그라운드 체인 출력 절단 시 foreground 재실행 + exit 코드
  직접 관측 (W-Q1).
- 상수·행번호 검증은 텍스트 grep이 아니라 모듈 read + 행 대조로 독립 확인했다.
- 인용 대조표 41행 전수는 스크립트 dump (저장소 외부 scratch) + 전 행 판정 — 약칭 행로는 명시
  매핑 테이블로 해소 (W-Q2).
- 오염 스캔은 UTF-8 명시 디코드 스크립트를 저장소 외부에 두고 실행 (문자 분류 기준 = 스펙 확장
  패턴, 한글 제외). 양성 대조 문자열은 코드포인트 조립으로 스크립트 내 조립 (Git Bash printf는
  \u escape 미해석 — P3-4/P6-8 규율), 리터럴은 보고서에 싣지 않고 코드포인트로만 인용.
- alembic 검증은 읽기 방향 실측만 (revision/down_revision 파일 대조 + head 판정) — DB 파일
  무접촉, round trip은 P6-1 보고서 실측 기록 인용 (스펙 지정).
- 코드/문서/테스트 수정 없음 — 산출물은 본 보고서 1건뿐이다 (scratch 스크립트 3건은 저장소 외부).

---

## R-Q1 — 커맨드 계약 8종 독립 재실행 (전부 exit 0)

### backend (cwd `backend/`, 프로젝트 환경 `.venv`)

| # | Command | 기대(QA 스펙) | 실측 관측 | Exit |
|---|---|---|---|---|
| 1 | `python -m pip install -e ".[dev]"` | exit 0 | exit 0 — editable 재인식, pip 업그레이드 notice만 | 0 |
| 2 | `ruff check .` | exit 0 | `All checks passed!` | 0 |
| 3 | `ruff format --check .` | exit 0 | `138 files already formatted` — §14.6 기록(138)과 일치 | 0 |
| 4 | `python -m pytest -rs` | **731 passed + 4 skipped** | `731 passed, 4 skipped, 1 warning in 26.44s` — **정확 일치**; exit 코드는 별도 foreground 재실행으로 직접 관측 (`PYTEST_EXIT:0`, 26.96s 재확인) | 0 |

- skip 4건 `-rs` 사유 실측: `test_file_scanner.py:179/:199/:216` + `test_workspace_paths.py:135`
  — 전부 "OS refuses symlink creation (Windows without developer mode)". **P3-6/P4-6/P5-7/P6-8와
  동일 4건·동일 파일·동일 사유** — Phase 7 신규 skip 0.
- warning 1건 = Starlette/httpx2 TestClient deprecation (§12.3 이계승, 무관).

### frontend (cwd `frontend/`)

| # | Command | 기대(QA 스펙) | 실측 관측 | Exit |
|---|---|---|---|---|
| 5 | `npm ci` | exit 0 | exit 0 — `found 0 vulnerabilities` | 0 |
| 6 | `npm run lint` (oxlint) | exit 0 | exit 0 — 오류·경고 출력 없음 (무침묵) | 0 |
| 7 | `npm test` (vitest run) | **260 passed (32 files)** | `Test Files 32 passed (32) / Tests 260 passed (260)` — 2.41s, **정확 일치** | 0 |
| 8 | `npm run build` (tsc -b && vite build) | exit 0 | exit 0 — 177 modules transformed, dist 3에셋 (index.html 0.45kB / css 17.01kB / js 348.78kB), 162ms | 0 |

**판정: PASS** — 8/8 exit 0, 기대 카운트 정확 일치 (731+4 / 260·32 files).

---

## R-Q2 — 안전 감사 (위반 0 목표, 6항 전수 실측)

| 점검 | 방법 | 실측 결과 |
|---|---|---|
| 1. `shell=True` 실사용 0 | `app/` 전체 grep + subprocess 지점 전수 목록화 | **실사용 0건** — 전 매치 = 금지 문구 독스트링(runner.py:4)·규율 노트(:97/:102/evidence_service.py:356/git_history.py:411) + runner.py:148 실효 `shell=False` 1건. 실행 지점 **2곳 전부 무변화**: runner.py:127/:148 (명시 shell=False) + git_history.py:158 (`_utf8_executor` — 호출처 :172 `run_git(executor=...)` 주입뿐, run_git shell=False 고정). `import subprocess` = runner.py:27·git_history.py:61뿐 — **P2/P3 계승 파일 목록 대조: Phase 7 변경 16파일(routes 5+schemas 5+main.py+tests 5) 양 파일 무접촉**. Phase 7 신규 subprocess 지점 0 |
| 2. 토큰/API key 로깅 0 | Phase 7 logger 지점 전수 read + 전 저장소 패턴 grep + 합성 canary 라이브 probe | Phase 7 변경 파일의 logger 호출지점 **3파일 전수 read**: analysis.py:203-208 (run_id/category/fact_key만 — 값 내용 미포함, 독스트링 :195 규율과 일치) · reevaluation.py:255 (fixed message)/:276 (run id만 — 계약 :61 "run id 가능, 내용 절대 금지" 일치) · main.py:61-67 (app_env/host/port/llm_enabled 비시크릿 + "never log tokens or API keys" 커멘트). 나머지 라우터 3종(decision/settings/evaluation) logger 호출 0 (grep). 전 저장소 엄격 시크릿 패턴(ghp_/github_pat_/sk-+20/AKIA) grep = **0매치** (app+src non-test). 완곡 패턴 9매치 = 오탐 분류 (P6-8 선례): `token=` 키워드 인자 4(clone — 로깅 아님) + Bearer env 주입 1(runner.py:188 GIT_CONFIG_VALUE_0) + 요청 헤더 구성 2(github/llm client) + 독스트링 2 — **실 시크릿 유출 0**. **합성 canary probe**(in-process 순수 함수): `_sanitize_output`(runner.py:212 — 서명 (text, token) 2인자 실측, W-Q4)에 합성 ghp 토큰 주입 → `***` 치환 확인 · `_mask_snippet`(llm/exceptions.py:38)에 합성 sk- 키 + Bearer 토큰 주입 → 전부 `***` 치환 확인 (**3/3 통과 — P6-8 결과 재현**). 스위트 내 canary 테스트 4건은 731 실행에서 통과 |
| 3. 읽기 전용 git + 코드 실행 0 | READ_ONLY_COMMANDS read + exec/eval grep | `READ_ONLY_COMMANDS` 5종 무변화 (git_history.py:107-115 — rev-parse --verify HEAD / --is-inside-work-tree / symbolic-ref --short HEAD / rev-list --count HEAD / log --max-count) + 검증기 cat-file + 워크스페이스 관리 3종(clone 로컬/fetch 원격 읽기/merge --ff-only 로컬) — **원격 쓰기 git 명령 0**. `exec(/eval(/os.system/os.popen/__import__/importlib` grep(app/) = **0건** — 분석 저장소 코드 실행 경로 0 (P6-8 동일) |
| 4. 네트워크 지점 + OpenAIClient 게이트 순서 | import grep + reevaluation.py handler read | httpx import = **github/client.py:22 + llm/client.py:23뿐** (기존 어댑터 2종 — Phase 7 신규 네트워크 지점 0; requests/urllib/socket 0). **게이트 순서 재검증 (R5)**: reevaluation.py handler 실측 — :225-227 malformed/unknown id → **404 short-circuit** (최우선) → :231-232 `llm_enabled` → **409** → :233-234 `llm_model` → **409** → :239 `with OpenAIClient(settings)` 생성 ("the first production OpenAIClient construction point in app/" 주석과 일치 — **양 409 게이트가 client 생성 이전**, ruling R-D2 순서 정확). `llm_enabled: bool = False` 기본 off (config.py:39) |
| 5. GitHub 쓰기 작업 0 | client 메서드 grep + Phase 7 파일 대조 | github client = `self._client.get` 1종뿐(:191) — post/put/patch/delete **0** (P6-8 무변화). 전 저장소 `.post(` grep 매치 = FastAPI 라우터 데코레이터 6 (로컬 API — GitHub 쓰기 아님) + llm/client.py:110 (승인 어댑터)뿐. Phase 7 변경 파일의 github client/contact 0 (16파일 목록 대조) |
| 6. 시크릿 커밋 0 | git 이력 + ignore + diff 패턴 | 추적 env 파일 = `.env.example`·`frontend/.env.example` placeholder뿐; `.gitignore:6`이 양스택 `.env` ignored 매치 확인; **Phase 7 레인지 추가된 env류 파일 0** (`git log --diff-filter=A` 대조); Phase 7 변경 98파일 전수 엄격 패턴 스캔 = **0매치** |

**판정: PASS** — 위반 0건. subprocess 지점 분류는 P3-6 비차단 노트/P4-6/P5-7/P6-8과 동일 상태
유지 (Phase 7 신규 0).

---

## R-Q3 — 규율 감사 (Phase 7 UI 표면, 10항 전수 코드 실측)

| # | 점검 | 실측 결과 |
|---|---|---|
| 1 | score null = "보류" 배지, 0 미표시 | **3층 전부 실재**: scoreBadge(evaluationReviewHelpers.ts:34-38 — null→"보류" 회색 :36, 실점 0은 파랑 :38) + 마크업 pin(EvaluationReviewView.test.tsx:144-154 — :148 `toContain('>보류</span>')` + **:150 `not.toContain('>0</span>')`** + :153 실 0점은 `>0</span>` 렌더 + :154 보류 아님) + 순수 함수 pin(evaluationReviewHelpers.test.ts:23-26). helpers 순수성 유지 (DOM-free) |
| 2 | availability 배지 규율 (실패 ≠ 부재) | availabilityBadge(detailHelpers.ts:49-59): PRESENT "존재" green / ABSENT **"확실한 부재"** gray :54 / **UNKNOWN "수집 실패·한도·미지원" amber :55-56** / NOT_APPLICABLE — §7.4 결정 3 미러. 테스트 pin(detailHelpers.test.ts:40-43 — "never renders UNKNOWN as absence" + :43 `not.toContain('부재')`). formatFactValue(:70) 순수 표시 직렬화 (값을 사실 주장으로 파싱 0) |
| 3 | 정직 상태 3종 | 빈 목록: EvaluationReviewView.tsx:379 ("평가 기록 없음 — run 상태는 Detail 허브에서 확인하세요") / EvidenceExplorerView.tsx:423. not-found: EvidenceExplorerView.tsx:384 ("찾지 못했습니다 — 페이지 한도/다른 run 가능" — 부정 단정 없이 한도 가능성 병기). 보류·미생성: EvaluationReviewView.tsx:410 ("추천 미생성" EmptyState — alert 아님) / DecisionHistoryView.tsx:160 ("아직 결정 없음" — 200+null 정직 상태). **어떤 표면도 결측을 negative fact로 표현하지 않음** |
| 4 | untrusted 텍스트만 렌더 | `dangerouslySetInnerHTML` **실사용 0** — 언급 8건 전부 forbidden 기록 커멘트 (api/evidence.ts:60, DecisionHistoryView:24, EvaluationReviewView:37/:280, EvidenceExplorerView:39, RepositoriesView:25, RepositoryDetailView:17, integration improvementSpec:138 — §14.5 열거와 파일 단위 일치). observation/excerpt/reasoning/명세서 markdown 전부 텍스트 노드 (escape pin 존재). `innerHTML/eval(/new Function` non-test grep 0 |
| 5 | append-only — 결정 표면 컨트롤 부재 | structural pin 실재: DecisionHistoryView.test.tsx:176-191 — loaded 상태에서 **buttonCount === 1** (:187 — 폼 submit 전용, helper :52) + `>수정</button>`/`>삭제</button>` 부재 (:190-191) + `<a ` 부재 (:189). 코드 grep: DecisionHistoryView.tsx 수정/삭제 컨트롤 0 — 안내 텍스트 1행(:206)뿐. contract note 계승(api/decision.ts:58). backend 수정·삭제 경로 0 (P6-5 계승 — application/ 무접촉) |
| 6 | Flow D 표시·복사만 | 배선 전수 read(EvaluationReviewPage.tsx): query 3종(run/evaluations/recommendation) + spec mutation + clipboard writeText(:64-66) + refetch retry뿐 — **명세서 실행·코드 수정 경로 0**. 생성 버튼(recommendation non-null 시 :250) + markdown `pre` 원문(:281-283 — 렌더링 라이브러리 미도입) + 복사 + fallback(:291) + 경계 안내 1행(:295 "RepoLens는 코드를 수정하지 않습니다 — 명세서를 복사해 외부 코딩 Agent에 전달하세요." — **PRD :61 "Repository Intelligence 자체는 코드를 수정하지 않습니다" 미러 실측 일치**) |
| 7 | 422/409 fixed verbatim 미반영 | decision: useDecisionHistory.test.ts:150-173 — :173 message `toBe('invalid final_category')`, 제출 값('NOT_A_CATEGORY' :161)이 응답에 미포함. spec: useImprovementSpec.test.ts:49-64 — :63-64 단일 fixed 409 verbatim (per-cause 구분 부재). 재평가: useRepositoryDetail.test.ts:178-218 — 409 게이트 + 502 verbatim. display 분유: describeTriggerError(detailHelpers:113)/describeSpecError(evaluationReviewHelpers:118) — frontend 재구성 문구 0 |
| 8 | AI 추천·사용자 결정 분리 (FR-10) | decisionSourceLabel(decisionHistoryHelpers.ts:69-71) **양방향** — recommendation_id null→"직접 결정" / non-null→"추천 참조"; 폼 직접 결정 명시 라벨(DecisionHistoryView.tsx:205 "직접 결정으로 기록됩니다 (recommendation 참조 없음 — recommendation_id = null)"); final_category 6종 wire 어휘 select(FINAL_CATEGORY_OPTIONS :31 — DELETE_CANDIDATE 포함 R-D2.1). PRD :196("AI 추천과 사용자 결정이 구분된다") 실측 일치. **참고: 스펙 인용 "DP :196"은 근사치 — DP :196은 빈 행, 실 앵커는 PRD :196 (§14.5 인용은 정확; NC-E 기록)** |
| 9 | criterion flat 렌더 ruling (W-12) + 문구 4곳 | flat 렌더(서비스 `(created_at,id)` 순서 passthrough) ruling §14.5 :1609-1621 기록 실재 + 문구 정정 4곳 diff 실측(evaluation.py:27-30/:190-195 + evaluation.ts:16-19/:154-161 — prose-only, 코드/Literal 0) + contract identity 재검증 통과(아래 R-Q5.5) + **schemas/evaluation.py:141-142 제5 occurrences 실재 → NC routing 권고(R-Q5.4)** |
| 10 | Evidence 규율 계승 (P4/P5 pin 무파손) | validation.py 3중 검증 intact — :88 존재(malformed도 lookup map에서 resolve 불가 → 동일 거부) / :95 repository_id 일치 / :101 analysis_run_id 일치 (**P6-8 행번도 정확 일치**) + Phase 7 application/ 디렉터리 변경 **0파일** (git diff 대조) + P4/P5 검증 테스트는 731 스위트에서 통과 |

**판정: PASS** — 규율 위반 0건.

---

## R-Q4 — 완료 조건 판정 (DP 문서 권위 — NC-3 선례)

문서 실측: Phase 7 절 = **:174-201** (:174 헤더, :177 목표, :179 "### 화면", :180-186 화면 7,
:188 "### 작업", :189-195 작업 7, :197 "### 완료 조건", :198-201 완료 조건 4). 스펙 인용
":189-195 매핑"·":198-201 판정" 행번도와 정확 일치.

### 작업 항목 (:189-195) — 7/7 충족, wave 근거 대조표

| 행 | 항목 | 판정 | wave 근거 (실측) |
|---|---|---|---|
| :189 | API 연동 | **충족** | P7-1~P7-3 backend 표면 (openapi 18 경로 in-process 실측 — GET 12 + POST 6) + P7-4 클라이언트 이식 (http.ts request<T> 유일 fetch 진입점 :93 + 모듈 7종 — fetch 17: GET 11 + POST 6 non-test 카운트 실측) |
| :190 | 로딩·빈 상태·오류 상태 | **충족** | P7-4 StateViews.tsx (LoadingState :15 aria-busy+animate-pulse / EmptyState :26 / ErrorState :39 role="alert"+retry) + 화면별 4상태(loading/error/empty/loaded)+stale 관행 + P7-8 수렴 (RepositoriesView 로컬 3컴포넌트 삭제 — 마크업 동일) |
| :191 | 분석 진행 상태 | **충족** | P7-5 runStatusBadge 5종 wire 어휘(detailHelpers.ts:26 — Detail 허브 리스트+run 상세) + P7-8 micro-refinement (Evaluation Review 헤더 배지 — EvaluationReviewView.tsx:77 optional prop + EvaluationReviewPage.tsx:83 `runDetail.data?.status ?? null` 기존 조인 재사용, **신규 쿼리 0** import 대조) |
| :192 | 필터 및 정렬 | **충족** | P7-8 — 서버 사이드 필터 (evidenceExplorerHelpers.ts:34 category 9종/:52 source_type 5종 — 클라이언트 행 필터링 0) + 페이지네이션 (EVIDENCE_PAGE_SIZE=100 :68, limit 미전송, 경계 disabled, 정직 범위 표시 :222 count 사용) + 표시 정렬 (sortRepositories repositoriesHelpers.ts:122 — 서비스 항등 passthrough pin RepositoriesView.test.tsx:354 + 이름 코드포인트 비교 :127-128) |
| :193 | 평가 항목과 Evidence 연결 표시 | **충족** | P7-6 — evidence_ids → `?evidence=` 하이라이트 링크 (evaluationReviewHelpers.ts:84 evidenceExplorerHref + 빈 배열 정직 표시 :184) + EvidenceExplorerView 3분 (매칭 ring :258 + "인용됨" 배지 :273 + 상단 안내 :403 / 미발견 정직 노트 :384) |
| :194 | 최종 분류 변경 | **충족** | P7-7 — Decision History 기록 폼 (select 6종 wire verbatim :229 + append-only structural pin) + P7-8 통합 Flow A (decisionHistory.integration.test.tsx 2건 — POST body 3키 toEqual pin + refetch에 새 결정 표시 = append-only 서사) |
| :195 | 데스크톱 사용성 검증 | **충족** | P7-8 — R-Y6 감사 7화면 × 7체크 findings 표 + micro-fix 2종: th scope="col" **QA 재실측 정확 일치** (전 표면 occurrence 27 = 실효 attribute 23 (RepositoriesView 8 + RepositoryDetailView 11 + DecisionHistoryView 4) + 커멘트 언급 4 (JSX comment :182/:161/:176/:237) — 문서 "커멘트 언급 4건 제외" 조항과 완전 부합, W-Q5) + 헤딩 h4→h3 |

### 완료 조건 (:198-201)

| 행 | 조건 | 판정 | 근거 (실측) |
|---|---|---|---|
| :198 | 실제 데이터로 모든 핵심 화면 동작 | **오너 대기 — 정직 기록 (충족 주장 없음)** | GITHUB_TOKEN 부재 (PROJECT_CONTEXT :135 "GITHUB_TOKEN pending — no real repos visible" 원문 확인; provider GITHUB 전용) + 로컬 LLM 엔드포인트 미연결(llm_enabled=False 기본). 픽스처 기반(stubFetch + fixtures.ts 12종 빌더 — :14-192 실측) 통합으로 대체하며 **통합 테스트 docblock 자체가 충족 주장 부재를 기록**: decisionHistory.integration.test.tsx "Fixtures stand in for the backend (:198 '실제 데이터' remains owner-pending — GITHUB_TOKEN absent; no fulfillment is claimed here)" — Phase 5 :147/:151 동일 등급 선례 (PROJECT_CONTEXT :178 확인) |
| :199 | 추천 근거를 UI에서 확인 가능 | **충족** | Evaluation Review (P7-6) — reasoning 전문 렌더(EvaluationReviewView.tsx:144) + recommendation summary/rationale(:194) + evidence_ids → Evidence Explorer 하이라이트 연결(:84/:258/:273/:403) + recommendation 정직 null 상태 검증 경로(:410 "추천 미생성" — 200+null은 상태이지 오류 아님, alert 미사용) |
| :200 | 사용자가 최종 분류를 변경 가능 | **충족** | Decision History 폼 (P7-7) — select 6종(FINAL_CATEGORY_OPTIONS :31 DELETE_CANDIDATE 포함 — 사용자 경로 6종 전부 유효 R-D2.1) + append-only (변경 = 신규 row, 이력은 원 결정 보존) + integration 테스트 (P7-8 Flow A 2건 — blank reason → null 관행 포함) 검증 경로 |
| :201 | 주요 흐름에 대한 E2E 또는 통합 UI 테스트 | **충족 (픽스처 수준 경계 기록)** | `frontend/src/integration/` **4파일 7테스트 실측** (decisionHistory 2 + improvementSpec 2 + evidencePagination 2 + navigation 1) + 파일 상단 `// @vitest-environment jsdom` docblock 1행 격리 4건 전부 실재 + clipboard stub 증명 (setClipboard :72-73 + writeText exact-markdown pin + "복사했습니다" status 행 + clipboard 부재 fallback 2번째 테스트 — P7-7 residual 해소) + vite.config.ts 무수정(plugins only). **경계**: jsdom 기반 — 실브라우저·실백엔드 E2E 아님 (§14.8 정직 기록과 일치) |

**판정: 작업 7/7 + 완료 조건 3/4 충족, :198 오너 대기 정직 기록 (충족 주장 0).**

---

## R-Q5 — §14 문서 감사 (전수)

### R-Q5.1 인용 대조표 41행 전수 재실측 — 41/41 일치

방법: 행 전체 dump 스크립트(저장소 외부)로 41 data rows(:1660-1700)의 전 행번호 인용을 실제
파일 내용과 대조 후 전 행 판정. 전수 결과:

- **일치 41/41** — 행별 앵커 전부 실측 위치·내용 일치 (주 예시: DP :177/:180-186/:188-195/:197-201
  · PRD :43/:57-61/:149-160/:162-166/:168-175/:196 · http.ts 7 anchor · evaluation 쌍 contract/문구
  정정/route docstring · App.tsx 라우트 테이블(:56 셸/:57-63 화면 7/:64-72 catch-all) · hooks 키·
  factory·invalidation 전 anchor · helpers 6파일 · View/Page 8파일 · test pin 10파일 11 인용 ·
  fixtures 12종 · integration 4파일 · package.json · models.py:29/:71-72 · reevaluation.py:42 ·
  main.py:25-33/:41/:92-99 (include_router 8줄 실측) · schemas/evaluation.py:134-146).
- 약칭 행로 17건(decision/reevaluation/settings 라우터·클라이언트 + test pin 10파일)은 명시 매핑
  테이블로 해소 후 대조 (W-Q2) — 전부 존재·일치.
- 절단된 범위 꼬리 부분 추가 검증: PRD :156-160(Comparison/Decision History/Settings + 챗봇 금지
  :160)·:175, App.tsx :70-74, useRepositoryDetail :73-84(enabled 게이트 :83 포함), useDecisionHistory
  :93-97(2번째 exact:true :96), EvidenceExplorerPage docstring, fixtures :14-192(빌더 12종 grep
  카운트 — 기존 4 + P7-4 6 + P7-6 2 = 12 정확).
- **오타· drifted 인용 0건** — 41행 전수 기준 (P7-9는 13건 표본이었고 QA는 전수 — 스펙 요구 충족).

### R-Q5.2 수치 전량 실측

| 수치 주장 | 실측 | 판정 |
|---|---|---|
| backend 731+4 | pytest 재실행 731 passed + 4 skipped | 일치 |
| frontend 260 · 32 files | vitest 재실행 260 passed (32 files) | 일치 |
| integration 4파일 7건 | ls + it( 카운트 2+2+2+1 = 7 | 일치 |
| devDeps +2 | package.json:21(@testing-library/react ^16.3.3)/:26(jsdom ^31.3.0) + P7-8 diff = 2라인 한정(dependencies 섹션 0) | 일치 |
| **fetch 17 vs openapi 18 = /health만 미fetch** | non-test 7모듈 request< 17 (GET 11 + POST 6 — POST method 명시 6: repositories 2/evaluation 1/decision 1/reevaluation 1/evidence 1) vs **app.openapi() in-process 실측 18 경로 (GET 12 + POST 6)** — 경로 목록 대조에서 frontend 미fetch 유일한 경로 = GET /health (backend 스모크 — §2 관례) | 일치 |
| 행 수 1382→1769 | `git show 8f3e21a:docs/DEVELOPMENT.md \| wc -l` = 1382; 현재 wc -l = 1769; P7-9 diff = +387/-0 | 일치 |
| ruff 138 files | 재실행 "138 files already formatted" | 일치 |
| pytest 1 warning (§12.3 이계승) | Starlette/httpx2 TestClient deprecation 관측 | 일치 |

### R-Q5.3 H2/H3 구조 + 분량 밴드

- H2 `## 14. Frontend Product UI (Phase 7)` = **:1341** 일치. H3 **8개** 행번도 정확: :1362(14.1)/
  :1405(14.2)/:1457(14.3)/:1494(14.4)/:1549(14.5)/:1623(14.6)/:1651(14.7)/:1702(14.8).
- 분량 밴드: +387 ∈ +250-400 (편차 없음).
- pure insertion 증명: diff hunk **단일** (`@@ -1338,6 +1338,393 @@`) — §1-§13/Appendix/인용 출처
  무접촉 (393-6 = 387 삽입).

### R-Q5.4 문구 정정 4곳 diff 리뷰 + schemas 제5 occurrences

- 4곳 diff (f0626da): evaluation.py contract 블록 불릿(:27-30 영역) + route docstring(:190-195) +
  evaluation.ts contract JSDoc(:16-19) + listEvaluations JSDoc(:154-161) — **prose-only 증명**:
  변경 hunk 전부 독스트링/주석 행, 코드·Literal·동작 0 (identity 재검증 통과가 보강 증명).
  정정 내용 일관성: 4곳 모두 동일 ruling 서술 (flat 서비스 순서 렌더 = ruled surface, 그룹핑은
  고려했으나 MVP 불필요, run당 criterion 유일성은 데이터 계층 미강제 = 관측/오너 큐) — contract
  쌍은 mechanical identity로 완전 일치, docstring 쌍은 양 언어 평행 서술.
- **schemas/evaluation.py:141-142 제5 occurrences 실재 확인**: `EvaluationListResponse` docstring이
  구 어휘("the screen's criterion grouping is the P7-6 client's responsibility") 잔존 — 정정 4곳과
  불일관. 영문 "grouping" grep 전수 대조: 잔존 구 어휘 = **이 1곳뿐** (analysis.py:286 /
  schemas/analysis.py:142 / analysis.ts:158 = fact 정렬 "결정론적 그룹핑" 무관 어휘; evaluation.py:193
  / evaluation.ts:158 = 정정 후 신규 어휘). → **NC 큐 routing 권고: 차기 backend 접촉 wave에서
  동일 ruling 문구 정정** (contract 블록 밖 schemas docstring이라 identity 영향 0 — P7-9 지시
  스코프(4곳) 밖 기록의 정합 처리).

### R-Q5.5 contract mechanical identity 전수 5쌍 byte 비교 재실행

P7-4 방법(클라이언트 " * " 3문자 prefix strip + bare " *" skip) 그대로 재실행:

| 쌍 | backend 행역 | frontend 행역 |행 수 | 결과 |
|---|---|---|---|---|
| evaluation | evaluation.py:19-64 | evaluation.ts:8-53 | 46/46 | **IDENTICAL** |
| analysis | analysis.py:15-57 | analysis.ts:8-50 | 43/43 | **IDENTICAL** |
| decision | decision.py:25-71 | decision.ts:8-54 | 47/47 | **IDENTICAL** |
| reevaluation | reevaluation.py:36-69 | reevaluation.ts:8-41 | 34/34 | **IDENTICAL** |
| settings | settings.py:21-28 | settings.ts:8-15 | 8/8 | **IDENTICAL** |

- **관측 노트 (NC-D)**: §14.1의 "evaluation 쌍 44행 IDENTICAL" 표현 — 원시 행역 :19-64/:8-53은
  각 46행이고, 44 = fence(`` ```text `` / `` ``` ``) 제외 본문 행(:20-63/:9-52) 카운트로 해석된다.
  identity 자체는 fence 포함 전 46행 byte 검증 통과로 성립 — counting convention 명료화 후보
  (차기 문서 패스), 불일관 아님.

### R-Q5.6 P7-9 drift 발견 3건 실재 검증 — NC 큐 처리 권고 목록

| # | drift 주장 (P7-9 기록) | QA 실재 검증 | 권고 |
|---|---|---|---|
| 1 | §13.0 main.py:25 stale (P7-3 이동) | **실재** — docs :672/:779/:991/:1039 4곳이 `main.py:25`를 P6-era 단일행 import(`from app.api.routes import evidence, health, repositories` — b23fa7e 실측) 근거로 인용; 현행 :25 = `from app.api.routes import (` multiline 블록 시작 (P7-1~P7-3 이동). Phase 7 무수정 discipline상 §12/§13 잔존 정합 | NC 큐 — 차기 문서 패스 후보 |
| 2 | schemas/evaluation.py:141-142 제5 occurrences | **실재** (R-Q5.4) — 구 어휘 잔존, 영문 grep 전수에서 유일한 잔존 | **NC routing 권고 — 차기 backend 접촉 wave 동일 ruling 문구 정정** |
| 3 | evidence.ts:4-6 느슨 행번도 | **실재** — porting note "module docstring :9-50" 주장 vs 실측 모듈 docstring span **:1-66** (contract fence :7-46) — 어떤 읽기와도 정확히 대응하지 않는 느슨 참조 | NC 큐 — 행번도 보조/path+symbol 권위 관행 (차기 문서 패스 후보) |

**R-Q5 판정: PASS** — 41행 전수 일치, 수치 전량 일치, 구조·밴드·identity 통과, drift 3건 전부
실재 확인(NC 큐 routing).

---

## R-Q6 — 크로스-phase 일관성

| 점검 | 방법 | 실측 결과 |
|---|---|---|
| 1. alembic 단선 + RUNNING 계약 | revision/down_revision 전 파일 대조 + persistence read | 체인: fdd62b51799c(baseline, down=None) → 28f5a548b0c3 → 2fa00e246106 → ad7dcf45b38f → 023842aaa24a → **f24cf6cbae63**(head). **단일 head = f24cf6cbae63** (6파일 전수 대조 — 어떤 down_revision도 head를 가리키지 않음), Phase 7 신규 migration 0. RUNNING 계약(P3-4) 무변화: finish_analysis_run(analysis_persistence.py:92) non-RUNNING → ValueError(:108-111) + non-terminal 대상 검사(:112-116) — **P6-8 행번도 정확 일치**, application/ 디렉터리 Phase 7 변경 0파일 |
| 2. 기준선 추이 정확성 | STATE.md + wave 보고서 + 커밋 stat 3-way 대조 | **backend**: 673+4(P6-8) → **693+4**(P7-1 +20 — STATE :19 + 보고서 "693 passed") → **709+4**(P7-2 +16 — STATE :20 + 보고서) → **731+4**(P7-3 +22 — STATE :21 + 보고서) → P7-4~P7-9 불변(731+4 — 본 QA 재실행). 산술 전부 일치. 스펙 인용 "673→709(P7-2)→731(P7-3)"은 P7-1 중간점(693)을 압축한 근사치로 기록 (전 추이 4지점 검증). **frontend**: 76(P3) → 102(P7-4 +26) → 147(P7-5 +45) → 197(P7-6 +50) → 232(P7-7 +35) → **260**(P7-8 +28 = 유닛 21 + 통합 7) — 각 wave STATE·보고서 대조 + 산술 일치 (76+26=102, +45=147, +50=197, +35=232, +28=260). 커밋 계열 대조: 스펙 열거에 **5c7d1ce**가 P7-2 feat 자리 — 실측 5c7d1ce = Phase 7 킥오프 state 커밋(레이지 경계 d9faaf5^), P7-2 feat = **d5506e1** (스펙 근사치 — NC-G; 추이 검증은 d5506e1 기준으로 수행) |
| 3. frontend wave의 backend 무접촉 | wave별 커밋 파일 목록 전수 | P7-4(20파일)/P7-5(19)/P7-6(19)/P7-7(18)/P7-8(23) 변경 목록 = **frontend/ 전용 — non-frontend 0파일 (5 wave 전수 대조)**. devDeps +2(package.json)가 유일 dependency 예외 (P7-8 diff 2라인 — dependencies 섹션 0). P7-9(3파일) = 문서 wave 소유 (DEVELOPMENT.md + evaluation.py/ts prose-only). P7-1~P7-3 backend wave = backend/ + tests만 (main.py 포함) |
| 4. Phase 7 누적 diff 분해 | per-commit stat + 누적 shortstat 대조 | 레인지 17커밋 — 제품 9(+14,158/−325, 파일 인스턴스 120 = wave 간 중복 포함) + chore(state) 8(+1,616/−71) = grand +15,774/−396 vs **누적 98파일 +15,549/−171**. 차이 **225/225 = 재편집 중복 계산** (동일 행이 여러 커밋에서 편집되면 총계에 N회, 누적 diff에는 순변경 1회) — 메커니즘 실증: main.py 누적 순변경 +22/−1 vs per-commit 합 +24/−3 (P7-1 +2/−1, P7-2 +2/−1, P7-3 +20/−1 — 동일 행 재편집 2회 중복). **누적 diff 권위** (P6-8 정합 기록과 동일). unique 파일 수 98 = 누적 파일 수 일치 |

**판정: PASS** — 크로스-phase 위반 0건.

---

## R-Q7 — NC/오너 큐 검증 + §7.8 체크포인트 준비

### R-Q7.1 NC-1 큐 무변경 검증

- P7-9 주장 "§1-§13/Appendix 무접촉" — **증명**: DEVELOPMENT.md diff 단일 hunk(:1338 영역 §14
  삽입만) + 제품 diff 3파일(DEVELOPMENT.md/evaluation.py/evaluation.ts) 중 §1-§13 해당 0.
- NC-1 drift 항목 spot: §12 :838 "prompts.py:26"(실측 :38) / :840 "prompts.py:57"(실측 :70) —
  **아직 stale = 큐 무변경 유지** (P6-8 NC-1 기록과 정확 일치; Appendix C stale ×10은 동일 큐
  소속 — P7-9 무접촉으로 잔존 정합).

### R-Q7.2 오너 큐 문서화 확인 — 15항 전건 추적 가능

| 항목 | 추적 위치 (실측) |
|---|---|
| GITHUB_TOKEN 실데이터 (:198/:147/:151 등급) | PROJECT_CONTEXT :135/:109/:178/:194 + STATE + integration docblock + §14.8 |
| recommendation 연결 결정 UX (R-X1) | P7-8 보고서 R-Y8.1 + §14.8 :1719-1722 + STATE P7-7/P7-8 |
| criterion 유일성 스키마 결정 (R-Y8.3 관측) | P7-8 보고서 + §14.8 :1714-1718 + models.py:29/:71-72 인용 |
| §7.4 인용 체인 drift | PROJECT_CONTEXT :194 + §7.7 decision 12 |
| R3 missing_information_json | PROJECT_CONTEXT :194 (12파일 추적) |
| GITHUB_METADATA ruling | PROJECT_CONTEXT :194 (8파일) |
| R-P3/R-P4 ruling 상수 | PROJECT_CONTEXT :194 (5파일) |
| rule-5 2차 보류 + affinity 매핑 | PROJECT_CONTEXT :194 (affinity 5파일) |
| httpx2 재평가 | §7.7 decision 11 (18파일) |
| NC-4 FK PRAGMA | §7.7 decision 11 (2파일) |
| NC-6 criterion 정규화 | §7.7 decision 11 (2파일) |
| read_failed 가시성 | §7.7 decision 11 (4파일) |
| other_extensions 미영속화 | §7.7 decision 11 (4파일) |
| script.py.mako | §7.7 decision 11 (4파일) |
| Dashboard aggregate (W-1) | STATE P7-5 settlement + §14.2 :1436-1439 (발명 금지 준수 기록) |

**관측 (체크포인트 입력)**: §7.7 decision 11 carryover 2건이 Phase 7에서 소비되었다 —
"model_identifier '' → Phase 7 trigger validation" = P7-3 R5 수렴 게이트(llm_model 409 —
reevaluation.py:233-234 실측)로 fulfilled, "jsdom/testing-library" = P7-8 devDeps +2로
fulfilled. 잔여 carryover는 위 표 + NC 큐에 정합하게 잔존.

### R-Q7.3 §7.8 기록 대상 목록 초안 (Coordinator 체크포인트 입력 — PROJECT_CONTEXT는 Coordinator 소유)

Phase 7 wave별 결정/ruling 집계 초안 (15건):

1. **Wave 구조**: P7-1~P7-3 API wave(backend) → P7-4~P7-8 화면 wave(frontend, backend 무접촉
   증명) → P7-9 문서 wave(§14 + 문구 정정) → P7-10 QA 게이트 — P6-7/P6-8 분리 선례 (P7-8
   보고서 "Wave 정정" 기록).
2. **string-detail 확장 (R-F1, P7-4)**: P7-4 유일 동작 변경 — plain string detail → message
   verbatim + fallbackCode(status)(http.ts:77-79); 객체 detail 경로(P1 어휘) 불변(:80-87).
   이동 코드는 byte-identical 기계 확인.
3. **contract-pinned 클라이언트 규율 (P7-4~P7-6)**: 모듈 7종, fetch 17(GET 11+POST 6) vs
   openapi 18 — /health만 미fetch(백엔드 스모크 관례). mechanical identity 5쌍 (QA 전수
   재검증 IDENTICAL).
4. **criterion flat 렌더 ruling (W-12, P7-6)**: 그룹핑 고려했으나 MVP 불필요 — 프로필 10
   criterion당 run당 평가 ≤1 전제, R-E2 행 기반 passthrough가 :193 충족. 다중 평가 가능성
   발생 시 재논의 조건 기록.
5. **R-X3 전제 교정 (P7-7)**: 원 ruling의 "RecommendationOut.repository_id 사용" 지시 필드
   wire 부재(9필드 실측) + "Detail 허브 기존 행 링크 충분" 전제 불성립(decisions행 링크 0 grep)
   → worker ask → (a)+(c) 병행 교정 ruling 수신·그대로 구현. 교훈: dispatch 전 wire 필드 실측.
6. **append-only structural pin 규율 (P7-7)**: buttonCount===1(폼 submit 전용) + 수정/삭제
   버튼·링크 부재 — 컨트롤 부재 자체를 테스트가 증명 (텍스트 나열 아님).
7. **폴링 거부 ruling (R-Y4, P7-8)**: 동기 실행 계약(P3-4 — reevaluation.py:42)상 서버 측
   비동기 완료 없음 → refetchInterval은 실재하지 않는 진행의 가장화; react-query v5
   refetchOnWindowFocus가 탭 포커스 갱신 커버; 진행률 퍼센트 발명 금지(backend 미노출).
8. **R-Y8 이연 4건 (P7-8)**: R-Y8.1 recommendation 연결 결정 UX(오너 큐 — R-X1 원문 유지) /
   R-Y8.2 그룹핑 문구 정정(P7-9 문서 wave에서 fulfilled) / R-Y8.3 그룹핑 재논의 조건 검증
   (유일성 구조적 미강제 → flat 렌더 유지) / R-Y8.4 :198 실데이터(오너 대기 정직 기록).
9. **렌더타임 조정 (W-2, P7-8)**: runId 변경 시 offset 리셋 = React 정준 "adjust state when a
   prop changes" 패턴 — set-state-in-effect warning 회피 + transient stale-offset fetch 제거
   (spec 열거 밖 선택의 투명 기록).
10. **criterion 유일성 관측 (R-Y8.3, P7-8 독립 확인)**: domain 계층이 run당 criterion당 유일성
    미강제(models.py:29/:71-72 — append-only, DATA_MODEL 미지정) → W-12 전제가 데이터 계층에선
    부분 부정확; 유일성 강제는 스키마 결정(오너/NC 큐).
11. **devDeps +2 한정 (P7-8)**: jsdom@^31.3.0 + @testing-library/react@^16.3.3 (React 19 peer
    충족, ERESOLVE 0) — dependencies 섹션 diff 0. §7.7 carryover "jsdom/testing-library" 소비.
12. **사용성 감사 규율 (R-Y6, P7-8)**: 7×7 체크 findings + th scope 23건(QA 재실측: 27
    occurrence − 커멘트 4 = 23 정확) + h4→h3; a11y 라이브러리 미도입(fireEvent 내장 ruling).
13. **§14 문서화 범위 (P7-9)**: pure insertion +387/-0 단일 hunk(§1-§13 무접촉) + 문구 정정
    4곳(prose-only) + identity 5쌍 재검증 + NC-1 큐 유지 + drift 3건 기록만(NC 큐).
14. **P7-1~P7-3 API wave ruling 집계**: P7-1 W-1~W-10(no-contact 복제 P4-3 결정 6 선례 +
    key-set pin, opaque str id, sync GET 405→404 코너 정직 기록) / P7-2 W-1~W-3(상수 라우터 간
    import, helper 중복 선례, 도메인 자율) / P7-3 W-1~W-13(settings_routes alias, 좁은 catch
    표면 ValueError+IntegrityError, plain str 422, check order, 무사전 조회, 어휘, logging 22건,
    mirror 독립, 실 파이프라인 FAILED, ValueError 주입 등).
15. **carryover 소비 관측**: model_identifier 검증(P7-3 R5 게이트) + jsdom/testing-library
    (P7-8) fulfilled — 잔여 carryover는 R-Q7.2 표 + NC 큐 정합.

---

## R-Q8 — 오염 스캔 (전수 + 양성 대조)

- 방법: UTF-8 명시 디코드 스크립트(저장소 외부 scratch), 스펙 확장 패턴
  `[\u4e00-\u9fff\u3040-\u30ff\u0400-\u04ff\u200b\u0e00-\u0e7f\u1e00-\u1eff]` (한글 제외 —
  베트남어 다이아크리틱 range 포함), 행/열 위치 보고.
- 대상: **Phase 7 변경 98파일 전수** (`git diff --name-only d9faaf5^..f0626da`) + **P7 wave
  보고서 9건 전수** (P7-1~P7-9 — 스펙 "7건" vs 실측 9건, superset 스캔: W-Q3) = **107파일**.
- 결과: **오염 0건, 디코드 실패 0 files**.
- **양성 대조**: CJK 4문자 제어열(U+68C0 U+67E5 U+6587 U+4EF6 — 스크립트 내 코드포인트 조립,
  Git Bash printf \u 미해석 회피) → **4문자 감지 OK** (스캐너 작동 증명). **음성 대조**: 순 한글
  문장 → **0 감지 OK** (한글 오탐 없음). SELFTEST OK.
- **보고서 자체 스캔**: 본 보고서 작성 후 동일 스크립트로 자기 검사 — 결과 하단 "보고서 자기
  검사" 절에 기록 (P5-7/P6-8 선례: QA 보고서가 감찰 제외 대상 아님).

**판정: PASS** — 오염 기준 문자 0건 (107파일 + 보고서 자체).

---

## Findings

### Blocking (코드 수정 필요): **0건**

### Non-blocking / 기록 (Coordinator 판단 — QA는 수정하지 않음)

| # | 발견 | 분류 근거 |
|---|---|---|
| NC-A | §13.0 main.py:25 stale — docs :672/:779/:991/:1039 4곳의 P6-era 단일행 import 인용 vs 현행 multiline 블록 시작 :25 (P7-9 drift 발견 1 실재 검증) | 문서 인용 정확도 — 코드 무관, P7-9 무수정 discipline 정합, 차기 문서 패스 후보 |
| NC-B | schemas/evaluation.py:141-142 제5 occurrences — 구 "criterion grouping is the P7-6 client's responsibility" 어휘 잔존 (영문 grep 전수에서 유일한 잔존 구 어휘) | **routing 권고: 차기 backend 접촉 wave 동일 ruling 문구 정정** — contract 블록 밖이라 identity 영향 0, P7-9 지시 스코프(4곳) 밖 기록 정합 |
| NC-C | evidence.ts:4-6 porting note "docstring :9-50" 느슨 행번도 — 실측 span :1-66 (fence :7-46) (P7-9 drift 발견 3 실재 검증) | 행번도 보조/path+symbol 권위 관행 — 차기 문서 패스 후보 |
| NC-D | §14.1 "evaluation 쌍 44행 IDENTICAL" counting convention — 원시 행역 46행(fence 포함), 44 = fence 제외 본문 행; identity는 전 46행 byte 검증 통과 | 표현 명료화 후보 (차기 문서 패스) — 불일관 아님 |
| NC-E | QA 스펙 인용 "DP :196"(AI 추천·사용자 결정 분리) — DP :196 빈 행; 실 앵커 PRD :196 (§14.5 인용 정확) | 스펙 근사치 — NC-3 선례(문서 권위), 제품 무관 |
| NC-F | QA 스펙 "P7 wave 보고서 7건" — 실측 9건(P7-1~P7-9) | 스펙 근사치 — QA는 9건 superset 스캔으로 처리 |
| NC-G | QA 스펙 커밋 계열 열거의 5c7d1ce = Phase 7 킥오프 state 커밋(d9faaf5^) — P7-2 feat는 d5506e1 | 스펙 근사치 — 추이 검증은 d5506e1 기준(STATE·보고서 대조) 수행 |
| NC-1 | (계승) §12 prose drift ×2(:838/:840 — spot에서 아직 stale 확인) + Appendix C stale ×10 | P6-8 adjudicated 큐 — 무변경 유지 (P7-9 무접촉 증명) |

### 잔여 리스크

1. **:198 실데이터 E2E 미실행**: GITHUB_TOKEN + 로컬 LLM 엔드포인트 오너 대기 — 픽스처 수준
   통합이 대체(전 경로 테스트 pin). 실데이터 관측은 오너 연결 후 권장.
2. **E2E 경계**: 통합 테스트는 jsdom 기반 — 실브라우저·실백엔드 아님 (§14.8 정직 기록과 일치).
3. **Windows symlink skip 4건**: CI ubuntu에서는 0 skip 기대 (P5-7/P6-8 관행 정합).
4. **감사 중 HEAD 이동**: 4d1a25c(state 전용)가 커맨드 실행 도중 도착 — 제품 트리 f0626da
   동일성으로 무해. 후속 QA 기준선은 4d1a25c 제품 트리 = f0626da로 고정 권장.
5. **criterion 유일성 미강제**: 스키마 결정 오너 큐 (R-Y8.3) — 장기 다중 평가 축적 시 그룹핑
   재논의.

## 금지 사항 준수 확인

- 읽기 전용 — 코드/문서/테스트 수정 0. 산출물 = 본 보고서 1건 + 저장소 외부 scratch 스크립트
  3건(citation dump/identity/contamination). commit/push 0 (settlement = Coordinator 영역).
- 커맨드 계약 외 destructive 명령 0. 분석 저장소 코드 실행 0. 외부 네트워크 호출 0 (테스트
  스위트의 MockTransport/픽스처 제외; openapi()는 in-process; canary probe는 순수 함수
  in-process — 분석 대상 저장소·외부 엔드포인트 무접촉).
- DB 파일 무접촉 (alembic 읽기 방향 대조만 — round trip은 P6-1 기록 인용, 스펙대로 QA는 체인만).
- 시크릿 로깅 없음 (canary는 테스트 픽스처 관행의 합성 문자열만).
- 보고서 인용 신뢰 0 — 전 수치·인용 직접 실행/실측 (이전 보고서는 방법론 참조만).
- `worker_done` 1건으로 종료.

## 워커 결정 기록 (AGENTS.md 규칙 7 — smallest reasonable choices)

| # | 결정 | 근거 |
|---|---|---|
| W-Q1 | 백그라운드 pytest 체인 출력 절단 시 foreground 재실행 + exit 코드 직접 관측 | 요약 행만으로는 exit 계약 증명이 아님 — `PYTEST_EXIT:0` 직접 확보 |
| W-Q2 | 인용 41행 전수 = 스크립트 dump(저장소 외부) + 전 행 판정; 약칭 행로 17건은 명시 매핑 테이블 해소 | 전수 요구(스펙) + 행 번지의 기계적 대조 신뢰성 |
| W-Q3 | 보고서 스캔 9건 (스펙 "7건"의 superset) | 누락 리스크 회피 — safer side |
| W-Q4 | canary probe는 실측 서명 기준 (_sanitize_output(text, token) 2인자) | P6-8 서술은 1인자 인상 — 현행 시그너처가 권위 |
| W-Q5 | th scope="col" 검증 = 27 occurrence 전수 분류 (실효 23 + 커멘트 4) | 단순 카운트(27)와 문서 주장(23)의 차이를 문서 자신의 "커멘트 4건 제외" 조항으로 해소 — 정확 일치 확인 |
| W-Q6 | "44행" identity 주장은 불일관 대신 counting convention 노트(NC-D)로 기록 | fence 제외 독해가 self-consistent하고 identity 자체는 전 행 검증 통과 |
| W-Q7 | openapi 18 경로는 app.openapi() in-process 실측 | STATE.md 인용 신뢰 대신 독립 관측 (무네트워크·무DB) |

## 보고서 자기 검사 (오염 스캔 — P5-7/P6-8 선례)

- 초안 자기 스캔(동일 스크립트, UTF-8 명시 디코드): **8건 감지**(행 166/223/240/372 — CJK 문자열
  4개: U+5185 U+5BB9 U+4E0E / U+884C U+6570 / U+5904 / U+5904 U+7684 — 작성 중 유입). 스펙 원칙
  "QA 보고서가 오염원이지 감찰 제외 대상이 아니다"(P5-7/P6-8/P7-9 선례)가 적발 메커니즘으로 작동했다.
- 조치: 전 건 한글 대응어로 치환(오염 어는 본 보고서에 리터럴 재기재하지 않고 코드포인트로만 기술)
  + 동시 비오염 오타 6건 교정(미강제/관측 노트/전용/기록/충족 주장 부재/공백).
- 최종본 재스캔 결과: **오염 0건** — 한자/가나/키릴/태국문/ZWSP/라틴확장 0, 디코드 실패 0.
  양성 대조 4문자 감지/음성 대조 0 재확인(R-Q8 SELFTEST OK).