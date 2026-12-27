# Phase 7-8: 필터·정렬 UI + 진행 상태 감사 + 통합/E2E + 사용성 감사 — Implementer Report

- Task ID: task_57724bd20e4f
- Dispatch ID: ctx_d11b1851cf3a
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Coordinator ruling R-Y1~R-Y8 그대로 Phase 7-8 화면 wave를 구현했다. (1) **Evidence
필터 (R-Y1)**: `EvidenceExplorerView`에 category/source_type select 2종 (Page 상태
소유 — controlled props 관행), '전체' 기본 = undefined = 파라미터 생략 (정의된
파라미터만 직렬화 관행 유지), **클라이언트 측 행 필터링 없음** (count = 서버 집계
정직성). 어휘 상수 `EVIDENCE_CATEGORY_OPTIONS` (9종) / `EVIDENCE_SOURCE_TYPE_OPTIONS`
(5종) — evidenceExplorerHelpers readonly 배열, api/evidence.ts 타입 typing, wire
어휘 verbatim 라벨 (FINAL_CATEGORY_OPTIONS 선례), 테스트 pin 9+5 개수+멤버십.
hook `evidenceQueryOptions(runId, query?)` — query 정의 시 queryKey 4번째 요소에
고정 키 순서 (category→source_type→offset→limit) 정의된 파라미터만 안정 직렬화;
**기본 호출은 P7-6 3요소 키 유지** (기존 key pin green). validate invalidation
무수정 — prefix 매칭이 확장 키를 커버 (테스트 pin). 필터 변경 → offset 0 리셋;
필터는 runId 변경 시 **유지** (W-1 선택 기록). (2) **페이지네이션 (R-Y2)**: limit
고정 100 (`EVIDENCE_PAGE_SIZE` client 미러 — limit 파라미터는 절대 미전송), prev
disabled ⟺ offset===0 / next disabled ⟺ offset+100>=count, 정직 범위 표시 '전체
{count}건 중 {offset+1}–{offset+items.length} 표시', items 빈데 count>0이면 빈 상태
유지 (컨트롤 숨김 — W-3 선택 기록), **runId 변경 → offset 리셋** (W-2 렌더타임
조정 — 통합 테스트 real navigation pin), ?evidence= 하이라이트 not-found 노트
문구 무변경 (해당 로직 diff 불이). (3) **정렬 (R-Y3)**: `sortRepositories(items,
mode)` 순수 helper — '서비스 순서' (기본, 항등 passthrough pin) / '이름' (full_name
코드포인트 비교 — locale 의존 회피, 전순서, tie-break 불요), 원본 불변 (신규
배열). RepositoriesView 툴바 select (한국어 표시 라벨). **거부 기록**: 페이지네이션된
evidence 리스트의 페이지 단위 클라이언트 정렬 (현재 페이지만 정렬 = 전역 순서
왜곡); 타 전 리스트 서비스 순서 passthrough 불변. (4) **진행 상태 (R-Y4)**: 감사
결과 — runStatusBadge 5종이 전 표면 (Detail 허브 리스트·run 상세) 커버, 구체적
정직성 격차 없음. 승인 micro-refinement 구현: Evaluation Review 헤더 run status
배지 — `runDetail.data?.status` (이미 fetch됨 — **신규 쿼리 없음**), pending이면
honest null (배지 숨김), runStatusBadge 재사용, View optional prop, 테스트 2건.
**폴링 거부 ruling 기록** (아래 R-Y4 절). (5) **통합/E2E (R-Y5)**: devDeps +2
(jsdom@31.3.0 + @testing-library/react@16.3.3 — 버전 선택 근거 아래), 파일 상단
`// @vitest-environment jsdom` docblock 격리 (vite.config.ts 무수정 — 기존 232
테스트 node 환경 불변), `frontend/src/integration/` 4파일 **7 테스트**: Flow A
결정 경로 2건 (stateful stub — POST body pin recommendation_id null/final_category/
decision_reason → refetch에 새 결정 표시 + append-only 서사 / blank reason → null),
Flow D 명세서 2건 (생성 → pre 원문 → 복사 → `navigator.clipboard.writeText` stub이
정확히 markdown 인자 호출 → '복사했습니다' status 행 / clipboard 부재 fallback
안내) — **P7-7 residual 'clipboard 동작 단위 테스트 없음' 해소**, 페이지네이션
통합 2건 (서버 파라미터 배선 + 범위 스텝 + runId 변경 offset 리셋/필터 유지 —
real navigation / 필터 변경 → offset 리셋), 네비게이션 smoke 1건 (선택 항목 —
저비용). (6) **사용성 감사 (R-Y6)**: 7 화면 × 7 체크 findings 표 (아래) —
micro-fix 2종: th scope='col' 23건 (4 테이블), Evaluation Review 헤딩 skip
h4→h3. (7) **R-Y7 수렴**: RepositoriesView 로컬 ErrorState/EmptyState/
LoadingSkeleton → 공유 StateViews 교체 (마크업·시맨틱 동일 실측 — 조건 충족;
ErrorState message는 호출부 합성 W-12), 동작 변경 없음, 기존 테스트 green.
(8) **R-Y8**: 이연 4건 기록 (아래 절 — 구현 없음). **테스트 최종 260** = 기준선
232 + 28 (유닛 21 + 통합 7) — 추정 ~25-40 충족. 명령 계약 4종 전부 exit 0.
**backend/docs 무접촉** (git status 증명 — 예외: package.json direct devDeps +2
라인 + package-lock.json 재해결만), 신규 runtime 의존성 없음, commit/push
수행하지 않음 (Coordinator settlement — P7-4~P7-7 선례).

## Files

신규 (4):
- `frontend/src/integration/decisionHistory.integration.test.tsx`: Flow A 2건 —
  stateful stubFetch (POST가 결정을 기록, current/history GET이 기록분을 제공 —
  append-only 서사 관측), POST body pin (`toEqual` 3키), blank reason → null
- `frontend/src/integration/improvementSpec.integration.test.tsx`: Flow D 2건 —
  clipboard defineProperty stub (writeText exact markdown pin + '복사했습니다'
  status 행) / clipboard 부재 fallback 안내. spec markdown 픽스처는
  EvaluationReviewView.test.tsx 동일 FR-11 형상 로컬 사본 (W-8), recommendation
  픽스처는 IMPROVE 카테고리 (W-9)
- `frontend/src/integration/evidencePagination.integration.test.tsx`: 2건 —
  필터 → 서버 파라미터 배선 → 다음 페이지 offset=100 → 범위 스텝 → real
  navigation (useNavigate 캡처)으로 runId 변경 시 offset 리셋 + 필터 유지;
  필터 변경 → stepped offset 리셋. NavigateCapture는 effect 기반 캡처 (W-10)
- `frontend/src/integration/navigation.integration.test.tsx`: 1건 — Dashboard
  → 글로벌 nav '저장소' → Explorer live client-side 라우트 (선택 항목 —
  App.test.tsx 마운트 커버리지 위 저비용 보강)

변경 (19):
- `frontend/package.json`: devDependencies +2라인 한정 (`@testing-library/react`
  `^16.3.3`, `jsdom` `^31.3.0`) — R-Y5.1 승인 예외 (direct devDeps +2 한계)
- `frontend/package-lock.json`: lockfile 재해결 (+560줄 — 트랜지티브 44 엔트리
  내재, @testing-library/dom@10.4.2 자동 설치 포함; 기록)
- `frontend/src/hooks/useEvidenceExplorer.ts`: `serializeEvidenceQuery` (고정 키
  순서, 정의된 파라미터만) + `evidenceQueryOptions(runId, query?)` 4번째 키 요소
  (기본 호출 3요소 유지) + docstring
- `frontend/src/hooks/useEvidenceExplorer.test.ts`: +4 (필터/offset URL pin,
  키 정규화, invalidation prefix 커버리지 — 확장 4요소 키)
- `frontend/src/pages/EvidenceExplorerView.tsx`: FilterBar (select 2 — wire 이름
  라벨 htmlFor+id, '전체' 옵션) + PaginationControls (prev/next + 정직 범위
  스팬) + props 7종 + docstring
- `frontend/src/pages/EvidenceExplorerView.test.tsx`: viewProps 기본값 +7 (의도된
  prop 배선 갱신 — P7-7 선례) + 필터바 2건 + 페이지네이션 4건 (경계/범위/리셋)
- `frontend/src/pages/EvidenceExplorerPage.tsx`: filter/offset 상태 소유 +
  `buildEvidenceListQuery` (정의된 파라미터만 — 완전 기본 상태 undefined →
  3요소 키; offset 0 생략; limit 미전송) + runId offset 리셋 (W-2 렌더타임
  조정) + 필터 핸들러 offset 리셋 + prev/next 핸들러
- `frontend/src/pages/evidenceExplorerHelpers.ts`: `EVIDENCE_CATEGORY_OPTIONS`
  (9종 wire 순서) / `EVIDENCE_SOURCE_TYPE_OPTIONS` (5종) / `EVIDENCE_PAGE_SIZE`
  (100 — backend default 미러, W-5)
- `frontend/src/pages/evidenceExplorerHelpers.test.ts`: +3 (9+5 개수·멤버십·순서,
  페이지 사이즈)
- `frontend/src/pages/repositoriesHelpers.ts`: `RepositorySortMode` +
  `REPOSITORY_SORT_OPTIONS` (한국어 라벨) + `sortRepositories` (코드포인트
  비교, 신규 배열)
- `frontend/src/pages/repositoriesHelpers.test.ts`: +3 (서비스 항등 + 파생 배열 /
  코드포인트 순서 — localeCompare와 반대 순서 쌍 / 양 모드 입력 불변) — 기존
  테스트 단정 무변경 (import 줄·docstring 갱신분만)
- `frontend/src/pages/RepositoriesView.tsx`: 정렬 select (툴바, htmlFor+id) +
  `sortRepositories(data.items, sortMode)` 배선 + **R-Y7 수렴** (로컬 3컴포넌트
  삭제 → 공유 StateViews; ErrorState message 호출부 합성 W-12) + th scope 8 (R-Y6)
  + RepositoryTable prop `data`→`items` (W-11)
- `frontend/src/pages/RepositoriesView.test.tsx`: viewProps 기본값 +2 + 정렬 3건
  (서비스 passthrough 순서 pin / 이름 모드 역전 / select chrome — selected 옵션
  마크업 포함)
- `frontend/src/pages/RepositoriesPage.tsx`: sortMode 상태 + prop 배선
- `frontend/src/pages/EvaluationReviewView.tsx`: `runStatus?: RunStatus | null`
  optional prop (W-7) + 헤더 배지 (runStatusBadge 재사용 — null이면 숨김) +
  R-Y6 fix (spec 헤딩 h4→h3 — 추천 h2 아래 레벨 skip 해소)
- `frontend/src/pages/EvaluationReviewView.test.tsx`: +2 (FAILED 배지 렌더 /
  runStatus 부재 → 배지 없음 — 추천 존재 렌더로 'FAILED' 부분문자열 충돌 회피)
- `frontend/src/pages/EvaluationReviewPage.tsx`: `runStatus={runDetail.data?.status
  ?? null}` 배선 (동일 조인 쿼리 — 신규 쿼리 없음, R-Y4.2)
- `frontend/src/pages/RepositoryDetailView.tsx`: th scope='col' 11 (RunsTable 5 +
  FactsTable 6 — R-Y6)
- `frontend/src/pages/DecisionHistoryView.tsx`: th scope='col' 4 (R-Y6)

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `npm ci` | PASS | exit 0 — found 0 vulnerabilities (lockfile 재해결 — 예상됨; 최종 트리에서 재실행 후 test 재검증) |
| `npm run lint` (oxlint) | PASS | exit 0 — warning/error 0 (침묵 출력). 작업 중 신규 warning 2건 발생 (react(set-state-in-effect) / react(globals)) → W-2 렌더타임 조정 / W-10 effect 캡처로 해소 후 최종 무침묵 |
| `npm test` (vitest run) | PASS | 32 files / **260 passed** (기준선 232 + 신규 28 — 유닛 21 + 통합 7; npm ci 재설치 후 재실행 260 green) |
| `npm run build` (tsc -b && vite build) | PASS | exit 0 — 신규 integration 파일 tsc 타입체크 포함 (include: src) |
| backend/docs 무접촉 | PASS | `git status --porcelain`: frontend 변경 19 + 신규 4 (integration) 만 — backend/docs 파일 0건 (731+4 불변). 예외: package.json (+2 devDeps 라인) + package-lock.json만 |
| 오염 스캔 | PASS | node 스캔 23 코드 파일 + 보고서 재스캔 — 확장 범위 [\u4e00-\u9fff \u3040-\u30ff \u0400-\u04ff \u200b \u0e00-\u0e7f \u1e00-\u1eff] **0 hit** (Hangul U+AC00+는 의도적 제외) |
| 무관 변경/시크릿 스캔 | PASS | diff +1444/−100 전량 task 관련; 시크릿 grep 히트는 오탐 (js-tokens 패키지명, 'tokens' 어휘 표기 문구) — GitHub 토큰/자격증명 없음, 저장소 코드 실행 없음 |
| runtime 의존성 금지 | PASS | 신규 의존성은 devDependencies만 (dependencies 섹션 diff 0) — user-event/a11y 라이브러리 미도입 (ruling대로 fireEvent 내장) |
| dangerouslySetInnerHTML 금지 pin | PASS | 실제 사용 0건 — 코드 내 5건 언급 전부 'forbidden' 기록 주석 (api/evidence.ts, DecisionHistoryView, EvaluationReviewView ×2, integration 테스트 주석) |
| 기존 테스트 단정 무삭제 | PASS | 테스트 파일 diff의 deletion은 import 줄 갱신·docstring 재작성뿐 — 기존 단정 삭제/약화 0건 (viewProps 기본값 추가는 P7-7 의도된 갱신 선례) |

### 보고서 요구사항 증명 (task spec)

- **R-Y1 pin**: 'pins the 9 category options — wire order, verbatim tokens, full
  membership' / 'pins the 5 source-type options…' (개수+멤버십+순서); hook 키
  정규화 테스트 — `(queryKey as readonly unknown[])[3]`의 Object.keys ===
  ['category', 'offset'] (정의된 파라미터만, 고정 순서) + 'source_type'/'limit'
  미포함; 기본 호출 3요소 키 pin 기존 테스트 green 무수정; invalidation 커버리지
  테스트 — 확장 4요소 키 관측 상태에서 mutate 후 listCalls 1→2 (prefix 매칭
  무수정 증명).
- **R-Y2 pin**: 뷰 경계 — prev disabled (offset 0) / next disabled
  (offset+limit>=count — count=100 offset=0, count=250 offset=200 경계); 정직
  범위 '전체 250건 중 1–2 표시' / '101–102 표시' (count 사용 — items.length 기반
  arithmetics); 리셋 — 통합 테스트 2건 (runId real navigation → offset 없는
  요청 + 필터 유지 / 필터 변경 → stepped offset 리셋).
- **R-Y3 pin**: 서비스 모드 항등 (fetch 순서 === 렌더 순서 — zeta/org < alpha/org
  역전 없음) + 기본 렌더 passthrough; 이름 모드 코드포인트 (mason/Zebra vs
  mason/apple — 'Z' U+005A < 'a' U+0061, localeCompare와 반대 순서 쌍으로
  locale 의존 회피 증명); 원본 배열 불변 양 모드.
- **R-Y4**: 배지 테스트 2건 — runStatus='FAILED' → `>FAILED</span>` + bg-red-100
  (추천 존재 렌더 — '추천 미생성' 메시지의 'FAILED' 부분문자열 충돌 회피) /
  runStatus 부재 → 배지 없음. 신규 쿼리 없음 (동일 runDetail 조인 — Page diff
  3줄).
- **R-Y5**: Flow A POST body pin — `toEqual({final_category: 'IMPROVE',
  recommendation_id: null, decision_reason: '…'})` (3키 완전 일치); Flow D
  clipboard pin — `writeText` `toHaveBeenCalledTimes(1)` +
  `toHaveBeenCalledWith(specMarkdown)` (정확히 markdown 인자) + role='status'
  '복사했습니다' 행.
- **최종 테스트 건수 (추정 기록)**: **260** = 기준선 232 + **28** (추정 ~25-40
  범위 내 — 편차 없음): 유닛 21 (EvidenceExplorerView +6 / RepositoriesView +3 /
  repositoriesHelpers +3 / evidenceExplorerHelpers +3 / useEvidenceExplorer +4 /
  EvaluationReviewView +2) + 통합 7 (decisionHistory 2 / improvementSpec 2 /
  evidencePagination 2 / navigation 1).

## R-Y6 findings 표 (7 화면 × 7 체크 — 측정 근거 포함)

| 화면 | label 연결 | button type | 헤딩 계층 | role=status/alert | 테이블 시맨틱 | 키보드 | 포커스 가시성 |
|---|---|---|---|---|---|---|---|
| Dashboard | N/A (폼 컨트롤 없음 — CTA는 Link) | ✓ | ✓ h1→h2 | ✓ alert ×1 | N/A (테이블 없음) | ✓ 네이티브 | ✓ UA 기본 |
| Repositories Explorer | ✓ 신규 정렬 select htmlFor+id (W-4) | ✓ | ✓ h1 | ✓ status ×2 + alert ×3 | **FIXED: th scope='col' ×8** (선택 열 th aria-label 포함) | ✓ | ✓ |
| Repository Detail 허브 | N/A (폼 컨트롤 없음) | ✓ | ✓ h1→h2→h3×2 | ✓ status ×1 + alert ×4 | **FIXED: th scope='col' ×11** (runs 5 + facts 6) | ✓ | ✓ |
| Evaluation Review | N/A (폼 컨트롤 없음) | ✓ (생성/복사/재시도) | **FIXED: spec 헤딩 h4→h3** (추천 h2 아래 skip); criterion h3→하위 h4 ✓ | ✓ status ×2 (복사 피드백) + alert ×3 | N/A (article/section — 테이블 없음) | ✓ | ✓ |
| Evidence Explorer | ✓ 신규 필터 select htmlFor+id ×2 (W-4) | ✓ (validate/페이지네이션/재시도) | ✓ h1→h2 | ✓ status ×1 + alert ×2 | N/A (행 마크업 — 데이터 테이블 아님) | ✓ | ✓ |
| Decision History | ✓ 기존 폼 label ×2 | ✓ (submit type='submit') | ✓ h1→h2×3 | ✓ alert ×3 — 성공 피드백 = 콘텐츠 변경 (current 패널 + 이력 append); 전용 status 행 없음 (P7-7 설계 현황 — redesign 경계 내 유지) | **FIXED: th scope='col' ×4** | ✓ | ✓ |
| Settings | N/A (read-only dl/dt/dd — 컨트롤 없음) | ✓ | ✓ h1 | ✓ alert ×1 | N/A (dl 시맨틱 ✓) | ✓ | ✓ |

측정 방법: button type = `<button` 태그 전수 파싱 12/12 type 속성 확인 (node);
포커스 = outline 억제 grep 0건 (outline-none/focus:outline/outline:none — UA
기본 유지); 키보드 = 전 컨트롤 네이티브 (select/input/button/a — 커스텀 위젯
없음); 헤딩 = 화면별 h1-h4 출현 순서 대조 (컴포넌트 정의 순서와 무관하게 DOM
렌더 구조 기준); role = 화면별 role='status'/'alert' grep 전수.

## R-Y4 폴링 거부 ruling 기록 (인용)

Ruling 원문 (dispatch):

> **폴링 거부 기록**: 동기 실행 계약 (P3-4)상 서버 측 비동기 완료 없음 →
> refetchInterval은 실재하지 않는 진행을 가장화. react-query v5
> refetchOnWindowFocus 기본값이 탭 포커스 갱신을 커버. 진행률 퍼센트 발명 금지
> (backend 미노출). 보고서에 ruling 기록.

검증: backend `reevaluation.py` 동기 실행 계약 실측 ('동기 실행: 응답은 완료된
트리거 결과' — run은 트리거 요청 내에서 RUNNING 생성→완료). 트리거 mutation 상태
3종 (로딩 disabled/성공 요약행/실패 alert)은 P7-5에서 이미 커버 — 폴링 코드
추가 없음. 진행률 퍼센트 위젯 없음 (backend 미노출 — 발명 금지 준수).

## R-Y5 버전 선택 근거

- `@testing-library/react ^16.3.3` → resolved **16.3.3**: 16.x 계열이 React 19
  peer 선언 (`react: ^18.0.0 || ^19.0.0`) — ruling '@testing-library/react >=16
  확인' + React 19.3.1 호환 충족. `@testing-library/dom@10.4.2` 트랜지티브
  자동 설치 (peer 아님 — 내재).
- `jsdom ^31.3.0` → resolved **31.3.0** (Node 26 계열 환경에서 resolve 실패
  없음).
- npm resolve 결과 **ERESOLVE 0건** — blocking ask 발동 사유 없음 (force 불요,
  ruling대로).
- package.json direct devDeps **+2라인** 실측 (diff 증명) — '+2건 한계' 충족;
  package-lock.json 트랜지티브 44 엔트리 (+560줄)는 내재 (ruling 기록 요구
  그대로 기록).
- user-event / jest-dom / a11y 라이브러리 미도입 — fireEvent 내장 사용
  (ruling), disabled 단정도 순수 DOM 속성 사용 (jest-dom 부재).

## R-Y8 이연 4건 기록 (구현 없음)

1. **recommendation 연결 결정 UX** (폼의 recommendation_id 채움): **오너 큐
   이연** — R-X1 원문 ruling 유지 (직접 결정 명시 라벨). wire·읽기 측은 이미 이
   shape 지원 (DecisionOut.recommendation_id nullable + decisionSourceLabel
   '추천 참조' 분기) — 쓰기 경로만 제품 표면 결정 = 오너 검토. 보고서 기록으로
   종결 (P7-7 residual 계승).
2. **evaluation.ts 그룹핑 문구 정정**: **P7-9 문서 wave 이연** — 실측 확인:
   frontend `api/evaluation.ts` :17/:155-157 및 backend `evaluation.py`
   :28-29/:191이 'criterion 그룹핑은 P7-6 클라이언트 책임' 문구로 mechanical
   identity이나 실제 화면은 flat 렌더 → backend+frontend 동시 동일 수정 요구 →
   본 wave backend 무접촉 discipline상 제외 (P6-7 docstring 선례 = 문서 wave
   소유). 문구 현행 유지 (무수정).
3. **criterion 그룹핑 재논의 조건 검증** (P7-7 W-12 계승): grep 실측 —
   `domain/evaluation/models.py` 'Rows are append-only within a run (no unique
   constraint — DATA_MODEL does not specify one)' + `evaluation/validation.py`는
   criterion 어휘 검증만 (run당 criterion당 ≤1 유일성 강제 없음) → 구조적
   강제 **미충족** → **'flat 렌더 유지'** 기록. 구현 없음.
4. ** :198 실데이터**: 오너 대기 (GITHUB_TOKEN 부재) — 통합 테스트는 픽스처
   기반 (stubFetch + fixtures.ts 빌더), 실데이터 충족 주장 없음. 정직 기록.

## Acceptance criteria

- [x] 커맨드 계약 4종 exit 0 — test = 232 + 28 = **260** (실측 기록; npm ci 후
  재검증)
- [x] :192 필터 — category/source_type select 서버 배선 (클라이언트 행 필터링
  없음), 어휘 verbatim 9+5 pin, offset 리셋 (필터 변경 핸들러)
- [x] :192 페이지네이션 — prev/next 경계 disabled pin, 정직 범위 표시 (count
  사용), runId 변경 offset 리셋 (통합 real-navigation pin) + 필터 유지
- [x] :192 정렬 — Explorer 표시 정렬 (기본 passthrough pin + 이름 코드포인트
  모드 + 불변성), 타 리스트 서비스 순서 불변 + evidence 정렬 거부 기록
- [x] :191 — 상태 표면 감사 (findings 표) + Evaluation Review 헤더 배지
  (honest null — 신규 쿼리 없음) + 폴링 거부 ruling 기록 (인용 포함)
- [x] :195 — 사용성 findings 표 (7×7) + micro-fix (th scope 23건 + 헤딩 skip
  1건) — 리디자인/a11y 라이브러리 없음
- [x] :201 — integration 테스트: Flow A 결정 경로 + Flow D 복사 (clipboard
  stub exact 인자) green, jsdom docblock 격리 (vite.config.ts 무수정, 기존
  node 환경 불변), 필수 2종 + 선택 항목 포함 7건
- [x] 기존 232 테스트 green (additive — 최소 의도 prop 갱신만: viewProps 기본값
  2파일; 단정 삭제/약화 0건)
- [x] backend/docs 무접촉 (package.json direct devDeps +2 한외 예외), 오염
  스캔 0 hit (확장 범위, 보고서 재스캔 포함)
- [x] R-Y8 이연 4건 + R-Y4 ruling 기록 (본 보고서)

## Risks and limitations

- **W-2 메커니즘 spec 열거 밖 선택**: spec은 'effect 또는 key 기반 리셋'을 열거 — 선택한
  렌더타임 조정은 제3 메커니즘이다 (의도 충족: 리마운트 불보장 under 리셋 +
  테스트 pin). 근거: react(set-state-in-effect) warning 회피 + transient
  stale-offset fetch 제거 (커밋 전 재렌더). Coordinator 문자 조정 가능 — 기록.
- **runId 변경 과도 상태**: 새 run의 evidence fetch 중 loading 상태 표시 (기존
  key별 캐시 정책). append-only 원장이므로 stale 행 표시 불가 — 무해.
- **통합 테스트는 jsdom 기반**: 실브라우저/실백엔드 E2E 아님 — :198 실데이터
  검증은 오너 대기 (R-Y8.4), 충족 주장 없음.
- **DecisionHistory 성공 피드백**: 전용 role='status' 행 없음 (콘텐츠 변경이
  피드백 — P7-7 설계). findings 표에 기록, 현황 유지 (micro-fix 경계: 리디자인
  아님).
- **RepositoryTable prop rename** (data→items): 내부 prop (미export) — 뷰가
  정렬 결과를 전달, 기존 테스트 green, 동작 변경 없음 (W-11).
- **필터 라벨이 wire 이름** (category/source_type): R-Y6 label 연결은
  htmlFor+id로 충족하나, 한국어 라벨은 제품 문구 결정 (wire-verbatim 선례
  유지 — W-4).
- **작업 중 lint warning 2건**: 최종 검증 전에 해소 (W-2/W-10) — 최종 lint는
  무침묵. 기록은 투명성 차원.

## Remaining work

- P7-9: 문서 wave (§14) + QA — R-Y8.2 evaluation.ts 그룹핑 문구 정정
  (backend+frontend 동시)이 여기 소속.
- 오너: :198 실데이터 검증 (GITHUB_TOKEN), recommendation 연결 결정 UX
  (R-Y8.1 쓰기 경로).
- 커밋/settlement: Coordinator 수행 (Worker는 commit/push 금지 — P7-4~P7-7
  선례).

## 워커 결정 기록 (AGENTS.md 규칙 7 — smallest reasonable choices, objection 시 조정 가능)

| 결정 | 선택 | 근거 |
|---|---|---|
| **W-1 필터 runId 변경 유지** | 필터는 유지, offset만 리셋 | R-Y1.4 명시 '선택 기록, Coordinator 조정 가능' — 동일 어휘 공간이 전 run에 적용 (wire vocabulary run 비의존) |
| **W-2 runId offset 리셋 메커니즘** | 렌더타임 상태 조정 (spec 문자: effect/key) | effect는 react(set-state-in-effect) warning + transient fetch 유발; 렌더타임 조정은 React 정준 패턴 (props 변경 시 상태 조정) — warning 0 + 커밋 전 재렌더로 transient 제거. 테스트 pin는 메커니즘 무관 (real navigation → offset 없는 요청). Coordinator 문자 조정 가능 |
| **W-3 빈 페이지 컨트롤 숨김** | items 0이면 PaginationControls 미렌더 (빈 상태 유지) | spec '컨트롤 숨김 가능 — worker 선택 기록'; 경계 논리 (next disabled ⟺ offset+limit>=count)가 offset 초과 진입을 UI 경로상 차단 |
| **W-4 필터 라벨 = wire 이름** | 'category'/'source_type' (mono font) + htmlFor+id | FINAL_CATEGORY_OPTIONS wire-verbatim 선례 + R-Y6 label 연결; 한국어 번역은 제품 문구 결정 (범위 외) |
| **W-5 EVIDENCE_PAGE_SIZE=100** | client 상수 미러, limit 파라미터는 미전송 | backend default limit 고정 (ruling '선택자 없음') — 페이지 사이즈는 계약 미러로만 존재 |
| **W-6 이름 정렬 코드포인트** | `<`/`>` 비교 (localeCompare 아님) | R-Y3.2 명시 (locale 의존 회피 결정론) — full_name unique → 전순서, tie-break 불요; Z/a 역전 쌍 테스트로 증명 |
| **W-7 runStatus optional prop** | `runStatus?: RunStatus \| null` (default null) | R-Y4.2 'View에 optional prop' — 뷰 단독 render 테스트 호환; honest null = 배지 숨김 (상태 발명 없음) |
| **W-8 SPEC_MARKDOWN 로컬 상수** | integration 테스트 내 로컬 사본 | EvaluationReviewView.test.tsx 픽스처 동일 형상 — per-file fixture 관행 (크로스 import 없음) |
| **W-9 Flow D recommendation IMPROVE** | `makeRecommendation({recommended_category: 'IMPROVE'})` | backend가 비-IMPROVE를 409로 거부 (실측) — stub 200의 현실성 유지 |
| **W-10 NavigateCapture effect 캡처** | useNavigate 값을 effect에서 module 변수에 대입 | react(globals) — 렌더 중 재대입 warning; effect가 공인 위치 (navigate 신원 안정) |
| **W-11 RepositoryTable prop rename** | `data: RepositoriesResponse` → `items: RepositoryOut[]` | 뷰가 sortRepositories 결과를 전달 — 내부 prop (미export); 기존 테스트 마크업 pin green; 동작 변경 없음 |
| **W-12 ErrorState message 합성** | 호출부에서 '저장소 목록을 불러오지 못했습니다: {error.message}' | R-Y7 명시 (공유 ErrorState는 message string 수신) — 시맨틱 동일 수렴 조건 충족 |