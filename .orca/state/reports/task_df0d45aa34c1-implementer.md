# Phase 0-4: Frontend React+TS 초기화 (스캐폴딩 + 의존성 + 빌드 smoke) — Implementer Report

- Task ID: task_df0d45aa34c1
- Dispatch ID: ctx_48c43f6bdc31
- Report outcome: SUCCEEDED
- Date: 2026-12-21

## Summary

DEVELOPMENT_PLAN Phase 0 작업 5에 따라 `frontend/` 패키지를 Vite react-ts 템플릿(create-vite v9.4.2)으로 스캐폴딩하고, 결정된 스택(Tailwind v4 + React Router 8.5.5 + TanStack Query 5.108.9)을 npm으로 설치·최소 연결했다. `VITE_API_BASE_URL` 연동(`frontend/.env.example` → `.env` 복사 + `src/config.ts` 설정 모듈)을 추가하고, `npm run build` 성공과 `npm run dev` 기동(HTTP 200)→종료 관측으로 smoke를 검증했다. 제품 범위 확대 없이 스캐폴딩 + 빌드 통과 수준 최소 연결만 구현했다.

실행 환경: Node v26.15.1 + npm 11.21.3 (P0-B 업그레이드 완료분). corepack/pnpm/yarn 미사용 — npm만 사용 (결정 #4).

버전 실측 (lockfile + `npm ls` 일치):

| 패키지 | 결정/매트릭스 | 설치 실측 (package-lock.json) | 상태 |
|---|---|---|---|
| react / react-dom | 19.3.1 | 19.3.1 | 일치 |
| vite | 8.4.5 | 8.4.5 | 일치 |
| @vitejs/plugin-react | 6.3.1 | 6.3.1 | 일치 |
| react-router | 8.5.5 | 8.5.5 | 일치 (패키지명 `react-router` 유지 확인 — npm registry 조회) |
| tailwindcss | 4.3.5 | 4.3.5 | 일치 |
| @tailwindcss/vite | 4.3.5 | 4.3.5 | 일치 (peer vite ^8 충족) |
| @tanstack/react-query | 5.108.9 | 5.108.9 | 일치 |
| typescript | 템플릿 기본값 (결정 #9) | **7.1.2** (`~7.1.2`, 매트릭스 기준선과 동일) | 기록 |

템플릿 부속 실측: create-vite v9.4.2, @types/node ^26.6.12, @types/react 19.3.4, @types/react-dom 19.3.0, 린터 oxlint ^1.98.0 (템플릿 기본 — eslint 아님).

RR 8.5.5 메타데이터 실측: `engines node >=22.22.0` (Node 26.15.1 충족), `peer react >=19.2.7` (react 19.3.1 충족).

## Files

신규 스캐폴딩 (create-vite react-ts 템플릿 생성분 + 본 작업 수정/추가분):

- `frontend/package.json`: 템플릿 생성 + 의존성 추가 — dependencies: react-router ^8.5.5, @tanstack/react-query ^5.108.9 / devDependencies: tailwindcss ^4.3.5, @tailwindcss/vite ^4.3.5
- `frontend/package-lock.json`: 신규 (npm 설치 산출물, 트리 존재 확인 — 커밋은 Coordinator)
- `frontend/vite.config.ts`: 수정 — `@tailwindcss/vite` 플러그인 추가 (react 플러그인 유지)
- `frontend/src/index.css`: 수정 — 템플릿 데모 CSS 대체, Tailwind v4 방식 `@import "tailwindcss";` 1줄
- `frontend/src/main.tsx`: 수정 — 최소 구성: `QueryClientProvider`(QueryClient) > `BrowserRouter` > `Routes` > `Route path="/" element={<App />}`
- `frontend/src/App.tsx`: 수정 — 템플릿 데모 화면 대체, Tailwind 유틸리티 클래스를 쓰는 최소 placeholder (RepoLens 제목 + `apiBaseUrl` 표시). 비즈니스 화면 없음
- `frontend/src/config.ts`: 신규 — `import.meta.env.VITE_API_BASE_URL` 읽는 설정 모듈, fallback `http://127.0.0.1:8000`
- `frontend/src/vite-env.d.ts`: 신규 — `ImportMetaEnv.VITE_API_BASE_URL?: string` 타입 보강 (vite/client types 유지)
- `frontend/.env.example`: 신규 — `VITE_API_BASE_URL=http://127.0.0.1:8000` (루트 .env.example의 Frontend 섹션과 동일 값)
- `frontend/.env`: `.env.example`에서 복사 (로컬 파일 — git ignored 확인)
- `frontend/src/App.css`: 삭제 — 데모 App.tsx 대체로 참조 제거 (Tailwind preflight와 충돌 소지)
- 템플릿 생성분 유지: `frontend/index.html`, `frontend/tsconfig*.json`, `frontend/.oxlintrc.json`, `frontend/.gitignore`, `frontend/README.md`, `frontend/public/favicon.svg`, `frontend/public/icons.svg`, `frontend/src/assets/{hero.png,react.svg,vite.svg}` ( 데모 잔여물 — 미참조, 번들 미포함, 무해)

보고서: `.orca/state/reports/task_df0d45aa34c1-implementer.md` (본 파일).

범위 외 변경 없음: `docs/`, 루트 파일(README/AGENTS/.gitignore/루트 .env.example), `backend/`, `workspace/` 미수정.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `npm view <pkg> version` (registry 사전 확인) | PASS | react 19.3.1, vite 8.4.5, typescript 7.1.2, react-router 8.5.5, tailwindcss 4.3.5, @tailwindcss/vite 4.3.5, @tanstack/react-query 5.108.9 — 매트릭스 전 항목 일치 (2026-12-21 조회) |
| `npm create -y vite@latest frontend -- --template react-ts` | PASS | `create-vite v9.4.2 ... Scaffolding project in C:\dev\repo-lens\frontend... Done.` (비대화형, exit 0) |
| `npm install react-router@8.5.5 @tanstack/react-query@5.108.9` + `npm install -D tailwindcss@4.3.5 @tailwindcss/vite@4.3.5` | PASS | `found 0 vulnerabilities` ×2; `npm ls` 결과: react-router@8.5.5, tailwindcss@4.3.5, @tailwindcss/vite@4.3.5, @tanstack/react-query@5.108.9, react@19.3.1, vite@8.4.5, typescript@7.1.2, @vitejs/plugin-react@6.3.1 — peer/engines 위반 없음 |
| `npm run build` (`tsc -b && vite build`) | PASS | `vite v8.4.5 building client environment for production... ✓ 139 modules transformed. dist/index.html 0.45 kB, dist/assets/index-*.css 7.30 kB, dist/assets/index-*.js 281.97 kB — ✓ built in 130ms`, exit 0 (tsc 타입체크 포함 통과) |
| 빌드 산출물에 Tailwind/RR 연결 증거 | PASS | dist CSS 내 `tailwindcss v4.3.5` 마커 + `max-w-2xl`/`text-gray-600` 유틸리티 검출; dist JS 내 react-router 코드 검출 (TQ는 번들 내 심벌 이름 미노출이나 tsc+vite 해석 성공으로 연결 확인) |
| `npm run lint` (oxlint, 템플릿 기본) | PASS | exit 0, 경고/오류 없음 |
| `npm run dev` 기동 관측 | PASS | `VITE v8.4.5 ready in 264 ms`, `➜ Local: http://localhost:5173/` — `curl http://localhost:5173/` → **HTTP 200**, 응답 HTML에 `/@vite/client` + `/@react-refresh` (dev 모드 확인) |
| `npm run dev` 종료 관측 | PASS | netstat 리스너 PID 4680 `taskkill /T /F` → `port 5173 closed - dev server terminated` |
| `package-lock.json` 트리 존재 | PASS | `frontend/package-lock.json` 73,897 bytes; lockfile 버전 추출표 §Summary와 일치 |
| git ignore 동작 | PASS | `git check-ignore -v`: `frontend/.env` → 루트 `.gitignore:6:.env` 적용(무시), `frontend/.env.example` → `!.env.example` 재허용(추적 가능); `node_modules/`, `dist/`도 무시 확인 |
| git status 범위 | PASS | 본 작업 변경분 = `frontend/` (untracked 신규) + 보고서 1건. 조사 중 확인된 동시 변경분(`backend/app/infrastructure/` — P0-3 워커, `.orca/state/CURRENT_TASK.md`·`STATE.md` — Coordinator)은 OWNERSHIP 범위 외이므로 미개입 |
| 설계 문서/루트 파일 무수정 | PASS | `docs/`, README.md, AGENTS.md, .gitignore, 루트 .env.example — git status 변경 없음 |

비고 (smoke 중 관측된 환경 사실): Windows에서 vite dev 서버는 `[::1]:5173` (IPv6 localhost)에 리스닝하며, 콘솔 출력의 포트 번호에 ANSI 이스케이프 코드가 포함된다 — 자동화 파이프라인(P0-7 CI 등)에서 로그 파싱 시 유의.

## Acceptance criteria

- [x] frontend/ 스캐폴딩 완료 — react-ts 템플릿 (create-vite v9.4.2; TS 7.1.2 / Vite 8.4.5 실측 기록 — §Summary 표, 결정 #9 기록 완료)
- [x] 의존성 설치 성공 — react-router 8.5.5, tailwindcss 4.3.5, @tanstack/react-query 5.108.9 실측 일치 (package.json/lockfile/npm ls 증거 — §Verification)
- [x] Tailwind v4 + RR + TQ 구성이 빌드 통과 수준 최소 연결 (vite.config 플러그인 + CSS import / BrowserRouter-Routes-Route 1개 라우트 / QueryClientProvider — 빌드 exit 0, §Verification)
- [x] VITE_API_BASE_URL 연동 존재 (`frontend/.env.example` + `.env` 복사 + `src/config.ts`가 import.meta.env 읽음 — App placeholder에 표시)
- [x] `npm run build` 성공 실관측 + `npm run dev` 기동/종료 관측 (HTTP 200 → taskkill → 포트 닫힘 확인 — §Verification)
- [x] package-lock.json 트리 존재 (커밋은 Coordinator)
- [x] git status 변경분이 frontend/ (+ 보고서) 내이다 (동시 디스패치 변경분은 미개입 — §Verification)

## Risks and limitations

- `package.json`은 캐럿 범위(^/~), 정확 버전 고정은 lockfile이 담당 (ARCHITECTURE §3 lockfile 전략 — 커밋 시 `package-lock.json` 동행 필수, Coordinator).
- 템플릿 데모 자산 `src/assets/{hero.png,react.svg,vite.svg}`가 미참조로 남아 있다 (번들 미포함, 무해) — 정리 여부는 Phase 7 UI 작업 시 결정 가능.
- dev 서버 기본 바인딩이 localhost(IPv6 ::1)이며 `--host` 미사용 — 로컬 smoke 외 네트워크 노출 없음 (의도된 상태).
- CI(P0-7)에서 Windows 로컬과 ubuntu runner 간 포트/리스너 관측 방식 차이는 smoke 스크립트 재작성 시 유의.
- `frontend/.env`는 git ignored — 신규 환경 부트스트랩 시 `.env.example` 복사 단계가 필요 (문서화는 P0-8 범위).
- 프론트엔드 테스트 러너(vitest, 결정 #6)는 본 태스크 범위 외 — 테스트 파일 없음 (P0-6에서 구성).

## Remaining work

- 본 태스크 범위 내: 없음.
- 후속 (타 태스크): Coordinator의 `frontend/` + lockfile 커밋, P0-6 (lint/test 명령 구성 — oxlint는 템플릿 기본으로 이미 동작), P0-8 (개발 실행 문서에 frontend 부트스트랩 명령 기록), Phase 7 onward (실제 대시보드 화면).