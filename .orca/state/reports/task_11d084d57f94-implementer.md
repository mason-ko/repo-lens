# Phase 7-4: frontend 셸(7라우트) + 공통 상태 컴포넌트 + API 클라이언트 확장 + Settings 화면 — Implementer Report

- Task ID: task_11d084d57f94
- Dispatch ID: ctx_40f31d1df3fa
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Coordinator ruling R-F1~R-F6 그대로 frontend 제품 셸 기반을 완성했다. (1) **http.ts 추출**:
`request`/`parseErrorDetail`/`ApiRequestError`/`fallbackCode`(+`ApiErrorDetail` interface)를
`repositories.ts`에서 `api/http.ts`로 이동하고 repositories.ts는 import + 재수출로 public
surface를 유지 — 기존 테스트 76/76 green이 회귀 증명이고, 이동 코드는 HEAD 대비
byte-identical로 기계 확인했다(class/request/fallback 전수). 유일 동작 변경은 ruling 지시대로
`parseErrorDetail`의 **plain-string detail 확장** — Phase 7 fixed message(`{"detail":
"repository not found"}` 등)가 message verbatim + `HTTP_<status>` fallback code로 통과하고
객체 detail 경로(sync/clone 어휘)는 불변. (2) **클라이언트 5종**: `api/{analysis,evaluation,
decision,reevaluation,settings}.ts` — 라우터 미러, contract-pinned docstring(백엔드 라우터
contract 블록 **verbatim 이식** — 5종 전수 mechanically identical 확인), interface 1:1 포팅
(`RepositoryOut`은 repositories.ts type import 재사용), fetch 12종(조회 9 + POST 3 —
recordDecision/spec/reevaluation trigger). (3) **라우트 테이블 7+catch-all**: `App.tsx`가
라우트 테이블 + 셸 레이아웃(nav 3링크 + `<Outlet/>`) 소유, `main.tsx`는 providers 유지
(단일 Route 래퍼 제거). placeholder 5종은 공유 `PlaceholderPage`(title + 정직 note),
RepositoriesPage는 `/repositories`로 이동, SettingsPage는 이 wave 완전 구현. (4) **공통 상태
컴포넌트**: `components/StateViews.tsx`(LoadingState/EmptyState/ErrorState — RepositoriesView
a11y 관행 계승: `aria-busy="true"`/`animate-pulse`/`role="alert"`+retry). (5) **Settings 화면**:
`hooks/useSettings.ts`(factory export 관행) + `SettingsPage`(연결) + `SettingsView`(표현 —
비시크릿 4필드 verbatim, llm_enabled 배지, secret 경계 안내, **llm_enabled=False 재평가 409
게이트 진단 가이던스**). 신규 테스트 **26건**(http 5 / clients 8 / settings hook 2 /
SettingsView 6 / App 셸 5) 포함 전체 vitest **102 passed**(기준선 76 + 신규만 증가), 명령
계약 4종 전부 exit 0(npm ci/lint/test/build). **backend/docs/package.json 무접촉**(git status
증명 — backend 731+4 불변 전제, 백엔드 커맨드 재실행 불요). 커밋은 수행하지 않았다(과제
범위 아님 — Coordinator settlement).

### 워커 결정 기록 (AGENTS.md 규칙 7 — smallest reasonable choices, objection 시 조정 가능)

| 결정 | 선택 | 근거 |
|---|---|---|
| **W-1 `ApiErrorDetail` 동이동 + 재수출** | ruling 이동 목록(request/parseErrorDetail/ApiRequestError/fallbackCode)에 없는 interface지만 `parseErrorDetail`의 반환 타입이므로 http.ts로 함께 이동, repositories.ts는 `export type` + value 재수출 | http.ts는 하위 계층(self-contained)이어야 함 — repositories.ts→http.ts 타입 순환 import보다 재수출이 clean; public surface(import 경로)는 ruling 요구대로 불변(기존 consumer/tests 경로 그대로) |
| **W-2 string-detail code 경로** | `parseErrorDetail`이 string detail에 `fallbackCode(response.status)`를 직접 적용(code: string interface 유지); `request`의 `detail?.code ?? fallbackCode(...)`는 unparseable body용으로 그대로 유지 | ruling "code는 기존 HTTP_<status> fallback 유지"를 interface 변경 없이 달성; 401/429/502 P1 테이블도 string detail에 동일 적용 |
| **W-3 RepositoriesView 미개선** | StateViews는 새 컴포넌트로만 제공, RepositoriesView는 리팩토링하지 않음 | R-F4 스코프는 "Settings 화면에서 사용, P7-5+ 재사용 기반"; RepositoriesView 리팩토링은 무관 변경 + 기존 30여 테스트 회귀 리스크. markup 관행(클래스/a11y)은 정확히 미러해 P7-5+ 전환 용이 |
| **W-4 SettingsView stale 경고** | ruling "상태 3종"에 stale(refetch 실패 + 기존 데이터) inline 경고 1줄 추가(RepositoriesView "목록 갱신 실패" 관행 계승) + 테스트 1건 | refetch 실패를 조용히 무시하지 않기 위함; 주 3-state 분기는 유지(ErrorState는 data===null일 때만) |
| **W-5 gating 가이던스 분기** | `llm_enabled=False` 분기만 구현(ruling 명시); `llm_model=""` 제2 409 게이트는 빈 필드 표시로 진단 가능 — 명시 가이던스는 P7-5+ 필요 시 | ruling 스코프 준수; 제2 게이트 문구는 백엔드 fixed message("reevaluation requires llm model to be configured")와 1:1 대응이라 화면 wave에서 추가 용이 |
| **W-6 placeholder 제목/nav 라벨** | placeholder title = DEVELOPMENT_PLAN 화면명 영문 그대로(Dashboard/Repository Detail/Evaluation Review/Evidence Explorer/Decision History), nav 라벨 = 한국어(대시보드/저장소/설정 — ruling 문구), NotFound는 PlaceholderPage 재사용(title/note 만 교체) | 화면명은 문서 source-of-truth verbatim(번역 발명 금지); nav는 ruling이 한국어로 지시; NotFound 별도 파일은 "최소" 요구에 불필요 |
| **W-7 id path interpolation** | `encodeURIComponent` 없이 template interpolation verbatim | id는 API 응답의 서버 발행 UUID 문자열(사용자 입력 아님); backend malformed==404 규율이 방어선 — 인코딩 발명 불요(analysis.ts docstring에 기록) |
| **W-8 테스트 26건(추정 ~16-20 초과)** | clients 8(함수 12종 전수 path/method/body+parse pin) + App 5(라우트 8종 전수 렌더) + SettingsView 6(W-4 포함) | 과소가 아닌 표면 completeness — 12 fetch 함수/8 라우트/3 상태+gating 전부에 테스트 존재; 건수 범위는 과제의 추정치임을 기록(P7-3 W-9 선례) |
| **W-9 trailing newline** | 신규 파일은 trailing newline 없음 — frontend HEAD 관행(확인한 8파일 중 7개가 NO-NL, worker-era 파일 전체) | App.tsx의 scaffold-era NL만 outlier; frontend 명령 계약에 formatter gate 없음(oxlint/tsc/vite 무관). P7-3의 ruff 교정은 backend 한정 관행 |
| **W-10 MemoryRouter 폴백 불요** | 라우트 테스트는 MemoryRouter + renderToStaticMarkup 그대로 수행 | react-router 8.5.5 MemoryRouter는 SSR-safe 실측 통과 — ruling이 허용한 "라우트 테이블 데이터 export 폴백"은 사용하지 않음 |

## Files

- `frontend/src/api/http.ts`: **신규** — 공유 HTTP plumbing(R-F1): `request<T>`(export), `ApiRequestError`(export), `ApiErrorDetail`(export), `FALLBACK_CODES`/`fallbackCode`/`parseErrorDetail`(private). 유일 동작 변경: `parseErrorDetail` plain-string detail 분기(message verbatim + fallbackCode). 이동 코드 3종은 HEAD repositories.ts와 byte-identical 기계 확인.
- `frontend/src/api/repositories.ts`: **수정(plumbing만)** — contract docstring(:1-40) **무수정**, interface/fetch/describe*Error 전부 불변; 이동 블록(~82행) 삭제 + `import { ApiRequestError, request } from './http.ts'` + 재수출 2줄(value + type). `apiBaseUrl` import 제거(request 이동으로 미사용 — noUnusedLocals).
- `frontend/src/api/analysis.ts`: **신규** — R-F2 클라이언트(라우터 미러). contract 블록 verbatim 이식(백엔드 analysis.py — mechanical identical 확인). `RunStatus`/`FactCategory`/`FactAvailability`/`FactSourceType` union(backend Literal mirror) + `AnalysisRunOut`(11필드)/`RunFactOut`(value: unknown — availability 규율 passthrough)/envelope 2종 + fetch 4종(getRepository/listAnalysisRuns/getAnalysisRun/listRunFacts). `RepositoryOut`은 repositories.ts type import 재사용.
- `frontend/src/api/evaluation.ts`: **신규** — contract verbatim 이식(evaluation.py). `RecommendedCategory`/`EvaluationConfidence`/`RecommendationConfidence`(독립 mirror 2종 — domain autonomy 계승) + `EvaluationOut`(9필드 — score nullable passthrough)/`RecommendationOut`(9필드)/envelope 2종 + `ImprovementSpecResponse` + fetch 3종(listEvaluations/getRecommendation/postImprovementSpec — bodyless POST).
- `frontend/src/api/decision.ts`: **신규** — contract verbatim 이식(decision.py). `FinalCategory`(6종 — 사용자 경로 전부 유효 R-D2.1) + `DecisionOut`(6필드)/`DecisionRequest`(request body — final_category plain string)/envelope 2종 + fetch 3종(recordDecision JSON body/getCurrentDecision/listDecisionHistory).
- `frontend/src/api/reevaluation.ts`: **신규** — contract verbatim 이식(reevaluation.py). `ReevaluationResponse`(run/evaluations_count/recommendation — AnalysisRunOut은 analysis.ts, RecommendationOut은 evaluation.ts type import 재사용 — backend 공유 schemas 미러) + fetch 1종(triggerReevaluation — bodyless POST). R5 게이트 409/FAILED run 정직 상태 docstring 기록.
- `frontend/src/api/settings.ts`: **신규** — contract verbatim 이식(settings.py). `LlmSettingsOut`(비시크릿 4필드) + fetch 1종(getLlmSettings). 비시크릿 경계(R-D3) + gating 진단 표면 지위 docstring.
- `frontend/src/components/StateViews.tsx`: **신규** — R-F4: `LoadingState`(count prop, 기본 3행)/`EmptyState`(message)/`ErrorState`(message + onRetry + retryLabel 기본 "다시 시도") — RepositoriesView markup/a11y 관행 정확 미러(`aria-busy="true"`/`animate-pulse`/`role="alert"`/동일 tailwind 클래스).
- `frontend/src/pages/PlaceholderPage.tsx`: **신규** — R-F3 공유 placeholder(title + note 기본 "후속 Phase 7 wave에서 구현 예정입니다.").
- `frontend/src/hooks/useSettings.ts`: **신규** — R-F5: `settingsQueryKey = ['settings', 'llm'] as const` + `settingsQueryOptions` factory + `useLlmSettings`(useRepositories 관행 — factory export, DOM 없음).
- `frontend/src/pages/SettingsPage.tsx`: **신규** — 연결 컨테이너(isPending/error/data/refetch → SettingsView props; 읽기 전용이라 invalidation 배선 없음).
- `frontend/src/pages/SettingsView.tsx`: **신규** — 표현(R-F5): 상태 3분(showFullError/error+data stale 경고/loaded) + 4필드 verbatim 행(lbl=wire 필드명, llm_enabled 배지 활성/비활성 green/amber) + secret 경계 note + `llm_enabled=False` gating 가이던스(409 거부 + 이 화면 진단 + .env 활성화). StateViews 사용.
- `frontend/src/App.tsx`: **수정** — R-F3 라우트 테이블 + 셸: `AppShell`(nav 3링크 NavLink active 스타일 + `<Outlet/>`, pathless layout route) + 라우트 8종(아래 최종 형태). scaffold 주석 갱신(셸 기술).
- `frontend/src/main.tsx`: **수정** — providers 유지 + `<App />` 직접 렌더(단일 `<Route path="/">` 래퍼 제거 — R-F3).
- `frontend/src/test/fixtures.ts`: **수정(additive)** — R-F6 item 5: builder 6종 추가(`makeAnalysisRun`/`makeRunFact`/`makeEvaluation`/`makeRecommendation`/`makeDecision`/`makeLlmSettings`) + type import 확장. 기존 builder 무수정.
- `frontend/src/api/http.test.ts`: **신규** — 테스트 5건(Verification 목록 참조).
- `frontend/src/api/clients.test.ts`: **신규** — 테스트 8건(클라이언트 5종 표면 pin).
- `frontend/src/hooks/useSettings.test.ts`: **신규** — 테스트 2건(QueryObserver factory 구동).
- `frontend/src/pages/SettingsView.test.tsx`: **신규** — 테스트 6건(상태 3종 + stale + gating 분기).
- `frontend/src/App.test.tsx`: **신규** — 테스트 5건(라우트 8종 렌더 + nav 3링크; MemoryRouter + renderToStaticMarkup).
- `.orca/state/reports/task_11d084d57f94-implementer.md`: 본 보고서.
- **무변경(읽기 전용 확인):** `backend/**` 전체(731+4 불변 — git status 출력 없음), `docs/**`, `frontend/package.json`/`package-lock.json`(의존성 목록 금지 범위), `frontend/src/{pages/Repositories*,hooks/useRepositories,config.ts,index.css}`(기존 관행 원본), `vite.config.ts`, `.oxlintrc.json`.

## Verification

모든 명령 cwd `frontend/`. 명령 계약 4종 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| 기준선 확인 | PASS | `npx vitest run` = **76 passed (76)** — task 스펙 기준선과 일치(구현 전 실측) |
| #1 `npm ci` | PASS | exit 0 — lockfile 동기( package.json 무수정), 0 vulnerabilities |
| #2 `npm run lint` (oxlint) | PASS | exit 0, warning 0(초기 clients.test 미사용 변수 1건 수정 후) |
| #3 `npm test` (vitest — 최종) | PASS | **102 passed (102)** = 기준선 76 + 신규 26만 증가; npm ci 이후 재실행으로도 102 확인 |
| #4 `npm run build` (tsc -b + vite build) | PASS | exit 0 — 151 modules transformed, dist 산출물 생성 |
| http.ts 추출 회귀 증명 | PASS | extraction 직후 기존 6파일 **76/76 green**(repositories.test 30여 건 전수 포함 — public surface 불변의 행위 증명); 이동 코드 byte-identical 기계 비교: `ApiRequestError` class identical=true / `request` fn identical=true(export 키워드 제외) / `FALLBACK_CODES`+`fallbackCode` identical=true |
| repositories.ts contract docstring 무수정 | PASS | `git diff` hunk이 import(:41) + 이동 블록 삭제(:130-217)뿐 — docstring(:1-40) 영역 hunk 없음 |
| string-detail 확장 동작 증명 | PASS | `http.test.ts`: 404 `{"detail":"repository not found"}` → message verbatim + `HTTP_404`; 409 gate message → verbatim + `HTTP_409`; 객체 detail(401 AUTH_FAILED/422 array) 불변 회귀 pin; `useSettings.test.ts` 500 string detail → ApiRequestError.message="internal error" verbatim 통과 |
| contract 블록 drift 검사 | PASS | 백엔드 라우터 5종 ```text 블록 vs frontend 이식본 mechanical diff — **5종 전수 IDENTICAL**(JSDoc ` * ` prefix 제거 후 byte 비교) |
| 라우트 테이블 실측 | PASS | `App.test.tsx`: 라우트 8종 전수 MemoryRouter 렌더 — placeholder 5(title+note), /repositories(RepoLens+skeleton), /settings(Settings+skeleton), catch-all(NotFound, pending-note 아님), nav 링크 3(href/라벨) |
| backend/docs/의존성 무접촉 | PASS | `git status --short` = frontend/src 변경만(수정 4 + 신규 15 + 보고서); `git diff --stat -- backend/ docs/ frontend/package.json frontend/package-lock.json` 출력 없음 |
| 외부 문자 오염 스캔 | PASS | 신규/수정 20파일 non-ASCII 클래스 전수 스캔: Hangul + EM DASH + § + · + → + en-dash뿐(전부 기존 관행 — §/·/→는 frontend HEAD 원본 사용, en-dash는 repositories.ts 기존) — **CJK ideograph/CJK 구두점/fullwidth 0** |
| 시크릿 노출 없음 | PASS | Settings 화면은 비시크릿 4필드만 렌더(contract R-D3 passthrough); 토큰 핸들링/로깅 경로 없음; fixtures의 합성 값은 전부 synthetic |
| shell=True/저장소 코드 실행/외부 전송 없음 | PASS | frontend 순수 렌더/조회 코드 — 실행 경로 없음; fetch는 apiBaseUrl(로컬)만; 테스트는 fetch mock(외부 호출 0) |
| 줄끝 일관성 | PASS | 신규 파일 LF, trailing newline 없음 — frontend HEAD 관행(확인 8파일 중 7개 NO-NL; W-9). autocrlf warning은 저장소 공통 정보성 출력 |

### 신규 테스트 26건 목록 (기능 영역 매핑)

- **http.ts (R-F1 plumbing pin) 5건:** string detail verbatim(404 repository not found + 409 gate message, fallback code HTTP_404/HTTP_409) / 객체 detail 불변(sync 401 AUTH_FAILED message verbatim + clone 422 array detail → HTTP_422 generic — P1 회귀) / fetch 실패 → status 0 + NETWORK_ERROR / unparseable body → HTTP_500 + "요청 실패 (HTTP 500)" + retryAfter null / 객체 detail retry_after 파싱(42 → 42)
- **clients 5종 (R-F2) 8건:** analysis detail pair(getRepository/getAnalysisRun path+parse) / analysis list pair(listAnalysisRuns/listRunFacts envelope) / evaluation(listEvaluations envelope + postImprovementSpec bodyless POST `{method:'POST'}` + markdown parse) / evaluation recommendation(200 parse + **200+null 상태** — "결측은 부정 사실 아님") / decision(recordDecision JSON body 3필드 verbatim + DecisionOut parse) / decision(current 200+null 상태 + history envelope) / reevaluation(triggerReevaluation bodyless POST + run/count/recommendation envelope) / settings(getLlmSettings path + 4필드 parse)
- **settings hook 2건:** QueryObserver pending→success(4필드 payload) / 실패 시 ApiRequestError(string detail verbatim 포함) + query key stability(['settings','llm'])
- **SettingsView 6건:** loading(skeleton a11y) / error(message+다시 시도+role=alert) / stale(refetch 실패 + 기존 데이터 → inline 경고, retry 버튼 없음) / loaded(4필드 verbatim — wire 라벨/값/배지 클래스/secret 경계 note) / gating 분기(llm_enabled=false → 비활성 배지+409 가이던스 / true → 가이던스 부동)
- **App 셸 5건:** placeholder 5라우트(title+정직 note) / /repositories 마운트(첫 페인트 skeleton) / /settings 마운트 / catch-all(NotFound — pending note 아님) / nav 3링크(대시보드//저장소//설정/ href)

## Acceptance criteria

- [x] frontend 커맨드 계약 4종 exit 0 — npm ci(0) / lint(0, warning 0) / test(**102 = 76+26**, 신규만 증가) / build(0). 신규 건수 26은 추정 ~16-20 초과 — W-8(표면 completeness, P7-3 W-9 선례)
- [x] http.ts 추출 + string-detail 확장, 기존 테스트 green 유지 — 76/76 green(extraction 직후 실측) + 이동 코드 byte-identical + contract docstring 무수정(diff hunk 증명) + string/객체 detail 양쪽 pin
- [x] 클라이언트 모듈 5종 contract-pinned — contract 블록 5종 mechanical IDENTICAL + fetch 12종 path/method/body/parse pin(clients.test 8건) + interface 1:1 포팅(RepositoryOut 재사용 포함)
- [x] 라우트 테이블 7+catch-all — App.test 라우트 8종 전수 렌더 + nav 3링크 + 셸(Outlet) 실측
- [x] Settings 화면 4필드 + gating 가이던스 — SettingsView.test 6건(verbatim/note/gating 분기/stale) + useSettings factory 2건
- [x] backend 무접촉(731+4 불변 전제) — git status/diff 증명(백엔드 커맨드 재실행 불요 — 무변경)
- [x] 신규 의존성 불요 — package.json/package-lock.json 무수정(diff 출력 없음)

## Risks and limitations

- **placeholder 5종은 파라미터 미표시** — `/repositories/:repositoryId`·`/analysis-runs/:runId/*` placeholder는 title/note만 렌더(worst-case "최소" 요구). P7-5~7 화면이 params를 사용하게 된다.
- **nav 저장소 링크 prefix-active** — NavLink 기본 prefix 매칭으로 `/repositories/:id`에서도 저장소 링크가 active(의도된 UX — explorer/detail이 같은 섹션). 대시보드 링크는 v8에서 root 전용(문서화됨).
- **llm_model 빈 문자열 표시** — verbatim 규칙상 빈 model은 빈 필드로 렌더(제2 409 게이트 상태); 가이던스는 ruling 스코프대로 enabled=False 분기만(W-5). P7-5+에서 보강 가능.
- **react-query SSR 첫 페인트 비결정성 없음 전제** — 라우트 테스트는 첫 페인트(pending) 상태만 어서션(RepositoriesPage.test 선례 — fetch resolve 전 스냅샷). 에러 UI는 view 레벨에서 증명(SettingsView.test).
- **StateViews/RepositoriesView 중복 상태** — W-3대로 리팩토링하지 않아 로딩/에러/빈 마크업이 두 곳에 공존(클래스 동일). P7-5+ 전환 시 RepositoriesView를 StateViews로 수렴시키면 해소.
- **describe*Error guidance 부재(의도됨)** — Phase 7 코드(AUTH_FAILED 외)용 guidance는 ruling대로 P7-5+ 화면 wave에서 필요 시점에 추가. 현재 Phase 7 오류는 message verbatim passthrough로 사용자에게 노출된다.

## Remaining work

- P7-5~P7-7: Dashboard/Repository Detail/Evaluation Review/Evidence Explorer/Decision History 화면 구현(placeholder 교체) + Explorer 개선(필터/정렬 :192) + 분석 진행 상태 UI(:191) + 재평가 트리거 화면(triggerReevaluation 클라이언트는 준비됨).
- P7-8: E2E/통합 UI 테스트(:201), 데스크톱 사용성 검증(:195).
- 선택: RepositoriesView → StateViews 수렴(W-3), SettingsView 제2 게이트 가이던스(W-5), Phase 7 코드용 describe*Error guidance.
- Coordinator settlement 후속: 본 보고서 + 코드 커밋은 Coordinator 책임(과제 범위 아님).