# Phase 7-7: Decision History 화면 + 최종 분류 변경 + 명세서 복사 (Flow D) — Implementer Report

- Task ID: task_365c6ca5112c
- Dispatch ID: ctx_b4bcd2a61a4b
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Coordinator ruling R-X1~R-X5 + 교정된 R-X3 ruling (a)+(c) 병행 그대로 Phase 7-7 화면
wave를 구현했다. (1) **Decision History 화면 (R-X1)**: `DecisionHistoryPage`(연결 —
폼 상태 Page 소유) + `DecisionHistoryView`(표현 — controlled props) +
`decisionHistoryHelpers`(순수) 신규; App.tsx placeholder(:62) 교체 →
DEVELOPMENT_PLAN :180-186의 7개 화면 전부 실제 라우트 (PLACEHOLDER_ROUTES 1→0).
현재 결정 패널 (정직 null "아직 결정 없음" — 200+null은 404 아님) + 이력 테이블
(서비스 `(created_at, id)` ASC passthrough — **수정·삭제 UI 없음: append-only
structural 증명**) + 결정 기록 폼 (select 6종 wire 어휘 verbatim — DELETE_CANDIDATE
포함 R-D2.1 / decision_reason 선택 text / recommendation_id=null 직접 결정 명시
라벨 / 422 fixed verbatim alert = drift 방어선). (2) **Flow D 명세서 UI (R-X2)**:
Evaluation Review 추천 패널 확장 — "개선 명세서 생성" 버튼 (recommendation non-null
시 노출) + markdown 원문 mono `pre` 블록 (**렌더링 라이브러리 도입 없음** — FR-11
6절 heading 원문에서 관측 가능) + "복사" 버튼 (`navigator.clipboard.writeText` —
Page 배선; 미지원 환경 fallback 안내 로컬 state) + 409 fixed verbatim + 안내
(사유 구분 발명 없음) + mutation 상태 3종 (로딩 disabled / 성공 결과 표시 / 실패
alert — 409 verbatim 분리). **Flow D 4단계 규율: 표시/복사만 — 명세서 내용 실행·
코드 수정 경로 없음** (표시 텍스트는 untrusted 데이터 — React 텍스트 렌더만).
(3) **hooks (R-X4)**: `useDecisionHistory.ts` (current/history factory 2종 +
`recordDecisionMutationOptions(repositoryId, queryClient)` — onSuccess 2키
invalidation) + `useImprovementSpec.ts` (bodyless spec mutation — 생성은 순수
조합이라 invalidation 없음). (4) **R-X3 교정 ruling (a)+(c)**: (a)
EvaluationReviewPage가 export된 `analysisRunQueryOptions` factory 재사용
(run-detail 조인 쿼리 1종 — 신규 훅 코드 불요) → 헤더 "결정 이력" 링크
(repository_id = AnalysisRunOut.repository_id — **recommendation null 무관 노출**;
pending/failed면 숨김 = 보조 요소 silent degradation, 오류 UI 없음); (c) Detail
허브 정보 패널 영역 "결정 이력" 링크 (route param href — 추가 쿼리 불요).
`decisionHistoryHref` helper 신규 (target 화면 helper 모듈 — evidenceExplorerHref
관행 미러). (5) **테스트 신규 35건** — 전체 vitest **232 passed** (기준선 197 +
35), 명령 계약 4종 전부 exit 0 (delta 후 전체 재실행). **backend/docs/
package.json 무접촉** (git status 증명 — frontend/src 18파일만: 신규 9 + 변경 9),
기존 api 클라이언트 (decision/evaluation/analysis) 무수정 — contract docstring
drift 없음, 신규 의존성 불요, decision client 기존 pin (P7-4) 무수정 green 유지.
커밋은 수행하지 않았다 (Coordinator settlement — P7-4~P7-6 선례: Worker는
commit/push 금지).

## Files

신규 (9):
- `frontend/src/hooks/useDecisionHistory.ts`: current/history factory 2종 +
  `recordDecisionMutationOptions` (onSuccess 2키 exact invalidation) + hook 3종
  (R-X1/R-X4 키 설계 — `['repositories', id, 'decisions'|'decisions', 'current']`)
- `frontend/src/hooks/useDecisionHistory.test.ts`: 4건 (ASC passthrough + key/URL
  pin / 200+null data 해소 / body + 2키 invalidation / 422 verbatim reject —
  제출 값 미반영)
- `frontend/src/hooks/useImprovementSpec.ts`: `specMutationOptions` (bodyless —
  생성 순수 조합이라 invalidation 없음) + hook (R-X2/R-X4)
- `frontend/src/hooks/useImprovementSpec.test.ts`: 3건 (bodyless POST + markdown
  result / 409 single fixed verbatim / 404 opaque verbatim)
- `frontend/src/pages/DecisionHistoryPage.tsx`: 연결 컨테이너 (폼 상태 Page 소유 —
  default NEEDS_REVIEW W-1; recommendation_id=null 직접 결정 기록; reason trim →
  blank null W-10)
- `frontend/src/pages/DecisionHistoryView.tsx`: 표현 뷰 (현재 결정 패널 / 이력
  테이블 / 기록 폼 3섹션 + 상태 4종 + stale 관행 — 수정·삭제 컨트롤 코드 상 부재)
- `frontend/src/pages/DecisionHistoryView.test.tsx`: 12건 (상태 4 / current
  null·loaded 2 / 이력 순서·빈 2 / 폼 4 — append-only structural pin 포함)
- `frontend/src/pages/decisionHistoryHelpers.ts`: `FINAL_CATEGORY_OPTIONS` (6종
  wire 순서) + `finalCategoryBadge` + `decisionSourceLabel` + `decisionHistoryHref`
  (순수 — W-4/W-12)
- `frontend/src/pages/decisionHistoryHelpers.test.ts`: 6건 (badge 2 / options 1 /
  출처 라벨 2 / href 1)

변경 (9):
- `frontend/src/App.tsx`: decisions 라우트 placeholder → DecisionHistoryPage +
  docstring (7화면 전부 실제 — PlaceholderPage는 404 catch-all 전용)
- `frontend/src/App.test.tsx`: PLACEHOLDER_ROUTES loop 테스트 제거 (배열 1→0 —
  vacuous loop; W-7) + Decision History 마운트 테스트 1건 신규 (net 0)
- `frontend/src/pages/EvaluationReviewView.tsx`: 추천 패널 Flow D 확장 (생성
  버튼 / pre 원문 / 복사 버튼 / 실패·복사 피드백 행) + 헤더 cross-nav 링크
  (`repositoryId` prop — R-X3 교정: recommendation 무관) + docstring
- `frontend/src/pages/EvaluationReviewView.test.tsx`: viewProps 기본값 +2 prop;
  기존 "명세서 버튼 부재" pin → 존재 반전 (P7-6 pin은 Flow D P7-7 소유권 이동에
  따른 의도된 갱신); Flow D 5건 + cross-nav 2건 신규
- `frontend/src/pages/EvaluationReviewPage.tsx`: spec mutation + clipboard 배선
  (copyFeedback 로컬 state — 신규 생성 시 reset W-9) + run-detail 조인 쿼리
  (exported factory 재사용 — W-6) + prop 배선 + docstring
- `frontend/src/pages/evaluationReviewHelpers.ts`: `describeSpecError` (409 →
  conflict + 안내 / other → verbatim 또는 generic — describeTriggerError 관행
  미러) + `SpecFailureKind`/`SpecFailureDisplay`/`SpecCopyFeedback` 타입
- `frontend/src/pages/evaluationReviewHelpers.test.ts`: describeSpecError 2건 신규
- `frontend/src/pages/RepositoryDetailView.tsx`: 정보 패널 영역 "결정 이력" 링크
  1행 (R-X3 교정 (c) — route param href, 추가 쿼리 불요) + docstring 1문장
- `frontend/src/pages/RepositoryDetailView.test.tsx`: 링크 테스트 1건 신규 —
  **기존 테스트 파손 0** (마크업 스코프 pin만 존재 — marker 수준 갱신 불요; ruling
  허용 분은 미사용)

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `npm ci` | PASS | exit 0 — found 0 vulnerabilities (delta 전후 2회 실행) |
| `npm run lint` (oxlint) | PASS | exit 0 — warning/error 0 (침묵 출력) |
| `npm test` (vitest run) | PASS | 28 files / **232 passed** (기준선 197 + 신규 35 — delta 후 재실행, npm ci 재설치 후 재검증) |
| `npm run build` (tsc -b && vite build) | PASS | exit 0 — modules transformed (delta 후 2회) |
| backend 무접촉 | PASS | `git status --porcelain`: frontend/src 18파일만 (신규 9 + 변경 9) — backend/docs/package.json 부재 (731+4 불변) |
| 기존 api 클라이언트 무수정 | PASS | `api/decision.ts`/`api/evaluation.ts`/`api/analysis.ts` 변경 목록에 없음 (read-only 소비 — decision client 기존 pin 무수정 green) |
| CJK 오염 스캔 | PASS | node 스캔 (CJK Unified/Ext A/Compat + 가나/가타카나/halfwidth) 18파일 — 0 hit |
| 무관 변경/시크릿 스캔 | PASS | diff 검토 (534 insertions/79 deletions — 전량 task 관련: 라우트 교체·패널 확장·링크·테스트; deletions은 docstring/viewProps 의도치 않은 교체분) — 시크릿 없음, 저장소 코드 실행 없음 |

### 보고서 요구사항 증명 (task spec)

- **append-only 증명 (수정·삭제 버튼 부재 pin)**: `DecisionHistoryView.test.tsx`
  "offers no update/delete controls — append-only is structural, not just
  textual" — loaded 상태에서 `<button` 출현 횡 **=== 1** (폼 submit 전용) +
  `<a ` 부재 + `>수정</button>`/`>삭제</button>` 부재. 뷰 코드에 수정·삭제
  컨트롤 자체가 없음 (컨트랙트에도 해당 route 부재 — `api/decision.ts` contract
  note 계승: "the append-only history is never updated or deleted here").
- **422 verbatim 증명 (값 미반영)**: hook 계층 — `useDecisionHistory.test.ts`
  "rejects with the verbatim 422 fixed message" (status 422 + message ===
  'invalid final_category' + 제출 값 'NOT_A_CATEGORY'가 message에 미포함);
  view 계층 — `DecisionHistoryView.test.tsx` "shows the fixed 422 message
  verbatim" (alert에 'invalid final_category' + frontend 재구성 문구 없음).
  select가 6종으로 제한하므로 UI 경로에서는 사실상 도달 불가 = drift 방어선
  (ruling 원문 그대로).
- **409 verbatim 증명**: hook 계층 — `useImprovementSpec.test.ts` (message ===
  'improvement spec cannot be generated for this run'); helper 계층 —
  `evaluationReviewHelpers.test.ts` describeSpecError conflict kind verbatim;
  view 계층 — EvaluationReviewView.test.tsx 409 테스트가 per-cause 사유 구분
  문구 ('IMPROVE 아님'/'evaluations 비어' 등) **부재** pin (단일 fixed 규율 —
  사유 구분 발명 금지).
- **Flow D 규율 증명 (표시/복사만 — 실행 경로 없음)**: pre 블록은 React 텍스트
  렌더 (markdown 원문 그대로 — `dangerouslySetInnerHTML` 없음, 렌더링 라이브러리
  의존성 없음 — package.json 무변경, git status); 명세서 내용을 실행하거나
  코드를 수정하는 경로가 코드베이스에 추가되지 않음 (화면은 표시/복사 버튼만
  배선); 경계 안내 1행 ("RepoLens는 코드를 수정하지 않습니다 — 명세서를 복사해
  외부 코딩 Agent에 전달하세요")은 PRD :57-61 step 3-4 미러 (W-11). 복사는
  로컬 API (`navigator.clipboard`)만 사용 — 외부 전송 없음 (fetch는 apiBaseUrl
  로컬만).
- **최종 테스트 건수 (Coordinator 지시 기록)**: **232** = 기준선 197 + 35 —
  신규 4파일 25건 (useDecisionHistory 4 / useImprovementSpec 3 /
  decisionHistoryHelpers 6 / DecisionHistoryView 12) + 기존 파일 증분 10건
  (EvaluationReviewView +7 / evaluationReviewHelpers +2 / RepositoryDetailView
  +1 / App.test −1+1 net 0). 추정 ~20-30 초과 → W-3 (P7-5 W-7 / P7-6 W-10
  선례: 기록 후 수용).

## Acceptance criteria

- [x] frontend 커맨드 계약 4종 exit 0 — npm ci / lint (0 warning) / test
  (**232** = 197 + 35) / build — R-X3 delta 후 전체 재실행
- [x] Decision History 화면 — placeholder 교체 (:62), 현재 결정/이력/폼 3섹션 +
  상태 4종 + stale (:200 "사용자가 최종 분류를 변경 가능" UI 경로)
- [x] append-only — 수정·삭제 UI 없음 (버튼 수 structural pin + 코드 부재)
- [x] Flow D — 명세서 생성/복사 UI + 409 verbatim + 경계 안내 (표시/복사만,
  실행 경로 없음, 렌더러 미도입)
- [x] R-X3 교정 ruling (a)+(c) — run-detail 조인 링크 (recommendation 무관 노출
  + silent degradation) + Detail 허브 정보 패널 링크
- [x] AI 추천과 사용자 결정 분리 (:196) — 출처 라벨 (직접 결정/추천 참조) +
  폼 직접 결정 명시 라벨 (FR-10)
- [x] backend 무접촉 (731+4 불변) — git status 증명: backend 파일 0건 변경

## Risks and limitations

- **R-X3 전제 교정 기록 (Coordinator 지시 — risks/decision 절)**: ruling 원문
  "RecommendationOut.repository_id 사용" 지시 필드는 wire에 실재하지 않음
  (backend `app/api/schemas/evaluation.py:111-131` — 9필드:
  id/analysis_run_id/recommended_category/summary/rationale/overall_confidence/
  evidence_ids/limitations/created_at; frontend 미러 동일). 또한 ruling 전제
  "Detail 허브 → Decision History 링크는 P7-5 기존 행 링크로 충분"도 실측상
  불성립 (UI 전체 grep에서 decisions행 링크 0건 — Detail 허브 runs 행 링크는
  per-run 화면만 가리킴). Worker ask (msg_17844f4aeb63) → Coordinator 교정
  ruling ((a)+(c) 병행 + 링크 노출 조건을 "run-detail 해소 시 — recommendation
  무관"으로 교정) 수신, 그대로 구현. 원 ruling 문서는 미수정 (state 문서 —
  Coordinator 소유).
- **run-detail silent degradation (ruling 기록 요구)**: EvaluationReviewPage의
  3번째 쿼리 (run-detail 조인)가 pending/failed면 "결정 이력" 링크가 숨겨짐 —
  보조 요소라 오류 UI 없음. 조인 실패 시 evaluations/recommendation 쿼리가
  동일 run id로 404 discipline을 각 섹션 오류 경로로 surface하므로 별도 오류
  UI가 정보를 가리지 않음.
- **키 prefix 중복 (W-2)**: current 키가 history 키의 prefix 확장 — non-exact
  invalidation은 parent 키 1회로 current를 중복 refetch (실측 3 calls) →
  양쪽 invalidation에 `exact: true`. run-detail 키 `['analysis-runs', runId]`는
  Detail 허브 selected-run 쿼리와 캐시 공유 (동일 엔드포인트/동일 데이터 —
  충돌 없음; 네비게이션 시 캐시 hit 가능).
- **clipboard 동작 단위 테스트 없음**: 테스트 환경 DOM 부재 —
  `navigator.clipboard.writeText` 호출 경로는 P7-8 E2E 영역 (ruling 범위 밖).
  뷰의 copyFeedback 표시 (copied/fallback 2행)는 render 테스트됨.
- **recommendation 연결 결정 residual**: 폼은 recommendation_id=null (직접
  결정)만 기록 — Evaluation Review 추천 패널 진입 시 연결 가능 결정 UX는
  residual decision (오너 검토 — 후속 wave; ruling R-X1 원문 기록 유지).
- **폼 성공 시 미리셋 (W-8)**: 기록 성공 후 폼 값 유지 (ruling 무요구 — 최소
  변경). current/history 패널은 invalidation refetch로 새 결정을 반영.

## Remaining work

- P7-8: 필터·정렬 UI (:192), 분석 진행 상태 정교화 (:191), E2E/통합 (:201 —
  clipboard 동작 포함), 페이지네이션.
- P7-9: 문서 (§14) + QA.
- Residual decision: recommendation 연결 결정 UX (폼 recommendation_id 채움 —
  오너 검토 필요 시 후속 wave).
- 커밋/settlement: Coordinator 수행 (Worker는 commit/push 금지 — P7-4~P7-6
  선례).

## 워커 결정 기록 (AGENTS.md 규칙 7 — smallest reasonable choices, objection 시 조정 가능)

| 결정 | 선택 | 근거 |
|---|---|---|
| **W-1 폼 select 기본 카테고리** | `NEEDS_REVIEW` | select에 placeholder 옵션 없음 (ruling "UI 경로에서는 사실상 도달 불가" 전제 — 6종 제한). 6종 중 NEEDS_REVIEW는 중립 어휘 토큰 — 우발 제출 시 행동 카테고리 (PIN/DELETE)가 사전 선택되는 위험 회피 |
| **W-2 2키 invalidation `exact: true`** | history+current 키 양쪽 exact invalidation | current 키가 history 키의 prefix 확장 — non-exact는 parent invalidation이 current refetch를 중복 유발 (실측 3 calls). exact는 ruling 문자 "2키 invalidation"을 유지하면서 키별 refetch를 결정적 1회로 만듦 |
| **W-3 신규 테스트 35건 (추정 ~20-30 초과)** | 표면 completeness — R-X1~R-X5 열거 표면 전수 + 교정 ruling (a)+(c) 테스트 | 신규 4파일 25 + 기존 증분 10 (App −1/+1 net 0). P7-5 W-7 (~20-28 → 45) / P7-6 W-10 (~20-30 → 50) 선례 — 기록 후 수용 |
| **W-4 `decisionHistoryHref` 위치** | `decisionHistoryHelpers.ts` (target 화면 helper 모듈) | evidenceExplorerHref 선례 미러 (target 화면의 route builder는 그 화면 helper에 존재). 2화면 (EvaluationReviewView/RepositoryDetailView) 공유 — cross-import는 formatDate 선례 |
| **W-5 cross-nav 링크 위치** | EvaluationReviewView: 헤더 행 (subtitle 아래) / Detail 허브: 정보 패널 영역 | 교정 ruling이 recommendation 무관 노출 요구 → 추천 패널 (non-null 전용 렌더) 위치 불가. Detail 허브는 ruling (c) "정보 패널 영역 최소 diff" 그대로 |
| **W-6 Page 수준 `useQuery` import** | EvaluationReviewPage가 react-query 직접 import + factory 재사용 | ruling 원문 "export된 analysisRunQueryOptions 재사용 — 신규 훅 코드 불요"의 문자적 준수. 대안 (useSelectedRunDetail 훅 재사용)은 P7-5 selection 의미-name 충돌 — page 수준 react-query import 최초 등재는 기록 |
| **W-7 App.test placeholder loop 테스트** | PLACEHOLDER_ROUTES 배열+loop 테스트 제거, 마운트 테스트 대체 | 1→0 후 loop 테스트는 vacuous (0회 반복). "전체 라우트 실제 화면" 증명은 Decision History 마운트 테스트 + 기존 404 catch-all 테스트가 수행 |
| **W-8 성공 후 폼 미리셋** | 기록 성공 후 입력값 유지 | ruling에 reset 요구 없음 — 최소 변경. 패널 invalidation refetch가 피드백 (P7-5 트리거 성공 요약행 선례도 무요구 였음) |
| **W-9 copyFeedback 신규 생성 시 reset** | 생성 핸들러에서 setCopyFeedback(null) 후 mutate | 이전 문서의 "복사했습니다" 행이 새 명세서에 남으면 stale 피드백 (위생) |
| **W-10 decision_reason blank → null** | trim 후 빈 문자열이면 null 전송 | "선택 text" — 결측은 null 매핑 (em dash 표시 관행). 공백 전용도 결측 |
| **W-11 Flow D 경계 안내 행** | "RepoLens는 코드를 수정하지 않습니다 — 명세서를 복사해 외부 코딩 Agent에 전달하세요" 1행 | PRD :57-61 step 3-4 미러 (발명 아님) — 복사 전달물 용도 안내. 생성기 경고 문구 (backend `_GENERATION_WARNING`)는 markdown 원문에 별도 포함 |
| **W-12 append-only 안내 문구** | "이 결정 이력은 append-only입니다 — 기록한 결정은 수정·삭제할 수 없습니다" 텍스트 | contract note (api/decision.ts docstring)의 사용자 기대치 설정 — 텍스트 언급은 컨트롤 제공이 아님 (structural 증명은 DecisionHistoryView.test.tsx 버튼 수 pin) |