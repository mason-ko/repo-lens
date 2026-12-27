# Current Task

- **Task ID (runtime hint, machine-local):** P7-8 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_d11b1851cf3a
- **Title:** Phase 7-8: Evidence 필터·페이지네이션 + Explorer 정렬 + 진행 상태 감사 + 사용성 + 통합/E2E 테스트
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p7-8-filters-pagination-integration.md`)
- **Acceptance criteria:** frontend 커맨드 계약 4종 exit 0 (baseline 232 + 신규 ~25-40건, npm ci lockfile 재해결 예상); :192 필터(category/source_type 서버 배선, 어휘 verbatim 9+5 pin)+페이지네이션(count 정직 범위, 경계 disabled, runId 변경 offset 리셋)+정렬(Explorer 기본 passthrough pin/이름 코드포인트, 페이지 단위 정렬 거부 기록); :191 진행 상태 감사+Evaluation Review 헤더 배지(honest null)+폴링 거부 ruling 기록(동기 실행 P3-4); :195 사용성 findings 표+micro-fix; :201 integration 테스트(`frontend/src/integration/` jsdom docblock 격리 — Flow A 결정 경로+Flow D clipboard 복사 stub); backend/docs 무접촉(731+4 불변 — package.json direct devDeps 2건이 유일 예외); 기존 232 테스트 green(additive, 최소 의도 prop 갱신만)
- **Relevant context:** 동기 실행 계약 P3-4(폴링 거부 근거), R-E1 필터 UI 소유권(evidence.ts:53-56), P7-5 정렬 규율+dashboardHelpers top-5 인가 선례, P7-6 MemoryRouter/stubFetch/fixtures 관행, P7-7 viewProps 의도 갱신 선례(pin 약화 금지), fixtures 빌더 전수 존재. 이연 기록 전용: recommendation 연결 결정 UX(오너 큐 — R-X1 유지), evaluation.ts 그룹핑 문구 정정(P7-9 — contract identity 양측 동시), criterion 그룹핑 재논의 조건 검증(≤1/구현 없음), :198 실데이터(오너 대기 — 충족 주장 금지)
- **Report:** `.orca/state/reports/task_57724bd20e4f-implementer.md` 예정 (R-Y8 이연 4건 + R-Y4 폴링 거부 ruling + R-Y5 버전 선택 근거 기록 필수)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.