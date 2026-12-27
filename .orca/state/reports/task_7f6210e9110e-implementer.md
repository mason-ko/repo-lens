# Phase 1-4: React 저장소 목록 페이지 — Implementer Report

- Task ID: task_7f6210e9110e
- Dispatch ID: ctx_95600bb8c51f
- Report outcome: SUCCEEDED
- Date: 2026-12-27 (로컬 KST 약 17:10–17:25)

## Summary

DEVELOPMENT_PLAN Phase 1 작업 7(저장소 선택 UI)을 구현했다. 고정 계약(P1-3 미러 원문) 기준으로
`GET /repositories` 목록 표시 + `POST /repositories/sync` 트리거 + 클라이언트 측 선택(§7.2 결정 5 —
영속화 금지)을 Tailwind 최소 대시보드 구성으로 구현하고, 백엔드/토큰 공백 상태에서는 **fetch mock 기반**
(vitest 44건)으로 검증했다. `npm run lint` / `npm test` / `npm run build` 전부 exit 0(신규 의존성 0,
`package.json` 불변). 실백엔드 연동은 범위 외(P1-3 미구현)이며 mock 검증이 태스크 완료 기준이다.

## 구현 동작

1. **API 클라이언트** (`src/api/repositories.ts`): contract 타입(`RepositoryOut` 16필드 — `local_path`
   제외, `SyncResult`, `ApiErrorDetail`) + `fetchRepositories()` / `syncRepositories()` fetch 래퍼
   (`config.ts`의 `apiBaseUrl` 사용). 오류는 `ApiRequestError`(status/code/retryAfter)로 정규화 —
   FastAPI `{"detail": {...}}` 및 래퍼 없는 detail 본문을 모두 허용, 본문 파싱 실패 시
   status 기반 폴백(401→AUTH_FAILED, 429→RATE_LIMITED, 502→GITHUB_UNREACHABLE, 기타→`HTTP_<status>`;
   fetch 자체 실패는 frontend-local sentinel `NETWORK_ERROR`/status 0 —/backend 계약 코드가 아님을 주석 명기).
   `describeSyncError()`로 code별 안내 메시지 매핑(401: GITHUB_TOKEN 설정 안내 — 토큰 자체는 다루지 않음,
   429: retry_after 초 표시, 502: 연결 실패 안내).
2. **react-query 훅** (`src/hooks/useRepositories.ts`): `useRepositories()`(query) +
   `useSyncRepositories()`(mutation — 성공 시 `['repositories']` invalidate, 요약 결과 반환).
   options factory(`repositoriesQueryOptions`, `syncMutationOptions`)를 export해 훅과 테스트가
   동일 배선을 공유.
3. **저장소 목록 UI**: 행 = 체크박스 + `full_name`(html_url 새 탭 링크, `rel="noopener noreferrer"`)
   + visibility 배지(PUBLIC=green / PRIVATE=amber — 작업 3 구분 표시) + `description`(null→"—")
   + `default_branch` + `updated_at_remote` + `last_synced_at`. 동기화 버튼(진행 중 disabled +
   "동기화 중…") → 결과 요약(`가져옴 N · 신규 N · 업데이트 N · 변경 없음 N`) / 오류 시 code별 안내.
   행별 체크박스 → `Set<id>` useState(영속화 금지 — localStorage 등 일절 없음) + "N개 선택됨" 카운트.
   4상태 UI: 로딩(skeleton 3행 animate-pulse, aria-busy) / 오류(메시지 + "다시 시도" refetch 버튼;
   데이터 보유 상태의 갱신 실패는 인라인 경고 + 기존 목록 유지) / 빈 목록("저장소가 없습니다 — 동기화
   버튼을 눌러…") / 목록. 스타일은 기존 플레이스홀더 톤(회색 계열, max-w 컨테이너) 유지, 장식 최소.
4. **테스트** (fetch mock 기반, 신규 npm 의존성 0): 상세는 §테스트 전략 결정 참조. 44건 전체 통과
   (기존 `config.test.ts` 1건 포함).

## 변경 파일 (쓰기 범위 `frontend/src/**` 내 — 전건 신규 except App.tsx)

| 파일 | 변경 |
|---|---|
| `frontend/src/api/repositories.ts` | 신규 — contract 타입 + fetch 래퍼 + 오류 정규화 + describeSyncError |
| `frontend/src/api/repositories.test.ts` | 신규 — 16건 (URL/본문 파싱, 빈 목록, 401/429/502 detail 매핑, 파싱 실패 폴백, NETWORK_ERROR, POST sync, 안내 메시지 6종) |
| `frontend/src/hooks/useRepositories.ts` | 신규 — query key + options factory + 2 훅 |
| `frontend/src/hooks/useRepositories.test.ts` | 신규 — 5건 (QueryObserver pending→success / 오류, MutationObserver 요약 반환 + invalidate→refetch 실측, mutate 오류 전파, query key 고정) |
| `frontend/src/pages/RepositoriesPage.tsx` | 신규 — 컨테이너(훅↔뷰 배선, 선택 useState) |
| `frontend/src/pages/RepositoriesPage.test.tsx` | 신규 — 3건 (SSR: 로딩 skeleton / 캐시 데이터 테이블 / 빈 상태) |
| `frontend/src/pages/RepositoriesView.tsx` | 신규 — 프레젠테이션 뷰(4상태 + 테이블 + 동기화 바 + 선택) |
| `frontend/src/pages/RepositoriesView.test.tsx` | 신규 — 13건 (SSR 4상태, 배지 매핑, 링크 속성, escaping, 선택 카운트/checked 행 분별, 동기화 요약, disabled, 401/429/502 안내) |
| `frontend/src/pages/repositoriesHelpers.ts` | 신규 — `toggleSelection`(불변) + `formatDate` |
| `frontend/src/pages/repositoriesHelpers.test.ts` | 신규 — 6건 (토글 add/remove/불변성, 날짜 포맷 3종) |
| `frontend/src/test/fixtures.ts` | 신규 — `makeRepository` factory + `jsonResponse` 헬퍼 |
| `frontend/src/App.tsx` | 수정 — Phase 0 플레이스홀더 → `<RepositoriesPage />` 셸 |

수정 금지 파일(`package.json`, `backend/**`, `docs/**`, `.github/**`) 변경 없음. git commit/push 없음.

## UI 구성 결정 기록 (태스크 위임 사항)

1. **페이지 분리**: App.tsx는 얇은 라우트 셸로 유지하고 `pages/RepositoriesPage.tsx`(컨테이너 —
   훅/상태) + `pages/RepositoriesView.tsx`(프레젠테이션 — props 기반 순수 렌더)로 분리.
   이유: (a) DOM 없는 테스트 환경에서 4상태 UI를 직접 검증하려면 props 기반 뷰가 필요,
   (b) 훅 배선과 렌더 로직 분리. Phase 7 대시보드 확장 시 뷰 재사용 지점이 됨.
2. **시간 표시 형식**: `updated_at_remote` / `last_synced_at`는 ISO date(`YYYY-MM-DD`, UTC slice)로
   표시, null → "—". 상대 시간("3일 전")은 기각 — 시계 의존성으로 테스트 비결정성 + 단일 사용자
   로컬 대시보드에 불필요한 복잡도. 비ISO 값도 "—" 폴백(결정 3: missing data ≠ negative fact).
3. **테스트 전략 (핵심 제약 대응)**: jsdom/testing-library 부재 + 신규 의존성 금지 → 4층 검증:
   (a) API 레이어: `vi.stubGlobal('fetch')` mock — 계약 URL/본문/오류 detail;
   (b) 훅 배선: react-query export `QueryObserver`/`MutationObserver`를 options factory와 함께 직접
   구동(서브스크래치로 API 시그니처 실측 확인 후 작성) — sync→invalidate→refetch가 fetch 호출
   카운트(1→2)로 실증됨;
   (c) UI 렌더: `react-dom/server` `renderToStaticMarkup`(node 환경, DOM 불필요) — 4상태 전부 +
   체크박스 checked 행 분별 + 동기화 요약/오류 안내;
   (d) 순수 함수: toggleSelection/formatDate 직접 단위 테스트.
   **한계 명기**: react-query SSR에서 오류 상태는 optimistic fetch-on-mount(`retryOnMount` 기본값)
   때문에 비결정적 → 컨테이너 SSR 테스트는 loading/success/empty만 주장하고 오류 UI는 뷰 레벨
  (props 직접 주입) +Observer 레벨(오류 데이터 흐름)로 분리 증명. 이벤트 핸들링(체크박스 onClick
   실행)은 DOM 부재로 미검증 — 토글 로직은 (d)로, 배선은 컨테이너 코드 리뷰로 커버.
4. **공통 픽스처 위치**: `src/test/fixtures.ts`(기존 테스트 디렉터리 관례가 없어 신규 결정 —
   colocated 관례 유지 + 4개 테스트 파일 공유 factory 필요).
5. **visibility 배지**: 계약 값(PUBLIC/PRIVATE)을 그대로 텍스트로 표시 + 색상 구분(green/amber).
   한국어 라벨(공개/비공개)은 API 값과의 1:1 매핑 가독성을 위해 기각.
6. **동기화 요약 포맷**: `가져옴 N · 신규 N · 업데이트 N · 변경 없음 N` (role="status").

## 실행 결과 (cwd `frontend/`, 실측)

| 명령 | 결과 |
|---|---|
| `npm run lint` (oxlint) | **exit 0** — warning/error 0건 (수정 1건: 테스트 내 unsafe optional chaining warning 제거 후 재실행) |
| `npm test` (vitest run) | **exit 0** — `Test Files 6 passed (6)`, `Tests 44 passed (44)` (기존 config.test.ts 포함) |
| `npm run build` (tsc -b + vite build) | **exit 0** — 144 modules transformed, `dist/` 생성 (JS 298.60 kB / gzip 93.91 kB) |

tsc 중간 실행에서 미사용 파라미터 1건(TS6133) 발견 → `_url` 수정 후 전체 3종 재실행해 최종 exit 0 확인.

## 검증 및 안전 점검

- **contract 일치**: `RepositoryOut` 16필드/타입이 P1-3 스펙 원문과 필드 레벨 일치(타입 주석에 계약
  인용 원문 포함). `SyncResult` 4카운트, 오류 detail `{code, message, retry_after?}` 매핑. drift 없음.
- **토큰/시크릿**: 프론트는 토큰을 읽지·전송하지 않음 — grep 스캔 결과 `GITHUB_TOKEN` 문구 전건이
  안내 메시지/테스트 assertion(백엔드 .env 설정 guide)뿐. 시크릿 0건.
- **신뢰 불가 콘텐츠**: description 등은 React 텍스트 렌더(기본 escaping) — `dangerouslySetInnerHTML`
  0건, hostile description(`<img onerror>`)가 `&lt;img`로 escape됨을 테스트로 증명(ARCHITECTURE §10).
- **선택 영속화 없음**: useState 메모리 상태만 — localStorage/sessionStorage/DB 쓰기 0건(§7.2 결정 5).
- **범위**: git status에서 내 변경은 `frontend/src/**` 12파일만. 단, 작업 트리에는 ** 병렬 P1-3
  워커의 backend 변경**(`backend/app/**`, alembic migration, backend tests, `pyproject.toml`,
  `env.py`) 및 타 태스크 리포트 2건이 untracked/modified로 혼재 — 내 범위 밖이며 건드리지 않음
  (Coordinator 커밋 시 태스크별 분리 권장).
- 챗봇/대시보드 고도화(Phase 7), 선택 영속화(Phase 2), GitHub 쓰기 없음 — CONSTRAINTS 준수.

## Risks

1. **실백엔드 미검증**: P1-3 미구현 + 토큰 공백으로 mock 기반 완료(태스크 기준 충족). P1-3 완료 후
   실제 `GET/POST` 연동 스모크(특히 detail 본문 shape — FastAPI 래퍼 유불문 모두 처리했으나) 권장.
2. **인터랙션 테스트 공백**: DOM 테스트 환경 부재로 체크박스/버튼 이벤트 실행 자체는 미검증
   (렌더 상태 + 순수 로직 + observer 배선으로 대체). jsdom/testing-library 도입은 별도 의존성
   결정 사안(Coordinator/제품 오너 승인 필요).
3. **SSR 오류 상태 caveat**: 컨테이너 레벨 오류 렌더는 react-query optimistic 거동으로 비결정적이라
   뷰 레벨 검증으로 분리함(§테스트 전략 3 명기). 브라우저 실동작에서는 표준 react-query 거동.
4. **병렬 워커 혼재 트리**: backend 변경이 같은 워크트리에 존재 — 커밋 분리 실패 시 범위 오염 위험
   (내 변경은 frontend/src 고정).

## Remaining work

- P1-3 백엔드 완료 후 실API 연동 스모크(별도 태스크 — 토큰 설정 사용자 의존, PROJECT_CONTEXT §7.2 결정 7).
- Phase 2: 선택 영속화 + clone 대상 선택 연동(범위 외).
- 제품 오너 승인 사안: 없음(위임된 워커 결정 6건은 §UI 구성 결정 기록에 명기).