# Phase 8-6 Comparison UI - 비교 화면 (wave 6/8 - Flow C 프론트엔드 표면) - Implementer Report

- Task ID: task_56db5fa4752b
- Dispatch ID: ctx_b5a617bc7b09
- Report outcome: SUCCEEDED
- Date: 2026-12-28

## Summary

P8-6으로 Flow C(PRD :51-55)의 프론트엔드 표면을 신규 추가했다: `api/comparison.ts`(contract 블록 = backend `routes/comparison.py` docstring :39-101의 기계적 미러 + wire 타입 미러 5종), `hooks/useComparisons.ts`(pair-정규화 query key + 트리거 mutation options factory), `pages/ComparisonPage.tsx`(state owner) + `ComparisonView.tsx`(표현 계층) + `comparisonHelpers.ts`(순수 어휘/오류 매핑), 테스트 파일 4종(신규 테스트 48개). `App.tsx`에 8번째 화면 라우트 `/comparisons` + NAV_LINKS 4번째 항목('비교') + docstring 이력을 추가하고 `App.test.tsx`에 mount/nav pin 2개를 확장했다(기존 pin 무수정). **frontend 한정** — backend/domain/docs/migration 무접촉(`git status` proof: 변경 14파일 전부 `frontend/src` 하위 + 본 보고서). 전체 스위트 260+54=314 passed(36 파일)로 정확히 일치하고, 4커맨드 계약(npm ci / lint / test / build) 전부 exit 0. commit/push는 수행하지 않았다(Coordinator 영역).

## Files

신규 9파일(계측 `wc -l`):

- `src/api/comparison.ts` (197줄): contract docstring 블록(backend comparison.py :39-101 verbatim 미러 — drift 금지) + 타입 미러(`RelationType` 4값 union verbatim, `ComparisonRelationOut` 8필드, `ComparisonSkipOut`, `ComparisonTriggerRequest` 2키, `ComparisonTriggerResponse` relations+skips, `ComparisonListResponse` items+count) + `triggerComparison`(POST) / `listComparisons`(GET query 2키) — 전부 공유 `request()` 사용.
- `src/hooks/useComparisons.ts` (122줄): `comparisonsQueryKey(a,b)` = `['comparisons', ...[a,b].sort()]`(pair-정규화 — backend 목록은 order-agnostic), `comparisonsIdleQueryKey`(미선택 상태, `enabled:false`), `comparisonsQueryOptions` + `useComparisons`, `triggerComparisonMutationOptions`(onSuccess = exact pair key 무효화 — swap 순서 포함) + `useTriggerComparison`.
- `src/hooks/useComparisons.test.ts` (182줄, 테스트 6개): QueryObserver/MutationObserver DOM-free — key 정규화, caller-order URL 직렬화, disabled idle 상태(fetch 0 호출 pin), mutation 무효화가 swap 순서를 커버, verbatim rejection(409/422/502).
- `src/pages/ComparisonPage.tsx` (80줄): state owner — `useRepositories`(공유 `['repositories']` key, 신규 query 발명 없음), pair 선택 `useState`(클라이언트 전용, 영속화 없음), `triggeredPair` order-sensitive 매칭(설명 A/B 어휘가 호출 순서를 기술하므로 A/B swap은 envelope을 목록 표면으로 되돌림).
- `src/pages/ComparisonView.tsx` (414줄): 표현 계층 — 저장소 쌍 선택 섹션(ErrorState/LoadingState/빈 저장소/단일 저장소 guidance/2 selects + stale 경고), 비교 결과 섹션(트리거 버튼 `disabled={!pairReady || isTriggering}`, 페어 미완성 시 EmptyState guidance, 트리거 envelope/목록 표면, 실패 guidance 분기), skips 섹션(보류 차원 시각화), RelationCard 8필드 렌더.
- `src/pages/ComparisonView.test.tsx` (338줄, 테스트 24개): renderToStaticMarkup + MemoryRouter — 선택 상태, 페어 게이팅(`disabled=""` pin), 트리거 envelope 표면, 목록 표면, 실패 guidance(R-86.4 전 분기).
- `src/pages/comparisonHelpers.ts` (190줄): `relationTypeBadge`(4값 — 코드 verbatim 보존 + 한글 라벨), `skipReasonLabel`(5 코드 verbatim + 기본 passthrough), `similarityScoreBadge`(null='보류' / int), `formatComparisonSummary`, `describeComparisonError`(kind 7종: gate/conflict/edge/repository/incomplete/network/other — fixed 메시지 verbatim 상수 매칭).
- `src/pages/comparisonHelpers.test.ts` (173줄, 테스트 16개): 어휘 + 코드 verbatim pin, POSSIBLE_DUPLICATE='중복 가능성'(단정 '중복' 아님), score 보류/실제 0, summary 문구, 오류 매핑 8분지 전체.
- `src/integration/comparison.integration.test.tsx` (187줄, 테스트 2개, jsdom): Flow C 경로 — 쌍 선택(disabled true→false pin) → 목록 empty → 트리거 → summary + 관계 행 + skips 렌더 + 목록 무효화(listCalls 1→2); A/B swap이 envelope을 지우고 목록 표면으로 복귀.

변경 5파일:

- `src/App.tsx`: docstring 이력(8번째 화면 + 전역 링크 4개 + '비교' = ARCHITECTURE "Comparisons"의 한글 렌더링) + `ComparisonPage` import(alphabetical 선두) + NAV_LINKS 4번째 `{ to: '/comparisons', label: '비교' }` + 라우트 `/comparisons`.
- `src/App.test.tsx`: docstring 이력 추가 + 신규 테스트 2개(`/comparisons` mount pin — first paint, 4번째 nav link pin — `href="/comparisons"` + `>비교</a>`). 기존 pin 전부 무수정.
- `src/api/clients.test.ts`: docstring(6번째 pin 클라이언트) + 신규 describe 'comparison client (P8-5 contract)' 테스트 3개 — 트리거 body pin(2키), 목록 query pin(`?repository_a_id=...&repository_b_id=...`), 정직한 200 empty.
- `src/integration/navigation.integration.test.tsx`: docstring 확장 노트 + 신규 테스트 1개 — Dashboard → 전역 nav '비교' 클릭 → Comparison 화면 h1 + 트리거 버튼(smoke). 기존 테스트 무수정.
- `src/test/fixtures.ts`: docstring + `makeComparisonRelation`(PURPOSE_SIMILARITY, score 85, grounding evidence id 1개) + `makeComparisonSkip`(PURPOSE_SIMILARITY, 'no_citable_evidence') 빌더 추가.

무접촉 경로 확인: `git status` = 변경 5 + 신규 untracked 9 전부 `frontend/src` 하위(+ 본 보고서); backend/domain/persistence/docs/migration 변경 0. 빌드 산출물 `dist/`는 gitignore(저장소 :29 / frontend :11)로 경계 무오염.

## 설계 결정 (워커 결정 큐 - R-86.9 기록 필수 항목)

### 1. nav 라벨 = '비교'

ARCHITECTURE 어휘 "Comparisons"의 한글 렌더링. 기존 3개 링크(대시보드/저장소/설정)와 동일한 한글 관행. 4번째(마지막) 위치 — 화면 이력과 평행.

### 2. pair 선택 UX = 2 select, 클라이언트 전용

`저장소 A` / `저장소 B` 2 select(id `comparison-repository-a/b`, label pin 가능). 선택은 `useState` — 영속화 없음(URL/저장소/state 모두). 셀프 페어(a==b) → 트리거 disabled + 정직한 guidance('서로 다른 저장소 두 개를 선택하세요' — 422 edge를 트리거 전에 미러하되 422 표시 경로는 helper에 유지). 저장소 <2 → 선택-미완성 guidance(EmptyState family, 오류 아님). 저장소 0 → 정직한 empty('저장소가 없습니다…'). 목록 재표시 메커니즘 = 트리거 envelope 우선 + 하단 목록 표면(결정 7).

### 3. evidence deep link 없음

evidence id별 run 귀속이 현재 wire 계약에 모델되지 않음(`evidence_ids`는 id 배열만 — P8-5 handoff :82 "excerpt/content_hash 없음"). cross-run attribution 매핑의 발명은 금지(R-86.3)하므로 섹션 note로 정직하게 기록: "Evidence id는 비교 주장의 grounding 참조입니다 — id별 run 귀속은 비교 행에 포함되지 않습니다." chip은 mono 리스트로 렌더링(FR-08 grounding 참조 표면).

### 4. query key 설계 = pair-정규화(sorted) + exact 무효화

`['comparisons', ...[a, b].sort()]` — backend 목록이 order-agnostic(P8-5 테스트 pin)이므로 A/B swap이 동일 캐시를 공유. 미선택/셀프 페어는 idle key `['comparisons', 'unselected']` + `enabled:false`(fetch 0 호출 pin). mutation onSuccess는 `comparisonsQueryKey(trigger.repository_a_id, trigger.repository_b_id)` + `exact:true` — 정렬된 key이므로 caller 순서 무관하게 무효화(테스트: listCalls 1→2, swap 커버).

### 5. integration 접근 = 신규 파일 + nav smoke 확장

신규 `comparison.integration.test.tsx`(jsdom docblock — Flow C 전체 경로: 선택 → 트리거 → envelope → 무효화 → 목록; A/B swap envelope 클리어) + 기존 `navigation.integration.test.tsx`에 Dashboard→Comparison nav smoke 1개 확장(기존 테스트 무수정). 선택 근거: Flow C 표면은 기존 nav smoke(대시보드→저장소)와 대칭인 전용 파일이 적절(결합 완화).

### 6. 표시 어휘 표 (코드 verbatim 경계 포함)

| wire 코드 | 표시 라벨 | 비고 |
|---|---|---|
| `TECH_STACK_SIMILARITY` | 기술 스택 유사성 | blue badge; 코드 verbatim 병기 |
| `STRUCTURE_SIMILARITY` | 구조 유사성 | blue badge; 코드 verbatim 병기 |
| `PURPOSE_SIMILARITY` | 목적 유사성 | blue badge; 코드 verbatim 병기 |
| `POSSIBLE_DUPLICATE` | **중복 가능성** | amber badge — 가능성 어휘, 단정 '중복' 금지 |

skip reason 코드(5종 verbatim + 한글 라벨; 미등록 코드는 verbatim passthrough): `no_present_facts`=수집된 사실 없음 / `no_citable_evidence`=인용 가능한 근거 없음 / `unparseable_values`=값 해석 불가 / `no_usable_signals`=사용 가능한 신호 없음 / `deferred_judgement`=판정 보류. skip 행 = badge 라벨 + reason 코드 verbatim + 한글 라벨(relation_type 코드는 skip 행에 미표기 — 스펙의 verbatim 요구는 reason 코드; 관계 행은 라벨+코드 병기).

### 7. 목록 query 용도 = 재진입 표면 (트리거 우선 렌더)

트리거 응답이 완결 결과(R-Y4 폴링 거부)이므로: 트리거 직후는 envelope(`triggerResult`)가 상단 표면을 차지하고, 하단 목록 표면은 재진입/refresh 용도로 유지. `triggeredPair`는 order-sensitive — A/B swap 시 envelope이 클리어되고 목록 표면으로 복귀(설명의 A/B 어휘가 호출 순서를 기술하므로 swap 전 envelope은 사실과 어긋남). 목록 query는 공유 key이므로 mutation 무효화가 목록의 최신 상태를 보장(결정 4).

### 8. 기타 기록 결정

- **score 보류 규율**: `similarity_score` null → '보류' badge(회색), 실제 0은 '0'으로 렌더(P7-6 convention; DATA_MODEL :102/:147 — null은 0이 아니다). markup pin: `>보류</span>` / `not.toContain('>0</span>')`.
- **explanation text-only**: React 텍스트 노드만(dangerouslySetInnerHTML 0 — §10 untrusted content). escape pin: `&lt;script&gt;` 렌더 + `not.toContain('<script>')`.
- **오류 guidance 분기**: gate(409 LLM) → Settings 링크('LLM 평가 게이트 거부'), conflict(409) → 재분석 guidance('새 분석 run을 만들어...'), incomplete(502) → 'comparison did not complete' verbatim + '다시 시도해도 안전합니다', repository(404) → 쌍 재선택 guidance, edge(422) → '서로 다른 저장소 두 개로 쌍을 다시 선택하세요', network/other → 추가 줄 없음(fixed 메시지 자체가 충분). 전부 ErrorState/alert family.
- **zero-row 정직 상태**: 스킵 0 + 행 0 = '저장된 비교 행이 없습니다.'(오류 아님); 스킵 >0 + 행 0 = '...분석 정보가 부족한 차원은 보류되었습니다.'(완료 조건 4 시각화).
- **과거 행 자연 이탈**: UI는 '현재 비교'만 표시 — historical 행은 latest-run 해석 때문에 GET 표면에서 자연 이탈(P8-5 handoff :111), UI 측 추가 처리 없음.
- **테스트 스텁**: 전부 stubFetch + jsonResponse(`test/fixtures.ts`) — real endpoint 호출 0. 트리거 envelope 픽스처는 orchestration의 차원 분할 불변식(차원당 행 또는 skip, 동시 아님 — comparison_orchestration.py :531-587 검증)을 따라 TECH_STACK 관계 + PURPOSE skip으로 구성(run 1에서 위반을 발견해 수정 — 기록).

## P8-7 Handoff (R-86.9)

### 최종 UI 표면

```text
화면: Comparison (8번째 화면)
라우트: /comparisons (App.tsx Route)
전역 nav: 4번째 링크 '비교' (대시보드/저장소/설정/비교)
선택: 저장소 A / 저장소 B 2 select (클라이언트 전용, 영속화 없음)
트리거: '비교 실행' 버튼 (동기 POST — 응답이 완결 결과; 실행 중 '비교 실행 중…' + disabled)
표면: 저장소 쌍 선택 섹션 + 비교 결과 섹션 (envelope/목록) + 보류된 비교 차원 섹션
```

### 표시 규율 기록 (display discipline)

- **text-only 렌더**: explanation/evidence_ids = untrusted content(§10) — React 텍스트 노드 + mono chip만; dangerouslySetInnerHTML 0; 지시 추종 0; 코드 실행 0.
- **어휘 매핑**: 결정 6 표 전문 — 4 relation 타입 + 5 reason 코드, 코드 verbatim 경계 명시, POSSIBLE_DUPLICATE='중복 가능성'(가능성 어휘).
- **정직 상태**: score null='보류'(never 0, 실제 0은 0으로 표시), zero-row 200(스킵 presence로 보류 서술 구분), 단일/zero 저장소 guidance(오류 아님), 과거 행 자연 이탈('현재 비교'만 표시), stale refetch 경고(행 유지 + 인라인 경고).

### 오너 검토 요청 등급 요약

1. **nav 라벨 '비교'**: 한글 2음절 — 대안('저장소 비교' 등)은 nav 폭 어긋남 우려로 미채택. 오너 확정 불요나 기록용.
2. **pair 선택 메커니즘**: 2 select 클라이언트 전용(영속화 없음). 저장소 3+ 선택 UI(N-way)는 P8-5 오너 큐 #2(제품 결정)에 상속 — 현 표면은 pair 전용.
3. **evidence deep link 부재**: id별 run 귀속 미모델링 — cross-run 매핑 발명 금지. future wave에서 evidence id→run 조회 계약이 생기면 deep link 검토.
4. **POSSIBLE_DUPLICATE 어휘 '중복 가능성'**: 단정 '중복' 금지(R-86.3) — 오너 검토 등급(제품 어휘 결정).

### 워커 결정 큐 (전부 기록)

결정 1-8 전문: nav 라벨 / 2-select UX / deep link 없음 / pair-정규화 key + exact 무효화 / integration 파일 전략 / 표시 어휘 표 / 목록 query = 재진입 표면 / skip 행 rendering 규율 + 픽스처 분할 불변식.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| 기준선 vitest(변경 전) | PASS | 260 passed, 32 파일 — 스펙 기준선과 정확히 일치 |
| `npm ci` | PASS | exit 0(lockfile 재설치) |
| `npm run lint` | PASS | exit 0(oxlint — 성공 시 무출력 관행, 2회 반복 확인) |
| `npm test` | PASS | **314 passed (314), 36 파일** = 260+54 신규 정확 일치(+48 신규 4파일, App.test +2, clients.test +3, nav integration +1); 파일 수 32+4=36 일치 |
| `npm run build` | PASS | exit 0 — `tsc -b` + vite build(182 modules, dist 359.93 kB). **주의**: 첫 build는 exit 2(TS6196 `ComparisonPage.tsx` 미사용 타입 import — oxlint/vitest가 잡지 못한 항목) → import 제거 후 전체 체인 재실행, 4커맨드 전부 exit 0 재확인 |
| git 경계성 | PASS | `git status`: 변경 5 + untracked 9 전부 `frontend/src` 하위(+ 본 보고서); backend/domain/docs/migration diff 0; commit/push 미수행 |
| 오염 스캔 | PASS | 아래 오염 스캔 섹션: 변경 14파일 6-range 0 hit + chr() 양성 대조군 6/6 + 픽스처 삭제 확인 + 비Hangul dump(확립 기호만) |
| 온디스크 검증 | PASS | grep 마커: `App.tsx` :19/:33/:70(ComparisonPage import / NAV_LINKS / Route), `useComparisons.ts` :47/:55(query key), `fixtures.ts` :214/:235(빌더), `ComparisonView.test.tsx` :177(수정 코멘트) — 전 edit disk 도달 확인 |
| 안전 규칙 | PASS | explanation/evidence id text-only(지시 추종 0, 코드 실행 0), 시크릿 로깅 0, real network 0(전부 stubFetch), GitHub write 0, 저장소 스크립트 실행 0 |

## Acceptance criteria

- [x] R-86.1 신규 5파일(api/hooks/page/view/helpers) + 테스트 4파일; App.tsx 라우트+nav+docstring; App.test mount/nav pin(기존 pin 무수정); frontend 한정(backend 0 diff proof); TS 미러(8필드/4값 verbatim/envelopes/요청 2키) - Files, Git 경계성
- [x] R-86.2 공유 `['repositories']` key 재사용(신규 query 없음); 클라이언트 전용 선택; 셀프 페어 트리거 차단+guidance(422 표시 경로 유지); <2 저장소 EmptyState guidance; 0 저장소 정직 empty; 동기 트리거 disabled={isTriggering} - 결정 2, ComparisonView 테스트
- [x] R-86.3 관계 8필드/행; relation_type 코드 verbatim+라벨; score 정수/null='보류'(never 0); explanation text-only(innerHTML 0, escape pin); evidence_ids grounding chip(deep link 없음+note); skips 5코드 verbatim; zero-row 정직 200; POSSIBLE_DUPLICATE='중복 가능성'; '현재 비교'만 - 결정 3/6/8, 테스트 pin
- [x] R-86.4 fixed 메시지 verbatim(번역/재구성 없음); 409 LLM→Settings 링크; 409 conflict→재분석 guidance; 502→verbatim+재시도; 404→쌍 재선택; 422→fixed 어휘; NETWORK_ERROR→network family; ErrorState 사용 - 결정 8, describeComparisonError 8분지 테스트
- [x] R-86.5 NAV_LINKS 4번째('비교'); 라우트 /comparisons; App.tsx docstring 이력(8번째 화면 정직 업데이트); App.test 확장(기존 pin 무수정); nav smoke 통합 - 결정 1/5
- [x] R-86.6 request()+contract 블록 미러; 트리거 useMutation+options factory(409 verbatim docstring 규율); 목록 useQuery+options factory; pair-scope key 설계+무효화 기록; stubFetch+jsonResponse(real endpoint 0) - 결정 4, clients.test/useComparisons.test
- [x] R-86.7 커버리지: client 3 + helpers 16 + view 24 + hook 6 + App pin 2 + integration 3(nav 1 + comparison 2) = 신규 54; pin 패밀리 전부(text-only/escape, score null은 0이 아님, skips verbatim, 409 Settings, self-pair block, zero-row, nav 4번째, route mount); 전체 314/36 정밀 일치 - Verification
- [x] R-86.8 4커맨드 exit 0(ci/lint/test/build — build는 TS6196 수정 후 전체 재실행); 오염 스캔 6-range 0 hit + chr() 양성 대조 + 픽스처 삭제 + 비Hangul dump; Hangul=frontend 합법 어휘(스캐너 범위 제외); 안전 규칙 전항 - Verification/오염 스캔
- [x] R-86.9 P8-7 handoff: 최종 UI 표면(화면/라우트/nav 어휘), 표시 규율 기록(text-only/어휘 매핑/정직 상태), 오너 검토 등급 요약 4건, 워커 결정 큐 8건 전문 - 위 Handoff 섹션

## Risks and limitations

- 동기 트리거: 긴 비교는 요청을 차단한다(폴링 없음 — R-Y4 규율; P3-4 선례). UI는 진행 중 상태를 관측할 수 없고 트리거 버튼이 '비교 실행 중…' 상태로만 표시된다.
- envelope order-sensitive: A/B swap 시 트리거 envelope이 클리어된다(설명의 A/B 어휘가 호출 순서를 기술 — 결정 7). 목록 표면으로의 복귀는 의도된 정직 동작이나, swap 후 재트리거 전까지 envelope 정보 재표시는 불가.
- evidence deep link 부재: FR-08 grounding은 id 참조 표면만 제공 — id 클릭 시 원문 이동은 future 계약 필요(결정 3).
- 목록 재진입 표면의 stale 경고: refetch 실패 시 행 유지 + 인라인 경고('이전 조회 결과입니다') — 오류 표면과 stale 표면의 구분은 data presence 기반(ErrorState는 data===null일 때만).
- skip 행에 relation_type 코드 미표기(결정 6 기록): reason 코드가 주 identifier; 오너가 코드 병기를 원하면 스킵 행에 mono span 추가 1줄로 확장 가능.
- LLM 비결정성 상속: explanation/score는 호출마다 변할 수 있고 UI가 그대로 표시한다(P8-4/P8-5 record 유지). '현재 비교' 표면만 표시 — historical 행은 의도적으로 미노출.

## Remaining work

- P8-7 wave(다음 디스패치 — 스코프는 Coordinator 지정; 본 wave는 frontend 표면 완료).
- 오너 결정 4건(nav 라벨 확정 / pair 선택 메커니즘 / evidence deep link 계약 / POSSIBLE_DUPLICATE 어휘) + P8-5 오너 큐 상속 4건(LLM 비활성 전용 모드 / 3+ 저장소 / ValueError 코드 확정 / 파생 threshold 등).

## Worker decision log

| Decision | Rationale |
|---|---|
| nav 라벨 = '비교' (4번째) | ARCHITECTURE "Comparisons" 한글 렌더; 기존 한글 nav 관행; 화면 이력 평행 |
| 선택 = 2 select 클라이언트 전용 | 영속화 없음(스펙); self-pair/단일/zero 저장소 정직 guidance; label pin 가능 id |
| evidence deep link 없음 | id별 run 귀속 미모델링 — cross-run 매핑 발명 금지; 섹션 note로 정직 기록 |
| key = ['comparisons', ...[a,b].sort()] + exact 무효화 | backend 목록 order-agnostic → swap 캐시 공유; idle key enabled:false로 fetch 0 |
| integration = 신규 comparison 파일 + nav smoke 확장 | Flow C 전용 표면; 기존 nav smoke와 대칭; 기존 테스트 무수정 |
| 어휘 = 한글 라벨 + 코드 verbatim 병기 | 표시 어휘는 워커 discretion이나 코드 경계 보존(R-86.3); POSSIBLE_DUPLICATE='중복 가능성' |
| 목록 query = 재진입 표면, 트리거 envelope 우선 | 트리거 응답이 완결 결과(R-Y4); order-sensitive pairMatches로 swap 시 정직 클리어 |
| skip 행 = 라벨+reason 코드 verbatim+한글 라벨 | verbatim 요구는 reason 코드; relation_type 코드는 관계 행에 병기(기록) |
| 픽스처 = TECH 관계 + PURPOSE skip | orchestration 차원 분할 불변식(행 또는 skip, 동시 불가) — run 1 위반 발견 후 수정 |

## 오염 스캔

- 스캐너: 저장소 외부 스크래치 디렉터리에 둔 python 스캐너(`contamination_scan.py`), `PYTHONIOENCODING=utf-8`(cp949 크래시 교훈).
- 범위: CJK 한자 U+4E00-U+9FFF, 가나 U+3040-U+30FF, Cyrillic U+0400-U+04FF, ZWSP U+200B, Thai U+0E00-U+0E7F, Latin Extended U+1E00-U+1EFF. Hangul(syllables U+AC00-U+D7A3 + jamo 블록)은 frontend 합법 UI 어휘로 hit 제외.
- 스캔 대상: 변경 14파일(신규 9 + 변경 5) + 이 보고서.
- 결과: 코드 파일 14건 6-range hit 0(SCAN_EXIT=0, 전 파일 CLEAN). 보고서 자체도 기재 후 재스캔하여 6-range 0 hit 확인.
- 비Hangul codepoint dump(6-range 사각지대 보충): 전 파일 대상 non-ASCII/non-Hangul codepoint 전수 dump 결과 — U+00A7(§), U+00B7(·), U+2014(EM DASH), U+2026(…), U+2192(→)뿐. 전부 6-range 외 확립 기호(기존 파일 관행 — em dash/§는 P7/P8 wave부터 사용).
- 양성 대조군: `chr()`로 구성한 픽스처(U+4E2D / U+30C6 / U+042F / U+200B / U+0E01 / U+1E0D — 리터럴 없이 코드포인트 생성)가 스캐너에 6건 모두 감지됨(exit 1) → 스캐너 작동 확인. 픽스처 파일은 삭제 후 부재 확인(`ls` 실패, exit 2).
- 보고서 초안은 스캔 전 자체 검열로 정정: 가나 1건(게이팅 오기), CJK 3건(한자 오입력), Cyrillic 1건(오입력)을 초안 단계에서 한글로 대체 — 최종본은 위 스캔 결과와 일치.