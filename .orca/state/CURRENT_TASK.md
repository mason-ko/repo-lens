# Current Task

- **Task ID (runtime hint, machine-local):** P7-4 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_40f31d1df3fa
- **Title:** Phase 7-4: frontend 셸 + 상태 컴포넌트 + API 클라이언트 확장 + Settings 화면
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p7-4-frontend-shell.md`)
- **Acceptance criteria:** frontend 커맨드 계약 4종 exit 0 (npm ci/lint/test/build — baseline 76/76 + 신규 ~16-20건); http.ts 추출 + string-detail 확장 (기존 테스트 green 유지); 클라이언트 모듈 5종 contract-pinned; 라우트 테이블 7+catch-all; Settings 화면 4필드+gating 가이던스
- **Relevant context:** DOM 없음 관행 유지 (renderToStaticMarkup + QueryObserver factory — testing-library/jsdom 불도입), 백엔드 무접촉 (731+4 불변), 신규 의존성 불요 (react-router 8.5.5/react-query 5.108.9 설치됨), contract 출처 = 백엔드 라우터 docstring 5종
- **Report:** `.orca/state/reports/task_11d084d57f94-implementer.md` 예정 (라우트 테이블 최종 형태 + http 추출 증명 필수)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.