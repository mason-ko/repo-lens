# Phase 7-6: Evaluation Review + Evidence Explorer 화면 (criterion-Evidence 연결) — Implementer Report

- Task ID: task_9466fcf62604
- Dispatch ID: ctx_f51c4234715c
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Coordinator ruling R-E1~R-E6 그대로 Phase 7-6 화면 wave를 구현했다. (1) **`api/evidence.ts`
신규 클라이언트 (R-E1)**: 백엔드 `app/api/schemas/evidence.py` :9-50 계약 블록 + 라우터 규율
(opaque 404 / pydantic 422 / 결정적 재검사 결과)을 contract-pinned docstring으로 이식
(한국어 본문 + 영문 식별자, P7-4 5종 관행). `EvidenceOut` 12필드 1:1 (source_type/
validity_status는 백엔드 Literal mirror drift-pin union, category는 백엔드 출력 규율대로
string) + `EvidenceValidateResponse` + list envelope + fetch 2종 (`listRunEvidence(runId,
query?)` — 정의된 파라미터만 직렬화, bodyless / `validateEvidence(evidenceId)` — bodyless
POST). path interpolation은 W-7 선례 (서버 발행 id verbatim — docstring 기록). (2)
**Evaluation Review (R-E2)**: `EvaluationReviewPage`(연결) + `EvaluationReviewView`(표현) +
`evaluationReviewHelpers`(순수). 쿼리 2종 (evaluations — 서비스 `(created_at, id)` 순서
passthrough / recommendation — 정직 null). 평가 행: criterion verbatim + **score 배지
(null="보류", 0 치환 금지)** + confidence 배지 + reasoning 전문 + limitations/
missing_information (빈 배열 행 생략) + **evidence_ids → Evidence Explorer 링크
(`?evidence={id}` 하이라이트 파라미터)** — 빈 배열이면 "인용 Evidence 없음" 정직 표시.
recommendation 패널: category 배지 (6종 wire 어휘) + confidence + summary/rationale + run
참조 — 명세서 버튼 없음 (Flow D는 P7-7). (3) **Evidence Explorer (R-E3/R-E4)**:
`EvidenceExplorerPage`(연결 — `useSearchParams` 하이라이트 id 수신) + `EvidenceExplorerView`
+ `evidenceExplorerHelpers`. 행별 category/source_type/validity 배지 (wire 어휘) +
source_path/excerpt/locator_json (mono, locator pretty) + observation 전문 (**untrusted
데이터 — React 텍스트 렌더만, escape pin 테스트**) + content_hash 절취 (전체는 title
attribute) + collected_at + **행별 "재검사" 버튼** (mutation onSuccess 시 evidence 목록
invalidation + `role="status"` 요약행 — evidence_id + validity_status + reason verbatim,
P7-5 W-9 관행). 하이라이트: 매칭 행 ring + "인용됨" 배지 + 상단 안내 1줄 / **미발견 시 정직
노트** (부정 단정 금지) / 파라미터 없으면 일반 목록. (4) **hooks (R-E5)**:
`useEvaluationReview.ts` (factory 2종 — 키 `['analysis-runs', runId, 'evaluations'|
'recommendation']`) + `useEvidenceExplorer.ts` (evidence factory + validateMutation factory
— 키 `['analysis-runs', runId, 'evidence']`, onSuccess invalidation). (5) **App 라우트
교체**: evaluation/evidence placeholder 2종 → 실제 화면 (Decision History placeholder는
P7-7 유지). 신규 테스트 **50건** 포함 전체 vitest **197 passed** (기준선 147 + 신규만 증가
— 건수 초과 근거는 W-10), 명령 계약 4종 전부 exit 0 (npm ci / lint warning 0 / test /
build). **backend/docs/package.json 무접촉** (git status 증명 — frontend/src 변경만), 기존
evaluation/analysis 클라이언트 무수정 (contract docstring drift 없음), 신규 의존성 불요.
커밋은 수행하지 않았다 (Coordinator settlement — P7-4/P7-5 선례: Worker는 commit/push 금지).

## Files

신규 (16):
- `frontend/src/api/evidence.ts`: R-E1 클라이언트 — contract-pinned docstring + `EvidenceOut`
  12필드 + `EvidenceValidateResponse` + `ListRunEvidenceQuery` + `listRunEvidence`/
  `validateEvidence`
- `frontend/src/api/evidence.test.ts`: 클라이언트 계약 테스트 4건 (bare path/query 직렬화/
  bodyless POST/opaque 404 verbatim)
- `frontend/src/hooks/useEvaluationReview.ts`: evaluations/recommendation factory 2종 +
  hook 2종 (R-E5 키 설계)
- `frontend/src/hooks/useEvaluationReview.test.ts`: factory 2건 (key+URL pin / 200+null
  상태가 data로 해소)
- `frontend/src/hooks/useEvidenceExplorer.ts`: evidence factory + `validateMutationOptions`
  (onSuccess invalidation) + hook 2종
- `frontend/src/hooks/useEvidenceExplorer.test.ts`: 4건 (factory / invalidation refetch /
  404 verbatim / 결정적 200 결과 경로)
- `frontend/src/pages/EvaluationReviewPage.tsx`: 연결 컨테이너 (runId verbatim passthrough)
- `frontend/src/pages/EvaluationReviewView.tsx`: 표현 뷰 (평가 행 + recommendation 패널)
- `frontend/src/pages/EvaluationReviewView.test.tsx`: 11건 (상태 4종+stale / score pin /
  reasoning / 링크 / 빈 인용 / rec 패널·null·오류)
- `frontend/src/pages/EvidenceExplorerPage.tsx`: 연결 컨테이너 (`useSearchParams` 하이라이트)
- `frontend/src/pages/EvidenceExplorerView.tsx`: 표현 뷰 (행 + validate + 하이라이트 3종)
- `frontend/src/pages/EvidenceExplorerView.test.tsx`: 12건 (상태 4종+stale / 배지·mono /
  escape pin / null 필드 / validate 3종 / 하이라이트 3종)
- `frontend/src/pages/evaluationReviewHelpers.ts`: scoreBadge/confidenceBadge/
  recommendedCategoryBadge/evidenceExplorerHref (순수)
- `frontend/src/pages/evaluationReviewHelpers.test.ts`: 6건
- `frontend/src/pages/evidenceExplorerHelpers.ts`: validityBadge/sourceTypeBadge/
  categoryBadge/formatValidateSummary/formatLocatorJson/truncateContentHash (순수)
- `frontend/src/pages/evidenceExplorerHelpers.test.ts`: 9건

변경 (3):
- `frontend/src/App.tsx`: evaluation/evidence 라우트 2종 placeholder → 실제 화면 + docstring
- `frontend/src/App.test.tsx`: PLACEHOLDER_ROUTES 3→1 (Decision History만 유지) + 마운트
  테스트 2건 신규
- `frontend/src/test/fixtures.ts`: `makeEvidence`/`makeEvidenceValidateResult` builder 2종
  (evaluation/recommendation fixture의 evidence_ids와 인용 체인 일관)

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `npm ci` | PASS | exit 0 — found 0 vulnerabilities |
| `npm run lint` (oxlint) | PASS | exit 0 — warning/error 0 |
| `npm test` (vitest run) | PASS | 24 files / **197 passed** (기준선 147 + 신규 50 — W-10) |
| `npm run build` (tsc -b && vite build) | PASS | exit 0 — 171 modules transformed |
| backend 무접촉 | PASS | `git status --porcelain`: frontend/src 19파일만 (신규 16 + 변경 3) — backend/docs/package.json 부재 |
| 기존 클라이언트 무수정 | PASS | `api/evaluation.ts`/`api/analysis.ts` 변경 목록에 없음 (read-only 소비) |
| CJK 오염 스캔 | PASS | node 스캔 (CJK Unified/Ext A/Compat + 가나/가타카나) 19파일 — 0 hit (초안 중 1건 발견·수정 후 재스캔) |
| 무관 변경/시크릿 스캔 | PASS | diff 검토: 변경 3파일은 라우트 교체·테스트 목록 갱신·fixture 추가만 — 시크릿/무관 변경 없음 |

### 보고서 요구사항 증명 (spec :122-126)

- **score null "보류" 증명 (0 미표시)**: `EvaluationReviewView.test.tsx` "renders a null
  score as 보류 — never as 0" — `toContain('>보류</span>')` + **`not.toContain('>0</span>')`**
  (마크업 수준 0 미표시 pin) + 실제 0점은 `>0</span>` 렌더 (0은 정당한 점수 — 보류와 구분).
  helpers 테스트가 `scoreBadge(null).label === '보류'` + `not.toBe('0')`로 순수 함수 수준에서도
  pin. (보류 4층 규율 — DATA_MODEL :102 NULL은 0점 아님)
- **evidence_ids 링크·하이라이트 증명**: 링크 — `href="/analysis-runs/{runId}/evidence?evidence={id}"`
  2건 pin (EvaluationReviewView.test "renders the criterion, score/confidence badges…");
  하이라이트 — EvidenceExplorerView.test 3종 (매칭: "평가에서 인용된 Evidence입니다" +
  `ring-2` + "인용됨" 배지 각 1회 / 미발견: 정직 노트 + ring·배지 없음 + "존재하지 않습니다"
  부정 단정 없음 / 무파라미터: 일반 목록 불변).
- **validate 요약행 증명**: `role="status"` + "재검사 완료 — {evidence_id} · STALE · content
  differs from the issuance hash" verbatim (helpers 테스트가 순수 함수 수준에서도 동일 pin) +
  pending 시 버튼 `disabled=""` + 요청 수준 실패만 `role="alert"` (404 verbatim) + 결정적
  200 결과 (상태 유지 + reason)는 성공 경로 테스트.
- **정직 상태 3종 증명**: (a) recommendation null — "추천 미생성" EmptyState +
  `not.toContain('role="alert"')` (오류 아님 — hooks 테스트가 200+null이 data로 해소 증명);
  (b) 빈 목록 — "평가 기록 없음 — run 상태는 Detail 허브에서 확인하세요." / "이 run의
  Evidence 없음 — run 상태와 수집 사실은 Detail 허브에서 확인하세요." (부정 사실 아님);
  (c) 미발견 노트 — "이 run 목록에서 해당 Evidence를 찾지 못했습니다 — 페이지 한도/다른 run
  가능" (부정 단정 금지 — 페이지 한도/다른 run 가능성을 함께 표시).

## Acceptance criteria

- [x] frontend 커맨드 계약 4종 exit 0 — npm ci / lint / test (197 = 147 + 신규 50) / build
- [x] `api/evidence.ts` 신규 이식 — contract-pinned docstring + `EvidenceOut` 12필드 1:1 +
  fetch 2종 (클라이언트 테스트 4건 pin)
- [x] score null "보류" 배지 — 0 미표시 pin (`>0</span>` 부재 + helpers 순수 pin)
- [x] evidence_ids → 하이라이트 링크 + 미발견 정직 노트 (링크 2건 + 하이라이트 3종 테스트)
- [x] recommendation 정직 null 상태 — "추천 미생성" (alert 없음) + hooks 200+null 해소 pin
- [x] backend 무접촉 (731+4 불변) — git status 증빙: backend 파일 0건 변경

## Risks and limitations

- **페이지네이션 부재 (의도적)**: evidence 목록은 기본 파라미터 (limit 100)만 사용 — 100건
  초과 run은 잘리며 UI 페이징 없음 (spec 범위 밖: "limit 200 상한 내 MVP 볼륨"). `count`가
  페이지네이션 신호로 응답되므로 P7-8에서 배선 가능. 하이라이트 미발견 노트가 이 한도를
  정직하게 사용자에게 안내 ("페이지 한도/다른 run 가능").
- **validate pending 표시방법**: mutation 진행 중 전 행 버튼 disabled (뷰는 boolean 수신 —
  per-row pending 표시는 ruling이 요구하지 않는 페이지 상태 필요, W-9).
- **criterion 그룹핑 미구현**: `api/evaluation.ts` docstring의 "화면의 criterion 그룹핑은
  P7-6 클라이언트 책임" 노트와 달리, R-E2는 행 기반 필드 목록 + 서비스 순서 passthrough를
  명시 — 그룹핑 UI는 발명하지 않고 Coordinator 결정으로 남김 (W-12).
- **E2E/통합 없음**: renderToStaticMarkup 단위/표면 테스트만 (testing-library/jsdom 도입은
  spec 범위 밖 — P7-8 E2E에서 논의).

## Remaining work

- P7-7: Decision History 화면 + 최종 분류 변경 + 명세서 복사 (Flow D) — 본 화면의 명세서
  생성/복사 버튼 없음 (ruling 명시).
- P7-8: 필터·정렬 UI (evidence 클라이언트 query 파라미터는 준비 완료 — UI 배선 금지 준수),
  진행 상태 정교화, E2E/통합, 페이지네이션 UI.
- Coordinator 결정: criterion 그룹핑 필요 여부 (W-12 — evaluation.ts docstring 노트 vs
  R-E2 행 기반 목록).
- 커밋/settlement: Coordinator 수행 (Worker는 commit/push 금지 — P7-4/P7-5 선례).

## 워커 결정 기록 (AGENTS.md 규칙 7 — smallest reasonable choices, objection 시 조정 가능)

| 결정 | 선택 | 근거 |
|---|---|---|
| **W-1 helpers 파일명** | `evaluationReviewHelpers.ts` / `evidenceExplorerHelpers.ts` | 기존 관행 (repositoriesHelpers/detailHelpers/dashboardHelpers) = 화면명 기반; Page/View 파일명은 spec 원문 그대로 |
| **W-2 score 배지 색** | 점수 있음 = blue, 보류 = gray — **임계값 밴딩 없음** | 백엔드가 점수 밴드(상/중/하)를 정의하지 않음 — 밴딩 발명은 제품 정책 invention. 보류는 회색 (중립 상태), 점수는 파란색 (표면) |
| **W-3 recommendation 패널 필드 집합** | ruling 열거 그대로: category 배지 + confidence + summary/rationale + run 참조. evidence 링크·limitations는 패널에 표시하지 않음 | R-E2 원문 열거; :193 criterion-Evidence 연결은 평가 행 대상. 명세서 버튼 없음 (Flow D는 P7-7) |
| **W-4 recommendation "reasoning" 해석** | summary + rationale 2필드 모두 렌더 | RecommendationOut의 텍스트 필드가 이 2종 — ruling의 "reasoning"은 이 두 필드를 지칭 (EvaluationOut.reasoning과 별개 스키마) |
| **W-5 평가 행 created_at 표시** | formatDate (목록 관행) — 서비스 순서 `(created_at, id)`의 맥락 제공 | R-E2 필드 목록에 없으나 표시 무해 + 순서 passthrough 해석에 유용; 실행 상세 패널(풀 레코드) vs 목록(concise) 구분 관행 계승 |
| **W-6 evidence 행 null 필드 처리** | excerpt 행 생략 (spec 명시) / source_path·locator_json·content_hash null → em dash | excerpt만 "null이면 행 생략" 명시 — 나머지는 formatDate/formatFactValue 관행 (결측은 부재이지 부정 사실이 아님) |
| **W-7 category 배지 단일 스타일** | 9개 category 전체 neutral 1종 (`bg-gray-100 text-gray-800`) — 라벨이 wire 어휘, 색은 노이즈 | source_type 5종은 family 색 (palette 5색 재사용 — GITHUB_METADATA/STATIC_ANALYSIS blue 공유, 라벨로 구분); validity는 lifecycle 색 (GREEN/AMBER/RED) |
| **W-8 content_hash 절취** | 12자 prefix + `…`, 전체 값은 title attribute | "mono 절취 표시" 요구 + 값 자체는 관측 가능하게 (sha256 hex 64자 — 시각 절취만, 정보 손실 없음) |
| **W-9 validate pending 표시** | 진행 중 전 행 버튼 disabled, 라벨 "재검사" 유지 | 뷰는 `isValidatePending` boolean 수신 — per-row pending에는 페이지 상태 필요 (ruling 무요구); 전 행 disabled가 동기 실행의 정직한 표시 (P7-5 트리거 버튼 관행 미러) |
| **W-10 신규 테스트 50건 (추정 ~20-30 초과)** | evidence 클라이언트 4 / evaluationReviewHelpers 6 / evidenceExplorerHelpers 9 / EvaluationReviewView 11 / EvidenceExplorerView 12 / useEvaluationReview 2 / useEvidenceExplorer 4 / App +2 | 표면 completeness — R-E6 열거 표면 전수 (클라이언트 pin / 상태 4종×2 + stale×2 / score pin / escape pin / validate 3분 / 하이라이트 3분 / 정직 상태 3종 / mutation invalidation+404+결정적200 / factory key+URL) + W-1~W-9 결정 pin 가산. P7-5 W-7 선례 (추정 ~20-28 → 45건, 기록 후 수용). 기준선 147 전수 green + 신규만 증가 |
| **W-11 뷰 렌더 래퍼** | EvaluationReviewView 테스트는 MemoryRouter 래핑 (evidence Link 존재) / EvidenceExplorerView 테스트는 미래핑 (뷰에 Link·router hook 없음 — 하이라이트 파라미터는 페이지 소유) | react-router context는 Link 사용 시에만 필수 — 없는 의존을 발명하지 않음 (P7-5 W-6 관행) |
| **W-12 criterion 그룹핑 미구현** | 평가 행은 서비스 `(created_at, id)` 순서 flat 렌더 — 그룹핑 없음 | evaluation.ts docstring 노트("그룹핑은 P7-6 책임")와 R-E2 행 기반 목록 사이 해석 여지 — spec 원문(현 ruling) 우선, scope invention 회피. Coordinator 결정 사항으로 residual 기록 (P7-8 필터/정렬 wave 후보) |